"""POST /tools/design_sgrnas -- crisprDesign sgRNA enumeration.

Phase-5 design tool for the NHEJ and HDR strategy classes. Implementation
bridges out to a Bioconductor R script (`rscripts/design_sgrnas.R`) via
`r_bridge.call_r_script`; the FastAPI handler is a thin passthrough that
defends against unexpected JSON keys from R.

The R-side call is synchronous (subprocess), so the handler runs it via
`asyncio.to_thread` to keep the FastAPI event loop responsive.

R Bioconductor scope (v1): see the R script header -- the call surface is
sketched but unverified against a live install; tests mock
`call_r_script` and never invoke Rscript.
"""

from __future__ import annotations

import asyncio
from typing import Any

import r_bridge
import structlog
from fastapi import APIRouter

from shared.schemas.design import (
    DesignSgrnasInput,
    DesignSgrnasOutput,
    SgrnaCandidate,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/design_sgrnas",
    response_model=DesignSgrnasOutput,
)
async def design_sgrnas(payload: DesignSgrnasInput) -> DesignSgrnasOutput:
    r_payload: dict[str, Any] = {
        "gene_symbol": payload.gene_symbol,
        "target_region": payload.target_region,
        "pam_pattern": payload.pam_pattern,
        "cas_variant": payload.cas_variant,
    }
    result = await asyncio.to_thread(r_bridge.call_r_script, "design_sgrnas", r_payload)

    raw_sgrnas = result.get("sgrnas", [])
    if not isinstance(raw_sgrnas, list):
        raw_sgrnas = []

    sgrnas: list[SgrnaCandidate] = []
    for raw in raw_sgrnas:
        if not isinstance(raw, dict):
            continue
        try:
            sgrnas.append(SgrnaCandidate.model_validate(raw))
        except Exception:  # noqa: BLE001 -- defensive against R-side schema drift
            _logger.warning("design_sgrnas_candidate_skipped", raw=raw)
            continue

    note_raw = result.get("note")
    note = note_raw if isinstance(note_raw, str) else None

    _logger.debug(
        "design_sgrnas_done",
        gene_symbol=payload.gene_symbol,
        cas_variant=payload.cas_variant,
        candidates=len(sgrnas),
    )
    return DesignSgrnasOutput(
        gene_symbol=payload.gene_symbol,
        pam_pattern=payload.pam_pattern,
        cas_variant=payload.cas_variant,
        sgrnas=sgrnas,
        note=note,
    )
