"""LLM gateway service.

Multi-model: routes Kimi K2.6 to Fireworks AI (production reasoning + brief
extraction) and GPT-5.5 to OpenAI (Stage 4 gold-layer extraction + Tier-2
eval grading) per docs/architecture-v2.md §8.5 and docs/resources-v1.2.md §8.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from client import aclose_clients
from routes import router
from shared.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    try:
        yield
    finally:
        await aclose_clients()
        structlog.reset_defaults()


app = FastAPI(title="CRISPRoS llm-gateway", version="0.1.0", lifespan=lifespan)
app.include_router(router)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
