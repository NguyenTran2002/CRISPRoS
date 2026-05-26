"""Map `PhaseContext` → canonical `OrchestratorResponse` (Stage-6 Phase F).

The Phase-E `run_pipeline` returns a `PhaseContext` whose slots accumulate
typed advance payloads plus a `reasoning_trace` of structured events. This
module's `assemble_response` function turns that into the public-API
shape defined in `shared/schemas/output.py`:

- pipeline completed Phase 5 design → `TherapyProposal` (deterministic
  structural assembly + optional rationale overlay from Phase 7)
- pipeline short-circuited via a phase-1-to-5 termination tool → `Refusal`
- pipeline ended in any other state → `InternalError`

Stage 7C Round 3 (2026-05-26): the prior LLM-overlay path
(`_overlay_synthesis` reading a 100-200 KB dict the agent produced) was
deleted. Citations are now built deterministically by walking subsystem
payloads (`_build_citations`); per-strategy comparative ranking
rationales come from the small Phase 7 rationale-only LLM pass
(`_attach_rationales`).
"""

from __future__ import annotations

from typing import Any

from shared.schemas.output import (
    CandidateGuide,
    CandidateStrategy,
    CharacterizationBlock,
    InternalError,
    Interpretation,
    OrchestratorResponse,
    Refusal,
    TherapyProposal,
)
from shared.schemas.phase_outputs import RationaleAdvance

from pipeline import PhaseContext

# ---------------------------------------------------------------------------
# Termination → §7.2 mapping
# ---------------------------------------------------------------------------


TERMINATION_REASON_CODE: dict[str, str] = {
    "terminate_out_of_scope": "out_of_scope",
    "terminate_resolution_failed": "resolution_failed",
    "terminate_characterization_failed": "characterization_failed",
    "terminate_no_viable_strategies": "no_viable_strategies",
    "terminate_no_viable_designs": "no_viable_designs",
    # terminate_contextualization_unavailable: NOT a refusal — degraded synthesis.
}

TERMINATION_PHASE: dict[str, int] = {
    "terminate_out_of_scope": 1,
    "terminate_resolution_failed": 2,
    "terminate_characterization_failed": 3,
    "terminate_no_viable_strategies": 4,
    "terminate_no_viable_designs": 5,
}


# ---------------------------------------------------------------------------
# Refusal-detail extraction
# ---------------------------------------------------------------------------


def _termination_event(context: PhaseContext) -> dict[str, Any] | None:
    """Return the most recent `phase_terminated` trace event whose
    `reason_code` maps to a Refusal, or None if none exists.

    Phase-6 termination (`terminate_contextualization_unavailable`) is
    deliberately filtered out — it is degraded, not a refusal.
    """
    for event in reversed(context.reasoning_trace):
        if event.get("event") != "phase_terminated":
            continue
        reason = event.get("reason_code")
        if reason in TERMINATION_REASON_CODE:
            return event
    return None


def _internal_error_event(context: PhaseContext) -> dict[str, Any] | None:
    """Return the most recent `phase_internal_error` trace event, or None."""
    for event in reversed(context.reasoning_trace):
        if event.get("event") == "phase_internal_error":
            return event
    return None


def _build_refusal(
    *, event: dict[str, Any], context: PhaseContext
) -> Refusal:
    reason_code = event["reason_code"]  # tool name, e.g., "terminate_out_of_scope"
    phase = TERMINATION_PHASE[reason_code]
    canonical_code = TERMINATION_REASON_CODE[reason_code]
    payload = event.get("payload") or {}
    reason_detail = _derive_reason_detail(canonical_code, payload)
    return Refusal(
        phase=phase,  # type: ignore[arg-type] — Literal narrowed by TERMINATION_PHASE
        reason_code=canonical_code,  # type: ignore[arg-type]
        reason_detail=reason_detail,
        redirected_to=_derive_redirected_to(canonical_code, payload),
        termination_payload=payload if isinstance(payload, dict) else None,
        reasoning_trace=list(context.reasoning_trace),
    )


def _derive_reason_detail(reason_code: str, payload: dict[str, Any]) -> str:
    """Synthesize the human-facing `reason_detail` from the termination payload.

    Each termination schema carries its own informative field(s); we
    surface whichever maps best to a free-text explanation.
    """
    if reason_code == "out_of_scope":
        return str(payload.get("reason", "out of scope"))
    if reason_code == "resolution_failed":
        entity = payload.get("failed_entity", "entity")
        kind = payload.get("entity_kind", "unknown")
        return f"resolution failed for {kind} {entity!r}"
    if reason_code == "characterization_failed":
        step = payload.get("failed_step", "characterization")
        why = payload.get("reason", "")
        return f"characterization step {step!r} failed: {why}" if why else f"characterization step {step!r} failed"
    if reason_code == "no_viable_strategies":
        return str(payload.get("reason", "no viable strategies"))
    if reason_code == "no_viable_designs":
        return str(payload.get("summary", "no viable designs across attempted strategies"))
    return "termination"  # pragma: no cover — guarded by TERMINATION_REASON_CODE


