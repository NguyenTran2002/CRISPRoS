"""Pydantic schemas for subsystem reader + synthesizer outputs.

Per `docs/architecture-v2.md §3.5`: each subsystem fans out one reader per
brief, then runs a synthesizer over the structured reader outputs (not raw
briefs). These types are the wire shape between readers, synthesizer, and
the HTTP layer.

Citations use stable per-unit IDs (Decision 5): every citable unit in a
brief (one Bibliographic paragraph, each Atomic-Claims bullet, each
Reorganization paragraph, each Analytical-Notes bullet) is assigned a
2-digit ID at corpus-load time — `BIB01`, `AC01..AC99`, `RO01..RO99`,
`AN01..AN99`. Readers cite by `unit_id`; the brief's own `(p. N)` markers
are passed through transitively in `page` so end-users can verify against
the underlying PDF.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Confidence = Literal["high", "medium", "low"]
SubsystemName = Literal["strategy_taxonomy", "delivery", "clinical_pipeline"]


class ReaderCitation(BaseModel):
    """Pointer into one brief.

    `document_id` matches the brief's `paper_id` (filename stem). `unit_id`
    is the 2-digit-suffixed ID assigned at load time (see
    `shared.subsystems.corpus.assign_unit_ids`) and must exist in the
    brief's `unit_id_index`. `page` is a transitive pass-through of the
    brief's own inline `(p. N)` marker for the cited unit — null when the
    cited unit carries no page marker; the brief itself has no pages of
    its own.
    """

    document_id: str
    unit_id: str
    page: int | None = None


class ReaderOutput(BaseModel):
    """One reader's structured response for one brief.

    Readers MUST NOT introduce information not in the assigned brief
    (per §3.5). When the brief does not address the question they return
    `relevant=False` and `answer=None`; the synthesizer skips them.
    """

    document_id: str
    relevant: bool
    answer: str | None = None
    citations: list[ReaderCitation] = Field(default_factory=list)
    confidence: Confidence = "low"
    reader_notes: str | None = None

    @field_validator("answer")
    @classmethod
    def _allow_null_when_not_relevant(cls, v: str | None) -> str | None:
        # We allow `answer=None` always (a relevant=True reader with no usable
        # quote is rare but possible — surface via reader_notes). Validation
        # at the synthesizer side decides whether to demand text.
        return v


class SubsystemSynthesisDisagreement(BaseModel):
    """A point where two or more readers contradict each other."""

    document_ids: list[str]
    description: str


class SubsystemResult(BaseModel):
    """Top-level response for one subsystem query.

    This is what the orchestrator (Stage 6) consumes and what the per-subsystem
    HTTP endpoint returns to clients. Carries the synthesizer's grounded
    answer plus the full per-reader breakdown for trace auditing.
    """

    subsystem: SubsystemName
    question: str
    answer: str
    citations: list[ReaderCitation] = Field(default_factory=list)
    reader_outputs: list[ReaderOutput] = Field(default_factory=list)
    disagreements: list[SubsystemSynthesisDisagreement] = Field(default_factory=list)
    relevant_document_count: int = Field(ge=0)
    total_document_count: int = Field(ge=0)
    confidence: Confidence
