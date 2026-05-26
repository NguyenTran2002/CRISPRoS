"""Unit tests for the Stage-6 Phase-F output models.

Covers:
- minimal construction for each of the three variants;
- discriminated-union behavior (the literal `kind` field disambiguates);
- `extra="forbid"` rejects unknown keys;
- JSON round-trip (`model_dump_json` → `model_validate_json`) preserves
  data including nested optional fields.
"""

from __future__ import annotations

import json

import pytest
from pydantic import TypeAdapter, ValidationError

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


# ---------------------------------------------------------------------------
# TherapyProposal
# ---------------------------------------------------------------------------


def test_therapy_proposal_minimal_construct() -> None:
    proposal = TherapyProposal(
        query="HBB E6V CRISPR therapy",
        interpretation=Interpretation(scope_assessment="in_scope"),
    )
    assert proposal.kind == "therapy_proposal"
    assert proposal.query == "HBB E6V CRISPR therapy"
    assert proposal.interpretation.scope_assessment == "in_scope"
    assert proposal.characterization is None
    assert proposal.candidate_strategies == []
    assert proposal.degradation_notes == []


def test_therapy_proposal_full_construct() -> None:
    proposal = TherapyProposal(
        query="HBB E6V",
        interpretation=Interpretation(
            scope_assessment="in_scope",
            disease="sickle cell disease",
            variant={"vcv_id": "VCV000123"},
            gene={"symbol": "HBB"},
        ),
        characterization=CharacterizationBlock(
            variant_effect={"summary": "missense"},
            domain_context={"domain": "globin"},
        ),
        candidate_strategies=[
            CandidateStrategy(
                strategy="base_editing",
                cas_variant="ABE8e",
                candidate_guides=[
                    CandidateGuide(
                        spacer="GTAACGGCAGACTTCTCCAC",
                        pam="NGG",
                        strand="+",
                        on_target_score_primary=0.87,
                    )
                ],
                comparative_ranking_rationale="ranked first per taxonomy briefs",
            )
        ],
        reasoning_trace=[{"phase": 1, "event": "phase_advance"}],
        citations=[{"source": "doe-2024"}],
        degradation_notes=["phase6_contextualization_unavailable"],
    )
    assert proposal.candidate_strategies[0].strategy == "base_editing"
    assert proposal.candidate_strategies[0].candidate_guides[0].strand == "+"
    assert "phase6_contextualization_unavailable" in proposal.degradation_notes


def test_therapy_proposal_forbids_extras() -> None:
    with pytest.raises(ValidationError):
        TherapyProposal(
            query="x",
            interpretation=Interpretation(scope_assessment="in_scope"),
            extra_field="bogus",  # type: ignore[call-arg]
        )


def test_therapy_proposal_round_trip() -> None:
    original = TherapyProposal(
        query="HBB E6V",
        interpretation=Interpretation(
            scope_assessment="in_scope",
            disease="sickle cell disease",
        ),
        candidate_strategies=[
            CandidateStrategy(
                strategy="hdr",
                candidate_guides=[
                    CandidateGuide(spacer="ACGT" * 5, pam="NGG"),
                ],
            )
        ],
        reasoning_trace=[{"phase": 3, "event": "phase_advance"}],
    )
    blob = original.model_dump_json()
    restored = TherapyProposal.model_validate_json(blob)
    assert restored == original


# ---------------------------------------------------------------------------
# Refusal
# ---------------------------------------------------------------------------


def test_refusal_minimal_construct() -> None:
    r = Refusal(
        phase=1,
        reason_code="out_of_scope",
        reason_detail="diabetes is polygenic",
    )
    assert r.kind == "refusal"
    assert r.phase == 1
    assert r.reason_code == "out_of_scope"
    assert r.redirected_to is None
    assert r.termination_payload is None


