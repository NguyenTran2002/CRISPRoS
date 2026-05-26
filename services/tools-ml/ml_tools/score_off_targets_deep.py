"""POST /tools/score_off_targets_deep -- CRISPR-M off-target deep scorer.

Wraps a CPU PyTorch reimplementation of the Sun, Liu et al. multi-view
CNN+BiLSTM CRISPR-M architecture (MIT license, github.com/lyotvincent/CRISPR-M)
for sequence-only off-target probability scoring.

v1 scope (per docs/architecture-v2.md §4.4):
  * Mismatch + DNA-bulge pairs only ('-' encodes a DNA bulge in the
    off-target string).
  * No multi-modal epigenetic inputs (chromatin accessibility,
    methylation) -- deferred to v2.

Inference runs in a thread (`asyncio.to_thread`) so the CPU forward
pass does not pin the FastAPI event loop.
"""

from __future__ import annotations

import asyncio

import crispr_m
import structlog
from fastapi import APIRouter

from shared.schemas.design import ScoreOffTargetsDeepInput, ScoreOffTargetsDeepOutput

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/score_off_targets_deep",
    response_model=ScoreOffTargetsDeepOutput,
)
async def score_off_targets_deep(
    payload: ScoreOffTargetsDeepInput,
) -> ScoreOffTargetsDeepOutput:
    notes = _build_notes(payload)
    score = await asyncio.to_thread(
        crispr_m.score_off_target,
        payload.spacer,
        payload.off_target_site,
    )
    _logger.debug(
        "crispr_m_scored",
        spacer=payload.spacer,
        off_target_site_length=len(payload.off_target_site),
        crispr_m_score=score,
    )
    return ScoreOffTargetsDeepOutput(
        spacer=payload.spacer,
        off_target_site=payload.off_target_site,
        pam=payload.pam,
        crispr_m_score=score,
        model_id="crispr_m_v1",
        notes=notes,
    )


def _build_notes(payload: ScoreOffTargetsDeepInput) -> list[str]:
    notes: list[str] = []
    if crispr_m.IS_PLACEHOLDER:
        notes.append("placeholder_untrained_weights")
    if "-" in payload.off_target_site:
        notes.append("dna_bulge_encoded")
    if len(payload.off_target_site) != len(payload.spacer):
        notes.append("length_mismatch_handled_via_zero_padding")
    return notes
