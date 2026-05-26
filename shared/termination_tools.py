"""Register the six phase-specific termination tools (arch §3.3)."""

from __future__ import annotations

from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)
from shared.tool_registry import register_tool


@register_tool(
    name="terminate_out_of_scope",
    description="Terminate Phase 1 with an out-of-scope refusal when the query is not a monogenic-disease CRISPR therapy question (e.g., polygenic, infectious, enhancement, germline, or non-therapy queries).",
    phases=frozenset({1}),
    input_schema=TerminateOutOfScope,
    output_schema=TerminateOutOfScope,
)
async def _terminate_out_of_scope(args: TerminateOutOfScope) -> TerminateOutOfScope:
    return args


@register_tool(
    name="terminate_resolution_failed",
    description="Terminate Phase 2 when a named variant, gene, or disease cannot be resolved to a canonical identifier after exhausting resolution tools; report the failed entity and suggested alternatives.",
    phases=frozenset({2}),
    input_schema=TerminateResolutionFailed,
    output_schema=TerminateResolutionFailed,
)
async def _terminate_resolution_failed(
    args: TerminateResolutionFailed,
) -> TerminateResolutionFailed:
    return args


@register_tool(
    name="terminate_characterization_failed",
    description="Terminate Phase 3 when a required characterization step (sequence retrieval, locus context, variant-effect classification) fails irrecoverably; record the failed step, reason, and any partial results collected.",
    phases=frozenset({3}),
    input_schema=TerminateCharacterizationFailed,
    output_schema=TerminateCharacterizationFailed,
)
async def _terminate_characterization_failed(
    args: TerminateCharacterizationFailed,
) -> TerminateCharacterizationFailed:
    return args


@register_tool(
    name="terminate_no_viable_strategies",
    description="Terminate Phase 4 when every CRISPR strategy class considered for this variant is ruled out by the strategy-taxonomy subsystem; list the considered strategies and the disqualifying reason.",
    phases=frozenset({4}),
    input_schema=TerminateNoViableStrategies,
    output_schema=TerminateNoViableStrategies,
)
async def _terminate_no_viable_strategies(
    args: TerminateNoViableStrategies,
) -> TerminateNoViableStrategies:
    return args


@register_tool(
    name="terminate_no_viable_designs",
    description="Terminate Phase 5 when per-strategy design attempts all fail (no candidate guide, pegRNA, or base-edit window meets viability thresholds); summarize the per-strategy failure reasons.",
    phases=frozenset({5}),
    input_schema=TerminateNoViableDesigns,
    output_schema=TerminateNoViableDesigns,
)
async def _terminate_no_viable_designs(
    args: TerminateNoViableDesigns,
) -> TerminateNoViableDesigns:
    return args


@register_tool(
    name="terminate_contextualization_unavailable",
    description="Signal at Phase 6 that one or more contextualization subsystems (delivery, clinical-pipeline) are unavailable so the pipeline advances to Phase 7 synthesis with a degraded-contextualization note attached.",
    phases=frozenset({6}),
    input_schema=TerminateContextualizationUnavailable,
    output_schema=TerminateContextualizationUnavailable,
)
async def _terminate_contextualization_unavailable(
    args: TerminateContextualizationUnavailable,
) -> TerminateContextualizationUnavailable:
    return args
