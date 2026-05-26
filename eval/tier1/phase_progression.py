"""Tier 1: phase_progression_monotonic.

Inspect `reasoning_trace[*]` for `phase_start` events and verify the
phase numbers advance monotonically (allowing equal values for the
Phase-5 fanout, which dispatches multiple strategy sub-loops at the
same phase number).

Termination at any phase 1-5 with a Refusal is valid. Phase 6 degraded
synthesis followed by Phase 7 success is valid.

Not applicable to InternalError responses (the pipeline halted
mid-execution; phase progression up to the halt point is still
checkable, but the metric semantics are weak there).
"""

from __future__ import annotations

from typing import Any


def _extract_phase_starts(trace: list[dict]) -> list[int]:
    out: list[int] = []
    for ev in trace or []:
        if not isinstance(ev, dict):
            continue
        et = ev.get("event") or ev.get("event_type") or ev.get("type")
        if et == "phase_start":
            phase = ev.get("phase")
            if isinstance(phase, int):
                out.append(phase)
    return out


def check_production(response: dict) -> dict[str, Any]:
    trace = response.get("reasoning_trace", []) or []
    phases = _extract_phase_starts(trace)
    kind = response.get("kind")
    if not phases:
        return {
            "applicable": True,
            "passed": False,
            "phases_observed": [],
            "detail": f"reasoning_trace has no phase_start events (kind={kind})",
        }
    # Monotonic non-decreasing? (allow == for Phase 5 fanout)
    monotonic = all(phases[i] <= phases[i + 1] for i in range(len(phases) - 1))
    # Range sanity: 1..7
    in_range = all(1 <= p <= 7 for p in phases)
    # Refusal must terminate at the reported phase
    refusal_consistent = True
    if kind == "refusal":
        expected_phase = response.get("phase")
        if expected_phase is not None and expected_phase != max(phases):
            refusal_consistent = False
    passed = monotonic and in_range and refusal_consistent
    return {
        "applicable": True,
        "passed": passed,
        "phases_observed": phases,
        "monotonic": monotonic,
        "in_range": in_range,
        "refusal_consistent": refusal_consistent,
        "detail": (
            f"phases {phases} — monotonic={monotonic}, in_range={in_range}, "
            f"refusal_consistent={refusal_consistent}"
        ),
    }


__all__ = ["check_production", "_extract_phase_starts"]
