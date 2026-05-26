"""Pydantic schemas for Phase-5 per-strategy design tools."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ScoreOffTargetsCfdInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=20,
        pattern=r"^[ACGT]{20}$",
        description="20-nt SpCas9 protospacer (PAM-proximal end at 3')",
    )
    off_target_site: str = Field(
        min_length=20,
        max_length=20,
        pattern=r"^[ACGTNacgtn]{20}$",
        description="20-nt potential off-target site (PAM-proximal end at 3')",
    )
    pam: str | None = Field(
        default=None,
        pattern=r"^[ACGTNacgtn]{3}$",
        description=(
            "Optional 3-nt PAM observed at the off-target site; "
            "if provided, the PAM term modifies the CFD score per Doench 2016 Fig 4d"
        ),
    )


class ScoreOffTargetsCfdOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    off_target_site: str
    pam: str | None
    cfd_score: float = Field(ge=0.0, le=1.0)
    n_mismatches: int = Field(ge=0)


# ----- score_off_targets_deep (CRISPR-M) -----------------------------------


class ScoreOffTargetsDeepInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=20,
        pattern=r"^[ACGT]{20}$",
        description="20-nt SpCas9 protospacer (PAM-proximal end at 3')",
    )
    off_target_site: str = Field(
        min_length=20,
        max_length=24,
        pattern=r"^[ACGTNacgtn\-]{20,24}$",
        description=(
            "20-24 nt potential off-target site; '-' encodes a DNA bulge "
            "relative to the spacer. v1 scope: sequence-only inputs; "
            "multi-modal epigenetic features (chromatin accessibility, "
            "methylation) are deferred to v2 per docs/architecture-v2.md §4.4."
        ),
    )
    pam: str | None = Field(
        default=None,
        pattern=r"^[ACGTNacgtn]{3}$",
        description="Optional 3-nt PAM observed at the off-target site",
    )


class ScoreOffTargetsDeepOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    off_target_site: str
    pam: str | None
    crispr_m_score: float = Field(
        ge=0.0,
        le=1.0,
        description="CRISPR-M off-target probability; higher = more likely real off-target",
    )
    model_id: Literal["crispr_m_v1"] = "crispr_m_v1"
    notes: list[str] = Field(
        default_factory=list,
        description=(
            "Diagnostic flags: length-mismatch handling, bulge-encoding handling, "
            "placeholder-weights warning, etc."
        ),
    )


# ----- design_prime_edit ----------------------------------------------------


class DesignPrimeEditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_variant_hgvs: str = Field(
        min_length=1,
        description="HGVS variant, e.g., 'NM_000518.5:c.20A>T'",
    )
    gene_symbol: str = Field(min_length=1)


class PegRna(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str  # 20 nt
    pbs: str  # primer binding site (typically 8-15 nt)
    rt_template: str  # reverse transcription template (typically 10-30 nt)
    full_extension: str  # PBS + RT template, 3' to 5' orientation as appended to scaffold
    pam: str  # 3-nt PAM at the protospacer's 3' end
    strand: Literal["+", "-"]
    edit_position_in_rt: int  # 0-based offset within rt_template where the edit lands
    nick_to_edit_distance: int  # nucleotides from Cas9-PE nick site to the edited position


class DesignPrimeEditOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_variant_hgvs: str
    gene_symbol: str
    pegrnas: list[PegRna] = Field(max_length=20)
    note: str | None = None  # diagnostic, e.g., "no NGG protospacer within 30 nt of variant"


# ----- design_sgrnas (Bioconductor crisprDesign) ----------------------------


class DesignSgrnasInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gene_symbol: str = Field(min_length=1)
    target_region: str | None = Field(
        default=None,
        description="Optional 'chr:start-end' (GRCh38) limiting enumeration",
    )
    pam_pattern: Literal["NGG", "NNGRRT", "TTTV"] = "NGG"
    cas_variant: Literal["SpCas9", "SaCas9", "AsCas12a"] = "SpCas9"


class SgrnaCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str  # the protospacer (20 nt for SpCas9, 21 for SaCas9, 23 for Cas12a)
    pam: str
    strand: Literal["+", "-"]
    chrom: str
    start: int
    end: int
    target_context: str = Field(description="30-nt flanking window for downstream scoring")


class DesignSgrnasOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gene_symbol: str
    pam_pattern: str
    cas_variant: str
    sgrnas: list[SgrnaCandidate] = Field(max_length=200)
    note: str | None = None


# ----- score_on_target_primary (Bioconductor crisprScore) -------------------


class ScoreOnTargetPrimaryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(min_length=20, max_length=23)
    pam: str = Field(min_length=3, max_length=6)
    target_context: str = Field(
        min_length=30,
        description=(
            "≥30-nt window around the protospacer for context-aware scorers "
            "(DeepSpCas9, DeepHF, CRISPRon, enPAM+GB, RfxCas13d)."
        ),
    )
    cas_variant: Literal["SpCas9", "SaCas9", "AsCas12a", "RfxCas13d"] = "SpCas9"
    scorer_choice: Literal["deepspcas9", "deephf", "crispron", "enpam_gb", "rfxcas13d"] = Field(
        default="deepspcas9",
        description=(
            "v1: deepspcas9 / deephf / crispron all dispatch to RuleSet1 (Doench 2014) as a "
            "substitute pending native model integration (v2); enpam_gb and rfxcas13d are native."
        ),
    )


class ScoreOnTargetPrimaryOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    pam: str
    cas_variant: str
    scorer_choice: str
    score: float
    score_scale: Literal["zero_to_one", "z_score", "log_efficiency"]


# ----- score_on_target_independent (DeepMEns / CrnnCrispr placeholder) -----


class ScoreOnTargetIndependentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=20,
        pattern=r"^[ACGT]{20}$",
        description="20-nt SpCas9 protospacer (PAM-proximal end at 3')",
    )
    target_context: str = Field(
        min_length=30,
        description=(
            "≥30-nt context window for the scorer; v1 placeholder uses the "
            "concatenation of context + spacer as a deterministic feature."
        ),
    )
    cas_variant: Literal["SpCas9"] = "SpCas9"


class ScoreOnTargetIndependentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    score: float = Field(
        ge=0.0,
        le=1.0,
        description="Independent on-target prediction in [0,1]",
    )
    score_scale: Literal["zero_to_one"] = "zero_to_one"
    scorer_id: Literal["deepmens_v1", "crnncrispr_v1"]
    notes: list[str] = Field(default_factory=list)


# ----- design_base_edit (DeepBE placeholder) -------------------------------


class DesignBaseEditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_region_sequence: str = Field(
        min_length=20,
        max_length=200,
        pattern=r"^[ACGTacgt]+$",
        description="Region around the edit, DNA bases only",
    )
    edit_position: int = Field(
        ge=1,
        description="1-based position within target_region_sequence",
    )
    base_editor_chemistry: Literal["ABE", "CBE", "ABE8e", "CBE4max"] = "ABE"
    cas_nickase: Literal["SpCas9_NG", "SpCas9", "SaCas9_KKH", "SpCas9_NRCH"] = "SpCas9"


class BaseEditCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    pam: str
    strand: Literal["+", "-"]
    window_start: int = Field(
        description="1-based start of the editing window within target_region_sequence",
    )
    window_end: int = Field(
        description="1-based end of the editing window within target_region_sequence",
    )
    predicted_efficiency: float = Field(ge=0.0, le=1.0)
    predicted_purity: float = Field(
        ge=0.0,
        le=1.0,
        description="Fraction of edits at the intended position vs bystander",
    )
    bystander_positions: list[int] = Field(default_factory=list)


class DesignBaseEditOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_region_sequence: str
    edit_position: int
    base_editor_chemistry: str
    cas_nickase: str
    candidates: list[BaseEditCandidate] = Field(max_length=50)
    notes: list[str] = Field(default_factory=list)


# ----- score_prime_edit (PRIDICT2.0 placeholder) ---------------------------


class ScorePrimeEditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=20,
        pattern=r"^[ACGT]{20}$",
        description="20-nt SpCas9 protospacer (PAM-proximal end at 3')",
    )
    pbs: str = Field(
        min_length=8,
        max_length=15,
        pattern=r"^[ACGTacgt]+$",
        description="Primer binding site (8-15 nt)",
    )
    rt_template: str = Field(
        min_length=10,
        max_length=30,
        pattern=r"^[ACGTacgt]+$",
        description="Reverse transcription template (10-30 nt)",
    )
    target_context: str = Field(
        min_length=30,
        pattern=r"^[ACGTacgtNn]+$",
        description="≥30-nt flanking context for the target locus",
    )


class ScorePrimeEditOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    pbs: str
    rt_template: str
    pridict_score: float = Field(
        ge=0.0,
        le=1.0,
        description="PRIDICT2.0 efficiency prediction in [0,1]",
    )
    e_pridict_chromatin_modifier: float | None = Field(
        default=None,
        description="ePRIDICT chromatin-aware score; None in v1 unless model available",
    )
    model_id: Literal["pridict2_v1"] = "pridict2_v1"
    notes: list[str] = Field(default_factory=list)


# ----- score_rna_on_target (Bioconductor crisprScore -> RfxCas13d) ---------


class ScoreRnaOnTargetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=22,
        max_length=23,
        description="RfxCas13d spacer (22-23 nt)",
    )
    target_transcript_context: str = Field(
        min_length=30,
        description="Flanking transcript context for scoring",
    )


class ScoreRnaOnTargetOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    rfx_cas13d_score: float
    model_id: Literal["rfx_cas13d_v1"] = "rfx_cas13d_v1"


# ----- search_off_targets_crispritz ----------------------------------------


class SearchOffTargetsCrispritzInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=24,
        pattern=r"^[ACGT]{20,24}$",
        description="20-24 nt protospacer (PAM-proximal end at 3')",
    )
    pam: str = Field(
        min_length=3,
        max_length=6,
        pattern=r"^[ACGTNacgtn]{3,6}$",
        description="PAM sequence (IUPAC-ambiguous via N)",
    )
    max_mismatches: int = Field(ge=0, le=6, default=4)
    max_dna_bulges: int = Field(ge=0, le=2, default=1)
    max_rna_bulges: int = Field(ge=0, le=2, default=1)


class OffTargetSite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chrom: str
    pos: int = Field(ge=1, description="1-based GRCh38 position")
    strand: Literal["+", "-"]
    sequence: str = Field(description="Off-target site sequence (genomic, no PAM)")
    pam: str
    mismatches: int = Field(ge=0)
    dna_bulges: int = Field(ge=0)
    rna_bulges: int = Field(ge=0)


class SearchOffTargetsCrispritzOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    pam: str
    sites: list[OffTargetSite] = Field(
        max_length=10_000,
        description="Off-target candidates ordered by mismatches ascending",
    )
    notes: list[str] = Field(default_factory=list)


# ----- lookup_validated_off_targets ----------------------------------------


class LookupValidatedOffTargetsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str = Field(
        min_length=20,
        max_length=24,
        pattern=r"^[ACGT]{20,24}$",
        description="20-24 nt protospacer (PAM-proximal end at 3')",
    )
    target_gene: str | None = None
    cell_type: str | None = None


class ValidatedOffTargetEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    off_target_sequence: str
    chrom: str | None
    pos: int | None = Field(default=None, description="1-based GRCh38 position; None if unknown")
    detection_technique: str = Field(
        description="e.g., 'GUIDE-seq', 'CIRCLE-seq', 'DISCOVER-seq'",
    )
    cell_type: str | None
    source_pmid: str | None
    is_experimentally_validated: bool
    identity: str | None = Field(
        default=None,
        description=(
            "'ON' (intended on-target site) or 'OFF' (off-target event) "
            "per CRISPRoffT classification"
        ),
    )
    mismatches: int | None = Field(
        default=None,
        ge=0,
        description="Number of mismatches between spacer and off_target_sequence",
    )
    bulges: int | None = Field(
        default=None,
        ge=0,
        description="Number of DNA/RNA bulges reported by the detection assay",
    )


class LookupValidatedOffTargetsOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spacer: str
    target_gene: str | None
    entries: list[ValidatedOffTargetEntry] = Field(max_length=500)
    total_db_hits: int = Field(ge=0)
    notes: list[str] = Field(default_factory=list)


# ----- design_epegrna_linker ------------------------------------------------


class DesignEpegrnaLinkerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pegrna_3prime_extension: str = Field(
        min_length=10,
        max_length=80,
        pattern=r"^[ACGTUacgtu]+$",
        description="PBS + RT template, 5'->3' as appended to scaffold",
    )
    scaffold: Literal["sgRNA_F+E", "tevopreQ1", "mpknot"] = "tevopreQ1"
    linker_length: int = Field(ge=4, le=20, default=8)


class EpegrnaLinkerCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    linker: str
    full_3prime_extension_with_linker: str
    predicted_structure: str = Field(description="ViennaRNA dot-bracket notation")
    mfe_kcal_per_mol: float = Field(
        description="Minimum free energy (kcal/mol); more negative = more stable"
    )
    has_structural_clash: bool


class DesignEpegrnaLinkerOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pegrna_3prime_extension: str
    scaffold: str
    candidates: list[EpegrnaLinkerCandidate] = Field(max_length=20)
    notes: list[str] = Field(default_factory=list)


# ----- system_capabilities honesty manifest (Stage 7C Round 2, 2026-05-26) --
#
# Surfaces what each scorer / enumerator ACTUALLY is in the v1 implementation:
# RuleSet1 substituting for DeepSpCas9; real-trained CRISPR-M weights;
# CRISPRitz with the operator-built GRCh38 NGG index; CRISPRoffT priors at
# CC BY-NC. Populated by the orchestrator's Phase 5 deterministic prelude
# (services/orchestrator/pipeline.py:_build_system_capabilities) and passed
# into the Phase 5 LLM context via `extra_user_context` so the agent can
# honor `scorer_used` attribution in its rationale. Also flows through to
# Phase 7 synthesis via the reasoning_trace so the public TherapyProposal
# can disclose the v1 substitutions if downstream tooling wants them.
#
# Tools-deterministic and tools-ml services do NOT emit this block in their
# tool outputs (those services are HANDS-OFF for Conv 2) — it is an
# orchestrator-side construct assembled from known v1 facts.


class ScorerInfo(BaseModel):
    """One row of the SystemCapabilities manifest — describes a single scorer
    or enumerator and what it actually does in v1.
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        description="Short name of the scorer/enumerator, e.g., 'RuleSet1', 'CRISPR-M', 'CRISPRitz'.",
    )
    citation: str = Field(
        description="Primary citation, e.g., 'Doench et al. 2014, Nat Biotechnol 32:1262-1267'.",
    )
    method: str = Field(
        description="One-line method summary, e.g., 'CNN+LSTM (real trained weights, RTX 5090 LOGOCV)'.",
    )
    v1_substitute_for: str | None = Field(
        default=None,
        description=(
            "If this scorer is being used as a substitute in v1, names the scorer it is "
            "substituting for (e.g., RuleSet1 substitutes for DeepSpCas9). Null when the "
            "scorer is native / not a substitute."
        ),
    )
    v1_substitute_reason: str | None = Field(
        default=None,
        description=(
            "Why the substitute is being used; required when v1_substitute_for is set."
        ),
    )
    applies_to_cas_variants: list[str] = Field(
        default_factory=list,
        description=(
            "Cas variants this scorer applies to. Empty when not applicable "
            "(e.g., off-target enumerators that are spacer-pattern agnostic)."
        ),
    )
    license: str | None = Field(
        default=None,
        description="Data/license posture, e.g., 'CC BY-NC (operator-loaded)' for CRISPRoffT.",
    )


