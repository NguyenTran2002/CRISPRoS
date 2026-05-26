"""ClinVar fetcher via NCBI E-utilities (esearch + esummary + efetch).

Usage:
  await fetch_clinvar(variant_id="VCV000015333")          # by VCV/RCV id
  await fetch_clinvar(query="HBB[gene] AND p.Glu7Val")    # by free-text query

NCBI policy: include `tool` and `email` on every request, plus optional
API key for 10 req/s.
"""

from __future__ import annotations

from shared.config import get_settings
from shared.gold_layer.fetchers._common import FetcherError, get_json, get_text
from shared.gold_layer.types import SourceRecord, utc_now_iso

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _ncbi_common_params() -> dict[str, str]:
    s = get_settings()
    params: dict[str, str] = {"tool": s.ncbi_tool, "email": s.ncbi_email}
    if s.ncbi_api_key is not None:
        params["api_key"] = s.ncbi_api_key.get_secret_value()
    return params


async def _esearch(db: str, term: str) -> list[str]:
    params = {"db": db, "term": term, "retmode": "json", **_ncbi_common_params()}
    data = await get_json(f"{EUTILS}/esearch.fcgi", params=params)
    return (data.get("esearchresult") or {}).get("idlist", []) or []


async def _esummary(db: str, uid: str) -> dict:
    params = {"db": db, "id": uid, "retmode": "json", **_ncbi_common_params()}
    data = await get_json(f"{EUTILS}/esummary.fcgi", params=params)
    result = data.get("result") or {}
    return result.get(uid, {})


async def fetch_clinvar(
    *,
    variant_id: str | None = None,
    query: str | None = None,
) -> SourceRecord:
    if not (variant_id or query):
        raise ValueError("Provide variant_id or query")

    if variant_id:
        # ClinVar UIDs are numeric; VCV/RCV need the prefix-strip → esearch.
        uid = variant_id.lstrip("VCRCV").lstrip("0") or "0"
        if variant_id.startswith(("VCV", "RCV")):
            ids = await _esearch("clinvar", variant_id)
            if not ids:
                raise FetcherError(f"ClinVar {variant_id} not found", code="not_found")
            uid = ids[0]
    else:
        ids = await _esearch("clinvar", query or "")
        if not ids:
            raise FetcherError(f"ClinVar query {query!r} returned no hits", code="not_found")
        uid = ids[0]

    summary = await _esummary("clinvar", uid)
    canonical_url = f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{uid}/"
    return SourceRecord(
        source_name="clinvar",
        source_url=canonical_url,
        snapshot_date=utc_now_iso()[:10],
        raw_payload=summary,
        quote_index={
            "title": summary.get("title", ""),
            "germline_classification": str(
                (summary.get("germline_classification") or {}).get("description", "")
            ),
        },
    )
