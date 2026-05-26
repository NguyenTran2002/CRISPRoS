"""Tier 1: sgrna_score_reproducibility.

For each candidate guide in the agent's TherapyProposal that carries a
non-null `on_target_score_primary`, re-call the primary scorer via the
tools-ml service and check whether the returned score matches the
agent's claimed score within tolerance.

Tolerances:
  ML scorers (deepspcas9 / deephf / crispron / enpam_gb / rfxcas13d): 1e-2
  Deterministic scorers (heuristic / rule-based): 1e-3

If the agent omits `scorer_choice` in the candidate guide, we default
to `deepspcas9` (SpCas9 default per `services/tools-ml/ml_tools/
score_on_target_primary.py`). This is a known imprecision of the v1
metric — flagged in the report.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import httpx

TOOLS_ML_URL = os.environ.get("TOOLS_ML_URL", "http://localhost:8003")
DEFAULT_SCORER_CHOICE = "deepspcas9"
ML_SCORER_TOLERANCE = 1e-2
DET_SCORER_TOLERANCE = 1e-3


def _scorer_tolerance(scorer_choice: str) -> float:
    # All currently-supported scorers are ML — return the looser tol.
    return ML_SCORER_TOLERANCE


async def _rescore_one(
    client: httpx.AsyncClient,
    *,
    spacer: str,
    pam: str,
    target_context: str | None,
    cas_variant: str,
    scorer_choice: str,
) -> tuple[float | None, str]:
    """Returns (score, status). status == 'ok' on success, else error code."""
    body = {
        "spacer": spacer,
        "pam": pam,
        "target_context": target_context or (spacer + pam),  # safe fallback
        "cas_variant": cas_variant,
        "scorer_choice": scorer_choice,
    }
    try:
        resp = await client.post(
            f"{TOOLS_ML_URL.rstrip('/')}/tools/score_on_target_primary",
            json=body,
            timeout=120.0,
        )
    except httpx.RequestError as exc:
        return None, f"transport: {exc}"
    if resp.status_code != 200:
        return None, f"http_{resp.status_code}: {resp.text[:160]}"
    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        return None, f"parse: {exc}"
    score = data.get("score")
    if not isinstance(score, int | float):
        return None, f"non_numeric_score: {score!r}"
    return float(score), "ok"


async def check_production(
    response: dict,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    if response.get("kind") != "therapy_proposal":
        return {
            "applicable": False,
            "passed": None,
            "detail": f"agent kind={response.get('kind')!r} — no candidate guides to re-score",
        }
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient()
    try:
        re_scored: list[dict[str, Any]] = []
        for strat in response.get("candidate_strategies", []) or []:
            cas_variant = strat.get("cas_variant") or "SpCas9"
            for guide in strat.get("candidate_guides", []) or []:
                claimed = guide.get("on_target_score_primary")
                spacer = guide.get("spacer")
                pam = guide.get("pam")
                if claimed is None or not spacer or not pam:
                    continue
                scorer_choice = (guide.get("on_target_score_primary_choice")
                                 or DEFAULT_SCORER_CHOICE)
                target_context = guide.get("target_context") or (
                    guide.get("coordinates", {}) or {}
                ).get("target_context")
                rescored, status = await _rescore_one(
                    client,
                    spacer=spacer,
                    pam=pam,
                    target_context=target_context,
                    cas_variant=cas_variant,
                    scorer_choice=scorer_choice,
                )
                tol = _scorer_tolerance(scorer_choice)
                if rescored is None:
                    re_scored.append({
                        "spacer": spacer,
                        "pam": pam,
                        "claimed": claimed,
                        "rescored": None,
                        "status": status,
                        "within_tolerance": False,
                    })
                else:
                    re_scored.append({
                        "spacer": spacer,
                        "pam": pam,
                        "claimed": float(claimed),
                        "rescored": rescored,
                        "delta": round(abs(float(claimed) - rescored), 6),
                        "tolerance": tol,
                        "scorer_choice": scorer_choice,
                        "within_tolerance": abs(float(claimed) - rescored) <= tol,
                        "status": status,
                    })
    finally:
        if own_client:
            await client.aclose()

    total = len(re_scored)
    if total == 0:
        return {
            "applicable": False,
            "passed": None,
            "detail": "no candidate guides with non-null on_target_score_primary",
            "re_scored": [],
        }
    matched = sum(1 for r in re_scored if r["within_tolerance"])
    return {
        "applicable": True,
        "passed": matched == total,
        "total_guides": total,
        "within_tolerance": matched,
        "rate": round(matched / total, 3),
        "re_scored": re_scored,
        "detail": f"{matched}/{total} guides within tolerance",
    }


__all__ = ["check_production"]
