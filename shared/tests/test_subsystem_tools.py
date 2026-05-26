"""Tests for shared/subsystem_tools.py."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

# Importing the module registers the tools as a side effect.
import shared.subsystem_tools  # noqa: F401
from shared.schemas.subsystems import SubsystemRequest
from shared.subsystems.types import SubsystemResult
from shared.tests import registry_snapshot
from shared.tool_registry import REGISTRY, tools_for_phase


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    # Override the conftest default (clear=True) so the registered subsystem
    # tools remain visible to these tests.
    with registry_snapshot(clear=False):
        yield


# Per Stage 7C (2026-05-25): clinical-pipeline is callable from BOTH
# Phase 4 (variant-agnostic queries only — prompt-enforced) and Phase 6
# (general contextualization). All other subsystem tools are single-phase.
SUBSYSTEM_TOOLS = {
    "query_strategy_taxonomy_subsystem": ((4,), "http://subsystems:8001/strategy-taxonomy"),
    "query_delivery_subsystem": ((6,), "http://subsystems:8001/delivery"),
    "query_clinical_pipeline_subsystem": ((4, 6), "http://subsystems:8001/clinical-pipeline"),
}


@pytest.mark.parametrize("name,expected", list(SUBSYSTEM_TOOLS.items()))
def test_subsystem_tool_registered(
    name: str, expected: tuple[tuple[int, ...], str]
) -> None:
    phases, url = expected
    assert name in REGISTRY
    spec = REGISTRY[name]
    for phase in phases:
        assert phase in spec.phases
    assert spec.endpoint_url == url
    assert spec.handler is None  # remote stub
    assert spec.input_schema is SubsystemRequest
    assert spec.output_schema is SubsystemResult
    # Subsystem tools are not strategy-gated.
    assert spec.strategy_classes is None


def test_phase_4_includes_strategy_taxonomy_subsystem() -> None:
    names = {spec.name for spec in tools_for_phase(4)}
    assert "query_strategy_taxonomy_subsystem" in names
    # Stage 7C: clinical-pipeline is now Phase-4-available for variant-
    # agnostic queries (prompt enforces the gate).
    assert "query_clinical_pipeline_subsystem" in names
    # Delivery stays Phase 6 only.
    assert "query_delivery_subsystem" not in names


def test_phase_6_includes_delivery_and_clinical_pipeline_subsystems() -> None:
    names = {spec.name for spec in tools_for_phase(6)}
    assert "query_delivery_subsystem" in names
    assert "query_clinical_pipeline_subsystem" in names
    # Strategy-taxonomy is Phase 4 only.
    assert "query_strategy_taxonomy_subsystem" not in names
