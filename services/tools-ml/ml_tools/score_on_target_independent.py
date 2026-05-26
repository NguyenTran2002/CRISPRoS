"""POST /tools/score_on_target_independent -- DeepMEns independent on-target scorer.

Phase-5 cross-validation tool for the NHEJ and HDR strategy classes;
provides an independent estimate of SpCas9 on-target activity that the
orchestrator compares against `score_on_target_primary` (Bioconductor
crisprScore) to flag disagreement. Disagreement detection happens at
the orchestrator level, not here.

Inference runs in a thread (`asyncio.to_thread`) so the CPU forward
pass does not pin the FastAPI event loop.
"""

from __future__ import annotations

import asyncio

import deepmens
import structlog
from fastapi import APIRouter

from shared.schemas.design import (
    ScoreOnTargetIndependentInput,
    ScoreOnTargetIndependentOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/score_on_target_independent",
    response_model=ScoreOnTargetIndependentOutput,
)
async def score_on_target_independent(
    payload: ScoreOnTargetIndependentInput,
) -> ScoreOnTargetIndependentOutput:
    notes = _build_notes()
    score = await asyncio.to_thread(
        deepmens.score_on_target,
        payload.spacer,
        payload.target_context,
    )
    _logger.debug(
        "deepmens_scored",
        spacer=payload.spacer,
        target_context_length=len(payload.target_context),
        deepmens_score=score,
    )
    return ScoreOnTargetIndependentOutput(
        spacer=payload.spacer,
        score=score,
        scorer_id="deepmens_v1",
        notes=notes,
    )


def _build_notes() -> list[str]:
    notes: list[str] = []
    if deepmens.IS_PLACEHOLDER:
        notes.append("placeholder_untrained_weights")
    return notes