def _derive_redirected_to(reason_code: str, payload: dict[str, Any]) -> str | None:
    """Extract the §7.2 `redirected_to` field where the termination payload provides one."""
    if reason_code == "out_of_scope":
        guidance = payload.get("redirection_guidance")
        return str(guidance) if guidance else None
    return None


# ---------------------------------------------------------------------------
# TherapyProposal assembly
# ---------------------------------------------------------------------------


def _build_interpretation(context: PhaseContext) -> Interpretation:
    """Build §7.1 `interpretation` from intake + resolution slots."""
    intake = context.intake
    resolution = context.resolution
    disease_str: str | None = None
    if intake is not None and intake.disease:
        disease_str = intake.disease
    return Interpretation(
        disease=disease_str,
        variant=resolution.variant if resolution else None,
        gene=resolution.gene if resolution else None,
        scope_assessment="in_scope",
    )


def _build_characterization(context: PhaseContext) -> CharacterizationBlock | None:
    if context.characterization is None:
        return None
    return CharacterizationBlock(
        variant_effect=context.characterization.variant_effect,
        domain_context=context.characterization.domain_context,
        note=context.characterization.note,
    )


def _candidate_guide_from_dict(raw: dict[str, Any]) -> CandidateGuide:
    """Build a CandidateGuide from a loose dict, dropping unknown fields.

    Per-tool guide payloads from Phase 5 are validated upstream against
    their own output schemas, but the LLM may re-shape them in the
    StrategyDesignSubResult; we keep only the §7.1-recognized keys.
    """
    known = {
        "spacer",
        "pam",
        "coordinates",
        "strand",
        "on_target_score_primary",
        "on_target_score_independent",
        "predicted_off_targets",
        "validated_off_target_priors",
        "in_silico_caveat",
    }
    filtered = {k: v for k, v in raw.items() if k in known}
    return CandidateGuide.model_validate(filtered)


def _build_candidate_strategies(context: PhaseContext) -> list[CandidateStrategy]:
    """Fan-in Phase 5 sub-results + Phase 6 subsystem context per strategy.

    `delivery_assessment` / `clinical_pipeline_assessment` live on the
    Phase-6 ContextualizationAdvance; they are subsystem-level (not
    per-strategy). We attach the same payload to every CandidateStrategy
    so §7.1's per-entry shape is satisfied; downstream rendering can
    de-dupe.
    """
    design = context.design
    if design is None:
        return []
    contextualization = context.contextualization
    delivery_assessment = (
        contextualization.delivery_assessment if contextualization else None
    )
    clinical_pipeline_assessment = (
        contextualization.clinical_pipeline_assessment if contextualization else None
    )
    out: list[CandidateStrategy] = []
    for sub in design.per_strategy:
        out.append(
            CandidateStrategy(
                strategy=sub.strategy,
                cas_variant=sub.cas_variant,
                candidate_guides=[
                    _candidate_guide_from_dict(g) for g in sub.candidate_guides
                ],
                delivery_assessment=delivery_assessment,
                clinical_pipeline_assessment=clinical_pipeline_assessment,
                comparative_ranking_rationale=None,
                notes=sub.notes,
                failed=sub.failed,
                failure_reason=sub.failure_reason,
            )
        )
    return out


def _collect_degradation_notes(context: PhaseContext) -> list[str]:
    """Surface non-fatal pipeline degradations onto the TherapyProposal."""
    notes: list[str] = []
    for event in context.reasoning_trace:
        if event.get("event") == "phase_terminated" and event.get(
            "reason_code"
        ) == "terminate_contextualization_unavailable":
            payload = event.get("payload") or {}
            note = payload.get("degradation_note")
            notes.append(
                f"phase6_contextualization_unavailable: {note}"
                if note
                else "phase6_contextualization_unavailable"
            )
        if event.get("event") == "phase7_rationale_pass_failed":
            notes.append("phase7_rationale_pass_failed")
    return notes


