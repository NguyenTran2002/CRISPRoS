"""Tests for shared.tool_registry.tools_for_phase."""

from __future__ import annotations

from pydantic import BaseModel

from shared.tool_registry import register_tool, tools_for_phase


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


def test_filters_by_phase() -> None:
    @register_tool(name="p2", description="test description", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def a(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(name="p5", description="test description", phases=frozenset({5}), input_schema=_In, output_schema=_Out)
    async def b(args: _In) -> _Out:
        return _Out(y=1)

    names = {t.name for t in tools_for_phase(2)}
    assert names == {"p2"}


def test_filters_by_strategy_class_when_provided(monkeypatch) -> None:
    # Phase 5's agent surface is allowlist-narrowed since Stage 7C Round 2;
    # override the allowlist for this micro-test so the strategy_class
    # gating is exercised on its own merits without the allowlist
    # interfering.
    import shared.tool_registry as tr
    monkeypatch.setattr(
        tr, "PHASE5_AGENT_SURFACE_ALLOWLIST",
        frozenset({"t_nhej", "t_base", "t_any"}),
    )

    @register_tool(
        name="t_nhej", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def a(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(
        name="t_base", description="test description",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def b(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(
        name="t_any", description="test description",
        phases=frozenset({5}),
        strategy_classes=None,
        input_schema=_In,
        output_schema=_Out,
    )
    async def c(args: _In) -> _Out:
        return _Out(y=1)

    names_nhej = {t.name for t in tools_for_phase(5, strategy_class="nhej")}
    assert names_nhej == {"t_nhej", "t_any"}

    names_no_class = {t.name for t in tools_for_phase(5)}
    assert names_no_class == {"t_nhej", "t_base", "t_any"}


def test_unused_phase_returns_empty() -> None:
    assert tools_for_phase(7) == []
