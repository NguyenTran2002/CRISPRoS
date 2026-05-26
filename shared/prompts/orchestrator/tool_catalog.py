"""Render registry `ToolSpec`s into the system-prompt `{tool_catalog}` block.

Two helpers:

- `render_tool_catalog(specs)` — produces a stable, sorted bullet list:
    - `lookup_variant(variant: string) — Resolve an HGVS expression…`

- `render_phase_prompt(template, phase, strategy_class=None)` — fills the
  `{tool_catalog}` placeholder (and `{strategy_class}` if present) using
  `tools_for_phase(phase, strategy_class)` from the registry. The agent
  loop calls this at session start; the registry is the single source of
  truth for which tools the LLM is allowed to call in each phase.
"""

from __future__ import annotations

from typing import Any

from shared.schemas.base import Phase, StrategyClass
from shared.tool_registry import ToolSpec, tools_for_phase

EMPTY_CATALOG = "(no tools available in this phase)"


def _arg_type_string(prop: dict[str, Any]) -> str:
    """Best-effort JSON-schema type for one input-schema property."""
    t = prop.get("type")
    if isinstance(t, str):
        return t
    if isinstance(t, list):  # e.g. ["string", "null"]
        non_null = [x for x in t if x != "null"]
        return non_null[0] if non_null else "any"
    # Pydantic emits anyOf for unions in some cases.
    any_of = prop.get("anyOf")
    if isinstance(any_of, list) and any_of:
        for variant in any_of:
            vt = variant.get("type")
            if isinstance(vt, str) and vt != "null":
                return vt
    if "$ref" in prop:
        return "object"
    if "enum" in prop:
        return "string"
    return "any"


def _render_signature(spec: ToolSpec) -> str:
    schema = spec.input_schema.model_json_schema()
    props: dict[str, dict[str, Any]] = schema.get("properties", {}) or {}
    required = set(schema.get("required", []) or [])
    parts: list[str] = []
    # Stable ordering: required first (in property order), then optional.
    ordered = [n for n in props if n in required] + [
        n for n in props if n not in required
    ]
    for name in ordered:
        type_str = _arg_type_string(props[name])
        marker = "" if name in required else "?"
        parts.append(f"{name}{marker}: {type_str}")
    return f"{spec.name}({', '.join(parts)})"


def render_tool_catalog(specs: list[ToolSpec]) -> str:
    """Render `specs` as a deterministic bullet list of one line per tool.

    Format per line: `- <name>(<arg>: <type>, ...) — <description>`.
    Arguments are taken from `spec.input_schema.model_json_schema()` and
    typed by their JSON-schema `type` field. Sort is by tool name.

    An empty list returns `EMPTY_CATALOG` so the rendered prompt stays
    deterministic (no dangling section).
    """
    if not specs:
        return EMPTY_CATALOG
    lines = [
        f"- {_render_signature(spec)} — {spec.description}"
        for spec in sorted(specs, key=lambda s: s.name)
    ]
    return "\n".join(lines)


def render_phase_prompt(
    template: str,
    phase: Phase,
    strategy_class: StrategyClass | None = None,
) -> str:
    """Render a phase system-prompt template against the live registry.

    Substitutes:
    - `{tool_catalog}` ← `render_tool_catalog(tools_for_phase(phase, strategy_class))`
    - `{strategy_class}` ← the supplied strategy_class string (Phase 5 only;
      raises KeyError downstream if a template needs this and it's None).

    Phase 7's template has no `{tool_catalog}` placeholder; the function
    handles that by `.replace`-ing only the placeholders that appear.
    """
    specs = tools_for_phase(phase, strategy_class)
    catalog = render_tool_catalog(specs)
    rendered = template.replace("{tool_catalog}", catalog)
    if strategy_class is not None:
        rendered = rendered.replace("{strategy_class}", strategy_class)
    return rendered


__all__ = ["render_tool_catalog", "render_phase_prompt", "EMPTY_CATALOG"]