def test_refusal_full_construct_with_termination_payload() -> None:
    r = Refusal(
        phase=2,
        reason_code="resolution_failed",
        reason_detail="ClinVar returned no records for HBB:c.999X>Z",
        redirected_to="lookup_disease",
        termination_payload={
            "failed_entity": "HBB:c.999X>Z",
            "entity_kind": "variant",
            "attempted_queries": ["HBB:c.999X>Z"],
            "suggestions": [],
        },
        reasoning_trace=[{"phase": 2, "event": "phase_terminated"}],
    )
    assert r.termination_payload is not None
    assert r.termination_payload["failed_entity"] == "HBB:c.999X>Z"


def test_refusal_phase_must_be_1_through_5() -> None:
    # phase=6 is not a refusal (degraded), phase=7 has no termination tool.
    with pytest.raises(ValidationError):
        Refusal(phase=6, reason_code="out_of_scope", reason_detail="x")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        Refusal(phase=7, reason_code="out_of_scope", reason_detail="x")  # type: ignore[arg-type]


def test_refusal_reason_code_must_be_known() -> None:
    with pytest.raises(ValidationError):
        Refusal(phase=1, reason_code="totally_made_up", reason_detail="x")  # type: ignore[arg-type]


def test_refusal_forbids_extras() -> None:
    with pytest.raises(ValidationError):
        Refusal(
            phase=1,
            reason_code="out_of_scope",
            reason_detail="x",
            mystery_field=42,  # type: ignore[call-arg]
        )


def test_refusal_round_trip() -> None:
    original = Refusal(
        phase=4,
        reason_code="no_viable_strategies",
        reason_detail="no strategy class applies to truncating LoF in essential gene",
        termination_payload={
            "reason": "essential_gene_loss_of_function",
            "considered_strategies": ["nhej", "hdr"],
        },
    )
    restored = Refusal.model_validate_json(original.model_dump_json())
    assert restored == original


# ---------------------------------------------------------------------------
# InternalError
# ---------------------------------------------------------------------------


def test_internal_error_minimal_construct() -> None:
    e = InternalError(phase=3, detail="phase_iteration_cap_hit")
    assert e.kind == "internal_error"
    assert e.phase == 3
    assert e.detail == "phase_iteration_cap_hit"
    assert e.reasoning_trace == []


def test_internal_error_round_trip() -> None:
    original = InternalError(
        phase=5,
        detail="llm_call_failed: TimeoutError",
        reasoning_trace=[{"phase": 5, "event": "phase_internal_error"}],
    )
    restored = InternalError.model_validate_json(original.model_dump_json())
    assert restored == original


def test_internal_error_forbids_extras() -> None:
    with pytest.raises(ValidationError):
        InternalError(phase=2, detail="x", note="bogus")  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# Discriminated union
# ---------------------------------------------------------------------------


_RESPONSE_ADAPTER = TypeAdapter(OrchestratorResponse)


def test_union_discriminates_by_kind_therapy_proposal() -> None:
    blob = {
        "kind": "therapy_proposal",
        "query": "HBB E6V",
        "interpretation": {"scope_assessment": "in_scope"},
    }
    result = _RESPONSE_ADAPTER.validate_python(blob)
    assert isinstance(result, TherapyProposal)


def test_union_discriminates_by_kind_refusal() -> None:
    blob = {
        "kind": "refusal",
        "phase": 1,
        "reason_code": "out_of_scope",
        "reason_detail": "polygenic",
    }
    result = _RESPONSE_ADAPTER.validate_python(blob)
    assert isinstance(result, Refusal)


def test_union_discriminates_by_kind_internal_error() -> None:
    blob = {
        "kind": "internal_error",
        "phase": 4,
        "detail": "phase_iteration_cap_hit",
    }
    result = _RESPONSE_ADAPTER.validate_python(blob)
    assert isinstance(result, InternalError)


def test_union_json_round_trip_all_variants() -> None:
    for source in [
        TherapyProposal(
            query="q",
            interpretation=Interpretation(scope_assessment="in_scope"),
        ),
        Refusal(phase=2, reason_code="resolution_failed", reason_detail="x"),
        InternalError(phase=6, detail="phase_iteration_cap_hit"),
    ]:
        blob = source.model_dump_json()
        restored = _RESPONSE_ADAPTER.validate_python(json.loads(blob))
        assert type(restored) is type(source)
        assert restored == source
