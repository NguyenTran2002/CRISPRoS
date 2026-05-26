"""Tests for shared/tool_wrapper.py."""

from __future__ import annotations

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from shared import tool_wrapper
from shared.errors import (
    PhaseGateViolation,
    RemoteDispatchError,
    StrategyGateViolation,
    UnknownTool,
)
from shared.session import Session, canonical_json
from shared.tool_registry import register_tool
from shared.tool_wrapper import call_tool


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


async def test_call_tool_local_handler_happy_path() -> None:
    @register_tool(name="inc", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def inc(args: _In) -> _Out:
        return _Out(y=args.x + 1)

    session = Session(session_id="s", phase=2)
    out = await call_tool("inc", {"x": 41}, session)
    assert isinstance(out, _Out)
    assert out.y == 42


async def test_call_tool_unknown_tool_raises() -> None:
    session = Session(session_id="s", phase=2)
    with pytest.raises(UnknownTool):
        await call_tool("does_not_exist", {}, session)


async def test_call_tool_invalid_args_raises_validation_error() -> None:
    @register_tool(name="t", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=2)
    with pytest.raises(ValidationError):
        await call_tool("t", {"x": "not an int"}, session)


async def test_call_tool_handler_returning_bad_shape_raises_validation_error() -> None:
    @register_tool(name="bad", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return {"wrong": "shape"}  # type: ignore[return-value]

    session = Session(session_id="s", phase=2)
    with pytest.raises(ValidationError):
        await call_tool("bad", {"x": 1}, session)


async def test_call_tool_override_intercepts_and_skips_handler() -> None:
    invoked: list[int] = []

    @register_tool(name="overridden", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        invoked.append(args.x)
        return _Out(y=args.x)

    args = {"x": 7}
    key = ("overridden", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"y": 999}},
    )
    out = await call_tool("overridden", args, session)
    assert isinstance(out, _Out)
    assert out.y == 999
    assert invoked == []


async def test_call_tool_override_value_is_validated() -> None:
    @register_tool(name="bad_ov", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    args = {"x": 1}
    key = ("bad_ov", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"not_y": "wrong"}},
    )
    with pytest.raises(ValidationError):
        await call_tool("bad_ov", args, session)


async def test_call_tool_phase_gate_violation() -> None:
    @register_tool(name="p5", description="test description", phases=frozenset({5}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=2)
    with pytest.raises(PhaseGateViolation):
        await call_tool("p5", {"x": 1}, session)


async def test_call_tool_strategy_gate_violation() -> None:
    @register_tool(
        name="be_only", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=5, strategy_class="nhej")
    with pytest.raises(StrategyGateViolation):
        await call_tool("be_only", {"x": 1}, session)


async def test_call_tool_strategy_gate_pass() -> None:
    @register_tool(
        name="be_only2", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x + 1)

    session = Session(session_id="s", phase=5, strategy_class="base_editing")
    out = await call_tool("be_only2", {"x": 1}, session)
    assert isinstance(out, _Out)
    assert out.y == 2


async def test_call_tool_strategy_gate_requires_session_strategy_when_tool_gated() -> None:
    @register_tool(
        name="needs_class", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=5, strategy_class=None)
    with pytest.raises(StrategyGateViolation):
        await call_tool("needs_class", {"x": 1}, session)


async def test_call_tool_phase_gate_runs_before_override_lookup() -> None:
    @register_tool(name="p5_ov", description="test description", phases=frozenset({5}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    args = {"x": 1}
    key = ("p5_ov", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"y": 999}},
    )
    with pytest.raises(PhaseGateViolation):
        await call_tool("p5_ov", args, session)


async def test_call_tool_remote_dispatch_posts_args_and_parses_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class _FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return self._payload

    class _FakeClient:
        async def post(self, url: str, json: dict[str, object]) -> _FakeResponse:
            captured["url"] = url
            captured["json"] = json
            return _FakeResponse({"y": 123})

    monkeypatch.setattr(tool_wrapper, "get_http_client", lambda: _FakeClient())

    @register_tool(
        name="rem", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/rem",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    session = Session(session_id="s", phase=2)
    out = await call_tool("rem", {"x": 5}, session)
    assert isinstance(out, _Out)
    assert out.y == 123
    assert captured["url"] == "http://tools-deterministic:8002/rem"
    assert captured["json"] == {"x": 5}


async def test_call_tool_wraps_http_status_error_as_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeResponse:
        def __init__(self) -> None:
            self.status_code = 503
            self.text = "Service Unavailable"

        def raise_for_status(self) -> None:
            request = httpx.Request("POST", "http://x/")
            response = httpx.Response(503, request=request, text=self.text)
            raise httpx.HTTPStatusError("503", request=request, response=response)

        def json(self) -> dict[str, object]:  # pragma: no cover
            return {}

    class _FakeClient:
        async def post(self, url: str, json: dict[str, object]) -> _FakeResponse:
            return _FakeResponse()

    monkeypatch.setattr(tool_wrapper, "get_http_client", lambda: _FakeClient())

    @register_tool(
        name="rem503", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/rem503",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    session = Session(session_id="s", phase=2)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await call_tool("rem503", {"x": 5}, session)
    assert exc_info.value.tool_name == "rem503"
    assert exc_info.value.status_code == 503
    assert exc_info.value.endpoint_url == "http://tools-deterministic:8002/rem503"
    assert "Service Unavailable" in exc_info.value.body_excerpt


async def test_override_short_circuits_remote_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An override on a remote tool must return the override value without
    ever invoking the HTTP client."""

    class _ExplodingClient:
        async def post(
            self, url: str, json: dict[str, object]
        ) -> object:  # pragma: no cover — must not run
            raise AssertionError("http_client.post() invoked despite override")

    monkeypatch.setattr(tool_wrapper, "get_http_client", lambda: _ExplodingClient())

    @register_tool(
        name="rem_overridden", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/rem_overridden",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    args = {"x": 11}
    key = ("rem_overridden", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"y": 777}},
    )
    out = await call_tool("rem_overridden", args, session)
    assert isinstance(out, _Out)
    assert out.y == 777


async def test_call_tool_wraps_transport_error_as_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeClient:
        async def post(self, url: str, json: dict[str, object]) -> object:
            raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(tool_wrapper, "get_http_client", lambda: _FakeClient())

    @register_tool(
        name="rem_conn", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/rem_conn",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    session = Session(session_id="s", phase=2)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await call_tool("rem_conn", {"x": 5}, session)
    assert exc_info.value.status_code is None
    assert "connection refused" in exc_info.value.body_excerpt
