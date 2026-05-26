"""POST /tools/score_prime_edit -- PRIDICT2.0 pegRNA efficiency scorer.

Phase-5 scoring tool for the prime_editing strategy class. Wraps the
PyTorch reimplementation of the PRIDICT2.0 transformer-based pegRNA
scorer (Mathis 2024). Inputs are the spacer, PBS, RT template, and
flanking target context; output is the predicted editing efficiency
in [0, 1] plus a `e_pridict_chromatin_modifier` field that is always
`None` in v1 (ePRIDICT is deferred — see vendor/pridict2/SOURCE_COMMIT).

Inference runs in a thread (`asyncio.to_thread`) so the CPU forward
pass does not pin the FastAPI event loop.
"""

from __future__ import annotations

import asyncio

import pridict2
import structlog
from fastapi import APIRouter

from shared.schemas.design import ScorePrimeEditInput, ScorePrimeEditOutput

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/score_prime_edit",
    response_model=ScorePrimeEditOutput,
)
async def score_prime_edit(payload: ScorePrimeEditInput) -> ScorePrimeEditOutput:
    notes = _build_notes()
    score = await asyncio.to_thread(
        pridict2.score_prime_edit,
        payload.spacer,
        payload.pbs,
        payload.rt_template,
        payload.target_context,
    )
    _logger.debug(
        "pridict2_scored",
        spacer=payload.spacer,
        pbs_length=len(payload.pbs),
        rt_template_length=len(payload.rt_template),
        target_context_length=len(payload.target_context),
        pridict_score=score,
    )
    return ScorePrimeEditOutput(
        spacer=payload.spacer,
        pbs=payload.pbs,
        rt_template=payload.rt_template,
        pridict_score=score,
        e_pridict_chromatin_modifier=None,
        notes=notes,
    )


def _build_notes() -> list[str]:
    notes: list[str] = []
    if pridict2.IS_PLACEHOLDER:
        notes.append("placeholder_untrained_weights")
    notes.append("e_pridict_chromatin_modifier_deferred_v1")
    return notes
