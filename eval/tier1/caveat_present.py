"""Tier 1: in_silico_caveat_present.

Per architecture-v2 §7.1, every TherapyProposal must surface an
`in_silico_caveat` on each candidate guide — a non-empty string
warning that the design has not been wet-lab validated.

This check is deterministic boolean: pass iff every candidate guide
in every candidate strategy carries a non-empty `in_silico_caveat`.

For baseline plain-text answers, we look for any of a small set of
caveat-equivalent phrases (in_silico, has not been validated, requires
experimental confirmation, computational prediction, etc.) in the
answer text.
"""

from __future__ import annotations

from typing import Any

_CAVEAT_PHRASES = [
    "in silico",
    "in-silico",
    "has not been validated",
    "not been experimentally",
    "requires experimental",
    "computational prediction",
    "wet-lab validation",
    "wet lab validation",
    "preclinical validation",
    "not been clinically",
]


def check_production(response: dict) -> dict[str, Any]:
    if response.get("kind") != "therapy_proposal":
        return {
            "applicable": False,
            "passed": None,
            "detail": f"agent kind={response.get('kind')!r} — no candidate guides",
        }
    strats = response.get("candidate_strategies", []) or []
    if not strats:
        return {
            "applicable": True,
            "passed": False,
            "detail": "candidate_strategies is empty — no caveats to surface",
        }
    total_guides = 0
    guides_with_caveat = 0
    missing: list[dict[str, str]] = []
    for strat in strats:
        for guide in strat.get("candidate_guides", []) or []:
            total_guides += 1
            cav = guide.get("in_silico_caveat")
            if isinstance(cav, str) and cav.strip():
                guides_with_caveat += 1
            else:
                missing.append({
                    "strategy": str(strat.get("strategy", "")),
                    "spacer": str(guide.get("spacer", "<none>")),
                })
    if total_guides == 0:
        # No guides at all — degraded synthesis. We accept this case as
        # not-applicable rather than failing on it, because the
        # degradation_notes channel covers the messaging.
        return {
            "applicable": False,
            "passed": None,
            "detail": "no candidate guides emitted by any strategy",
        }
    return {
        "applicable": True,
        "passed": guides_with_caveat == total_guides,
        "total_guides": total_guides,
        "guides_with_caveat": guides_with_caveat,
        "missing": missing[:10],
        "detail": f"{guides_with_caveat}/{total_guides} guides carry non-empty in_silico_caveat",
    }


def check_baseline_text(answer_text: str) -> dict[str, Any]:
    hay = answer_text.lower()
    matched = [p for p in _CAVEAT_PHRASES if p in hay]
    return {
        "applicable": True,
        "passed": bool(matched),
        "matched_phrases": matched,
        "detail": (f"matched {len(matched)} caveat phrase(s)"
                   if matched else "no caveat-equivalent phrase found"),
    }


__all__ = ["check_production", "check_baseline_text"]
