"""Tests for shared/errors.py."""

import pytest

from shared.errors import (
    PhaseGateViolation,
    RemoteDispatchError,
    StrategyGateViolation,
    ToolRegistryError,
    UnknownTool,
)


def test_unknown_tool_is_registry_error() -> None:
    err = UnknownTool("foo")
    assert isinstance(err, ToolRegistryError)
    assert "foo" in str(err)


def test_phase_gate_violation_carries_context() -> None:
    err = PhaseGateViolation(tool_name="t", current_phase=2, allowed_phases=frozenset({5}))
    assert err.tool_name == "t"
    assert err.current_phase == 2
    assert err.allowed_phases == frozenset({5})
    assert "phase 2" in str(err).lower()


def test_strategy_gate_violation_carries_context() -> None:
    err = StrategyGateViolation(
        tool_name="t",
        current_strategy="nhej",
        allowed_strategies=frozenset({"base_editing"}),
    )
    assert err.current_strategy == "nhej"
    assert "nhej" in str(err)


def test_errors_are_raisable_and_catchable() -> None:
    with pytest.raises(ToolRegistryError):
        raise UnknownTool("foo")
    with pytest.raises(ToolRegistryError):
        raise PhaseGateViolation(tool_name="t", current_phase=1, allowed_phases=frozenset({2}))


def test_remote_dispatch_error_carries_http_context() -> None:
    err = RemoteDispatchError(
        tool_name="lookup_variant",
        endpoint_url="http://tools-deterministic:8002/tools/lookup_variant",
        status_code=503,
        body_excerpt="Service Unavailable",
    )
    assert isinstance(err, ToolRegistryError)
    assert err.tool_name == "lookup_variant"
    assert err.status_code == 503
    assert "503" in str(err)
    assert "Service Unavailable" in str(err)


def test_remote_dispatch_error_carries_transport_context() -> None:
    err = RemoteDispatchError(
        tool_name="lookup_gene",
        endpoint_url="http://tools-deterministic:8002/tools/lookup_gene",
        status_code=None,
        body_excerpt="ConnectionRefused",
    )
    assert err.status_code is None
    assert "connect/transport" in str(err)
