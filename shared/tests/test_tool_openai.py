"""Unit tests for `shared.tool_openai.to_openai_function_tools`."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

# Importing the side-effect modules below populates REGISTRY at import time.
import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.tests import registry_snapshot
from shared.tool_openai import to_openai_function_tools
from shared.tool_registry import REGISTRY


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    # Override the conftest default (clear=True) so the registered tools
    # imported above remain visible to these tests.
    with registry_snapshot(clear=False):
        yield


def test_empty_list_returns_empty_list():
    assert to_openai_function_tools([]) == []


def test_roundtrip_lookup_variant():
    spec = REGISTRY["lookup_variant"]
    [result] = to_openai_function_tools([spec])

    assert result["type"] == "function"

    fn = result["function"]
    assert fn["name"] == "lookup_variant"
    assert fn["description"] == spec.description

    params = fn["parameters"]
    assert params["type"] == "object"
    # Strict-mode patch must have been applied.
    assert params["additionalProperties"] is False
    # Every property key must appear in required.
    assert set(params["required"]) == set(params["properties"].keys())


def test_order_preserved():
    names = ["lookup_variant", "lookup_gene", "lookup_disease"]
    specs = [REGISTRY[n] for n in names]
    out = to_openai_function_tools(specs)

    assert [d["function"]["name"] for d in out] == names


@pytest.mark.parametrize(
    "tool_name",
    ["design_prime_edit", "design_sgrnas", "score_off_targets_cfd"],
)
def test_nested_defs_patched_through_converter(tool_name):
    """For tools whose input schemas reference nested Pydantic models, the
    `$defs` block in the rendered `parameters` must also have
    `additionalProperties: false` + full `required` lists at every object
    node. This exercises `patch_schema_for_strict_mode`'s recursion via
    the converter rather than calling it directly."""
    spec = REGISTRY[tool_name]
    [result] = to_openai_function_tools([spec])

    params = result["function"]["parameters"]

    # Walk the whole tree; every `type: object` with `properties` must be
    # patched.
    def _walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                assert node.get("additionalProperties") is False, (
                    f"missing additionalProperties=false in {tool_name}"
                )
                assert set(node.get("required", [])) == set(node["properties"].keys()), (
                    f"required mismatch in {tool_name}"
                )
            for v in node.values():
                _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(params)


def test_subsystem_tool_renders_with_description():
    """`query_strategy_taxonomy_subsystem` is the subsystem wrapper tool
    shipped in Phase B; ensure it survives the round-trip."""
    spec = REGISTRY["query_strategy_taxonomy_subsystem"]
    [result] = to_openai_function_tools([spec])

    fn = result["function"]
    assert fn["name"] == "query_strategy_taxonomy_subsystem"
    assert fn["description"]  # Phase-C invariant: non-empty
    assert fn["parameters"]["type"] == "object"
    assert fn["parameters"]["additionalProperties"] is False
