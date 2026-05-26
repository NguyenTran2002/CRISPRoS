"""Deterministic tools service.

Hosts variant/gene/sequence/citation lookups and lightweight scoring. Stage 2
adds the Phase-2 resolution tools, starting with `lookup_variant` (ClinVar via
NCBI E-utils). Each tool is a small FastAPI router mounted under `/tools/`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from tools.design_epegrna_linker import router as design_epegrna_linker_router
from tools.design_prime_edit import router as design_prime_edit_router
from tools.fetch_reference_sequence import router as fetch_reference_sequence_router
from tools.lookup_disease import router as lookup_disease_router
from tools.lookup_gene import router as lookup_gene_router
from tools.lookup_uniprot_domains import router as lookup_uniprot_domains_router
from tools.lookup_validated_off_targets import router as lookup_validated_off_targets_router
from tools.lookup_variant import router as lookup_variant_router
from tools.search_off_targets_crispritz import router as search_off_targets_crispritz_router

from shared.errors import RemoteDispatchError
from shared.http_client import aclose_http_client
from shared.logging import configure_logging

_logger = structlog.get_logger(__name__)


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


app = FastAPI(title="CRISPRoS tools-deterministic", version="0.1.0", lifespan=lifespan)
app.include_router(lookup_variant_router, prefix="/tools")
app.include_router(lookup_gene_router, prefix="/tools")
app.include_router(lookup_disease_router, prefix="/tools")
app.include_router(fetch_reference_sequence_router, prefix="/tools")
app.include_router(lookup_uniprot_domains_router, prefix="/tools")
app.include_router(design_prime_edit_router, prefix="/tools")
app.include_router(search_off_targets_crispritz_router, prefix="/tools")
app.include_router(lookup_validated_off_targets_router, prefix="/tools")
app.include_router(design_epegrna_linker_router, prefix="/tools")


@app.exception_handler(RemoteDispatchError)
async def _remote_dispatch_error_handler(
    request: Request, exc: RemoteDispatchError
) -> JSONResponse:
    """Map upstream tool failures to legible HTTP responses for the orchestrator.

    Without this, every RemoteDispatchError becomes an unhandled exception
    → FastAPI's default 500, which hides whether the underlying issue was
    a 429 throttle, a 5xx upstream error, or a transport failure. We map:

      upstream 429 -> 503 (with Retry-After: 1)
      upstream {500,502,503,504} -> 502
      upstream transport error (status_code is None) -> 504
      upstream other -> 502
    """
    upstream_status = exc.status_code
    body: dict[str, object] = {
        "tool": exc.tool_name,
        "upstream_status": upstream_status,
    }
    headers: dict[str, str] = {}
    if upstream_status == 429:
        body["detail"] = "upstream rate-limited"
        headers["Retry-After"] = "1"
        wrapper_status = 503
    elif upstream_status is None:
        body["detail"] = "upstream unreachable"
        wrapper_status = 504
    elif upstream_status in {500, 502, 503, 504}:
        body["detail"] = "upstream error"
        wrapper_status = 502
    else:
        body["detail"] = "upstream error"
        wrapper_status = 502
    _logger.warning(
        "remote_dispatch_error",
        tool=exc.tool_name,
        upstream_status=upstream_status,
        wrapper_status=wrapper_status,
        endpoint=exc.endpoint_url,
        body_excerpt=exc.body_excerpt[:200],
    )
    return JSONResponse(status_code=wrapper_status, content=body, headers=headers)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
