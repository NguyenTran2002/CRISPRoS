"""Unit tests for `shared.json_schema.patch_schema_for_strict_mode`."""

from __future__ import annotations

import copy

from pydantic import BaseModel, ConfigDict, Field

from shared.json_schema import patch_schema_for_strict_mode


class _Inner(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: int = Field(default=1)
    b: str | None = None


class _Outer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    inner: _Inner
    items: list[_Inner] = Field(default_factory=list)


def test_top_level_object_gets_additional_properties_and_required():
    raw = _Outer.model_json_schema()
    patched = patch_schema_for_strict_mode(raw)

    assert patched["type"] == "object"
    assert patched["additionalProperties"] is False
    assert set(patched["required"]) == set(patched["properties"].keys())


def test_nested_defs_patched():
    raw = _Outer.model_json_schema()
    patched = patch_schema_for_strict_mode(raw)

    defs = patched.get("$defs", {})
    assert defs, "expected nested $defs for the _Inner model"

    inner_schema = defs["_Inner"]
    assert inner_schema["type"] == "object"
    assert inner_schema["additionalProperties"] is False
    assert set(inner_schema["required"]) == set(inner_schema["properties"].keys())


def test_defaults_preserved():
    raw = _Outer.model_json_schema()
    patched = patch_schema_for_strict_mode(raw)

    inner = patched["$defs"]["_Inner"]
    # `a` has default=1 in Pydantic; that default must survive the patch.
    assert inner["properties"]["a"].get("default") == 1


def test_deep_copy_isolation():
    """Mutating the input afterwards must not change the patched output, and
    vice versa — the patcher must produce an independent tree."""
    raw = _Outer.model_json_schema()
    raw_snapshot = copy.deepcopy(raw)

    patched = patch_schema_for_strict_mode(raw)

    # Input is unchanged.
    assert raw == raw_snapshot

    # Mutating the patched result doesn't leak back into raw.
    patched["properties"]["name"]["description"] = "tampered"
    assert raw == raw_snapshot


def test_arrays_of_objects_patched():
    """Object nodes living under `items` (array elements) must also be
    patched. _Outer.items is `list[_Inner]`, so the array-element ref
    resolves into $defs/_Inner which test_nested_defs_patched already
    covers; here we verify an inline object-in-items case too."""
    schema = {
        "type": "object",
        "properties": {
            "rows": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"x": {"type": "integer"}},
                },
            }
        },
    }
    patched = patch_schema_for_strict_mode(schema)

    assert patched["additionalProperties"] is False
    assert patched["required"] == ["rows"]

    item_schema = patched["properties"]["rows"]["items"]
    assert item_schema["additionalProperties"] is False
    assert item_schema["required"] == ["x"]


def test_empty_object_schema_handled():
    """Object node with no `properties` is left alone — strict-mode patches
    are only applied where there is a `properties` map to enumerate."""
    schema = {"type": "object"}
    patched = patch_schema_for_strict_mode(schema)
    # No properties to enumerate, no patch applied. (The caller is expected
    # to ensure all real schemas have properties; this is just a guard.)
    assert "additionalProperties" not in patched
    assert "required" not in patched
