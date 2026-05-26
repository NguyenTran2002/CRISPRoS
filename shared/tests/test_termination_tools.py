"""Tests for shared/termination_tools.py."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

# Importing the module registers the tools as a side effect.
import shared.termination_tools  # noqa: F401
from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)
from shared.session import Session
from shared.tests import registry_snapshot
from shared.tool_registry import REGISTRY
from shared.tool_wrapper import call_tool


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    # Override the conftest default (clear=True) so the registered termination
    # tools remain visible to these tests.
    with registry_snapshot(clear=False):
        yield


TERMINATION_NAMES = {
    1: "terminate_out_of_scope",
    2: "terminate_resolution_failed",
    3: "terminate_characterization_failed",
    4: "terminate_no_viable_strategies",
    5: "terminate_no_viable_designs",
    6: "terminate_contextualization_unavailable",
}


@pytest.mark.parametrize("phase,name", list(TERMINATION_NAMES.items()))
def test_all_six_termination_tools_registered(phase: int, name: str) -> None:
    assert name in REGISTRY
    spec = REGISTRY[name]
    assert phase in spec.phases
    assert spec.handler is not None  # local
    assert spec.endpoint_url is None


async def test_terminate_out_of_scope_returns_pydantic_instance() -> None:
    session = Session(session_id="s", phase=1)
    out = await call_tool(
        "terminate_out_of_scope",
        {"reason": "germline edits out of scope", "redirection_guidance": "see X"},
        session,
    )
    assert isinstance(out, TerminateOutOfScope)
    assert out.reason.startswith("germline")


async def test_terminate_resolution_failed_roundtrip() -> None:
    session = Session(session_id="s", phase=2)
    out = await call_tool(
        "terminate_resolution_failed",
        {
            "failed_entity": "BRCA9",
            "entity_kind": "gene",
            "attempted_queries": ["BRCA9"],
            "suggestions": ["BRCA1"],
        },
        session,
    )
    assert isinstance(out, TerminateResolutionFailed)
    assert out.entity_kind == "gene"


async def test_terminate_characterization_failed_roundtrip() -> None:
    session = Session(session_id="s", phase=3)
    out = await call_tool(
        "terminate_characterization_failed",
        {"failed_step": "alphamissense", "reason": "miss", "partial_results": {}},
        session,
    )
    assert isinstance(out, TerminateCharacterizationFailed)


async def test_terminate_no_viable_strategies_roundtrip() -> None:
    session = Session(session_id="s", phase=4)
    out = await call_tool(
        "terminate_no_viable_strategies",
        {"reason": "no PAM", "considered_strategies": ["nhej"]},
        session,
    )
    assert isinstance(out, TerminateNoViableStrategies)


async def test_terminate_no_viable_designs_roundtrip() -> None:
    session = Session(session_id="s", phase=5, strategy_class="nhej")
    out = await call_tool(
        "terminate_no_viable_designs",
        {"per_strategy_failures": {"nhej": "fail"}, "summary": "x"},
        session,
    )
    assert isinstance(out, TerminateNoViableDesigns)


async def test_terminate_contextualization_unavailable_roundtrip() -> None:
    session = Session(session_id="s", phase=6)
    out = await call_tool(
        "terminate_contextualization_unavailable",
        {"unavailable_subsystems": ["delivery"], "degradation_note": "ok"},
        session,
    )
    assert isinstance(out, TerminateContextualizationUnavailable)
