"""HTTP client for the `llm-gateway` service.

This is the only place in the codebase that talks to Fireworks AI. Per
`docs/architecture-v2.md` §8.2 / §8.5 the gateway is the single LLM swap
point — callers (subsystem readers, brief authoring CLI, future
orchestrator phases) all go through `chat()` here.

Gateway URL resolves from the `LLM_GATEWAY_URL` environment variable.
Defaults to `http://localhost:8084` so the host-side .venv can hit the
docker-compose-published port without configuration; inside docker-compose
the orchestrator sets `LLM_GATEWAY_URL=http://llm-gateway:8004` (container
port).

This module is intentionally thin: it owns the wire shape, error wrapping,
and a cached `AsyncClient`. It does NOT own retries, rate-limit smoothing,
or telemetry — those live in the caller because they vary by use case
(brief-authoring CLI retries with backoff; runtime readers fail fast).
"""

from __future__ import annotations

import os
import time
from typing import Literal

import httpx
from pydantic import BaseModel, Field

from shared import kimi_params

AttachmentKind = Literal["image", "pdf", "text_file"]
# `tool` role carries the result of a function tool the assistant called in
# the prior turn; `tool_call_id` on GatewayMessage MUST be populated for
# role="tool" so the model can disambiguate which tool_call the result
# belongs to. Stage-6 agent loop uses this for tool result fan-in.
MessageRole = Literal["system", "user", "assistant", "tool"]

DEFAULT_GATEWAY_URL = "http://localhost:8084"
DEFAULT_TIMEOUT_SECONDS = 300.0
# Stage 7C Round 3 (2026-05-26): reverted 600 → 300. Phase 7 was split
# into pure-code structural assembly + a small rationale-only LLM call
# (~10 KB in, ~5 KB out), which doesn't need 10-min headroom. 5 min is
# comfortable for the largest legitimate single LLM round-trip in the
# pipeline (Phase 4 subsystem reader fan-in on a busy gateway).


class GatewayAttachment(BaseModel):
    kind: AttachmentKind
    media_type: str
    filename: str | None = None
    data_b64: str


class GatewayMessage(BaseModel):
    role: MessageRole
    content: str
    attachments: list[GatewayAttachment] | None = None
    # Populated only on role="tool" messages: the id of the assistant
    # tool_call this message is the result of. Required by the OpenAI
    # Chat Completions wire shape on tool-result turns.
    tool_call_id: str | None = None
    # Populated only on role="assistant" messages that echo a prior LLM
    # tool-call emission back into context history. Wire-parity principle
    # (Stage-6 Phase G fix): inputs and outputs of the same turn must use
    # the same fields. If the model emitted `tool_calls`, the assistant
    # message we feed back on iteration N+1 carries them natively (not
    # JSON-serialized into `content`) so Kimi K2.6 doesn't mistake the
    # JSON-in-content for its own next-turn output shape. The gateway's
    # `_render_message` translates this client-side flattened shape into
    # the OpenAI-native nested `{function:{name,arguments}}` on the wire.
    tool_calls: list["ToolCall"] | None = None
    # Populated only on role="assistant" messages echoing a prior LLM
    # turn. Kimi K2.6 multi-turn tool-calling REQUIRES the prior turn's
    # `reasoning_content` be preserved in context — per Moonshot docs,
    # an error is thrown otherwise. Stored client-side and rendered on
    # the wire by `_render_message` only when non-empty.
    reasoning_content: str | None = None


class GatewayUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float


class ToolCall(BaseModel):
    """Simplified client-side tool-call shape.

    The gateway returns OpenAI-wire `{id, type:"function", function:{name,
    arguments}}` per call; we flatten here for ergonomics in the Stage-6
    agent loop. `arguments_json` is the raw stringified JSON returned by
    the model — caller parses with `json.loads`.
    """

    id: str
    name: str
    arguments_json: str


# Resolve the forward-reference to ToolCall on GatewayMessage now that
# ToolCall is defined.
GatewayMessage.model_rebuild()


class GatewayResponse(BaseModel):
    model: str
    content: str
    reasoning_content: str = ""
    usage: GatewayUsage
    tool_calls: list[ToolCall] | None = None


class GatewayError(RuntimeError):
    """Wraps gateway-side and transport-side failures with a stable code.

    Codes:
        BAD_REQUEST   – 4xx other than 429
        RATE_LIMIT    – 429
        UPSTREAM      – 5xx from gateway (Fireworks upstream issue most often)
        TIMEOUT       – httpx timeout
        TRANSPORT     – other httpx transport errors (DNS, connect refused)
    """

    def __init__(self, code: str, *, status: int | None = None, detail: str = "") -> None:
        self.code = code
        self.status = status
        self.detail = detail
        super().__init__(f"{code} status={status} detail={detail!r}")


def get_gateway_url() -> str:
    return os.environ.get("LLM_GATEWAY_URL", DEFAULT_GATEWAY_URL).rstrip("/")


_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(DEFAULT_TIMEOUT_SECONDS, connect=10.0)
        )
    return _client


