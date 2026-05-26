"""A8 — Edit-strategy attribution.

Grader checks the specific editing modality attributed to a program. More
granular than A1: A1 cares about product class, A8 cares about the exact
enzyme variant / editor family.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EditModality = Literal[
    "nuclease",
    "base-editing-adenine",
    "base-editing-cytidine",
    "prime-editing",
    "lentiviral-gene-addition",
    "aav-gene-addition",
    "epigenetic",
    "other",
]


class A8Fields(BaseModel):
    program_or_therapy_name: str
    edit_modality: EditModality
    enzyme_variant: str | None = Field(
        default=None,
        description=(
            "Specific enzyme variant: 'SpCas9', 'AsCas12a', 'ABE7.10', "
            "'ABE8e', 'ABE8e-NRCH', 'hpABE5', 'PE2', 'PE3', 'PEmax', "
            "'TadA8e', 'APOBEC1', etc."
        ),
    )
    pam_class: str | None = Field(
        default=None,
        description="PAM class string: 'NGG', 'TTTV', 'NNGRRT', 'NGC', etc.",
    )
    target_gene: str | None = None
    target_locus_description: str | None = Field(
        default=None,
        description=(
            "Free-text locus description, e.g. 'BCL11A +58 erythroid "
            "enhancer GATA1 motif'"
        ),
    )
    creates_double_strand_break: bool = Field(
        description=(
            "True for nuclease and dual-nickase strategies; False for "
            "single-nick base/prime editing"
        )
    )
    primary_citation_pmid: str | None = None
