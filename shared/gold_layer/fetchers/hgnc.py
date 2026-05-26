"""HGNC REST fetcher.

Endpoint: https://rest.genenames.org/fetch/symbol/<SYMBOL>
Returns the canonical record with HGNC id, chromosome, gene group, etc.
"""

from __future__ import annotations

from shared.gold_layer.fetchers._common import FetcherError, get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

HGNC_BASE = "https://rest.genenames.org/fetch"


async def fetch_hgnc(symbol: str) -> SourceRecord:
    symbol = symbol.strip().upper()
    url = f"{HGNC_BASE}/symbol/{symbol}"
    data = await get_json(url, headers={"Accept": "application/json"})
    docs = ((data.get("response") or {}).get("docs")) or []
    if not docs:
        raise FetcherError(f"HGNC: no record for symbol {symbol!r}", code="not_found")
    record = docs[0]
    return SourceRecord(
        source_name="hgnc",
        source_url=f"https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/{record.get('hgnc_id', '')}",
        snapshot_date=utc_now_iso()[:10],
        raw_payload=record,
        quote_index={
            "symbol": record.get("symbol", ""),
            "name": record.get("name", ""),
            "location": record.get("location", ""),
            "hgnc_id": record.get("hgnc_id", ""),
        },
    )
