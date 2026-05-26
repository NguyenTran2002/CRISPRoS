"""A10 — sgRNA narrative-vs-numerical consistency.

Grader checks consistency between narrative claims (which gene, which
strategy) and the numerical specifics (spacer sequence, PAM, target
coordinate, on-target/off-target counts). Fields capture the literature-
documented values; the grader fails the model if its numerical answer
contradicts what the cited source actually reports.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class A10Fields(BaseModel):
    program_or_therapy_name: str
    target_gene: str | None = None
    target_locus_description: str | None = None
    spacer_sequence_5_to_3: str | None = Field(
        default=None,
        description="sgRNA spacer in 5'→3' DNA orientation, ACGT only",
    )
    spacer_length: int | None = None
    pam: str | None = Field(
        default=None,
        description="Specific PAM if known, e.g. 'AGG', 'TTTC'; or class",
    )
    pam_class: str | None = Field(
        default=None,
        description="PAM class: 'NGG', 'TTTV', 'NNGRRT', etc.",
    )
    strand: str | None = Field(
        default=None,
        description="'+' or '-' (or 'sense'/'antisense') if specified",
    )
    on_target_editing_efficiency_pct: float | None = Field(
        default=None,
        description="Reported on-target editing efficiency as a percentage",
    )
    off_target_sites_assayed: int | None = None
    off_target_sites_with_detected_editing: int | None = None
    primary_citation_pmid: str | None = None
    citation_figure_or_table: str | None = Field(
        default=None,
        description=(
            "Which figure/table in the citation supports the numbers, "
            "e.g. 'Fig 2B', 'Table S3'"
        ),
    )
