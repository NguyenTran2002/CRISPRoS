"""Mutalyzer v3 REST fetcher for HGVS variant normalization.

Endpoint: https://mutalyzer.nl/api/normalize/<hgvs>
Returns the normalized variant + equivalent descriptions across coordinate
systems.
"""

from __future__ import annotations

from urllib.parse import quote

from shared.gold_layer.fetchers._common import get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

MUTALYZER_BASE = "https://mutalyzer.nl/api"


async def fetch_mutalyzer(hgvs: str) -> SourceRecord:
    url = f"{MUTALYZER_BASE}/normalize/{quote(hgvs, safe=':>.()_+- ')}"
    data = await get_json(url)
    return SourceRecord(
        source_name="mutalyzer",
        source_url=url,
        snapshot_date=utc_now_iso()[:10],
        raw_payload=data,
        quote_index={
            "input": str(data.get("input_description", "")),
            "normalized": str(data.get("normalized_description", "")),
        },
    )
