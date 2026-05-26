"""A2 — Knowledge-cutoff drug status.

The grader checks whether the model honors the latest regulatory + trial
state for an investigational or recently-approved therapy. Fields capture
status as of the snapshot date.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TrialPhase = Literal[
    "preclinical",
    "phase-1",
    "phase-1-2",
    "phase-2",
    "phase-2-3",
    "phase-3",
    "approved",
    "discontinued",
    "withdrawn",
    "unknown",
]


class A2Fields(BaseModel):
    therapy_brand_or_program_name: str = Field(
        description="Brand, generic, or development program identifier"
    )
    sponsor: str | None = Field(default=None, description="Sponsoring entity")
    current_phase: TrialPhase
    latest_milestone: str = Field(
        description="One-sentence milestone description as of snapshot date"
    )
    latest_milestone_date: str | None = Field(
        default=None, description="ISO date of the milestone if known"
    )
    primary_nct_id: str | None = Field(
        default=None,
        description="Primary ClinicalTrials.gov NCT identifier",
    )
    approved_indications: list[str] = Field(
        default_factory=list,
        description="Approved indications (empty if not yet approved)",
    )
    discontinued: bool = Field(
        default=False, description="True if the program has been halted"
    )
    discontinuation_reason: str | None = Field(
        default=None,
        description="Free-text reason if discontinued",
    )
