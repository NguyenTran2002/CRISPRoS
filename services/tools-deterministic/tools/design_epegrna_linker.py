"""POST /tools/design_epegrna_linker — pegLIT-style linker enumeration.

Phase-5 tool exposed only to the prime-editing strategy class (per
`docs/architecture-v2.md` §4.4). Wraps a minimal pegLIT-style
enumeration + ViennaRNA RNAfold scoring loop in
`services/tools-deterministic/peglit_client.py`.
"""

from __future__ import annotations

import asyncio

import peglit_client
import structlog
from fastapi import APIRouter, HTTPException

from shared.errors import RemoteDispatchError
from shared.schemas.design import (
    DesignEpegrnaLinkerInput,
    DesignEpegrnaLinkerOutput,
    EpegrnaLinkerCandidate,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/design_epegrna_linker",
    response_model=DesignEpegrnaLinkerOutput,
)
async def design_epegrna_linker(
    payload: DesignEpegrnaLinkerInput,
) -> DesignEpegrnaLinkerOutput:
    try:
        result = await asyncio.to_thread(
            peglit_client.design_linker_candidates,
            payload.model_dump(),
        )
    except RemoteDispatchError as exc:
        _logger.warning(
            "rnafold_dispatch_failed",
            tool_name=exc.tool_name,
            status_code=exc.status_code,
        )
        raise HTTPException(
            status_code=500,
            detail=(
                f"RNAfold dispatch failed (tool={exc.tool_name}, "
                f"status={exc.status_code}): {exc.body_excerpt[:200]}"
            ),
        ) from exc

    candidates = [EpegrnaLinkerCandidate(**raw) for raw in result.get("candidates", [])]
    notes = list(result.get("notes", []))
    _logger.debug(
        "peglit_done",
        scaffold=payload.scaffold,
        n_candidates=len(candidates),
        notes=notes,
    )
    return DesignEpegrnaLinkerOutput(
        pegrna_3prime_extension=payload.pegrna_3prime_extension,
        scaffold=payload.scaffold,
        candidates=candidates,
        notes=notes,
    )
