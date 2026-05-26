"""Chat-completion orchestration for the multi-model gateway.

Two backends share this surface:

- **Fireworks AI / Kimi K2.6**: reasoning toggle via `extra_body.thinking`,
  sticky-cache routing via `user=conversation_id`, KV-cache stats in
  `prompt_tokens_details.cached_tokens`, `delta.reasoning_content` for
  thinking text. The original near-verbatim port from
  `MyLLM/backend/app/services/llm_service.py`.
- **OpenAI / GPT-5.5**: `reasoning_effort` as a top-level kwarg
  (low/medium/high/xhigh/none — see MyLLM `llm_service.py:917-918`), no
  extra_body, optional `response_format` JSON-schema, reasoning_tokens in
  `completion_tokens_details.reasoning_tokens` (OpenAI already includes
  them in `completion_tokens`).

Routing is by `model_info.provider`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from client import _extract_cached_tokens, get_async_client, get_openai_client
from model_registry import calculate_cost, get_model_info
from multimodal import build_multimodal_content
from schemas import ChatMessage, ChatRequest, ChatResponse, ToolCall, Usage


class GatewayError(Exception):
    """Wraps SDK / provider failures with a stable code for route translation."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class StreamChunk:
    content: str | None = None
    reasoning_content: str | None = None
    usage: dict | None = None
    # Raw OpenAI streaming-delta tool_calls fragments. Each fragment is a
    # dict carrying any of {index, id, type, function:{name, arguments}}.
    # OpenAI streams these in pieces (notably `function.arguments` accumulates
    # over many chunks); complete_chat() reassembles them.
    tool_call_fragments: list[dict] | None = None


def _render_message(msg: ChatMessage) -> dict:
    """Convert a ChatMessage into an OpenAI-format dict.

    Attachments are honored only on user-role messages — the assistant has
    no native attachment slot in the chat completions API.

    `role="tool"` messages carry `tool_call_id` per the OpenAI Chat
    Completions wire shape; attachments are ignored on tool messages.

    `role="assistant"` messages echoing a prior LLM turn carry `tool_calls`
    and/or `reasoning_content` natively (wire-parity principle, Stage-6
    Phase G). Client-side `tool_calls` arrive in the flattened shape
    `[{id, name, arguments_json}, ...]`; we translate to the OpenAI-native
    nested shape `{id, type:"function", function:{name, arguments}}` here.
    When `tool_calls` is present on an assistant message, `content` MUST
    be null on the wire (not empty-string) — OpenAI/Fireworks reject some
    configurations of empty-string content alongside tool_calls. Kimi K2.6
    additionally requires the prior turn's `reasoning_content` to be
    preserved (Moonshot docs); we forward it when non-empty.
    """
    if msg.role == "user" and msg.attachments:
        return {
            "role": "user",
            "content": build_multimodal_content(msg.content, msg.attachments),
        }
    if msg.role == "tool":
        return {
            "role": "tool",
            "tool_call_id": msg.tool_call_id,
            "content": msg.content,
        }
    if msg.role == "assistant" and (msg.tool_calls or msg.reasoning_content):
        out: dict = {"role": "assistant"}
        if msg.tool_calls:
            # Tool_calls + null content (not ""). OpenAI/Fireworks both
            # accept null content when tool_calls is present.
            out["content"] = msg.content if msg.content else None
            out["tool_calls"] = [
                {
                    "id": tc.get("id", ""),
                    "type": "function",
                    "function": {
                        "name": tc.get("name", ""),
                        "arguments": tc.get("arguments_json", ""),
                    },
                }
                for tc in msg.tool_calls
            ]
        else:
            out["content"] = msg.content
        if msg.reasoning_content:
            out["reasoning_content"] = msg.reasoning_content
        return out
    return {"role": msg.role, "content": msg.content}


def _build_api_messages(req: ChatRequest) -> list[dict]:
    messages: list[dict] = []
    if req.system:
        messages.append({"role": "system", "content": req.system})
    for msg in req.messages:
        messages.append(_render_message(msg))
    return messages