class SystemCapabilities(BaseModel):
    """Honesty manifest surfaced into the Phase 5 LLM context.

    Names every scorer / enumerator the deterministic prelude invoked,
    plus the `not_available_in_v1` list of scorers the agent might
    otherwise assume are present. Lets the Phase 5 + Phase 7 prompts
    write attribution faithfully ('on-target efficiency reported via
    RuleSet1, a Doench 2014 sequence-features scorer used in v1 in
    place of DeepSpCas9 pending v2 microservice integration').
    """

    model_config = ConfigDict(extra="forbid")

    primary_scorer: ScorerInfo
    independent_scorer: ScorerInfo
    off_target_enumerator: ScorerInfo
    off_target_priors: ScorerInfo
    base_editor_scorer: ScorerInfo | None = Field(
        default=None,
        description=(
            "Populated only when the strategy is base_editing; otherwise null. DeepBE "
            "deterministic heuristic v1 predictor (Komor 2016 + Anzalone 2020 rules)."
        ),
    )
    prime_editor_scorer: ScorerInfo | None = Field(
        default=None,
        description=(
            "Populated only when the strategy is prime_editing; otherwise null. "
            "PRIDICT2.0 placeholder in v1."
        ),
    )
    not_available_in_v1: list[str] = Field(
        default_factory=list,
        description=(
            "Scorers / models the agent might assume are present but are deferred to v2."
        ),
    )


