"""ClinicalTrials.gov v2 REST fetcher.

Endpoint: https://clinicaltrials.gov/api/v2/studies/<NCT>
Returns the full study record (protocolSection + statusModule + derivedSection).
"""

from __future__ import annotations

from shared.gold_layer.fetchers._common import FetcherError, get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

CT_API_BASE = "https://clinicaltrials.gov/api/v2"


async def fetch_clinicaltrials(nct_id: str) -> SourceRecord:
    """Pull a study record by NCT id.

    Raises FetcherError(code='not_found') for unknown NCTs.
    """
    nct_id = nct_id.upper().strip()
    if not nct_id.startswith("NCT"):
        raise ValueError(f"NCT id must start with 'NCT', got {nct_id!r}")

    url = f"{CT_API_BASE}/studies/{nct_id}"
    try:
        data = await get_json(url, params={"format": "json"})
    except FetcherError:
        raise

    protocol = data.get("protocolSection", {}) or {}
    status = (protocol.get("statusModule") or {}).get("overallStatus", "")
    last_update = (
        (protocol.get("statusModule") or {}).get("lastUpdatePostDateStruct") or {}
    ).get("date") or utc_now_iso()[:10]

    return SourceRecord(
        source_name="clinicaltrials",
        source_url=f"https://clinicaltrials.gov/study/{nct_id}",
        snapshot_date=str(last_update),
        raw_payload=data,
        quote_index={
            "official_title": (protocol.get("identificationModule") or {}).get(
                "officialTitle", ""
            ),
            "brief_title": (protocol.get("identificationModule") or {}).get(
                "briefTitle", ""
            ),
            "overall_status": status,
            "phase": ", ".join(
                (protocol.get("designModule") or {}).get("phases", []) or []
            ),
        },
    )
