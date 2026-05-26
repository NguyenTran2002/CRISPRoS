"""Pydantic schemas for Phase-3 variant characterization tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Canonical wording sourced from docs/architecture-v2.md §2.3 item 3.
IN_SILICO_CAVEAT = (
    "In-silico predictions only. Clinical use requires experimental validation. "
    "Off-target predictions in particular have a published validation gap "
    "(Park 2022: in-silico CFD top-10 validation 62-67% vs experimental 97.5%)."
)


class LookupUniprotDomainsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gene_symbol: str | None = None
    uniprot_id: str | None = None  # e.g., "P68871"
    protein_position: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _exactly_one_handle(self) -> LookupUniprotDomainsInput:
        has_gene = self.gene_symbol is not None and self.gene_symbol.strip() != ""
        has_uniprot = self.uniprot_id is not None and self.uniprot_id.strip() != ""
        if has_gene == has_uniprot:
            raise ValueError("Provide exactly one of gene_symbol or uniprot_id")
        return self


class UniprotFeature(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feature_type: str  # "Domain" | "Region" | "Active site" | etc.
    name: str | None
    start: int
    end: int
    evidence: str | None  # ECO code or human-readable string if present


class LookupUniprotDomainsOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uniprot_id: str | None
    recommended_name: str | None
    length: int | None
    domains: list[UniprotFeature] = Field(default_factory=list)
    features_at_position: list[UniprotFeature] | None = None


# ----- characterize_variant_effect ------------------------------------------


class AlphaMissenseScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    am_pathogenicity: float = Field(ge=0.0, le=1.0)
    am_class: Literal["likely_benign", "ambiguous", "likely_pathogenic"]
    transcript_id: str | None  # gnomAD reports per-transcript


class Esm2Score(BaseModel):
    model_config = ConfigDict(extra="forbid")

    llr: float  # log(P(variant)/P(wildtype)) at the substituted position
    model_id: Literal["facebook/esm2_t33_650M_UR50D"]


class GnomadConstraint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gene_symbol: str | None
    transcript_id: str | None
    pli: float | None  # probability of LoF intolerance
    loeuf: float | None  # LOF observed/expected upper bound
    mis_z: float | None  # missense Z-score
    syn_z: float | None  # synonymous Z-score


class CharacterizeVariantEffectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hgvs_p: str = Field(min_length=3, description="protein HGVS, e.g., 'p.Glu7Val' or 'p.E6V'")
    transcript_id: str | None = None  # MANE Select preferred (e.g., "ENST00000335295")
    gene_symbol: str = Field(min_length=1)


class CharacterizeVariantEffectOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: CharacterizeVariantEffectInput
    alphamissense: AlphaMissenseScore | None
    esm2: Esm2Score | None
    logofunc: None = None  # always None in v1; serialized for shape stability
    gnomad_constraint: GnomadConstraint | None
    deferred_components: list[str]  # always includes "logofunc" in v1
    in_silico_caveat: str
