"""Tests for structured-logging events emitted by shared.tool_wrapper.call_tool."""

from __future__ import annotations

import pytest
import structlog
from pydantic import BaseModel

from shared.session import Session, canonical_json
from shared.tool_registry import register_tool
from shared.tool_wrapper import call_tool


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


async def test_local_dispatch_emits_three_events_in_order() -> None:
    @register_tool(name="inc", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def inc(args: _In) -> _Out:
        return _Out(y=args.x + 1)

    session = Session(session_id="sess-1", phase=2)
    with structlog.testing.capture_logs() as logs:
        await call_tool("inc", {"x": 41}, session)

    events = [e["event"] for e in logs]
    assert events == ["tool_lookup", "tool_dispatch_start", "tool_dispatch_end"]

    for entry in logs:
        assert entry["tool_name"] == "inc"
        assert entry["session_id"] == "sess-1"
        assert entry["phase"] == 2
        assert entry["strategy_class"] is None

    assert logs[1]["dispatch_kind"] == "local"
    assert logs[1]["override_hit"] is False
    assert logs[2]["dispatch_kind"] == "local"
    assert logs[2]["override_hit"] is False
    assert isinstance(logs[2]["duration_ms"], float)
    assert logs[2]["duration_ms"] >= 0


async def test_override_dispatch_records_override_hit() -> None:
    @register_tool(name="ov", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:  # pragma: no cover — overridden
        raise NotImplementedError

    args = {"x": 5}
    key = ("ov", canonical_json(args))
    session = Session(session_id="sess-ov", phase=2, overrides={key: {"y": 99}})
    with structlog.testing.capture_logs() as logs:
        await call_tool("ov", args, session)

    assert logs[1]["event"] == "tool_dispatch_start"
    assert logs[1]["override_hit"] is True
    assert logs[2]["event"] == "tool_dispatch_end"
    assert logs[2]["override_hit"] is True


async def test_remote_dispatch_kind_is_remote(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, int]:
            return {"y": 1}

    class _FakeClient:
        async def post(self, url: str, json: dict[str, object]) -> _FakeResp:
            return _FakeResp()

    from shared import tool_wrapper

    monkeypatch.setattr(tool_wrapper, "get_http_client", lambda: _FakeClient())

    @register_tool(
        name="rem_log", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://x/y",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    session = Session(session_id="sess-rem", phase=2)
    with structlog.testing.capture_logs() as logs:
        await call_tool("rem_log", {"x": 1}, session)
    assert logs[1]["dispatch_kind"] == "remote"
    assert logs[2]["dispatch_kind"] == "remote"
