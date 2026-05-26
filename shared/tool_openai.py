"""Render `ToolSpec` entries into OpenAI Chat Completions function-tool dicts.

This is the Stage-6 agent loop's bridge between the in-process tool
registry (`shared.tool_registry.REGISTRY`) and the wire shape that Kimi
K2.6 (via Fireworks) and GPT-5.5 (via OpenAI) expect on the `tools` field
of a chat completion request. See `docs/architecture-v2.md §4` for the
broader tool-surface context.

Per OpenAI's Chat Completions API the wire shape is:

    {"type": "function",
     "function": {"name": <str>,
                  "description": <str>,
                  "parameters": <JSON-schema object>}}

We deliberately do NOT inject `"strict": True` into the `function` block.
Strict-mode for function-tool calls is provider-specific (OpenAI accepts
`function.strict: true`; Fireworks routes strictness through
`tool_choice` / `response_format` instead). The converter stays opaque to
that choice — the caller (`shared.agent_backend`, Phase D.1.b) decides
whether to wrap the result.
"""

from __future__ import annotations

from typing import Any

from shared.json_schema import patch_schema_for_strict_mode
from shared.tool_registry import ToolSpec


def to_openai_function_tools(specs: list[ToolSpec]) -> list[dict[str, Any]]:
    """Render `specs` into OpenAI function-tool dicts (order preserved).

    Each `ToolSpec` becomes one dict of the form::

        {"type": "function",
         "function": {"name": spec.name,
                      "description": spec.description,
                      "parameters": <strict-patched JSON-schema>}}

    The `parameters` JSON-schema is `spec.input_schema.model_json_schema()`
    run through `patch_schema_for_strict_mode` so every nested object node
    has `additionalProperties: false` and a full `required` list — what
    Kimi K2.6 / GPT-5.5 expect under strict-mode tool calls.
    """
    out: list[dict[str, Any]] = []
    for spec in specs:
        raw_schema = spec.input_schema.model_json_schema()
        parameters = patch_schema_for_strict_mode(raw_schema)
        out.append(
            {
                "type": "function",
                "function": {
                    "name": spec.name,
                    "description": spec.description,
                    "parameters": parameters,
                },
            }
        )
    return out


__all__ = ["to_openai_function_tools"]
