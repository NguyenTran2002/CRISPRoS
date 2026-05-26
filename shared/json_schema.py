"""JSON-schema helpers shared across the codebase.

Currently exposes a single utility, `patch_schema_for_strict_mode`, used by
both the subsystem reader/synthesizer LLM client (`shared.subsystems.llm`)
and the Stage-6 OpenAI tool-spec converter (`shared.tool_openai`) so the
gateway can pass strict-mode `response_format=json_schema` and strict-mode
function-tool parameters to Kimi K2.6 / GPT-5.5.

Strict-mode JSON-schema (OpenAI / Fireworks) requires every object node to
set `additionalProperties: false` and to list every key in `properties`
under `required`. Pydantic's `model_json_schema()` doesn't emit either by
default, and nested models live under `$defs`. We patch the whole tree.

Defaults are NOT stripped — Fireworks does not reject `default` fields in
strict-mode (canary-verified 2026-05-23 against Fireworks + Kimi K2.6 with
the real `ReaderOutput` shape — nullable fields, nested array, Literal
enum).
"""

from __future__ import annotations

import json
from typing import Any


def patch_schema_for_strict_mode(schema: dict) -> dict:
    """Return a deep-copy of `schema` with strict-mode patches applied.

    Walks every `type: object` node (including those under `$defs`,
    `properties`, `items`, `anyOf`, etc.) and:

    - sets `additionalProperties: false`
    - sets `required` to the full list of keys in `properties`

    Defaults are preserved. The input dict is never mutated.
    """
    patched = json.loads(json.dumps(schema))  # cheap deep copy
    _patch_in_place(patched)
    return patched


def _patch_in_place(node: Any) -> None:
    if isinstance(node, dict):
        if node.get("type") == "object" and "properties" in node:
            node["additionalProperties"] = False
            node["required"] = list(node["properties"].keys())
        # Recurse into every dict value (covers properties, items, anyOf,
        # $defs, etc).
        for value in node.values():
            _patch_in_place(value)
    elif isinstance(node, list):
        for item in node:
            _patch_in_place(item)


__all__ = ["patch_schema_for_strict_mode"]