# ----- ScoreInfo — per-candidate scoring provenance (used in prelude outputs)


class ScoreInfo(BaseModel):
    """One scoring result with provenance.

    Used by the Phase 5 deterministic prelude to surface honest
    `scorer_used` attribution onto each candidate, separately from the
    `requested_scorer` the agent (or the strategy contract) asked for.
    A score value of None means the scorer failed for that candidate.
    """

    model_config = ConfigDict(extra="forbid")

    value: float | None = Field(
        default=None,
        description="Score value, or null when the scorer failed/was unavailable.",
    )
    scale: str = Field(
        description=(
            "Score scale identifier matching the tool's output, e.g., 'zero_to_one', "
            "'z_score', 'log_efficiency'."
        ),
    )
    scorer_used: str = Field(
        description=(
            "Actual scorer that produced this value, e.g., 'RuleSet1', 'CRISPR-M', "
            "'DeepBE-heuristic'. May differ from requested_scorer."
        ),
    )
    scorer_used_citation: str = Field(
        description="Citation for the scorer_used; surfaces v1 attribution honestly.",
    )
    requested_scorer: str | None = Field(
        default=None,
        description=(
            "Scorer name the agent or design contract requested. None when no specific "
            "scorer was asked for. When this differs from scorer_used, a v1 "
            "substitution was applied (e.g., requested DeepSpCas9, got RuleSet1)."
        ),
    )
    note: str | None = Field(
        default=None,
        description="Optional one-line caveat, e.g., 'scorer returned HTTP 500 across retries'.",
    )


