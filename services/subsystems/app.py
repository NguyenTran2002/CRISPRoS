"""Subsystems service.

Hosts the three subsystem readers/synthesizers (strategy taxonomy, delivery,
clinical pipeline). Each subsystem endpoint runs the §3.5 parallel-readers
+ synthesizer pipeline over the brief corpus and returns a `SubsystemResult`.

`/healthz` stays dependency-free per CLAUDE.md (no corpus load, no gateway
ping). Brief loading and LLM-client init happen lazily on the first real
business call.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from services.subsystems import clinical_pipeline, delivery, strategy_taxonomy
from shared.http_client import aclose_http_client
from shared.llm_client import aclose as aclose_gateway_client
from shared.schemas.subsystems import SubsystemRequest
from shared.subsystems.types import SubsystemResult


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    # Close the gateway client httpx pool (lazy-init in shared.llm_client) and
    # the legacy shared.http_client pool on shutdown.
    await aclose_gateway_client()
    await aclose_http_client()


app = FastAPI(title="CRISPRoS subsystems", version="0.1.0", lifespan=lifespan)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/strategy-taxonomy", response_model=SubsystemResult)
async def strategy_taxonomy_endpoint(req: SubsystemRequest) -> SubsystemResult:
    return await strategy_taxonomy.query(req.question)


@app.post("/delivery", response_model=SubsystemResult)
async def delivery_endpoint(req: SubsystemRequest) -> SubsystemResult:
    return await delivery.query(req.question)


@app.post("/clinical-pipeline", response_model=SubsystemResult)
async def clinical_pipeline_endpoint(req: SubsystemRequest) -> SubsystemResult:
    return await clinical_pipeline.query(req.question)
