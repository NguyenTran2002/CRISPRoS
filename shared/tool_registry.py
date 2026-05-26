"""Tool registry: ToolSpec model, REGISTRY dict, registration decorator, phase filter."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

from shared.schemas.base import Phase, StrategyClass


class ToolSpec(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, frozen=True)

    name: str
    description: str
    phases: frozenset[Phase]
    strategy_classes: frozenset[StrategyClass] | None
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]
    endpoint_url: str | None
    handler: Callable[..., Awaitable[Any]] | None

    @model_validator(mode="after")
    def _exactly_one_dispatch(self) -> ToolSpec:
        has_url = self.endpoint_url is not None
        has_handler = self.handler is not None
        if has_url == has_handler:
            raise ValueError("ToolSpec must set exactly one of endpoint_url or handler")
        return self


REGISTRY: dict[str, ToolSpec] = {}


def register_tool(
    *,
    name: str,
    description: str,
    phases: frozenset[Phase],
    input_schema: type[BaseModel],
    output_schema: type[BaseModel],
    strategy_classes: frozenset[StrategyClass] | None = None,
    endpoint_url: str | None = None,
) -> Callable[[Callable[..., Awaitable[Any]]], Callable[..., Awaitable[Any]]]:
    """Decorator that registers a tool into REGISTRY.

    `description` is a one-sentence LLM-facing string ("Look up X to do Y")
    that the Stage-6 agent loop renders into the OpenAI function-tool spec
    via `shared.tool_openai.to_openai_function_tools`. It is the agent's
    signal for tool selection — write carefully.

    If `endpoint_url` is provided, the tool is registered as a remote stub
    (handler=None); call_tool will dispatch via HTTP. Otherwise the decorated
    function is registered as the local async handler.
    """

    def _decorate(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        if name in REGISTRY:
            raise ValueError(f"Tool {name!r} already registered")
        spec = ToolSpec(
            name=name,
            description=description,
            phases=phases,
            strategy_classes=strategy_classes,
            input_schema=input_schema,
            output_schema=output_schema,
            endpoint_url=endpoint_url,
            handler=None if endpoint_url is not None else fn,
        )
        REGISTRY[name] = spec
        return fn

    return _decorate


# Stage 7C Round 2 (2026-05-26): Phase 5's agent surface is narrowed to
# this allowlist. The deterministic prelude
# (services/orchestrator/phase5_prelude.py) handles enumeration + scoring
# + off-target search before the LLM call; the agent's narrowed role is
# selection + rationale + optional CRISPRoffT enrichment + optional
# subsystem-query rationale context. Tools NOT in this allowlist remain
# registered (and remain Phase-5 phase-gated so the prelude can call
# them) — they just don't appear in the agent's catalog.
PHASE5_AGENT_SURFACE_ALLOWLIST: frozenset[str] = frozenset({
    "query_strategy_taxonomy_subsystem",
    "query_delivery_subsystem",
    "query_clinical_pipeline_subsystem",
    "lookup_validated_off_targets",
    "terminate_no_viable_designs",
})


def tools_for_phase(phase: Phase, strategy_class: StrategyClass | None = None) -> list[ToolSpec]:
    """Return registered tools exposed in `phase`, optionally narrowed by strategy class.

    `strategy_class=None` means do not narrow: tools gated to a strategy class set
    are included regardless. When `strategy_class` is provided, a gated tool is
    included only if its set contains `strategy_class`; un-gated tools always
    pass.

    Stage 7C Round 2: Phase 5 additionally narrows to PHASE5_AGENT_SURFACE_ALLOWLIST.
    """
    out: list[ToolSpec] = []
    for spec in REGISTRY.values():
        if phase not in spec.phases:
            continue
        if phase == 5 and spec.name not in PHASE5_AGENT_SURFACE_ALLOWLIST:
            continue
        if strategy_class is not None and spec.strategy_classes is not None:
            if strategy_class not in spec.strategy_classes:
                continue
        out.append(spec)
    return out
