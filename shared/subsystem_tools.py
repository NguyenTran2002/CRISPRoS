"""Phase-4/6 subsystem wrapper tools — remote stubs registered into shared.tool_registry.REGISTRY.

The orchestrator imports this module at startup so its REGISTRY is populated
with the three subsystem-wrapping tools. Each tool is a thin remote stub that
proxies one natural-language question to the corresponding live HTTP endpoint
on `services/subsystems/` (see `architecture-v2.md §3.5 / §4.3 / §4.5`).
Actual implementations are the reader+synthesizer pipelines on the subsystems
service; dispatch is via endpoint_url through `shared.tool_wrapper.call_tool`.
"""

from __future__ import annotations

from shared.schemas.subsystems import SubsystemRequest
from shared.subsystems.types import SubsystemResult
from shared.tool_registry import register_tool

_BASE_URL = "http://subsystems:8001"


@register_tool(
    name="query_strategy_taxonomy_subsystem",
    description="Ask one focused question to the strategy-taxonomy subsystem; in Phase 4 used to enumerate which CRISPR edit-strategy classes are viable for the resolved variant; in Phase 5 (Round 2) used optionally to gather rationale citations supporting a particular per-strategy design choice. Returns a paper-cited synthesis whose citations must be preserved downstream.",
    phases=frozenset({4, 5}),
    input_schema=SubsystemRequest,
    output_schema=SubsystemResult,
    endpoint_url=f"{_BASE_URL}/strategy-taxonomy",
)
async def _query_strategy_taxonomy_subsystem_stub(
    args: SubsystemRequest,
) -> SubsystemResult:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="query_delivery_subsystem",
    description="Ask one focused question to the delivery subsystem about delivery feasibility for the chosen target tissue, covering accessibility, vehicles, and bottlenecks; available in Phase 5 (optional, for per-strategy rationale enrichment) and Phase 6 (primary contextualization use). Returns a paper-cited synthesis whose citations must be preserved downstream.",
    phases=frozenset({5, 6}),
    input_schema=SubsystemRequest,
    output_schema=SubsystemResult,
    endpoint_url=f"{_BASE_URL}/delivery",
)
async def _query_delivery_subsystem_stub(
    args: SubsystemRequest,
) -> SubsystemResult:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="query_clinical_pipeline_subsystem",
    description="Available in Phase 6 (always), Phase 4 (ONLY for variant-agnostic indications — e.g., trial-stage status for a known disease-target pair, NOT patient-variant workup; Phase 3 must have emitted note='variant_agnostic_query'), and Phase 5 (optional, for per-strategy rationale enrichment with clinical evidence). Returns clinical-development context for CRISPR programs (ex-vivo / in-vivo, trial phases, regulatory status, indication scope) as a paper-cited synthesis whose citations must be preserved downstream.",
    phases=frozenset({4, 5, 6}),
    input_schema=SubsystemRequest,
    output_schema=SubsystemResult,
    endpoint_url=f"{_BASE_URL}/clinical-pipeline",
)
async def _query_clinical_pipeline_subsystem_stub(
    args: SubsystemRequest,
) -> SubsystemResult:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")
