"""Per-phase advance-payload schemas for the Stage 6 agent loop.

Each Pydantic model in this module describes the *advance* payload a phase
emits when it chooses to advance (i.e., when no termination tool fires).
The orchestrator agent loop validates the LLM's non-tool response against
the matching schema for the current phase. Termination payloads live in
`shared.schemas.termination` (one model per `terminate_*` tool).

`dict` fields are deliberately loose: the per-tool output schemas already
validated those payloads inside `call_tool`, and this module's job is only
to give the agent loop enough structure to know which phase produced what.

Stage 7C Round 3 (2026-05-26): Phase 6 is now pure-code (no LLM); Phase 7
was split into pure-code structural assembly + a small rationale-only LLM
call. `SynthesisAdvance` (the bloated whole-TherapyProposal dict carrier)
was replaced by `RationaleAdvance` (per-strategy ranking rationale only).
`ContextualizationAdvance` is preserved because the pure-code Phase 6 path
still emits it (it is the structured carrier the response assembler reads
to populate citations + per-strategy delivery/clinical context).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from shared.schemas.base import StrategyClass


class _FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class IntakeAdvance(_FrozenModel):
    """Phase 1 advance payload.

    Emitted when the agent has parsed the query and judged it in-scope.
    Out-of-scope queries terminate via the `terminate_out_of_scope` tool
    (see `shared.schemas.termination.OutOfScope`); this model is the
    advance-only counterpart.
    """

    scope_assessment: Literal["in_scope"]
    disease: str = Field(
        ..., description="Natural-language disease term as parsed from the query."
    )
    variant: str | None = Field(
        default=None,
        description=(
            "HGVS expression, rsID, or symbol-style token. May be None when "
            "the query names only a disease; Phase 2 resolution will surface "
            "candidate variants from the disease anchor."
        ),
    )
    gene: str | None = Field(
        default=None,
        description=(
            "Best-effort gene symbol guess. Canonical resolution happens "
            "in Phase 2 via `lookup_gene`."
        ),
    )
    notes: str | None = Field(
        default=None,
        description="Optional free-text caveats about query parsing (e.g., ambiguity).",
    )


class ResolutionAdvance(_FrozenModel):
    """Phase 2 advance payload.

    The four optional `dict` fields carry the raw outputs of `lookup_variant`,
    `lookup_gene`, `lookup_disease`, and `fetch_reference_sequence` in that
    order. Each tool's response was already validated against its own
    output schema during `call_tool`; this model just preserves the per-
    entity payload for downstream phases.

    Resolution failures terminate via `terminate_resolution_failed`.
    """

    variant: dict | None = Field(
        default=None, description="Output of `lookup_variant` (ClinVar record)."
    )
    gene: dict | None = Field(
        default=None, description="Output of `lookup_gene` (NCBI Gene record)."
    )
    disease: dict | None = Field(
        default=None, description="Output of `lookup_disease` (OMIM gene-disease)."
    )
    reference_sequence_excerpt: dict | None = Field(
        default=None,
        description="Output of `fetch_reference_sequence` (GRCh38.p14 excerpt).",
    )


class CharacterizationAdvance(_FrozenModel):
    """Phase 3 advance payload.

    `variant_effect` is the consolidated `characterize_variant_effect`
    facade output (AlphaMissense + ESM + LoGoFunc + gnomAD aggregated in
    one call per §4.2). `domain_context` is the optional output of
    `lookup_uniprot_domains`; may be None when the variant is non-coding
    or domain context isn't applicable.

    Variant-agnostic queries (Stage 7C, 2026-05-25): when Phase 2
    resolved `variant=None` (e.g., NTLA-2001 / TTR-knockout therapy-status
    query where the indication has no patient variant), Phase 3 advances
    with `variant_effect=None`, `domain_context=None`, and
    `note="variant_agnostic_query"`. Phase 4 then routes to the
    clinical-pipeline subsystem in addition to strategy-taxonomy. This is
    the same degraded-advance idiom as Phase 6's
    `terminate_contextualization_unavailable` (architecture-v2.md §3.3).

    Substantive characterization failures still terminate via
    `terminate_characterization_failed`.
    """

    variant_effect: dict | None = Field(
        default=None,
        description=(
            "Output of `characterize_variant_effect` (aggregated scorer payload). "
            "None when the query is variant-agnostic (see `note`)."
        ),
    )
    domain_context: dict | None = Field(
        default=None,
        description="Output of `lookup_uniprot_domains`; None when not applicable.",
    )
    note: str | None = Field(
        default=None,
        description=(
            "Degraded-advance marker. Set to `\"variant_agnostic_query\"` when "
            "Phase 2 resolved variant=None and Phase 3 has nothing to characterize."
        ),
    )


CasVariant = Literal[
    "SpCas9",
    "SpCas9_NG",
    "SpCas9_HF1",
    "eSpCas9",
    "SaCas9",
    "SaCas9_KKH",
    "SpCas9_NRCH",
    "AsCas12a",
    "enAsCas12a",
    "RfxCas13d",
]
"""Phase 4 enum-constrained Cas variant choices (Stage 7C Round 2, 2026-05-26).

