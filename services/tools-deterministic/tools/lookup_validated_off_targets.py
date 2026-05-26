"""POST /tools/lookup_validated_off_targets — empirical off-target priors.

DATA SOURCE CLARITY: Wraps the public CRISPRoffT database
(ccsm.uth.edu/CRISPRoffT/) — a 3rd-party academic compendium of
experimentally measured CRISPR off-target events from the literature.
NOT internal QC, NOT gold-layer data. Provenance is the original assay
(GUIDE-seq / CIRCLE-seq / DISCOVER-seq / etc.) and the original paper's
PMID, both surfaced on every returned entry.

Phase-5 tool exposed to NHEJ / HDR / base-editing / prime-editing
strategy classes. The local sqlite index is populated from the upstream
bulk dump by ``vendor/crispr_offt/load.py`` (human-only filter applied
at load time: Assembly IN {'hg38','GRCh38'}). When the sqlite is
missing OR empty, the endpoint returns an empty entry list with
``notes=["crispr_offt_db_unavailable"]`` — callers treat that as "no
empirical prior available," not as an error.
"""

from __future__ import annotations

import asyncio

import crispr_offt_client
import structlog
from fastapi import APIRouter

from shared.schemas.design import (
    LookupValidatedOffTargetsInput,
    LookupValidatedOffTargetsOutput,
    ValidatedOffTargetEntry,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/lookup_validated_off_targets",
    response_model=LookupValidatedOffTargetsOutput,
)
async def lookup_validated_off_targets(
    payload: LookupValidatedOffTargetsInput,
) -> LookupValidatedOffTargetsOutput:
    result = await asyncio.to_thread(
        crispr_offt_client.lookup,
        payload.spacer,
        target_gene=payload.target_gene,
        cell_type=payload.cell_type,
    )
    entries = [ValidatedOffTargetEntry(**row) for row in result.get("entries", [])]
    _logger.debug(
        "crispr_offt_done",
        spacer=payload.spacer,
        n_entries=len(entries),
        total_db_hits=result.get("total_db_hits", 0),
        notes=result.get("notes", []),
    )
    return LookupValidatedOffTargetsOutput(
        spacer=payload.spacer,
        target_gene=payload.target_gene,
        entries=entries,
        total_db_hits=int(result.get("total_db_hits", 0)),
        notes=list(result.get("notes", [])),
    )