async def aclose() -> None:
    """Close the cached AsyncClient (call from FastAPI lifespan teardown)."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


class _ChatRequestBody(BaseModel):
    messages: list[GatewayMessage]
    system: str | None = None
    temperature: float = Field(default=kimi_params.TEMPERATURE)
    top_p: float = Field(default=kimi_params.TOP_P)
    max_tokens: int | None = None
    reasoning_enabled: bool = True
    conversation_id: str | None = None
    # Opaque pass-through for OpenAI-style structured-output. Used by the
    # subsystem readers/synthesizer to constrain Kimi K2.6 output to a strict
    # JSON-schema (canary-verified against Fireworks 2026-05-23).
    response_format: dict | None = None
    # Tool-calling: OpenAI-format `tools` + `tool_choice`. Forwarded
    # opaquely to the gateway, which forwards opaquely to the provider
    # (wire-identical across Fireworks Kimi K2.6 and OpenAI GPT-5.5).
    tools: list[dict] | None = None
    tool_choice: str | dict | None = None


async def chat(
    messages: list[GatewayMessage],
    *,
    system: str | None = None,
    temperature: float = kimi_params.TEMPERATURE,
    top_p: float = kimi_params.TOP_P,
    max_tokens: int | None = None,
    reasoning_enabled: bool = True,
    conversation_id: str | None = None,
    response_format: dict | None = None,
    tools: list[dict] | None = None,
    tool_choice: str | dict | None = None,
    timeout: float | None = None,
) -> GatewayResponse:
    """POST /v1/chat/completions on the gateway and return the parsed response.

    `temperature` + `top_p` default to the Kimi K2.6 locked benchmark values —
    see `shared/kimi_params.py` for the spec.

    `response_format` forwards an OpenAI-style structured-output spec to the
    gateway. The gateway threads it to the underlying provider unchanged.
    """
    # ---- Record/replay hook (Stage-7 dev infra) -----------------------
    # Single chokepoint: every production LLM call goes through here, so
    # the record/replay surface attaches here rather than at every caller.
    # Import locally to avoid an import cycle (`shared.trace` imports
    # this module's `GatewayMessage` / `GatewayResponse`).
    from shared.trace import (
        active_recorder,
        active_replayer,
        current_iteration,
        current_phase,
        llm_request_dict,
    )

    _replayer = active_replayer()
    _recorder = active_recorder()
    _trace_request = None
    if _replayer is not None or _recorder is not None:
        _trace_request = llm_request_dict(
            messages=messages,
            system=system,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
            response_format=response_format,
            conversation_id=conversation_id,
            reasoning_enabled=reasoning_enabled,
        )
    if _replayer is not None:
        cached = _replayer.consume(
            event_type="llm_call", request=_trace_request
        )
        return GatewayResponse.model_validate(cached)

    _started_iso: str | None = None
    _start_perf: float | None = None
    if _recorder is not None:
        from shared.trace import _utcnow_iso as _ts_now

        _started_iso = _ts_now()
        _start_perf = time.perf_counter()

    body = _ChatRequestBody(
        messages=messages,
        system=system,
        temperature=temperature,
        top_p=top_p,
        max_tokens=max_tokens,
        reasoning_enabled=reasoning_enabled,
        conversation_id=conversation_id,
        response_format=response_format,
        tools=tools,
        tool_choice=tool_choice,
    )
    url = f"{get_gateway_url()}/v1/chat/completions"
    client = _get_client()
    try:
        resp = await client.post(
            url,
            json=body.model_dump(exclude_none=True),
            timeout=timeout if timeout is not None else DEFAULT_TIMEOUT_SECONDS,
        )
    except httpx.TimeoutException as exc:
        raise GatewayError("TIMEOUT", detail=str(exc)) from exc
    except httpx.RequestError as exc:
        raise GatewayError("TRANSPORT", detail=str(exc)) from exc

    if resp.status_code == 429:
        raise GatewayError("RATE_LIMIT", status=429, detail=resp.text)
    if 400 <= resp.status_code < 500:
        raise GatewayError("BAD_REQUEST", status=resp.status_code, detail=resp.text)
    if resp.status_code >= 500:
        raise GatewayError("UPSTREAM", status=resp.status_code, detail=resp.text)

    # Translate gateway-shape tool_calls (`function.{name,arguments}`) to the
    # flattened client-side shape (`{id, name, arguments_json}`) before
    # validation. Caller works with `ToolCall.arguments_json` directly.
    payload = resp.json()
    if isinstance(payload, dict) and payload.get("tool_calls"):
        flattened: list[dict] = []
        for tc in payload["tool_calls"]:
            fn = (tc or {}).get("function") or {}
            flattened.append(
                {
                    "id": tc.get("id", ""),
                    "name": fn.get("name", ""),
                    "arguments_json": fn.get("arguments", ""),
                }
            )
        payload["tool_calls"] = flattened

    parsed = GatewayResponse.model_validate(payload)

    if _recorder is not None and _trace_request is not None:
        assert _start_perf is not None and _started_iso is not None
        duration_ms = (time.perf_counter() - _start_perf) * 1000.0
        _recorder.record_llm(
            request=_trace_request,
            response=parsed,
            phase=current_phase(),
            iteration=current_iteration(),
            started_at_utc=_started_iso,
            duration_ms=duration_ms,
        )

    return parsed
