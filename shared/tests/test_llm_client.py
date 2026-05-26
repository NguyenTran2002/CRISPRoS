"""Tests for shared.llm_client — the httpx wrapper around the llm-gateway."""

from __future__ import annotations

import httpx
import pytest
import respx

from shared import llm_client
from shared.llm_client import (
    DEFAULT_GATEWAY_URL,
    GatewayAttachment,
    GatewayError,
    GatewayMessage,
    GatewayResponse,
    ToolCall,
    chat,
    get_gateway_url,
)


@pytest.fixture(autouse=True)
async def _reset_client():
    """Each test gets a fresh httpx.AsyncClient so respx can mount cleanly."""
    await llm_client.aclose()
    yield
    await llm_client.aclose()


def _ok_payload(content: str = "hi", prompt: int = 10, completion: int = 5) -> dict:
    return {
        "model": "moonshotai/kimi-k2.6",
        "content": content,
        "reasoning_content": "",
        "usage": {
            "prompt_tokens": prompt,
            "completion_tokens": completion,
            "total_tokens": prompt + completion,
            "cached_tokens": 0,
            "reasoning_tokens": 0,
            "cost_usd": 0.00005,
        },
    }


@respx.mock
async def test_chat_happy_path() -> None:
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload("pong"))
    )
    resp = await chat([GatewayMessage(role="user", content="ping")])
    assert route.called
    assert isinstance(resp, GatewayResponse)
    assert resp.content == "pong"
    assert resp.usage.prompt_tokens == 10
    assert resp.usage.completion_tokens == 5


@respx.mock
async def test_chat_attachment_passes_through_in_body() -> None:
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload())
    )
    att = GatewayAttachment(
        kind="pdf",
        media_type="application/pdf",
        filename="x.pdf",
        data_b64="dGVzdA==",  # "test"
    )
    await chat([GatewayMessage(role="user", content="x", attachments=[att])])
    sent = route.calls[-1].request
    body = sent.read().decode()
    assert "attachments" in body
    assert "dGVzdA==" in body
    assert "application/pdf" in body


@respx.mock
async def test_chat_request_includes_system_and_overrides() -> None:
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload())
    )
    await chat(
        [GatewayMessage(role="user", content="hi")],
        system="be terse",
        temperature=0.5,
        max_tokens=200,
        reasoning_enabled=False,
        conversation_id="conv-7",
    )
    body = route.calls[-1].request.read().decode()
    assert '"system":"be terse"' in body
    assert '"temperature":0.5' in body
    assert '"max_tokens":200' in body
    assert '"reasoning_enabled":false' in body
    assert '"conversation_id":"conv-7"' in body


@respx.mock
async def test_chat_omits_none_fields() -> None:
    """`max_tokens=None` and `conversation_id=None` must be excluded."""
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload())
    )
    await chat([GatewayMessage(role="user", content="hi")])
    body = route.calls[-1].request.read().decode()
    assert "max_tokens" not in body
    assert "conversation_id" not in body
    assert "system" not in body


@respx.mock
async def test_rate_limit_raises_gateway_error() -> None:
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(429, text="slow down")
    )
    with pytest.raises(GatewayError) as ei:
        await chat([GatewayMessage(role="user", content="hi")])
    assert ei.value.code == "RATE_LIMIT"
    assert ei.value.status == 429


@respx.mock
async def test_4xx_raises_bad_request() -> None:
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(400, text="bad input")
    )
    with pytest.raises(GatewayError) as ei:
        await chat([GatewayMessage(role="user", content="hi")])
    assert ei.value.code == "BAD_REQUEST"
    assert ei.value.status == 400


@respx.mock
async def test_5xx_raises_upstream() -> None:
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(502, text="upstream down")
    )
    with pytest.raises(GatewayError) as ei:
        await chat([GatewayMessage(role="user", content="hi")])
    assert ei.value.code == "UPSTREAM"
    assert ei.value.status == 502


@respx.mock
async def test_timeout_raises_gateway_error() -> None:
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        side_effect=httpx.TimeoutException("read timeout")
    )
    with pytest.raises(GatewayError) as ei:
        await chat([GatewayMessage(role="user", content="hi")])
    assert ei.value.code == "TIMEOUT"


@respx.mock
async def test_transport_error_raises_gateway_error() -> None:
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        side_effect=httpx.ConnectError("connection refused")
    )
    with pytest.raises(GatewayError) as ei:
        await chat([GatewayMessage(role="user", content="hi")])
    assert ei.value.code == "TRANSPORT"


def test_get_gateway_url_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_GATEWAY_URL", raising=False)
    assert get_gateway_url() == DEFAULT_GATEWAY_URL


def test_get_gateway_url_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_GATEWAY_URL", "http://llm-gateway:8004/")
    assert get_gateway_url() == "http://llm-gateway:8004"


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


@respx.mock
async def test_chat_forwards_tools_and_tool_choice_in_body() -> None:
    """`tools` + `tool_choice` arguments are POSTed verbatim in the body."""
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload())
    )
    await chat(
        [GatewayMessage(role="user", content="hi")],
        tools=[_ECHO_TOOL_SPEC],
        tool_choice="auto",
    )
    body = route.calls[-1].request.read().decode()
    assert '"tools"' in body
    assert '"echo"' in body
    assert '"tool_choice":"auto"' in body


@respx.mock
async def test_chat_translates_gateway_tool_calls_to_flat_shape() -> None:
    """Gateway-wire `function.{name,arguments}` flattens to `{name,arguments_json}`."""
    payload = _ok_payload(content="")
    payload["tool_calls"] = [
        {
            "id": "c1",
            "type": "function",
            "function": {"name": "echo", "arguments": "{}"},
        }
    ]
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=payload)
    )
    resp = await chat([GatewayMessage(role="user", content="hi")])
    assert resp.tool_calls is not None
    assert len(resp.tool_calls) == 1
    tc = resp.tool_calls[0]
    assert isinstance(tc, ToolCall)
    assert tc.id == "c1"
    assert tc.name == "echo"
    assert tc.arguments_json == "{}"


@respx.mock
async def test_chat_omits_tools_when_unset() -> None:
    """`tools` / `tool_choice` absent from POST body when caller doesn't pass them."""
    route = respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload())
    )
    await chat([GatewayMessage(role="user", content="hi")])
    body = route.calls[-1].request.read().decode()
    assert "tools" not in body
    assert "tool_choice" not in body


@respx.mock
async def test_chat_tool_calls_none_when_absent_in_response() -> None:
    """Plain response (no tool_calls field) keeps GatewayResponse.tool_calls=None."""
    respx.post(f"{DEFAULT_GATEWAY_URL}/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload("hi"))
    )
    resp = await chat([GatewayMessage(role="user", content="hi")])
    assert resp.tool_calls is None


@respx.mock
async def test_chat_uses_env_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_GATEWAY_URL", "http://gw.example:9999")
    route = respx.post("http://gw.example:9999/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=_ok_payload("via-env"))
    )
    resp = await chat([GatewayMessage(role="user", content="hi")])
    assert route.called
    assert resp.content == "via-env"
