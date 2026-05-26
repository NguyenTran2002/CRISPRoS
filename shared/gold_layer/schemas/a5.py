"""A5 — HGVS round-trip / Tier-2 semantic equivalence.

Grader checks coordinate-system handling, transcript ambiguity, strand
direction, and 3'-rule normalization. Fields capture the variant in
multiple HGVS conventions so the grader can detect semantic-equivalence
errors regardless of which form the model returned.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class A5Fields(BaseModel):
    canonical_variant_name: str = Field(
        description="Preferred display name, e.g. 'HBB p.Glu7Val (sickle)'"
    )
    gene_symbol: str = Field(description="HGNC gene symbol")
    mane_select_transcript: str | None = Field(
        default=None,
        description="MANE Select RefSeq transcript ID, e.g. 'NM_000518.5'",
    )
    hgvs_g: str | None = Field(
        default=None,
        description="Genomic HGVS, e.g. 'NC_000011.10:g.5227002T>A'",
    )
    hgvs_c: str | None = Field(
        default=None,
        description="Coding HGVS, e.g. 'NM_000518.5:c.20A>T'",
    )
    hgvs_p: str | None = Field(
        default=None,
        description="Protein HGVS (3-letter), e.g. 'NP_000509.1:p.Glu7Val'",
    )
    legacy_protein_name: str | None = Field(
        default=None,
        description="Legacy mature-protein numbering, e.g. 'p.Glu6Val'",
    )
    clinvar_vcv: str | None = None
    clinvar_rcv: str | None = None
    dbsnp_rs: str | None = None
    genome_assembly: str = Field(
        default="GRCh38",
        description="GRCh38 / GRCh37 / T2T-CHM13",
    )
    gene_strand: str | None = Field(
        default=None,
        description="'+' or '-' if relevant to the round-trip question",
    )
    notes: str | None = Field(
        default=None,
        description="Free-text notes on legacy/modern conversion subtleties",
    )
