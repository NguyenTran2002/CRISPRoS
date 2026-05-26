"""POST /tools/score_on_target_primary -- crisprScore primary on-target.

Phase-5 design tool for the NHEJ, HDR, and RNA-editing strategy classes.
Wraps a Bioconductor R script (`rscripts/score_on_target_primary.R`) via
`r_bridge.call_r_script`. The FastAPI handler is a thin passthrough.

`scorer_choice` selects the underlying scorer:

* `deepspcas9`   -- crisprScore::getDeepSpCas9Scores (SpCas9)
* `deephf`       -- crisprScore::getDeepHFScores     (SpCas9 high-fidelity)
* `crispron`     -- crisprScore::getCRISPRonScores   (SpCas9)
* `enpam_gb`     -- crisprScore::getEnPAMGBScores    (AsCas12a)
* `rfxcas13d`    -- crisprScore::getRfxCas13dScores  (RNA Cas13d)

The score_scale field carries the scale interpretation the R script
returns (zero_to_one, z_score, log_efficiency).
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import r_bridge
import structlog
from fastapi import APIRouter, HTTPException

from shared.schemas.design import (
    ScoreOnTargetPrimaryInput,
    ScoreOnTargetPrimaryOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)

_VALID_SCALES = {"zero_to_one", "z_score", "log_efficiency"}


@router.post(
    "/score_on_target_primary",
    response_model=ScoreOnTargetPrimaryOutput,
)
async def score_on_target_primary(
    payload: ScoreOnTargetPrimaryInput,
) -> ScoreOnTargetPrimaryOutput:
    r_payload: dict[str, Any] = {
        "spacer": payload.spacer,
        "pam": payload.pam,
        "target_context": payload.target_context,
        "cas_variant": payload.cas_variant,
        "scorer_choice": payload.scorer_choice,
    }
    result = await asyncio.to_thread(r_bridge.call_r_script, "score_on_target_primary", r_payload)

    score_raw = result.get("score")
    if not isinstance(score_raw, int | float):
        raise HTTPException(
            status_code=502,
            detail=f"R service returned non-numeric score: {score_raw!r}",
        )
    scale_raw = result.get("score_scale")
    if not isinstance(scale_raw, str) or scale_raw not in _VALID_SCALES:
        raise HTTPException(
            status_code=502,
            detail=f"R service returned invalid score_scale: {scale_raw!r}",
        )

    _logger.debug(
        "score_on_target_primary_done",
        cas_variant=payload.cas_variant,
        scorer_choice=payload.scorer_choice,
        score=float(score_raw),
        score_scale=scale_raw,
    )
    return ScoreOnTargetPrimaryOutput(
        spacer=payload.spacer,
        pam=payload.pam,
        cas_variant=payload.cas_variant,
        scorer_choice=payload.scorer_choice,
        score=float(score_raw),
        score_scale=cast(Any, scale_raw),
    )
