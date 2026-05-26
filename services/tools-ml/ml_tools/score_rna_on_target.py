"""POST /tools/score_rna_on_target -- crisprScore RfxCas13d on-target.

Phase-5 design tool for the rna_editing strategy class. Wraps a
Bioconductor R script (`rscripts/score_rna_on_target.R`) via
`r_bridge.call_r_script`. The FastAPI handler is a thin passthrough.
"""

from __future__ import annotations

import asyncio
from typing import Any

import r_bridge
import structlog
from fastapi import APIRouter, HTTPException

from shared.schemas.design import (
    ScoreRnaOnTargetInput,
    ScoreRnaOnTargetOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/score_rna_on_target",
    response_model=ScoreRnaOnTargetOutput,
)
async def score_rna_on_target(
    payload: ScoreRnaOnTargetInput,
) -> ScoreRnaOnTargetOutput:
    r_payload: dict[str, Any] = {
        "spacer": payload.spacer,
        "target_transcript_context": payload.target_transcript_context,
    }
    result = await asyncio.to_thread(r_bridge.call_r_script, "score_rna_on_target", r_payload)

    score_raw = result.get("rfx_cas13d_score")
    if not isinstance(score_raw, int | float):
        raise HTTPException(
            status_code=502,
            detail=f"R service returned non-numeric rfx_cas13d_score: {score_raw!r}",
        )

    _logger.debug(
        "score_rna_on_target_done",
        spacer_length=len(payload.spacer),
        rfx_cas13d_score=float(score_raw),
    )
    return ScoreRnaOnTargetOutput(
        spacer=payload.spacer,
        rfx_cas13d_score=float(score_raw),
        model_id="rfx_cas13d_v1",
    )
