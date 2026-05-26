"""Unit tests for `shared.agent_backend`.

Covers ScriptedChatBackend's queue semantics + call recording, exhaustion
behavior, tool_call response carriage, and that GatewayChatBackend
satisfies the runtime-checkable Protocol without hitting the gateway.
"""

from __future__ import annotations

import pytest

from shared import kimi_params
from shared.agent_backend import (
    GatewayChatBackend,
    JSONChatBackend,
    ScriptedChatBackend,
)
from shared.llm_client import (
    GatewayMessage,
    GatewayResponse,
    GatewayUsage,
    ToolCall,
)


def _make_response(
    content: str = "",
    *,
    tool_calls: list[ToolCall] | None = None,
) -> GatewayResponse:
    return GatewayResponse(
        model="test-model",
        content=content,
        reasoning_content="",
        usage=GatewayUsage(
            prompt_tokens=1,
            completion_tokens=1,
            total_tokens=2,
            cost_usd=0.0,
        ),
        tool_calls=tool_calls,
    )


@pytest.mark.asyncio
async def test_scripted_backend_yields_responses_in_order() -> None:
    r1 = _make_response("first")
    r2 = _make_response("second")
    r3 = _make_response("third")
    backend = ScriptedChatBackend(responses=[r1, r2, r3])

    out1 = await backend.chat(
        messages=[GatewayMessage(role="user", content="hi")],
        system=None,
        tools=None,
        tool_choice=None,
        temperature=kimi_params.TEMPERATURE,
        conversation_id=None,
    )
    out2 = await backend.chat(
        messages=[GatewayMessage(role="user", content="hi")],
        system=None,
        tools=None,
        tool_choice=None,
        temperature=kimi_params.TEMPERATURE,
        conversation_id=None,
    )
    out3 = await backend.chat(
        messages=[GatewayMessage(role="user", content="hi")],
        system=None,
        tools=None,
        tool_choice=None,
        temperature=kimi_params.TEMPERATURE,
        conversation_id=None,
    )

    assert out1.content == "first"
    assert out2.content == "second"
    assert out3.content == "third"


@pytest.mark.asyncio
async def test_scripted_backend_raises_when_exhausted() -> None:
    backend = ScriptedChatBackend(responses=[_make_response("only")])

    await backend.chat(
        messages=[GatewayMessage(role="user", content="hi")],
        system=None,
        tools=None,
        tool_choice=None,
        temperature=kimi_params.TEMPERATURE,
        conversation_id=None,
    )

    with pytest.raises(RuntimeError, match="exhausted"):
        await backend.chat(
            messages=[GatewayMessage(role="user", content="hi")],
            system=None,
            tools=None,
            tool_choice=None,
            temperature=kimi_params.TEMPERATURE,
            conversation_id=None,
        )


@pytest.mark.asyncio
async def test_scripted_backend_empty_queue_raises_immediately() -> None:
    backend = ScriptedChatBackend(responses=[])
    with pytest.raises(RuntimeError, match="1-th call"):
        await backend.chat(
            messages=[GatewayMessage(role="user", content="hi")],
            system=None,
            tools=None,
            tool_choice=None,
            temperature=kimi_params.TEMPERATURE,
            conversation_id=None,
        )


@pytest.mark.asyncio
async def test_scripted_backend_records_call_kwargs() -> None:
    backend = ScriptedChatBackend(
        responses=[_make_response("ok"), _make_response("ok2")]
    )

    messages1 = [GatewayMessage(role="user", content="first user msg")]
    tools1 = [{"type": "function", "function": {"name": "lookup_variant"}}]
    await backend.chat(
        messages=messages1,
        system="you are an orchestrator",
        tools=tools1,
        tool_choice="auto",
        temperature=kimi_params.TEMPERATURE,
        conversation_id="conv-xyz",
    )

    messages2 = [
        GatewayMessage(role="user", content="first user msg"),
        GatewayMessage(role="assistant", content="ok"),
        GatewayMessage(role="user", content="follow-up"),
    ]
    await backend.chat(
        messages=messages2,
        system="you are an orchestrator",
        tools=tools1,
        tool_choice={"type": "function", "function": {"name": "lookup_variant"}},
        temperature=0.2,
        conversation_id="conv-xyz",
    )

    assert len(backend.calls) == 2

    call1 = backend.calls[0]
    assert call1["messages"] == messages1
    assert call1["system"] == "you are an orchestrator"
    assert call1["tools"] == tools1
    assert call1["tool_choice"] == "auto"
    assert call1["temperature"] == kimi_params.TEMPERATURE
    assert call1["conversation_id"] == "conv-xyz"

    call2 = backend.calls[1]
    assert call2["messages"] == messages2
    assert call2["tool_choice"] == {
        "type": "function",
        "function": {"name": "lookup_variant"},
    }
    assert call2["temperature"] == 0.2


@pytest.mark.asyncio
async def test_scripted_backend_carries_tool_calls() -> None:
    tc = ToolCall(id="c1", name="lookup_variant", arguments_json='{"hgvs": "x"}')
    backend = ScriptedChatBackend(responses=[_make_response(tool_calls=[tc])])

    out = await backend.chat(
        messages=[GatewayMessage(role="user", content="hi")],
        system=None,
        tools=[{"type": "function", "function": {"name": "lookup_variant"}}],
        tool_choice="auto",
        temperature=kimi_params.TEMPERATURE,
        conversation_id=None,
    )

    assert out.tool_calls is not None
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].id == "c1"
    assert out.tool_calls[0].name == "lookup_variant"
    assert out.tool_calls[0].arguments_json == '{"hgvs": "x"}'


def test_gateway_backend_instantiates_and_has_chat() -> None:
    # Don't hit the gateway — Phase E owns the integration test. Just verify
    # the class instantiates and exposes the expected coroutine method.
    backend = GatewayChatBackend()
    assert hasattr(backend, "chat")
    assert callable(backend.chat)


def test_backends_satisfy_runtime_checkable_protocol() -> None:
    # Protocol is @runtime_checkable so isinstance works.
    assert isinstance(GatewayChatBackend(), JSONChatBackend)
    assert isinstance(ScriptedChatBackend(responses=[]), JSONChatBackend)
