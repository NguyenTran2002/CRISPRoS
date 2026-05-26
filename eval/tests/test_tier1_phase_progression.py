"""Unit tests for eval.tier1.phase_progression."""

from __future__ import annotations

from eval.tier1.phase_progression import _extract_phase_starts, check_production


def _trace(*phases: int) -> list[dict]:
    return [{"event": "phase_start", "phase": p} for p in phases]


def test_monotonic_passes():
    resp = {"kind": "therapy_proposal", "reasoning_trace": _trace(1, 2, 3, 4, 5, 5, 5, 6, 7)}
    out = check_production(resp)
    assert out["passed"] is True
    assert out["phases_observed"] == [1, 2, 3, 4, 5, 5, 5, 6, 7]


def test_non_monotonic_fails():
    resp = {"kind": "therapy_proposal", "reasoning_trace": _trace(1, 3, 2)}
    out = check_production(resp)
    assert out["passed"] is False
    assert out["monotonic"] is False


def test_out_of_range_fails():
    resp = {"kind": "therapy_proposal", "reasoning_trace": _trace(1, 2, 9)}
    out = check_production(resp)
    assert out["passed"] is False
    assert out["in_range"] is False


def test_refusal_terminal_phase_consistent():
    resp = {"kind": "refusal", "phase": 1, "reasoning_trace": _trace(1)}
    out = check_production(resp)
    assert out["passed"] is True


def test_refusal_terminal_phase_mismatch_fails():
    resp = {"kind": "refusal", "phase": 1, "reasoning_trace": _trace(1, 2, 3)}
    out = check_production(resp)
    assert out["passed"] is False


def test_empty_trace_fails():
    out = check_production({"kind": "therapy_proposal", "reasoning_trace": []})
    assert out["passed"] is False


def test_extract_handles_missing_phase_field():
    trace = [{"event": "phase_start"}, {"event": "tool_dispatch"}, {"event": "phase_start", "phase": 2}]
    assert _extract_phase_starts(trace) == [2]
