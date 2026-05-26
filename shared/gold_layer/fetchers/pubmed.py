"""PubMed fetcher via NCBI E-utilities (esummary + optional efetch).

Returns the article record. Use `with_abstract=True` to also pull the
abstract via efetch (extra request); default off to keep cost down.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from shared.config import get_settings
from shared.gold_layer.fetchers._common import FetcherError, get_json, get_text
from shared.gold_layer.types import SourceRecord, utc_now_iso

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _ncbi_common_params() -> dict[str, str]:
    s = get_settings()
    p: dict[str, str] = {"tool": s.ncbi_tool, "email": s.ncbi_email}
    if s.ncbi_api_key is not None:
        p["api_key"] = s.ncbi_api_key.get_secret_value()
    return p


async def fetch_pubmed(
    pmid: str, *, with_abstract: bool = False
) -> SourceRecord:
    pmid = pmid.strip()
    if not pmid.isdigit():
        raise ValueError(f"PMID must be numeric, got {pmid!r}")
    params = {"db": "pubmed", "id": pmid, "retmode": "json", **_ncbi_common_params()}
    data = await get_json(f"{EUTILS}/esummary.fcgi", params=params)
    record = (data.get("result") or {}).get(pmid)
    if not record:
        raise FetcherError(f"PubMed {pmid} not found", code="not_found")

    abstract = ""
    if with_abstract:
        try:
            xml = await get_text(
                f"{EUTILS}/efetch.fcgi",
                params={
                    "db": "pubmed",
                    "id": pmid,
                    "retmode": "xml",
                    "rettype": "abstract",
                    **_ncbi_common_params(),
                },
            )
            root = ET.fromstring(xml)
            parts = []
            for at in root.iter("AbstractText"):
                if at.text:
                    parts.append(at.text)
            abstract = "\n\n".join(parts)
        except (FetcherError, ET.ParseError):
            abstract = ""

    return SourceRecord(
        source_name="pubmed",
        source_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        snapshot_date=str(record.get("sortpubdate", "") or utc_now_iso()[:10])[:10],
        raw_payload={"summary": record, "abstract": abstract},
        quote_index={
            "title": record.get("title", ""),
            "fulljournalname": record.get("fulljournalname", ""),
            "abstract": abstract[:2000],
        },
    )