def _normalize_reasoning_effort(value: str) -> str:
    """Map gateway-side reasoning_effort values to what the OpenAI API expects.

    OpenAI's Chat Completions API accepts: "minimal", "low", "medium", "high".
    Our gateway-side vocabulary includes "none" and "xhigh" (per MyLLM's
    GPT-5.4 adapter convention). Translate at the boundary.

    See MyLLM `llm_service.py:917-918` for the equivalent remap.
    """
    mapping = {
        "none": "minimal",
        "low": "low",
        "medium": "medium",
        "high": "high",
        "xhigh": "high",  # OpenAI tops out at "high" on the wire.
        # The "xhigh" tier internally maps to "high" but is documented as
        # OpenAI's recommended setting for hardest agentic tasks — kept
        # distinct in our config so we can switch back if OpenAI adds a
        # higher tier on the wire later.
    }
    if value not in mapping:
        raise ValueError(
            f"Unsupported reasoning_effort {value!r}; "
            f"expected one of {sorted(mapping)}"
        )
    return mapping[value]


def _build_request_params(req: ChatRequest) -> dict[str, Any]:
    """Assemble kwargs for the OpenAI SDK `chat.completions.create` call.

    Branches by `model_info.provider` to keep Fireworks-specific knobs
    (extra_body.thinking, unsupported_params stripping) out of the OpenAI
    path and vice versa.
    """
    model_info = get_model_info(req.model)

    params: dict[str, Any] = {
        "model": model_info.wire_id,
        "messages": _build_api_messages(req),
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    # Tool-calling: OpenAI-format `tools` + `tool_choice` are wire-identical
    # across Fireworks (Kimi K2.6) and OpenAI (GPT-5.5), so forward verbatim
    # on both branches. Placed up here (alongside `messages`) so they're set
    # before any provider-specific branching strips unsupported params.
    if req.tools is not None:
        params["tools"] = req.tools
    if req.tool_choice is not None:
        params["tool_choice"] = req.tool_choice

    if req.temperature != 0.7:
        params["temperature"] = req.temperature
    if req.top_p != 0.95:
        params["top_p"] = req.top_p
    if req.max_tokens is not None:
        # OpenAI's GPT-5 family rejects `max_tokens` and requires
        # `max_completion_tokens` (the reasoning-aware cap that bills
        # reasoning_tokens against the same budget). Fireworks/Kimi still
        # uses `max_tokens`. Branch at the boundary.
        if model_info.provider == "openai":
            params["max_completion_tokens"] = req.max_tokens
        else:
            params["max_tokens"] = req.max_tokens

    if model_info.provider == "fireworks":
        # Reasoning toggle: K2.6 exposes a hard on/off switch via extra_body.
        extra_body: dict[str, Any] = {}
        if model_info.supports_reasoning_toggle and req.reasoning_enabled is False:
            extra_body["thinking"] = {"type": "disabled"}
        if extra_body:
            params["extra_body"] = extra_body

        # Sticky-cache routing: Fireworks pins follow-up turns to the same
        # backend when the OpenAI `user` field is stable across turns.
        if req.conversation_id is not None:
            params["user"] = str(req.conversation_id)

        # response_format is opaque pass-through (JSON schema usage). Fireworks
        # honors OpenAI-style `response_format: {"type": "json_schema", ...}`
        # for Kimi K2.6, including strict-mode (canary-verified 2026-05-23
        # against the real ReaderOutput shape with nullable fields, a nested
        # array, and a Literal enum).
        if req.response_format is not None:
            params["response_format"] = req.response_format

        # Defense-in-depth: drop any params Kimi rejects.
        for key in set(model_info.unsupported_params):
            params.pop(key, None)

    elif model_info.provider == "openai":
        # OpenAI accepts reasoning_effort as a top-level kwarg. The
        # gateway-side vocabulary is normalized to the wire vocabulary here.
        if req.reasoning_effort is not None:
            if not model_info.supports_reasoning_effort:
                raise GatewayError(
                    f"Model {model_info.id!r} does not support reasoning_effort",
                    "UNSUPPORTED_PARAM",
                )
            params["reasoning_effort"] = _normalize_reasoning_effort(
                req.reasoning_effort
            )

        # response_format is opaque pass-through (JSON schema usage).
        if req.response_format is not None:
            params["response_format"] = req.response_format

        # Forward conversation_id as `user` if set (OpenAI uses it for abuse
        # monitoring; harmless when unset).
        if req.conversation_id is not None:
            params["user"] = str(req.conversation_id)

    else:  # pragma: no cover — guarded by the registry
        raise GatewayError(
            f"Unknown provider {model_info.provider!r} for model {model_info.id}",
            "UNKNOWN_PROVIDER",
        )

    return params


def _resolve_client(provider: str):
    if provider == "fireworks":
        return get_async_client()
    if provider == "openai":
        return get_openai_client()
    raise GatewayError(f"Unknown provider {provider!r}", "UNKNOWN_PROVIDER")


async def stream_chat(req: ChatRequest) -> AsyncIterator[StreamChunk]:
    """Async-iterate StreamChunk objects from the underlying Chat Completions stream.

    The final chunk always carries `.usage` populated with cost_usd, token
    counts, and cached_tokens.
    """
    from openai import APIError, RateLimitError  # local import keeps healthz cheap

    model_info = get_model_info(req.model)
    params = _build_request_params(req)
    client = _resolve_client(model_info.provider)

    try:
        stream = await client.chat.completions.create(**params)
    except RateLimitError as exc:
        raise GatewayError(f"Rate limit exceeded: {exc}", "RATE_LIMIT") from exc
    except APIError as exc:
        raise GatewayError(f"API error: {exc}", "API_ERROR") from exc

    try:
        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta

                reasoning_text = None
                if hasattr(delta, "reasoning_content") and delta.reasoning_content:
                    reasoning_text = delta.reasoning_content
                else:
                    extra = getattr(delta, "model_extra", None) or {}
                    r = extra.get("reasoning") if isinstance(extra, dict) else None
                    if r:
                        reasoning_text = r
                if reasoning_text:
                    yield StreamChunk(reasoning_content=reasoning_text)

                if delta.content:
                    yield StreamChunk(content=delta.content)

                # Tool-call fragments: OpenAI streams these as a list of
                # ChoiceDeltaToolCall objects on delta.tool_calls. Each
                # fragment carries any of {index, id, type, function.{name,
                # arguments}}; `function.arguments` is built up across many
                # chunks. Yield the raw fragment dicts and let
                # complete_chat() reassemble by index.
                raw_tool_calls = getattr(delta, "tool_calls", None)
                if raw_tool_calls:
                    fragments: list[dict] = []
                    for tc in raw_tool_calls:
                        frag: dict = {}
                        idx = getattr(tc, "index", None)
                        if idx is not None:
                            frag["index"] = idx
                        tc_id = getattr(tc, "id", None)
                        if tc_id is not None:
                            frag["id"] = tc_id
                        tc_type = getattr(tc, "type", None)
                        if tc_type is not None:
                            frag["type"] = tc_type
                        fn = getattr(tc, "function", None)
                        if fn is not None:
                            fn_dict: dict = {}
                            fn_name = getattr(fn, "name", None)
                            if fn_name is not None:
                                fn_dict["name"] = fn_name
                            fn_args = getattr(fn, "arguments", None)
                            if fn_args is not None:
                                fn_dict["arguments"] = fn_args
                            if fn_dict:
                                frag["function"] = fn_dict
                        if frag:
                            fragments.append(frag)
                    if fragments:
                        yield StreamChunk(tool_call_fragments=fragments)

            if chunk.usage:
                prompt_tokens = chunk.usage.prompt_tokens or 0
                completion_tokens = chunk.usage.completion_tokens or 0

                reasoning_tokens = 0
                details = getattr(chunk.usage, "completion_tokens_details", None)
                if details is not None:
                    reasoning_tokens = getattr(details, "reasoning_tokens", 0) or 0
                    # Some providers (Gemini-shaped) report reasoning outside
                    # the completion count; Fireworks K2.6 and OpenAI GPT-5.5
                    # already include it. The compensation here is a no-op
                    # when reasoning_tokens is already aggregated.
                    if reasoning_tokens and reasoning_tokens > completion_tokens:
                        completion_tokens = reasoning_tokens

                cached_tokens = _extract_cached_tokens(chunk.usage)
                cost_usd = calculate_cost(
                    model_info.id,
                    prompt_tokens,
                    completion_tokens,
                    cached_input_tokens=cached_tokens,
                )

                yield StreamChunk(
                    usage={
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": chunk.usage.total_tokens or (
                            prompt_tokens + completion_tokens
                        ),
                        "cached_tokens": cached_tokens,
                        "reasoning_tokens": reasoning_tokens,
                        "cost_usd": cost_usd,
                    }
                )
    except GatewayError:
        raise
    except Exception as exc:  # noqa: BLE001 — wrap arbitrary SDK exceptions
        raise GatewayError(f"Stream error: {exc}", "STREAM_ERROR") from exc


