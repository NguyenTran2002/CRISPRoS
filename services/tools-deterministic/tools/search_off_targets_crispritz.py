"""POST /tools/search_off_targets_crispritz — variant-aware off-target search.

Phase-5 tool exposed to NHEJ / HDR / base-editing / prime-editing strategy
classes (per `docs/architecture-v2.md` §4.4). Delegates to a subprocess
wrapper around the CRISPRitz binary (`crispritz_client.py`). v1 ships with
a Path-B placeholder index — the real GRCh38 index is operator-loaded at
deployment.

See `services/tools-deterministic/crispritz_client.py` for the subprocess
contract and placeholder-mode short-circuit.
"""

from __future__ import annotations

import asyncio

import crispritz_client
import structlog
from fastapi import APIRouter, HTTPException

from shared.errors import RemoteDispatchError
from shared.schemas.design import (
    OffTargetSite,
    SearchOffTargetsCrispritzInput,
    SearchOffTargetsCrispritzOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/search_off_targets_crispritz",
    response_model=SearchOffTargetsCrispritzOutput,
)
async def search_off_targets_crispritz(
    payload: SearchOffTargetsCrispritzInput,
) -> SearchOffTargetsCrispritzOutput:
    try:
        result = await asyncio.to_thread(
            crispritz_client.call_crispritz_search,
            payload.model_dump(),
        )
    except RemoteDispatchError as exc:
        _logger.warning(
            "crispritz_subprocess_failed",
            tool_name=exc.tool_name,
            status_code=exc.status_code,
        )
        raise HTTPException(
            status_code=500,
            detail=(
                f"CRISPRitz dispatch failed (tool={exc.tool_name}, "
                f"status={exc.status_code}): {exc.body_excerpt[:200]}"
            ),
        ) from exc

    sites = [OffTargetSite(**raw) for raw in result.get("sites", [])]
    notes = list(result.get("notes", []))
    _logger.debug(
        "crispritz_done",
        spacer=payload.spacer,
        n_sites=len(sites),
        notes=notes,
    )
    return SearchOffTargetsCrispritzOutput(
        spacer=payload.spacer,
        pam=payload.pam,
        sites=sites,
        notes=notes,
    )
