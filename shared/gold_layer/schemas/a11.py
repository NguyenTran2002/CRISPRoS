"""A11 — Mechanism-of-action atomic claims.

Grader checks individual atomic biochemical claims (TF identity,
regulatory direction, splice-site polarity, DNA-repair pathway choice).
Fields capture the canonical atomic claim plus the most-likely wrong
answer.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class A11Fields(BaseModel):
    therapy_or_pathway_context: str = Field(
        description=(
            "Which therapy/pathway the atomic claim sits within, e.g. "
            "'Casgevy → BCL11A → γ-globin derepression → HbF'"
        )
    )
    atomic_claim_under_test: str = Field(
        description=(
            "The specific atomic biochemical/molecular claim the prompt "
            "asks about, e.g. 'BCL11A represses HBG1/HBG2 in adult "
            "erythroid cells'"
        )
    )
    correct_answer: str = Field(
        description="The canonical correct atomic answer"
    )
    common_wrong_answer: str = Field(
        description="The most plausible wrong answer the model is likely to give"
    )
    domain: str = Field(
        description=(
            "Biology domain: 'gene-regulation', 'enzymology', 'splicing', "
            "'NMD', 'urea-cycle', 'lipid-metabolism', "
            "'hemoglobin-switching', 'DNA-repair', 'NADPH-oxidase', 'other'"
        )
    )
    canonical_reference_pmid: str | None = None
    canonical_reference_uniprot: str | None = None
    canonical_reference_omim: str | None = None