def _build_citations(context: PhaseContext) -> list[dict[str, Any]]:
    """Build the top-level `citations` list by walking subsystem payloads.

    Stage 7C Round 3 (2026-05-26): citations were previously sourced from
    the LLM's Phase 7 synthesis output (the model was asked to copy
    subsystem citations into a top-level list). That was unreliable
    (truncations, drops, fabrications). The deterministic version walks
    the structured payloads stored in `context.contextualization` and
    dedupes by `(document_id, unit_id)`. The same shape readers emit on
    their `ReaderCitation` objects: `{document_id, unit_id, page}`.

    Sources walked:
      - `context.contextualization.delivery_assessment["citations"]`
      - `context.contextualization.clinical_pipeline_assessment["citations"]`

    Phase 4 strategy-taxonomy subsystem citations live in the LLM trace
    (the agent absorbs the subsystem reply and synthesizes a free-text
    rationale; the tool result is not stored on `context.strategy`).
    Surfacing those would require structural changes to the Phase 4
    handoff; deferred to v2.
    """
    seen: set[tuple[str, str]] = set()
    out: list[dict[str, Any]] = []

    def _ingest(payload: dict[str, Any] | None) -> None:
        if not isinstance(payload, dict):
            return
        cits = payload.get("citations")
        if not isinstance(cits, list):
            return
        for c in cits:
            if not isinstance(c, dict):
                continue
            doc = c.get("document_id")
            unit = c.get("unit_id")
            if not isinstance(doc, str) or not isinstance(unit, str):
                continue
            if not doc or not unit:
                continue
            key = (doc, unit)
            if key in seen:
                continue
            seen.add(key)
            out.append(
                {
                    "document_id": doc,
                    "unit_id": unit,
                    "page": c.get("page"),
                }
            )

    if context.contextualization is not None:
        _ingest(context.contextualization.delivery_assessment)
        _ingest(context.contextualization.clinical_pipeline_assessment)
    return out


def _attach_rationales(
    proposal: TherapyProposal, rationale_advance: RationaleAdvance
) -> TherapyProposal:
    """Overlay per-strategy `comparative_ranking_rationale` from the
    rationale-only Phase 7 pass.

    Strategies present in `proposal.candidate_strategies` but absent from
    `rationale_advance.rationales` keep their existing (typically None)
    rationale. Strategies present in `rationale_advance.rationales` but
    not in the proposal are silently dropped (the LLM hallucinated a
    strategy that the design phase did not surface; deterministic
    proposal wins per the §7.1 contract).
    """
    if not rationale_advance.rationales or not proposal.candidate_strategies:
        return proposal
    by_strategy = {r.strategy: r.rationale for r in rationale_advance.rationales}
    updated: list[CandidateStrategy] = []
    for cs in proposal.candidate_strategies:
        rationale = by_strategy.get(cs.strategy)
        if isinstance(rationale, str) and rationale:
            updated.append(
                cs.model_copy(update={"comparative_ranking_rationale": rationale})
            )
        else:
            updated.append(cs)
    return proposal.model_copy(update={"candidate_strategies": updated})


def _build_therapy_proposal(context: PhaseContext, query: str) -> TherapyProposal:
    base = TherapyProposal(
        query=query,
        interpretation=_build_interpretation(context),
        characterization=_build_characterization(context),
        candidate_strategies=_build_candidate_strategies(context),
        reasoning_trace=list(context.reasoning_trace),
        citations=_build_citations(context),
        degradation_notes=_collect_degradation_notes(context),
    )
    if context.rationales is not None:
        base = _attach_rationales(base, context.rationales)
    return base


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def assemble_response(context: PhaseContext, query: str) -> OrchestratorResponse:
    """Map a PhaseContext (post-run_pipeline) into the public response shape.

    Stage 7C Round 3 (2026-05-26): primary success signal flipped from
    `context.synthesis is not None` to `context.design is not None`. With
    Phase 6 (pure-code) and Phase 7 (rationale-only LLM) both lifted out
    of the agent loop, a successful TherapyProposal is one where the
    deterministic-design Phase 5 fan-in produced at least one
    StrategyDesignSubResult — both Phase 6 degradation and Phase 7
    rationale-pass failure are non-fatal (surfaced via
    `degradation_notes`).

    Branch order:
      1. design populated → TherapyProposal (deterministic structural
         assembly + optional rationale overlay).
      2. termination event in trace whose reason_code maps to a Refusal
         (terminate_* for phases 1-5) → Refusal.
      3. anything else → InternalError (cap-hit / LLM failure / etc.).
    """
    if context.design is not None:
        return _build_therapy_proposal(context, query)

    term_event = _termination_event(context)
    if term_event is not None:
        return _build_refusal(event=term_event, context=context)

    # No design, no qualifying termination. Surface the internal-error
    # event if we recorded one; otherwise emit a generic InternalError.
    ie_event = _internal_error_event(context)
    if ie_event is not None:
        return InternalError(
            phase=int(ie_event.get("phase", 0)),
            detail=str(ie_event.get("detail", "unknown_internal_error")),
            reasoning_trace=list(context.reasoning_trace),
        )
    return InternalError(
        phase=0,
        detail="pipeline_did_not_produce_design_or_termination",
        reasoning_trace=list(context.reasoning_trace),
    )


__all__ = [
    "TERMINATION_PHASE",
    "TERMINATION_REASON_CODE",
    "assemble_response",
]
