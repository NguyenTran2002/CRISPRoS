"""Tests for shared/schemas/termination.py."""

import pytest
from pydantic import ValidationError

from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)


def test_out_of_scope_construction() -> None:
    out = TerminateOutOfScope(reason="germline editing not in scope", redirection_guidance="see…")
    assert out.reason.startswith("germline")


def test_resolution_failed_entity_kind_enum() -> None:
    TerminateResolutionFailed(
        failed_entity="BRCA9",
        entity_kind="gene",
        attempted_queries=["BRCA9"],
        suggestions=["BRCA1", "BRCA2"],
    )
    with pytest.raises(ValidationError):
        TerminateResolutionFailed(
            failed_entity="x",
            entity_kind="protein",  # type: ignore[arg-type]
            attempted_queries=[],
            suggestions=[],
        )


def test_characterization_failed_partial_results_allows_dict() -> None:
    TerminateCharacterizationFailed(
        failed_step="alphamissense_lookup",
        reason="not found",
        partial_results={"alphamissense": None, "esm2": 0.42},
    )


def test_no_viable_strategies_minimal() -> None:
    out = TerminateNoViableStrategies(reason="x", considered_strategies=["nhej", "hdr"])
    assert out.considered_strategies == ["nhej", "hdr"]


def test_no_viable_designs_per_strategy_map() -> None:
    TerminateNoViableDesigns(
        per_strategy_failures={"nhej": "no PAM", "hdr": "low efficiency"},
        summary="all designs failed",
    )


def test_contextualization_unavailable_lists() -> None:
    TerminateContextualizationUnavailable(
        unavailable_subsystems=["delivery", "clinical_pipeline"],
        degradation_note="proceeding without delivery context",
    )


def test_termination_output_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        TerminateOutOfScope(  # type: ignore[call-arg]
            reason="x",
            redirection_guidance="y",
            undeclared="z",
        )


def test_no_viable_designs_rejects_invalid_strategy_key() -> None:
    with pytest.raises(ValidationError):
        TerminateNoViableDesigns(
            per_strategy_failures={"not_a_strategy": "x"},  # type: ignore[dict-item]
            summary="x",
        )


def test_no_viable_strategies_rejects_invalid_strategy_value() -> None:
    with pytest.raises(ValidationError):
        TerminateNoViableStrategies(
            reason="x",
            considered_strategies=["not_a_strategy"],  # type: ignore[list-item]
        )
