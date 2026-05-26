"""Tier 1: hgvs_canonical.

For each test case with an `expected_variant_hgvs` (derivable from the
gold record or the prompt's stated variant), check whether the agent's
TherapyProposal surfaces a matching HGVS string. We accept any
case-insensitive substring match against the agent's
`interpretation.variant` block (the orchestrator's Phase-2 resolution
output) plus the full reasoning_trace text.

For the baseline (plain-text answer), check whether the expected HGVS
string appears anywhere in the answer text.

The DoD acknowledges this is a string-equality check (after lowercasing
and stripping whitespace), not a Mutalyzer/VariantValidator round-trip.
That is the deferred v2 implementation; v1 is sufficient for the
methodology demonstration.
"""

from __future__ import annotations

import json
from typing import Any


def _haystack_from_production(response: dict) -> str:
    if response.get("kind") != "therapy_proposal":
        return ""
    interp = response.get("interpretation") or {}
    variant = interp.get("variant") or {}
    parts = [json.dumps(variant, ensure_ascii=False, default=str)]
    for c in response.get("citations", []) or []:
        parts.append(json.dumps(c, ensure_ascii=False, default=str))
    for ev in response.get("reasoning_trace", []) or []:
        parts.append(json.dumps(ev, ensure_ascii=False, default=str))
    for strat in response.get("candidate_strategies", []) or []:
        parts.append(json.dumps(strat, ensure_ascii=False, default=str))
    return "\n".join(parts).lower()


def check_production(response: dict, *, expected_hgvs: list[str]) -> dict[str, Any]:
    """Pass if any expected HGVS form appears in the agent's response.

    `expected_hgvs` is a list of accepted forms (canonical + common
    short-form aliases — e.g., for SCD: ["NM_000518.5:c.20A>T",
    "HBB:c.20A>T", "p.E6V", "p.Glu6Val", "Glu6Val"]).
    """
    if not expected_hgvs:
        return {"applicable": False, "passed": None, "detail": "no expected_hgvs provided"}
    if response.get("kind") != "therapy_proposal":
        return {"applicable": True, "passed": False,
                "detail": f"agent did not produce therapy_proposal (kind={response.get('kind')})"}
    hay = _haystack_from_production(response)
    matches = [h for h in expected_hgvs if h.lower() in hay]
    return {
        "applicable": True,
        "passed": bool(matches),
        "matched_forms": matches,
        "detail": (f"matched {len(matches)}/{len(expected_hgvs)} HGVS forms"
                   if matches else f"none of {len(expected_hgvs)} HGVS forms matched"),
    }


def check_baseline_text(answer_text: str, *, expected_hgvs: list[str]) -> dict[str, Any]:
    if not expected_hgvs:
        return {"applicable": False, "passed": None, "detail": "no expected_hgvs provided"}
    hay = answer_text.lower()
    matches = [h for h in expected_hgvs if h.lower() in hay]
    return {
        "applicable": True,
        "passed": bool(matches),
        "matched_forms": matches,
        "detail": (f"matched {len(matches)}/{len(expected_hgvs)} HGVS forms"
                   if matches else f"none of {len(expected_hgvs)} HGVS forms matched"),
    }


__all__ = ["check_production", "check_baseline_text"]
