"""Canonical orchestrator response models (Stage 6 Phase F).

Three discriminated-union variants matching `docs/architecture-v2.md`:

- `TherapyProposal` (§7.1)  — Phase 7 successful synthesis.
- `Refusal`         (§7.2)  — early termination in phases 1-5.
- `InternalError`            — pipeline failure outside the principled
                                refusal path (e.g., cap-hit on phases
                                2-6, LLM call failure, validation
                                failure twice in a row).

The three models are discriminated by the literal `kind` field.
`OrchestratorResponse` is the union type the orchestrator's
`POST /query` returns. FastAPI cannot cleanly represent the union in
OpenAPI without extra plumbing, so the endpoint returns the model's
`.model_dump()` directly and callers branch on `kind`.

Phase 6 termination (`terminate_contextualization_unavailable`) is
*degraded* — it never produces a Refusal; the pipeline still advances
to Phase 7 and surfaces the degradation via `TherapyProposal.degradation_notes`.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from shared.schemas.base import StrategyClass


class Interpretation(BaseModel):
    """§7.1 `interpretation` block.

    Captures the Phase-1 + Phase-2 resolved entities. Each field is a
    loose dict because the underlying tool outputs (ClinVar / NCBI
    Gene / OMIM) were already validated upstream during `call_tool`.
    """

    model_config = ConfigDict(extra="forbid")

    disease: str | None = None
    variant: dict[str, Any] | None = None
    gene: dict[str, Any] | None = None
    scope_assessment: Literal["in_scope"]


class CharacterizationBlock(BaseModel):
    """§7.1 `characterization` block.

    `variant_effect` carries the consolidated `characterize_variant_effect`
    output (AlphaMissense + ESM + LoGoFunc + gnomAD aggregated per
    architecture §4.2). `domain_context` is the optional
    `lookup_uniprot_domains` output. Both ride through as opaque dicts
    because the Phase-3 tool wrappers already validated them.

    Stage 7C (2026-05-25): both fields are now nullable. When Phase 3
    advances via the variant-agnostic short-circuit (Phase 2 resolved
    variant=null — e.g., NTLA-2001 / TTR knockout therapy-status
    query), both fields are None and `note=\"variant_agnostic_query\"`
    is set instead.
    """

    model_config = ConfigDict(extra="forbid")

    variant_effect: dict[str, Any] | None = None
    domain_context: dict[str, Any] | None = None
    note: str | None = None


class CandidateGuide(BaseModel):
    """A single candidate guide RNA (§7.1 `candidate_guides[*]` shape)."""

    model_config = ConfigDict(extra="forbid")

    spacer: str | None = None
    pam: str | None = None
    coordinates: dict[str, Any] | None = None
    strand: Literal["+", "-"] | None = None
    on_target_score_primary: float | None = None
    on_target_score_independent: float | None = None
    predicted_off_targets: list[dict[str, Any]] = Field(default_factory=list)
    validated_off_target_priors: list[dict[str, Any]] = Field(default_factory=list)
    in_silico_caveat: str | None = None


class CandidateStrategy(BaseModel):
    """A single strategy proposal within `candidate_strategies`.

    Phase 5 fans out across `viable_strategies`; each sub-loop produces
    one of these (modulo failure). `failed=True` strategies are still
    surfaced — Phase 7 ranks across the survivors, but the failed
    siblings preserve the failure rationale for explainability.
    """

    model_config = ConfigDict(extra="forbid")

    strategy: StrategyClass
    cas_variant: str | None = None
    candidate_guides: list[CandidateGuide] = Field(default_factory=list)
    delivery_assessment: dict[str, Any] | None = None
    clinical_pipeline_assessment: dict[str, Any] | None = None
    comparative_ranking_rationale: str | None = None
    notes: str | None = None
    failed: bool = False
    failure_reason: str | None = None


class TherapyProposal(BaseModel):
    """Phase-7 successful synthesis output (architecture-v2 §7.1).

    `degradation_notes` is the carry-channel for non-fatal degradations
    that occurred mid-pipeline — most notably Phase-6
    `terminate_contextualization_unavailable` and Phase-7 cap-hit.
    Downstream consumers (frontend / Stage-7 grader) check the list to
    decide how prominently to surface caveats.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["therapy_proposal"] = "therapy_proposal"
    query: str
    interpretation: Interpretation
    characterization: CharacterizationBlock | None = None
    candidate_strategies: list[CandidateStrategy] = Field(default_factory=list)
    reasoning_trace: list[dict[str, Any]] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    degradation_notes: list[str] = Field(default_factory=list)


class Refusal(BaseModel):
    """Early-termination refusal (architecture-v2 §7.2).

    Covers phases 1-5. Phase 6 is *degraded* (continues to Phase 7) so
    it never produces a Refusal. Phase 7 has no termination tool — its
    natural exit is the TherapyProposal itself.

    `termination_payload` is the dict-shape of the validated termination
    tool's output (TerminateOutOfScope / TerminateResolutionFailed /
    etc.); kept verbatim so Stage-7 graders can re-validate.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["refusal"] = "refusal"
    phase: Literal[1, 2, 3, 4, 5]
    reason_code: Literal[
        "out_of_scope",
        "resolution_failed",
        "characterization_failed",
        "no_viable_strategies",
        "no_viable_designs",
    ]
    reason_detail: str
    redirected_to: str | None = None
    termination_payload: dict[str, Any] | None = None
    reasoning_trace: list[dict[str, Any]] = Field(default_factory=list)


class InternalError(BaseModel):
    """Pipeline failure outside the principled-refusal path.

    Surfaces when phases 2-6 hit the iteration cap, an LLM call fails,
    or advance-payload validation fails twice in a row. Phase 1 cap-hit
    is translated to an `out_of_scope` Refusal upstream (per the
    Decision-2 policy in pipeline.py), so this never carries phase=1
    from a cap-hit.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["internal_error"] = "internal_error"
    phase: int
    detail: str
    reasoning_trace: list[dict[str, Any]] = Field(default_factory=list)


# Discriminated union — callers branch on `.kind`.
OrchestratorResponse = TherapyProposal | Refusal | InternalError


__all__ = [
    "CandidateGuide",
    "CandidateStrategy",
    "CharacterizationBlock",
    "InternalError",
    "Interpretation",
    "OrchestratorResponse",
    "Refusal",
    "TherapyProposal",
]