async def complete_chat(req: ChatRequest) -> ChatResponse:
    """Non-streaming convenience wrapper. Drains stream_chat and joins parts."""
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    usage_dict: dict[str, Any] = {}
    # Tool-call accumulation: OpenAI streams each tool call across many
    # fragments keyed by `index`. We accumulate {id, type, function.name,
    # function.arguments} per index — arguments is appended (it's a
    # streamed JSON string).
    tool_call_acc: dict[int, dict[str, Any]] = {}
    # Track insertion order for indices we've never seen as int (fallback
    # if a provider omits `index`; OpenAI/Fireworks both send it, but be
    # defensive). Stable across the stream.
    fallback_seq = 0

    async for chunk in stream_chat(req):
        if chunk.content:
            content_parts.append(chunk.content)
        if chunk.reasoning_content:
            reasoning_parts.append(chunk.reasoning_content)
        if chunk.usage:
            usage_dict = chunk.usage
        if chunk.tool_call_fragments:
            for frag in chunk.tool_call_fragments:
                idx = frag.get("index")
                if idx is None:
                    idx = fallback_seq
                    fallback_seq += 1
                slot = tool_call_acc.setdefault(
                    idx, {"id": None, "type": "function", "function": {"name": None, "arguments": ""}}
                )
                if frag.get("id"):
                    slot["id"] = frag["id"]
                if frag.get("type"):
                    slot["type"] = frag["type"]
                fn_frag = frag.get("function") or {}
                if fn_frag.get("name"):
                    slot["function"]["name"] = fn_frag["name"]
                if fn_frag.get("arguments") is not None:
                    slot["function"]["arguments"] += fn_frag["arguments"]

    tool_calls: list[ToolCall] | None = None
    if tool_call_acc:
        tool_calls = []
        for idx in sorted(tool_call_acc.keys()):
            slot = tool_call_acc[idx]
            # Defensive defaults — a malformed stream that never set id or
            # name would otherwise crash ToolCall validation. Empty string
            # is harmless downstream (callers can spot it and skip).
            tool_calls.append(
                ToolCall(
                    id=slot["id"] or "",
                    type=slot["type"] or "function",
                    function={
                        "name": slot["function"]["name"] or "",
                        "arguments": slot["function"]["arguments"],
                    },
                )
            )

    model_info = get_model_info(req.model)
    return ChatResponse(
        model=model_info.id,
        content="".join(content_parts),
        reasoning_content="".join(reasoning_parts),
        usage=Usage(
            prompt_tokens=usage_dict.get("prompt_tokens", 0),
            completion_tokens=usage_dict.get("completion_tokens", 0),
            total_tokens=usage_dict.get("total_tokens", 0),
            cached_tokens=usage_dict.get("cached_tokens", 0),
            reasoning_tokens=usage_dict.get("reasoning_tokens", 0),
            cost_usd=usage_dict.get("cost_usd", 0.0),
        ),
        tool_calls=tool_calls,
    )
