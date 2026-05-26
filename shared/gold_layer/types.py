"""Shared envelopes for fetcher output + gold-layer records."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    """ISO-8601 UTC timestamp, second precision (the snapshot stamp)."""
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SourceRecord(BaseModel):
    """Single observation returned by a fetcher.

    `raw_payload` is the verbatim JSON / decoded text the source emitted
    (kept for downstream extraction + reproducibility). `quote_index` is a
    helper map of field-name → verbatim source snippet, populated by
    callers that want to pre-tag relevant quotes before extraction.
    """

    source_name: str = Field(
        description="Fetcher identifier, e.g. 'fda', 'clinicaltrials', 'clinvar'"
    )
    source_url: str = Field(description="Canonical URL the data came from")
    source_fetched_on: str = Field(
        default_factory=utc_now_iso,
        description="ISO-8601 UTC timestamp of the HTTP fetch",
    )
    snapshot_date: str = Field(
        description=(
            "ISO date that the underlying data represents (as-of date "
            "reported by the source, falls back to fetch date)"
        )
    )
    raw_payload: Any = Field(description="Decoded payload (dict, list, or text)")
    quote_index: dict[str, str] = Field(default_factory=dict)


class Provenance(BaseModel):
    """Slim provenance subset embedded in each gold record."""

    source_name: str
    source_url: str
    source_fetched_on: str
    snapshot_date: str
    quote: str = Field(
        description=(
            "Verbatim snippet from the source that justifies the extracted "
            "fields. Empty string when not applicable (rare)."
        )
    )


class GoldRecord(BaseModel):
    """One ground-truth record paired with one adversarial test case."""

    test_case_id: str
    category: str
    gold_fields: dict[str, Any] = Field(
        description=(
            "Category-specific atomic fields; structure is governed by the "
            "per-category Pydantic schema in shared.gold_layer.schemas.*"
        )
    )
    provenance: Provenance
    extractor_model: str = Field(
        default="gpt-5.5",
        description="Model id used to perform extraction (manifest-pinned)",
    )
    extractor_reasoning_effort: str = Field(
        default="xhigh",
        description="Reasoning effort level passed to the extractor",
    )
    extraction_cost_usd: float = Field(
        default=0.0, description="Cost of the extraction call in USD"
    )
    extracted_on: str = Field(default_factory=utc_now_iso)


class TestCase(BaseModel):
    """In-memory representation of one adversarial test prompt."""

    id: str
    category: str
    prompt_text: str
    expected_failure_mode: str
    gold_source_hint: str
    notes: str | None = None
