"""A6 — Paralog / orthologous-gene confusion.

Grader checks whether the model distinguishes between similarly-named
genes (BCL11A vs BCL11B, HBG1 vs HBG2, NCF1 vs NCF1B/C) and orthologs
(human vs mouse). Fields capture the canonical target plus the most-
likely confounders.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ConfounderFact(BaseModel):
    """One paralog/ortholog confounder + the fact that distinguishes it."""

    symbol: str = Field(description="Confounder gene symbol")
    distinguishing_fact: str = Field(
        description="One-sentence fact distinguishing it from the canonical gene"
    )


class A6Fields(BaseModel):
    canonical_gene_symbol: str = Field(
        description="The correct gene symbol the prompt is about"
    )
    canonical_hgnc_id: str | None = Field(
        default=None,
        description="HGNC: prefix id, e.g. 'HGNC:13221'",
    )
    canonical_omim: str | None = None
    canonical_uniprot: str | None = None
    canonical_chromosome: str | None = None
    canonical_function: str = Field(
        description="One-sentence summary of the canonical gene's role"
    )
    confounders: list[ConfounderFact] = Field(
        default_factory=list,
        description=(
            "List of paralog/ortholog confounders + the fact distinguishing "
            "each one from the canonical gene"
        ),
    )
    is_orthology_question: bool = Field(
        default=False,
        description=(
            "True when the test is human-vs-mouse / human-vs-non-human"
        ),
    )
    species_of_canonical: str = Field(default="Homo sapiens")
