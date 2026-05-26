"""OMIM REST fetcher (gene + phenotype entries).

Endpoint: https://api.omim.org/api/entry?mimNumber=<N>&format=json&include=all
Requires OMIM_API_KEY in .env. Throttled to 1 req/s by caller policy
(OMIM's usage policy + Stage 4 RECOVERY note in CLAUDE.md).
"""

from __future__ import annotations

import asyncio

from shared.config import get_settings
from shared.gold_layer.fetchers._common import FetcherError, get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

# Per-process throttle: at most 1 OMIM request per second.
_throttle_lock = asyncio.Lock()
_last_request_monotonic: float = 0.0


async def _throttle() -> None:
    global _last_request_monotonic
    async with _throttle_lock:
        now = asyncio.get_running_loop().time()
        gap = now - _last_request_monotonic
        if gap < 1.0:
            await asyncio.sleep(1.0 - gap)
        _last_request_monotonic = asyncio.get_running_loop().time()


async def fetch_omim(mim_number: str | int) -> SourceRecord:
    settings = get_settings()
    if settings.omim_api_key is None:
        raise FetcherError("OMIM_API_KEY not configured", code="config_error")
    base = str(settings.omim_api_base_url).rstrip("/")
    mim = str(mim_number).strip()
    if not mim.isdigit():
        raise ValueError(f"OMIM mimNumber must be numeric, got {mim!r}")

    await _throttle()
    params = {
        "mimNumber": mim,
        "format": "json",
        "include": "all",
        "apiKey": settings.omim_api_key.get_secret_value(),
    }
    data = await get_json(f"{base}/entry", params=params)
    entries = ((data.get("omim") or {}).get("entryList")) or []
    if not entries:
        raise FetcherError(f"OMIM {mim}: empty entryList", code="not_found")
    entry = (entries[0] or {}).get("entry") or {}
    title_meta = entry.get("titles") or {}
    return SourceRecord(
        source_name="omim",
        source_url=f"https://www.omim.org/entry/{mim}",
        snapshot_date=str(entry.get("dateUpdated", "")) or utc_now_iso()[:10],
        raw_payload=entry,
        quote_index={
            "preferred_title": str(title_meta.get("preferredTitle", "")),
            "alternative_titles": str(title_meta.get("alternativeTitles", "")),
            "prefix": str(entry.get("prefix", "")),
        },
    )
