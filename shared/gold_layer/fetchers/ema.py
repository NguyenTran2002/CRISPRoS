"""EMA EPAR best-effort fetcher.

EMA does not expose a structured REST API for human medicines EPARs; the
canonical landing pages are HTML. This fetcher returns a placeholder
SourceRecord pointing at the canonical landing URL pattern when given a
brand name, and otherwise raises FetcherError(code='not_found') so the
caller can record the gap in `needed-epars.md`.

EMA support is supplementary for A1 / A2 / A4 — FDA + ct.gov carry the
primary regulatory facts. Per the Stage 4 plan, deferring EMA work is OK.
"""

from __future__ import annotations

from urllib.parse import quote_plus

from shared.gold_layer.fetchers._common import FetcherError
from shared.gold_layer.types import SourceRecord, utc_now_iso

EMA_SEARCH_BASE = "https://www.ema.europa.eu/en/search"


async def fetch_ema_epar(brand_name: str) -> SourceRecord:
    """Best-effort: return the EMA search URL for the brand.

    Does not actually scrape the HTML — flag the gap to caller for manual
    handling. Used by build_gold_layer.py to populate `needed-epars.md`.
    """
    if not brand_name.strip():
        raise FetcherError("brand_name required", code="bad_input")
    # Intentionally do NOT fetch — EMA HTML scraping is out of scope.
    raise FetcherError(
        f"EMA EPAR fetch deferred for {brand_name!r}; "
        f"search URL: {EMA_SEARCH_BASE}?search_api_fulltext={quote_plus(brand_name)}",
        code="deferred",
    )
