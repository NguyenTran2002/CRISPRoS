"""Crossref REST fetcher.

Endpoint: https://api.crossref.org/works/<DOI>
Useful for A3 reference-resolvability checks and DOI→PMID alignment.
"""

from __future__ import annotations

from urllib.parse import quote

from shared.gold_layer.fetchers._common import get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

CROSSREF_BASE = "https://api.crossref.org/works"


async def fetch_crossref(doi: str) -> SourceRecord:
    doi = doi.strip().removeprefix("https://doi.org/").removeprefix("doi.org/")
    url = f"{CROSSREF_BASE}/{quote(doi, safe='')}"
    data = await get_json(url, headers={"User-Agent": "CRISPRoS/0.1 (gold-layer extractor)"})
    msg = data.get("message") or {}
    return SourceRecord(
        source_name="crossref",
        source_url=f"https://doi.org/{doi}",
        snapshot_date=str(msg.get("indexed", {}).get("date-time", utc_now_iso()))[:10],
        raw_payload=msg,
        quote_index={
            "title": (msg.get("title") or [""])[0] if msg.get("title") else "",
            "container-title": (msg.get("container-title") or [""])[0]
            if msg.get("container-title")
            else "",
            "DOI": msg.get("DOI", ""),
            "issued": str(msg.get("issued", "")),
        },
    )
