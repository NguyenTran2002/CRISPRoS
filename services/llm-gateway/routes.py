"""HTTP routes for the LLM gateway."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import structlog
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from model_registry import list_models
from multimodal import MultimodalBuildError
from schemas import ChatRequest, ChatResponse, ModelsResponse
from service import GatewayError, complete_chat, stream_chat

router = APIRouter()
log = structlog.get_logger(__name__)


@router.get("/v1/models", response_model=ModelsResponse)
async def get_models() -> ModelsResponse:
    return ModelsResponse(models=list_models())


@router.post("/v1/chat/completions", response_model=ChatResponse)
async def chat_completions(req: ChatRequest) -> ChatResponse:
    try:
        resp = await complete_chat(req)
    except MultimodalBuildError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GatewayError as exc:
        status = 429 if exc.code == "RATE_LIMIT" else 502
        raise HTTPException(status_code=status, detail=exc.message) from exc
    log.info(
        "chat_completion",
        model=resp.model,
        prompt_tokens=resp.usage.prompt_tokens,
        completion_tokens=resp.usage.completion_tokens,
        cached_tokens=resp.usage.cached_tokens,
        cost_usd=resp.usage.cost_usd,
        conversation_id=req.conversation_id,
    )
    return resp


@router.post("/v1/chat/completions/stream")
async def chat_completions_stream(req: ChatRequest) -> StreamingResponse:
    """Server-sent events: each chunk is a JSON-encoded StreamChunk payload.

    Frame shape: `data: {"content": "...", "reasoning_content": null, "usage": null}\\n\\n`.
    The final frame carries `.usage`; a closing `data: [DONE]\\n\\n` follows.
    """

    async def _iter() -> AsyncIterator[bytes]:
        try:
            async for chunk in stream_chat(req):
                payload = {
                    "content": chunk.content,
                    "reasoning_content": chunk.reasoning_content,
                    "usage": chunk.usage,
                }
                yield f"data: {json.dumps(payload)}\n\n".encode("utf-8")
            yield b"data: [DONE]\n\n"
        except MultimodalBuildError as exc:
            err = {"error": {"code": "MULTIMODAL_BUILD_ERROR", "message": str(exc)}}
            yield f"data: {json.dumps(err)}\n\n".encode("utf-8")
        except GatewayError as exc:
            err = {"error": {"code": exc.code, "message": exc.message}}
            yield f"data: {json.dumps(err)}\n\n".encode("utf-8")

    return StreamingResponse(_iter(), media_type="text/event-stream")
