"""Pydantic schemas for Phase 2 resolution tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LookupVariantInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        min_length=1,
        description="HGVS / rsID / VCV ID / freeform symbol+variant",
    )


class ClinVarRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vcv_id: str
    hgvs_canonical: str | None
    gene_symbol: str | None
    classification: str | None
    review_status: str | None
    last_evaluated: str | None
    raw_clinvar_url: str


class LookupVariantOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    records: list[ClinVarRecord] = Field(max_length=5)
    total_hits: int


class LookupGeneInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        min_length=1,
        description="alias, official symbol, or NCBI Gene ID",
    )


class LookupGeneOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    ncbi_gene_id: str | None
    hgnc_id: str | None
    hgnc_symbol: str | None
    aliases: list[str] = Field(default_factory=list)
    description: str | None
    chromosome: str | None
    type_of_gene: str | None
    mane_select_transcript: str | None


class GeneAssociation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gene_symbol: str | None
    gene_mim: str | None
    inheritance: str | None
    phenotype_mim: str | None


class LookupDiseaseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1)


class LookupDiseaseOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    mim_number: str | None
    preferred_title: str | None
    alternative_titles: list[str] = Field(default_factory=list)
    gene_associations: list[GeneAssociation] = Field(default_factory=list)
    summary_excerpt: str | None


class FetchReferenceSequenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accession: str = Field(
        min_length=1,
        description="NCBI nucleotide accession (e.g., NC_000011.10)",
    )
    start: int = Field(ge=1, description="1-based inclusive")
    end: int = Field(ge=1, description="1-based inclusive")
    strand: Literal["+", "-"] = "+"


class FetchReferenceSequenceOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accession: str
    start: int
    end: int
    strand: Literal["+", "-"]
    sequence: str
    assembly: Literal["GRCh38.p14"] = "GRCh38.p14"
