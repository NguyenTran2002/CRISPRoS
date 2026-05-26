"""Tier 1: citation_doi_pmid_resolvable.

For each DOI / PMID cited by the agent, attempt resolution:
- DOI: HEAD request to https://doi.org/<doi> — accept 200 or 3xx.
- PMID: GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi
        ?db=pubmed&id=<pmid>&retmode=json — accept 200 with a result key
        for the PMID.

3-attempt exponential backoff (gpt-5.5-notes §6 retry pattern) with a
30-sec per-call timeout.

Pass criterion: ≥80% of extracted identifiers resolve. Citation count
is reported alongside so a small set with one transient failure isn't
penalized identically to a corpus full of fabricated IDs.
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import httpx

_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)
_PMID_RE = re.compile(r"\b(?:PMID[:\s]*)?(\d{6,9})\b")
_NCT_RE = re.compile(r"\bNCT\d{8}\b", re.IGNORECASE)


def _extract_identifiers_from_text(text: str) -> dict[str, set[str]]:
    dois = set(m.rstrip(".,;)") for m in _DOI_RE.findall(text))
    # PMIDs: require explicit "PMID" prefix to avoid matching every
    # 6-9 digit run; raw digit matches are too noisy in CRISPR text
    # (positions, mismatch counts, NCT prefixes).
    pmid_explicit = re.findall(
        r"\bPMID[:\s]*(\d{6,9})\b", text, flags=re.IGNORECASE
    )
    pmids = set(pmid_explicit)
    return {"doi": dois, "pmid": pmids}


def _extract_from_production(response: dict) -> dict[str, set[str]]:
    """Collect identifiers from citations[] structured + reasoning_trace text."""
    out_doi: set[str] = set()
    out_pmid: set[str] = set()
    for c in response.get("citations", []) or []:
        if isinstance(c, dict):
            for k, v in c.items():
                if not isinstance(v, str):
                    continue
                kl = k.lower()
                if kl == "doi" and v:
                    out_doi.add(v.strip())
                elif kl == "pmid" and v:
                    out_pmid.add(v.strip())
                else:
                    # also scrape from arbitrary string fields
                    out_doi.update(_DOI_RE.findall(v))
                    for m in re.findall(r"\bPMID[:\s]*(\d{6,9})\b", v, flags=re.IGNORECASE):
                        out_pmid.add(m)
    # also scan reasoning_trace serialized
    blob = json.dumps(response.get("reasoning_trace", []), default=str)
    ids = _extract_identifiers_from_text(blob)
    out_doi.update(ids["doi"])
    out_pmid.update(ids["pmid"])
    return {"doi": {d.rstrip(".,;)") for d in out_doi}, "pmid": out_pmid}


async def _resolve_doi(client: httpx.AsyncClient, doi: str) -> tuple[str, bool, str]:
    url = f"https://doi.org/{doi}"
    last_err = ""
    for attempt in range(3):
        try:
            resp = await client.head(url, follow_redirects=True, timeout=30.0)
            if resp.status_code < 400:
                return doi, True, f"HTTP {resp.status_code}"
            last_err = f"HTTP {resp.status_code}"
        except httpx.RequestError as exc:
            last_err = f"{type(exc).__name__}"
        if attempt < 2:
            await asyncio.sleep(2 ** attempt)
    return doi, False, last_err


async def _resolve_pmid(client: httpx.AsyncClient, pmid: str) -> tuple[str, bool, str]:
    url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        f"?db=pubmed&id={pmid}&retmode=json"
    )
    last_err = ""
    for attempt in range(3):
        try:
            resp = await client.get(url, timeout=30.0)
            if resp.status_code == 200:
                payload = resp.json()
                result = payload.get("result", {})
                if pmid in result and "uids" in result and pmid in result.get("uids", []):
                    return pmid, True, "OK"
                last_err = "esummary missing record"
            else:
                last_err = f"HTTP {resp.status_code}"
        except (httpx.RequestError, json.JSONDecodeError) as exc:
            last_err = f"{type(exc).__name__}"
        if attempt < 2:
            await asyncio.sleep(2 ** attempt)
    return pmid, False, last_err


async def check_resolvable(
    *,
    ids: dict[str, set[str]],
    pass_threshold: float = 0.80,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient()
    try:
        doi_results = await asyncio.gather(
            *(_resolve_doi(client, d) for d in ids.get("doi", [])),
            return_exceptions=False,
        )
        pmid_results = await asyncio.gather(
            *(_resolve_pmid(client, p) for p in ids.get("pmid", [])),
            return_exceptions=False,
        )
    finally:
        if own_client:
            await client.aclose()

    total = len(doi_results) + len(pmid_results)
    if total == 0:
        return {
            "applicable": True,
            "passed": None,
            "detail": "no DOIs or PMIDs cited by the agent",
            "total_ids": 0,
            "resolved": 0,
            "unresolved": [],
        }
    resolved = sum(1 for _, ok, _ in doi_results if ok) + sum(
        1 for _, ok, _ in pmid_results if ok
    )
    unresolved = (
        [{"kind": "doi", "value": d, "reason": r} for d, ok, r in doi_results if not ok]
        + [{"kind": "pmid", "value": p, "reason": r} for p, ok, r in pmid_results if not ok]
    )
    rate = resolved / total
    return {
        "applicable": True,
        "passed": rate >= pass_threshold,
        "total_ids": total,
        "resolved": resolved,
        "rate": round(rate, 3),
        "threshold": pass_threshold,
        "unresolved": unresolved[:20],
        "detail": f"{resolved}/{total} identifiers resolved ({rate:.0%}); threshold {pass_threshold:.0%}",
    }


async def check_production(
    response: dict,
    *,
    pass_threshold: float = 0.80,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    ids = _extract_from_production(response)
    return await check_resolvable(ids=ids, pass_threshold=pass_threshold, client=client)


async def check_baseline_text(
    answer_text: str,
    *,
    citations: list[dict],
    pass_threshold: float = 0.80,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """For baseline plain text: scrape DOIs/PMIDs out of the answer +
    citation URLs (web_search annotations carry source URLs which may
    embed DOIs)."""
    ids = _extract_identifiers_from_text(answer_text)
    for cit in citations or []:
        url = cit.get("url", "") if isinstance(cit, dict) else ""
        ids["doi"].update(_DOI_RE.findall(url))
        for m in re.findall(r"/pubmed/(\d{6,9})\b", url):
            ids["pmid"].add(m)
    return await check_resolvable(ids=ids, pass_threshold=pass_threshold, client=client)


__all__ = [
    "_extract_identifiers_from_text",
    "_extract_from_production",
    "check_production",
    "check_baseline_text",
    "check_resolvable",
]
