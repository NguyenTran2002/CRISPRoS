"""openFDA drug label fetcher.

Searches openFDA's `drug/label.json` endpoint by BLA/NDA application
number first; falls back to brand name and generic name on miss. Returns
the first matching label record wrapped in a SourceRecord.

OPENFDA_API_KEY is optional (anonymous = 240 req/min, key = 240k/day).
"""

from __future__ import annotations

from urllib.parse import quote_plus

from shared.config import get_settings
from shared.gold_layer.fetchers._common import FetcherError, get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

FDA_LABEL_URL = "https://api.fda.gov/drug/label.json"


def _maybe_api_key_param() -> dict[str, str]:
    settings = get_settings()
    if settings.openfda_api_key is not None:
        return {"api_key": settings.openfda_api_key.get_secret_value()}
    return {}


async def _search(query: str) -> dict | None:
    params = {"search": query, "limit": "1", **_maybe_api_key_param()}
    try:
        data = await get_json(FDA_LABEL_URL, params=params)
    except FetcherError as exc:
        if exc.code == "not_found":
            return None
        raise
    results = data.get("results") or []
    return results[0] if results else None


async def fetch_fda_label(
    *,
    application_number: str | None = None,
    brand_name: str | None = None,
    generic_name: str | None = None,
) -> SourceRecord:
    """Fetch the first matching FDA label record.

    Provide at least one of the three identifiers. They are tried in order
    of specificity (application number → brand → generic).
    """
    if not any((application_number, brand_name, generic_name)):
        raise ValueError(
            "fetch_fda_label requires application_number, brand_name, or generic_name"
        )

    matched: dict | None = None
    matched_via = ""
    if application_number:
        matched = await _search(f'openfda.application_number:"{application_number}"')
        matched_via = f"application_number={application_number}"
    if matched is None and brand_name:
        matched = await _search(
            f'openfda.brand_name:"{quote_plus(brand_name)}"'
        )
        matched_via = f"brand_name={brand_name}"
    if matched is None and generic_name:
        matched = await _search(
            f'openfda.generic_name:"{quote_plus(generic_name)}"'
        )
        matched_via = f"generic_name={generic_name}"
    if matched is None and brand_name:
        matched = await _search(
            f'openfda.substance_name:"{quote_plus(brand_name)}"'
        )
        matched_via = f"substance_name={brand_name}"

    if matched is None:
        raise FetcherError(
            f"No openFDA label found "
            f"(app={application_number}, brand={brand_name}, generic={generic_name})",
            code="not_found",
        )

    openfda = matched.get("openfda") or {}
    snapshot = matched.get("effective_time") or utc_now_iso()[:10]
    return SourceRecord(
        source_name="fda",
        source_url=f"{FDA_LABEL_URL}?search={matched_via}",
        snapshot_date=str(snapshot),
        raw_payload=matched,
        quote_index={
            "brand_name": " ".join(openfda.get("brand_name", []) or []),
            "generic_name": " ".join(openfda.get("generic_name", []) or []),
            "application_number": " ".join(openfda.get("application_number", []) or []),
        },
    )
