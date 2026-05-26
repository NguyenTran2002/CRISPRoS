"""Stage 1 Definition-of-Done integration test (IMPLEMENTATION_PLAN-v1 §Stage 1).

Verifies the override architecture and phase gating end to end against the
shared/ registry primitives that the orchestrator will dispatch through.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from pydantic import BaseModel

# Pull termination tools into the registry so the DoD runs against the
# real Stage-1 surface.
import shared.termination_tools  # noqa: F401
from shared.errors import PhaseGateViolation
from shared.session import Session, canonical_json
from shared.tests import registry_snapshot
from shared.tool_registry import REGISTRY, register_tool
from shared.tool_wrapper import call_tool


class _MockIn(BaseModel):
    variant: str


class _MockOut(BaseModel):
    score: float


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    with registry_snapshot():
        yield


async def test_dod_register_call_and_override() -> None:
    invoked: list[str] = []

    @register_tool(
        name="mock_phase2_tool", description="test description",
        phases=frozenset({2}),
        input_schema=_MockIn,
        output_schema=_MockOut,
    )
    async def mock(args: _MockIn) -> _MockOut:
        invoked.append(args.variant)
        return _MockOut(score=0.5)

    session = Session(session_id="s", phase=2)
    out = await call_tool("mock_phase2_tool", {"variant": "HBB:E6V"}, session)
    assert isinstance(out, _MockOut)
    assert out.score == 0.5
    assert invoked == ["HBB:E6V"]

    args = {"variant": "HBB:E6V"}
    override_key = ("mock_phase2_tool", canonical_json(args))
    session_with_override = Session(
        session_id="s",
        phase=2,
        overrides={override_key: {"score": 0.99}},
    )
    invoked.clear()
    out2 = await call_tool("mock_phase2_tool", args, session_with_override)
    assert isinstance(out2, _MockOut)
    assert out2.score == 0.99
    assert invoked == []


async def test_dod_phase_gate_blocks_cross_phase_call() -> None:
    @register_tool(
        name="mock_phase5_tool", description="test description",
        phases=frozenset({5}),
        input_schema=_MockIn,
        output_schema=_MockOut,
    )
    async def mock(args: _MockIn) -> _MockOut:
        return _MockOut(score=0.0)

    session = Session(session_id="s", phase=2)
    with pytest.raises(PhaseGateViolation):
        await call_tool("mock_phase5_tool", {"variant": "x"}, session)


def test_dod_termination_tools_are_registered() -> None:
    expected = {
        "terminate_out_of_scope",
        "terminate_resolution_failed",
        "terminate_characterization_failed",
        "terminate_no_viable_strategies",
        "terminate_no_viable_designs",
        "terminate_contextualization_unavailable",
    }
    assert expected <= set(REGISTRY.keys())