# ----- PreloadedCandidates — internal prelude output shape -----------------


class PreloadedCandidate(BaseModel):
    """One candidate produced by the Phase 5 deterministic prelude.

    Shape is a §7.1 candidate_guide superset plus prelude-side metadata
    (the chosen `cas_variant` and per-scorer ScoreInfo blocks). The
    Phase 5 LLM agent reads this list, optionally enriches via
    lookup_validated_off_targets, and selects top-K into the
    StrategyDesignSubResult.candidate_guides[] array.
    """

    model_config = ConfigDict(extra="forbid")

    spacer: str | None = None
    pam: str | None = None
    strand: Literal["+", "-"] | None = None
    coordinates: dict[str, Any] | None = Field(
        default=None,
        description="Loose coordinates dict (chrom/start/end + any tool-specific extras).",
    )
    cas_variant: str | None = None
    primary_score: ScoreInfo | None = None
    independent_score: ScoreInfo | None = None
    base_edit_efficiency: ScoreInfo | None = None
    prime_edit_efficiency: ScoreInfo | None = None
    off_target_sites: list[dict[str, Any]] = Field(default_factory=list)
    validated_off_target_priors: list[dict[str, Any]] = Field(default_factory=list)
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Tool-specific extras the prelude wants to preserve verbatim "
            "(e.g., base-edit window, pegRNA PBS/RT/linker, in_silico_caveat)."
        ),
    )


class PreloadedCandidates(BaseModel):
    """Prelude output passed into Phase 5 LLM context via extra_user_context.

    `prelude_notes` records what the prelude did vs what it couldn't — the
    agent uses this to write honest caveats in its rationale.
    """

    model_config = ConfigDict(extra="forbid")

    strategy: str
    cas_variant: str | None
    candidates: list[PreloadedCandidate]
    system_capabilities: SystemCapabilities
    prelude_notes: list[str] = Field(default_factory=list)
