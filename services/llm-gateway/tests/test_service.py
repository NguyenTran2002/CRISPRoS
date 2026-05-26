"""Unit tests for service.complete_chat / stream_chat with the OpenAI SDK mocked.

These tests exercise:
- request_params construction (wire id, reasoning toggle, sticky cache,
  unsupported-param stripping)
- streaming decoder (reasoning_content vs content separation)
- usage extraction (cached_tokens, reasoning_tokens, total cost)
- GatewayError wrapping
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from schemas import ChatMessage, ChatRequest
from service import GatewayError, _build_request_params, complete_chat, stream_chat


def _make_chunk(
    *,
    content: str | None = None,
    reasoning: str | None = None,
    usage: dict | None = None,
    tool_call_fragments: list[dict] | None = None,
) -> SimpleNamespace:
    """Build a fake OpenAI streaming chunk.

    `tool_call_fragments` is a list of dicts like
    `{"index": 0, "id": "c1", "type": "function", "function": {"name": "x",
    "arguments": "{"}}` — each becomes a `SimpleNamespace` on
    `delta.tool_calls` so service.py's `getattr(...)` extraction sees the
    same shape the real `ChoiceDeltaToolCall` SDK objects expose.
    """

    tool_calls_attr: list[SimpleNamespace] | None = None
    if tool_call_fragments is not None:
        tool_calls_attr = []
        for frag in tool_call_fragments:
            fn_frag = frag.get("function")
            fn_ns = (
                SimpleNamespace(
                    name=fn_frag.get("name"),
                    arguments=fn_frag.get("arguments"),
                )
                if fn_frag is not None
                else None
            )
            tool_calls_attr.append(
                SimpleNamespace(
                    index=frag.get("index"),
                    id=frag.get("id"),
                    type=frag.get("type"),
                    function=fn_ns,
                )
            )

    delta = SimpleNamespace(
        content=content,
        reasoning_content=reasoning,
        tool_calls=tool_calls_attr,
        # model_extra empty so service.py falls through to delta.reasoning_content
        model_extra={},
    )
    has_payload = bool(content or reasoning or tool_calls_attr)
    choice = SimpleNamespace(delta=delta) if has_payload else None
    choices = [choice] if choice else []

    usage_obj: SimpleNamespace | None = None
    if usage is not None:
        prompt_details = SimpleNamespace(
            cached_tokens=usage.get("cached_tokens", 0)
        )
        completion_details = SimpleNamespace(
            reasoning_tokens=usage.get("reasoning_tokens", 0)
        )
        usage_obj = SimpleNamespace(
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["prompt_tokens"] + usage["completion_tokens"],
            prompt_tokens_details=prompt_details,
            completion_tokens_details=completion_details,
        )

    return SimpleNamespace(choices=choices, usage=usage_obj)


class _FakeStream:
    """Async iterator of pre-canned chunks."""

    def __init__(self, chunks: list[SimpleNamespace]):
        self._chunks = chunks

    def __aiter__(self):
        async def _gen():
            for c in self._chunks:
                yield c

        return _gen()


def _patch_client_with(chunks: list[SimpleNamespace]):
    """Return a context manager that swaps service.get_async_client."""

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(return_value=_FakeStream(chunks))
            )
        )
    )
    return patch("service.get_async_client", return_value=fake_client), fake_client


# ---------------------------------------------------------------------------
# request_params construction
# ---------------------------------------------------------------------------


def test_build_request_params_wire_id_and_defaults() -> None:
    req = ChatRequest(messages=[ChatMessage(role="user", content="hi")])
    params = _build_request_params(req)
    assert params["model"] == "accounts/fireworks/models/kimi-k2p6"
    assert params["stream"] is True
    assert params["stream_options"] == {"include_usage": True}
    # temperature defaults to 1.0 (non-default vs OpenAI's 0.7) → sent.
    assert params["temperature"] == 1.0
    assert params["messages"][0] == {"role": "user", "content": "hi"}


def test_reasoning_toggle_disabled_emits_extra_body() -> None:
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_enabled=False,
    )
    params = _build_request_params(req)
    assert params["extra_body"]["thinking"] == {"type": "disabled"}


def test_reasoning_toggle_enabled_omits_extra_body() -> None:
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_enabled=True,
    )
    params = _build_request_params(req)
    assert "extra_body" not in params or "thinking" not in params.get("extra_body", {})


def test_conversation_id_becomes_user_field_for_sticky_cache() -> None:
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        conversation_id="conv-42",
    )
    params = _build_request_params(req)
    assert params["user"] == "conv-42"


def test_system_prompt_prepended_to_messages() -> None:
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        system="be concise",
    )
    params = _build_request_params(req)
    assert params["messages"][0] == {"role": "system", "content": "be concise"}
    assert params["messages"][1] == {"role": "user", "content": "hi"}


def test_tool_message_round_trips_tool_call_id() -> None:
    # Tool-result messages must propagate `tool_call_id` to the OpenAI wire
    # shape; without it the model can't disambiguate which prior tool_call
    # the result belongs to. Stage-6 agent loop relies on this.
    req = ChatRequest(
        messages=[
            ChatMessage(role="user", content="look up the variant"),
            ChatMessage(role="assistant", content=""),
            ChatMessage(
                role="tool",
                content='{"ok": true}',
                tool_call_id="call_abc",
            ),
        ],
    )
    params = _build_request_params(req)
    tool_msg = params["messages"][-1]
    assert tool_msg == {
        "role": "tool",
        "tool_call_id": "call_abc",
        "content": '{"ok": true}',
    }


def test_assistant_tool_calls_render_native_with_null_content() -> None:
    """Wire-parity (Stage-6 Phase G): an assistant message echoing a prior
    LLM turn renders `tool_calls` natively (OpenAI nested shape) AND nulls
    `content` when tool_calls is present AND preserves `reasoning_content`.

    The orchestrator-side flattened shape `{id, name, arguments_json}` is
    translated into the OpenAI-native `{id, type, function:{name, arguments}}`
    by `_render_message`.
    """
    req = ChatRequest(
        messages=[
            ChatMessage(role="user", content="resolve the variant"),
            ChatMessage(
                role="assistant",
                content="",  # empty — gateway nulls this on the wire
                tool_calls=[
                    {
                        "id": "call_x",
                        "name": "lookup_variant",
                        "arguments_json": '{"query": "HBB:c.20A>T"}',
                    }
                ],
                reasoning_content="thinking about the variant...",
            ),
            ChatMessage(
                role="tool",
                content='{"ok": true}',
                tool_call_id="call_x",
            ),
        ],
    )
    params = _build_request_params(req)
    assistant = params["messages"][1]
    assert assistant == {
        "role": "assistant",
        "content": None,  # NOT "" — OpenAI/Fireworks prefer null with tool_calls
        "tool_calls": [
            {
                "id": "call_x",
                "type": "function",
                "function": {
                    "name": "lookup_variant",
                    "arguments": '{"query": "HBB:c.20A>T"}',
                },
            }
        ],
        "reasoning_content": "thinking about the variant...",
    }


def test_assistant_without_tool_calls_or_reasoning_renders_plain() -> None:
    """An assistant message with neither tool_calls nor reasoning_content
    falls through to the plain `{role, content}` shape (backward-compat).
    """
    req = ChatRequest(
        messages=[ChatMessage(role="assistant", content="hello")],
    )
    params = _build_request_params(req)
    assert params["messages"][0] == {"role": "assistant", "content": "hello"}


def test_fireworks_request_params_forwards_response_format() -> None:
    # Fireworks/Kimi K2.6 honors OpenAI-style response_format strict-mode
    # JSON-schema. The gateway must thread it through on the Fireworks
    # branch (the OpenAI branch already does — see test_gpt55_adapter.py).
    fmt = {
        "type": "json_schema",
        "json_schema": {"name": "x", "schema": {"type": "object"}, "strict": True},
    }
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        response_format=fmt,
    )
    params = _build_request_params(req)
    assert params["response_format"] == fmt


def test_unsupported_params_never_emitted() -> None:
    req = ChatRequest(messages=[ChatMessage(role="user", content="hi")])
    params = _build_request_params(req)
    for forbidden in (
        "top_k",
        "min_p",
        "repetition_penalty",
        "presence_penalty",
        "frequency_penalty",
        "stop",
    ):
        assert forbidden not in params


# ---------------------------------------------------------------------------
# streaming behavior
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_complete_chat_concatenates_content_and_reasoning() -> None:
    chunks = [
        _make_chunk(reasoning="thinking..."),
        _make_chunk(content="Hello"),
        _make_chunk(content=", world"),
        _make_chunk(
            usage={
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "cached_tokens": 3,
                "reasoning_tokens": 2,
            }
        ),
    ]
    cm, _ = _patch_client_with(chunks)
    with cm:
        resp = await complete_chat(
            ChatRequest(messages=[ChatMessage(role="user", content="hi")])
        )
    assert resp.content == "Hello, world"
    assert resp.reasoning_content == "thinking..."
    assert resp.usage.prompt_tokens == 10
    assert resp.usage.completion_tokens == 5
    assert resp.usage.cached_tokens == 3
    assert resp.usage.reasoning_tokens == 2
    # 7 non-cached at $0.95/M + 3 cached at $0.16/M + 5 output at $4/M.
    expected_cost = (7 / 1_000_000) * 0.95 + (3 / 1_000_000) * 0.16 + (5 / 1_000_000) * 4.0
    assert resp.usage.cost_usd == pytest.approx(expected_cost, rel=1e-9)


@pytest.mark.asyncio
async def test_stream_chat_yields_chunks_in_order() -> None:
    chunks = [
        _make_chunk(content="A"),
        _make_chunk(content="B"),
        _make_chunk(
            usage={
                "prompt_tokens": 1,
                "completion_tokens": 2,
                "cached_tokens": 0,
                "reasoning_tokens": 0,
            }
        ),
    ]
    cm, _ = _patch_client_with(chunks)
    with cm:
        collected = []
        async for c in stream_chat(
            ChatRequest(messages=[ChatMessage(role="user", content="hi")])
        ):
            collected.append((c.content, c.reasoning_content, c.usage))
    assert collected[0] == ("A", None, None)
    assert collected[1] == ("B", None, None)
    assert collected[2][0] is None and collected[2][1] is None
    assert collected[2][2]["prompt_tokens"] == 1


# ---------------------------------------------------------------------------
# error wrapping
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_rate_limit_error_wrapped_in_gateway_error() -> None:
    import httpx
    from openai import RateLimitError

    request = httpx.Request("POST", "https://api.fireworks.ai/inference/v1/chat/completions")
    response = httpx.Response(429, request=request)
    fake_create = AsyncMock(
        side_effect=RateLimitError("too many", response=response, body=None)
    )
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))
    )
    with patch("service.get_async_client", return_value=fake_client):
        with pytest.raises(GatewayError) as exc:
            async for _ in stream_chat(
                ChatRequest(messages=[ChatMessage(role="user", content="hi")])
            ):
                pass
    assert exc.value.code == "RATE_LIMIT"


# ---------------------------------------------------------------------------
# tool-calling: request_params forwarding + stream-fragment assembly
# ---------------------------------------------------------------------------


_ECHO_TOOL_SPEC = {
    "type": "function",
    "function": {
        "name": "echo",
        "description": "Echo a string back.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
}


def test_tools_and_tool_choice_forwarded_fireworks() -> None:
    """tools + tool_choice forward verbatim on the Fireworks/Kimi K2.6 branch."""
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        tools=[_ECHO_TOOL_SPEC],
        tool_choice="auto",
    )
    params = _build_request_params(req)
    assert params["model"] == "accounts/fireworks/models/kimi-k2p6"
    assert params["tools"] == [_ECHO_TOOL_SPEC]
    assert params["tool_choice"] == "auto"


def test_tools_and_tool_choice_forwarded_openai() -> None:
    """tools + tool_choice forward verbatim on the OpenAI/GPT-5.5 branch."""
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        model="gpt-5.5",
        tools=[_ECHO_TOOL_SPEC],
        tool_choice={"type": "function", "function": {"name": "echo"}},
    )
    params = _build_request_params(req)
    assert params["model"] == "gpt-5.5"
    assert params["tools"] == [_ECHO_TOOL_SPEC]
    assert params["tool_choice"] == {
        "type": "function",
        "function": {"name": "echo"},
    }


def test_tools_omitted_when_unset() -> None:
    """Default request has no `tools` / `tool_choice` kwargs leaking in."""
    req = ChatRequest(messages=[ChatMessage(role="user", content="hi")])
    params = _build_request_params(req)
    assert "tools" not in params
    assert "tool_choice" not in params


@pytest.mark.asyncio
async def test_complete_chat_assembles_tool_calls_from_stream_fragments() -> None:
    """OpenAI streams tool_calls as fragments; complete_chat reassembles them."""
    chunks = [
        _make_chunk(
            tool_call_fragments=[
                {
                    "index": 0,
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "echo", "arguments": '{"a":'},
                }
            ]
        ),
        _make_chunk(
            tool_call_fragments=[
                {"index": 0, "function": {"arguments": "1}"}}
            ]
        ),
        _make_chunk(
            usage={
                "prompt_tokens": 4,
                "completion_tokens": 8,
                "cached_tokens": 0,
                "reasoning_tokens": 0,
            }
        ),
    ]
    cm, _ = _patch_client_with(chunks)
    with cm:
        resp = await complete_chat(
            ChatRequest(
                messages=[ChatMessage(role="user", content="echo a=1")],
                tools=[_ECHO_TOOL_SPEC],
                tool_choice="auto",
            )
        )
    assert resp.tool_calls is not None
    assert len(resp.tool_calls) == 1
    tc = resp.tool_calls[0]
    assert tc.id == "c1"
    assert tc.type == "function"
    assert tc.function == {"name": "echo", "arguments": '{"a":1}'}
    # No content was streamed.
    assert resp.content == ""


@pytest.mark.asyncio
async def test_complete_chat_no_tool_calls_returns_none() -> None:
    """Plain content-only stream produces tool_calls=None."""
    chunks = [
        _make_chunk(content="hi"),
        _make_chunk(
            usage={
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "cached_tokens": 0,
                "reasoning_tokens": 0,
            }
        ),
    ]
    cm, _ = _patch_client_with(chunks)
    with cm:
        resp = await complete_chat(
            ChatRequest(messages=[ChatMessage(role="user", content="hi")])
        )
    assert resp.tool_calls is None
    assert resp.content == "hi"


@pytest.mark.asyncio
async def test_complete_chat_multiple_tool_calls_distinct_indices() -> None:
    """Two concurrent tool calls at index=0 and index=1 are assembled
    independently and emitted in index order."""
    chunks = [
        _make_chunk(
            tool_call_fragments=[
                {
                    "index": 0,
                    "id": "c0",
                    "type": "function",
                    "function": {"name": "alpha", "arguments": '{"x":'},
                },
                {
                    "index": 1,
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "beta", "arguments": '{"y":'},
                },
            ]
        ),
        _make_chunk(
            tool_call_fragments=[
                {"index": 0, "function": {"arguments": "1}"}},
                {"index": 1, "function": {"arguments": "2}"}},
            ]
        ),
        _make_chunk(
            usage={
                "prompt_tokens": 5,
                "completion_tokens": 5,
                "cached_tokens": 0,
                "reasoning_tokens": 0,
            }
        ),
    ]
    cm, _ = _patch_client_with(chunks)
    with cm:
        resp = await complete_chat(
            ChatRequest(messages=[ChatMessage(role="user", content="do both")])
        )
    assert resp.tool_calls is not None
    assert len(resp.tool_calls) == 2
    assert resp.tool_calls[0].id == "c0"
    assert resp.tool_calls[0].function == {"name": "alpha", "arguments": '{"x":1}'}
    assert resp.tool_calls[1].id == "c1"
    assert resp.tool_calls[1].function == {"name": "beta", "arguments": '{"y":2}'}