Round 1 unlocked `SpCas9_NRCH` end-to-end in `design_base_edit`; that's
honored here. `SaCas9_KKH` is enumerated but currently routes to the
`sacas9_kkh_v2_deferred` no-candidate stub in the design dispatcher
(real implementation requires a 6-nt PAM + 21-nt protospacer code path,
deferred to v2). All other variants either have a real implementation
(SpCas9, SpCas9_NG, SaCas9, AsCas12a, RfxCas13d) or substitute via the
RuleSet1 v1 fallback path documented in `score_on_target_primary`
(`SpCas9_HF1`, `eSpCas9`, `enAsCas12a`).
"""


BaseEditorChemistry = Literal[
    "ABE",
    "ABE8e",
    "ABE8e-NRCH",
    "CBE",
    "CBE4max",
]
"""Phase 4 enum-constrained base-editor chemistry choices (Stage 7C Round 2).

Mirrors `DesignBaseEditInput.base_editor_chemistry` with the addition of
`ABE8e-NRCH` (ABE8e on the SpCas9-NRCH NCN-PAM scaffold; the design
tool deduces NRCH-vs-NGG from the paired `cas_variant` rather than a
separate dispatch). `None` for non-base-editing strategies.
"""


class StrategyTarget(_FrozenModel):
    """Per-strategy genomic target derived from Phase 4 brief synthesis.

    Stage 7B addition (2026-05-25). Lifts brief-encoded coordinates into
    the structured Phase 4 → Phase 5 handoff so Phase 5 sub-loops can pass
    `target_region` directly to design tools (notably `design_sgrnas`)
    without re-deriving it from prose. The strategy-taxonomy briefs
    encode per-strategy target loci verbatim (e.g., BCL11A enhancer
    chr2:60,495,000-60,499,000 for Casgevy SCD; HBB locus for direct
    correction).

    Stage 7C Round 2 (2026-05-26): `cas_variant_hint: str | None` was
    replaced by enum-constrained `cas_variant: CasVariant | None` plus
    new `base_editor_chemistry: BaseEditorChemistry | None`. Phase 4's
    LLM is forced to commit to canonical values; the existing retry on
    advance-payload validation is the recovery mechanism.
    """

    strategy: StrategyClass
    target_gene: str = Field(
        ..., description="HGNC symbol of the gene the strategy edits."
    )
    target_region: str = Field(
        ...,
        description=(
            "Genomic interval in 'chrN:start-end' format (1-based, "
            "inclusive). Required for design tools. Per-strategy: HDR "
            "direct correction = gene-level interval ±200bp around variant; "
            "base_editing = tight window ±10bp around target codon; "
            "BCL11A enhancer disruption = chr2:60,495,000-60,499,000 "
            "(or actual coordinates from the strategy-taxonomy brief)."
        ),
    )
    cas_variant: CasVariant | None = Field(
        default=None,
        description=(
            "Cas variant the strategy uses, enum-constrained (see CasVariant "
            "Literal). Required when strategy ∈ {nhej, hdr, base_editing, "
            "prime_editing}; `None` only when truly absent from the brief or "
            "for rna_editing (which uses RfxCas13d implicitly). Phase 5's "
            "deterministic prelude dispatches the design tool based on this "
            "value; the agent does not override."
        ),
    )
    base_editor_chemistry: BaseEditorChemistry | None = Field(
        default=None,
        description=(
            "Base-editor chemistry, enum-constrained (see BaseEditorChemistry "
            "Literal). Required when strategy == 'base_editing'; `None` for all "
            "other strategy classes."
        ),
    )
    rationale: str = Field(
        ...,
        description="One-sentence why this target+strategy pairing.",
    )


class StrategyAdvance(_FrozenModel):
    """Phase 4 advance payload.

    `viable_strategies` is the per-§3.2 typical 2-4 strategy classes the
    agent will fan out across in Phase 5. `rationale` is a synthesized
    paragraph drawn from the strategy-taxonomy subsystem response; the
    underlying subsystem citations live on the synthesizer payload and
    must be carried through to Phase 7 synthesis (do NOT drop them).

    `per_strategy_targets` is a 1:1 mapping (one entry per viable
    strategy) carrying brief-derived genomic coordinates + Cas variant
    hints into Phase 5 — see `StrategyTarget`. Stage 7B addition.

    Empty viable strategies terminates via `terminate_no_viable_strategies`.
    """

    viable_strategies: list[StrategyClass] = Field(
        ...,
        min_length=1,
        description="Strategy classes Phase 5 will fan out across (1-5 entries).",
    )
    per_strategy_targets: list[StrategyTarget] = Field(
        ...,
        min_length=1,
        description=(
            "One entry per viable_strategy (1:1 mapping). Phase 5 reads "
            "this directly to populate `target_region` in design tool calls."
        ),
    )
    rationale: str = Field(
        ...,
        description=(
            "Synthesized rationale from the strategy-taxonomy subsystem. "
            "Subsystem citations are preserved separately on the trace; "
            "this field is a human-readable summary."
        ),
    )


class StrategyDesignSubResult(_FrozenModel):
    """Per-strategy design payload, one entry per Phase 5 parallel sub-loop.

    Each strategy's Phase 5 sub-loop emits exactly one of these. The
    parent loop collects them into `DesignAdvance.per_strategy` after
    `asyncio.gather` per §3.4. `failed=True` means the individual
    strategy's design pipeline could not complete; other strategies may
    still succeed and Phase 7 synthesis ranks across the survivors.
    Phase-wide `terminate_no_viable_designs` fires only when ALL
    strategies fail.
    """

    strategy: StrategyClass
    cas_variant: str | None = Field(
        default=None,
        description="Cas variant chosen for this strategy (e.g., SpCas9, ABE8e, Cas13d).",
    )
    candidate_guides: list[dict] = Field(
        default_factory=list,
        description=(
            "Per-guide payloads from design + scoring tools. Each entry "
            "matches the §7.1 candidate_guides shape. May be empty when "
            "failed=True."
        ),
    )
    notes: str | None = None
    failed: bool = False
    failure_reason: str | None = Field(
        default=None,
        description="Required when failed=True; one-line explanation.",
    )


class DesignAdvance(_FrozenModel):
    """Phase 5 advance payload — fan-in of per-strategy sub-results.

    The parent loop assembles this from each sub-loop's `StrategyDesignSubResult`
    return value. The agent itself only ever emits a single
    `StrategyDesignSubResult` per sub-session; the parent merges. If
    every per-strategy sub-result has `failed=True`, the parent calls
    `terminate_no_viable_designs` instead of advancing.
    """

    per_strategy: list[StrategyDesignSubResult] = Field(
        ..., min_length=1, description="One entry per strategy class attempted."
    )


class ContextualizationAdvance(_FrozenModel):
    """Phase 6 advance payload.

    Either or both subsystem payloads may be present. `terminate_contextualization_unavailable`
    is a *degraded* exit: the pipeline still advances to Phase 7 with a
    note attached (§3.3). Use this advance schema when at least one
    subsystem returned a usable answer; the dict fields carry the raw
    synthesizer outputs whose citations must be preserved through to
    Phase 7 synthesis (do NOT drop them).
    """

    delivery_assessment: dict | None = Field(
        default=None,
        description="Output of `query_delivery_subsystem` (synthesizer payload).",
    )
    clinical_pipeline_assessment: dict | None = Field(
        default=None,
        description="Output of `query_clinical_pipeline_subsystem` (synthesizer payload).",
    )


class StrategyRationale(_FrozenModel):
    """One per-strategy comparative ranking rationale.

    The §7.1 `candidate_strategies[*].comparative_ranking_rationale` field
    is produced by the small rationale-only Phase 7 LLM pass (Stage 7C
    Round 3, 2026-05-26). Anchored on the four ranking axes spelled out in
    the synthesis prompt: editing efficiency, precision (off-target risk +
    in-silico caveat), delivery feasibility, clinical-pipeline maturity.
    """

    strategy: StrategyClass
    rationale: str = Field(
        ...,
        min_length=1,
        description=(
            "Paragraph explaining this strategy's relative position vs. its "
            "siblings on the four ranking axes."
        ),
    )


class RationaleAdvance(_FrozenModel):
    """Phase 7 advance payload — per-strategy ranking rationales only.

    Stage 7C Round 3 (2026-05-26): Phase 7 split. The LLM is no longer
    asked to verbatim-echo a 100-200 KB TherapyProposal; the orchestrator
    builds the proposal deterministically (pure-code structural assembly +
    pure-code citation dedup) and the LLM produces ONLY the per-strategy
    comparative ranking rationales. Small input (~10 KB digest), small
    output (~5 KB).

    There is no Phase 7 termination tool; this advance IS the natural exit
    (§3.2). On failure the orchestrator returns a TherapyProposal without
    rationales populated + a `phase7_rationale_pass_failed` degradation
    note.
    """

    rationales: list[StrategyRationale] = Field(
        default_factory=list,
        description=(
            "One entry per candidate strategy. May be empty when the rationale "
            "LLM call failed or returned no usable content; the surrounding "
            "TherapyProposal still ships with `comparative_ranking_rationale=None` "
            "on each per-strategy entry."
        ),
    )


__all__ = [
    "IntakeAdvance",
    "ResolutionAdvance",
    "CharacterizationAdvance",
    "CasVariant",
    "BaseEditorChemistry",
    "StrategyTarget",
    "StrategyAdvance",
    "StrategyDesignSubResult",
    "DesignAdvance",
    "ContextualizationAdvance",
    "StrategyRationale",
    "RationaleAdvance",
]
