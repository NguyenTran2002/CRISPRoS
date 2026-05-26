"""Tests for shared/tool_registry.py."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from shared.tool_registry import REGISTRY, ToolSpec, register_tool


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


async def _handler(args: _In) -> _Out:
    return _Out(y=args.x + 1)


def test_toolspec_local_handler_valid() -> None:
    spec = ToolSpec(
        name="mock", description="test description",
        phases=frozenset({2}),
        strategy_classes=None,
        input_schema=_In,
        output_schema=_Out,
        endpoint_url=None,
        handler=_handler,
    )
    assert spec.name == "mock"
    assert spec.handler is _handler


def test_toolspec_remote_endpoint_valid() -> None:
    spec = ToolSpec(
        name="remote", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/foo",
        handler=None,
    )
    assert spec.endpoint_url is not None


def test_toolspec_requires_exactly_one_of_handler_or_endpoint() -> None:
    with pytest.raises(ValidationError, match="exactly one of endpoint_url or handler"):
        ToolSpec(
            name="both", description="test description",
            phases=frozenset({2}),
            strategy_classes=None,
            input_schema=_In,
            output_schema=_Out,
            endpoint_url="http://x/y",
            handler=_handler,
        )
    with pytest.raises(ValidationError, match="exactly one of endpoint_url or handler"):
        ToolSpec(
            name="neither", description="test description",
            phases=frozenset({2}),
            strategy_classes=None,
            input_schema=_In,
            output_schema=_Out,
            endpoint_url=None,
            handler=None,
        )


def test_register_tool_local_handler_inserts_into_registry() -> None:
    @register_tool(
        name="mock_local", description="test description",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    assert "mock_local" in REGISTRY
    spec = REGISTRY["mock_local"]
    assert spec.handler is fn
    assert spec.endpoint_url is None
    assert spec.phases == frozenset({2})


def test_register_tool_remote_endpoint_inserts_into_registry() -> None:
    @register_tool(
        name="mock_remote", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/mock",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover — never invoked
        raise NotImplementedError

    assert "mock_remote" in REGISTRY
    spec = REGISTRY["mock_remote"]
    assert spec.endpoint_url == "http://tools-deterministic:8002/mock"
    assert spec.handler is None
    assert spec.strategy_classes == frozenset({"nhej"})


def test_register_tool_double_registration_raises() -> None:
    @register_tool(name="dup", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def first(args: _In) -> _Out:
        return _Out(y=args.x)

    with pytest.raises(ValueError, match="already registered"):

        @register_tool(name="dup", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
        async def second(args: _In) -> _Out:  # pragma: no cover
            return _Out(y=args.x)


def test_register_tool_rejects_invalid_phase_at_runtime() -> None:
    with pytest.raises(ValidationError):

        @register_tool(
            name="bad_phase", description="test description",
            phases=frozenset({8}),  # type: ignore[arg-type]
            input_schema=_In,
            output_schema=_Out,
        )
        async def fn(args: _In) -> _Out:  # pragma: no cover
            return _Out(y=args.x)


def test_register_tool_rejects_invalid_strategy_class_at_runtime() -> None:
    with pytest.raises(ValidationError):

        @register_tool(
            name="bad_strategy", description="test description",
            phases=frozenset({5}),
            strategy_classes=frozenset({"not_a_strategy"}),  # type: ignore[arg-type]
            input_schema=_In,
            output_schema=_Out,
        )
        async def fn(args: _In) -> _Out:  # pragma: no cover
            return _Out(y=args.x)
