"""ML tools service.

Hosts heavy ML scorers (CRISPR-M, DeepBE, PRIDICT2.0, ESM-2) on CPU-only
PyTorch. Per CLAUDE.md, model loading is lazy on first business-endpoint
request — `/healthz` stays dependency-free, and the lifespan only registers
an explicit aclose for the shared HTTP client.

Stage 2 adds the Phase-3 `characterize_variant_effect` facade (composes
AlphaMissense + gnomAD constraint + local ESM-2 LLR inference).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from ml_tools.characterize_variant_effect import router as characterize_variant_effect_router
from ml_tools.design_base_edit import router as design_base_edit_router
from ml_tools.design_sgrnas import router as design_sgrnas_router
from ml_tools.score_off_targets_cfd import router as score_off_targets_cfd_router
from ml_tools.score_off_targets_deep import router as score_off_targets_deep_router
from ml_tools.score_on_target_independent import router as score_on_target_independent_router
from ml_tools.score_on_target_primary import router as score_on_target_primary_router
from ml_tools.score_prime_edit import router as score_prime_edit_router
from ml_tools.score_rna_on_target import router as score_rna_on_target_router

from shared.http_client import aclose_http_client
from shared.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    try:
        yield
    finally:
        await aclose_http_client()
        # Reset structlog so test-suite logging fixtures (e.g.,
        # structlog.testing.capture_logs) work after a TestClient lifespan
        # has exited. In production the process exits anyway.
        structlog.reset_defaults()


app = FastAPI(title="CRISPRoS tools-ml", version="0.1.0", lifespan=lifespan)
app.include_router(characterize_variant_effect_router, prefix="/tools")
app.include_router(score_off_targets_cfd_router, prefix="/tools")
app.include_router(score_off_targets_deep_router, prefix="/tools")
app.include_router(design_sgrnas_router, prefix="/tools")
app.include_router(score_on_target_primary_router, prefix="/tools")
app.include_router(score_on_target_independent_router, prefix="/tools")
app.include_router(design_base_edit_router, prefix="/tools")
app.include_router(score_prime_edit_router, prefix="/tools")
app.include_router(score_rna_on_target_router, prefix="/tools")


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
