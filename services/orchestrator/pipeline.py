"""Stage-6 orchestrator pipeline — ReAct-style per-phase agent loop.

Implements the 7-phase production pipeline per `docs/architecture-v2.md §3.2`:
Intake → Resolution → Characterization → Strategy → Per-Strategy Design →
Contextualization → Synthesis. Decisions locked in `STAGE6_RESUME.txt`:

- ReAct loop (Decision 1): one assistant turn per step; tool_calls trigger
  `call_tool` dispatch; results come back as role=tool messages; loop
  terminates on either a non-tool message OR the phase's termination tool.
- Iteration cap (Decision 2): per-phase iteration caps (see
  PHASE_ITERATION_CAP dict); ranges from 3 (intake/synthesis) to 20
  (Phase 5 design). Cap-hit policy:
  - Phase 1 → out_of_scope refusal (caller translates).
  - Phase 2-6 → internal error.
  - Phase 7 → degraded synthesis (we surface the cap-hit on the result).
- Phase 6 multi-tool_calls (Decision 4): `asyncio.gather` over `call_tool`.
- Phase 5 parallelism: `run_pipeline` fans out per viable strategy via
  `asyncio.gather`; one strategy's failure does not block siblings. Only
  if EVERY strategy fails does the pipeline emit `terminate_no_viable_designs`.
- Logging (Decision 7): every LLM call + every tool dispatch emits a
  structured log line — `phase`, `strategy_class`, `iteration`, `tool_name`,
  `usage` (tokens + cost). This is the trace the Stage-7 grader reads.

Phase F (next) will replace the loose `SynthesisAdvance.therapy_proposal`
dict with the canonical `TherapyProposal` model and add the `POST /query`
endpoint. This module ships only the loop + per-phase dispatch surface.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import structlog
from pydantic import BaseModel, ValidationError

from shared import kimi_params
from shared.agent_backend import JSONChatBackend
from shared.errors import (
    PhaseGateViolation,
    RemoteDispatchError,
    StrategyGateViolation,
    UnknownTool,
)
from shared.llm_client import GatewayMessage, GatewayResponse, ToolCall
from shared.prompts.orchestrator import (
    characterization as p_characterization,
    design as p_design,
    intake as p_intake,
    resolution as p_resolution,
    strategy as p_strategy,
    synthesis as p_synthesis,
)
from shared.prompts.orchestrator.tool_catalog import render_phase_prompt
from shared.schemas.base import Phase, StrategyClass
from shared.schemas.phase_outputs import (
    CharacterizationAdvance,
    ContextualizationAdvance,
    DesignAdvance,
    IntakeAdvance,
    RationaleAdvance,
    ResolutionAdvance,
    StrategyAdvance,
    StrategyDesignSubResult,
)
from shared.schemas.subsystems import SubsystemRequest
from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
    TerminationOutput,
)
from shared.session import Session
from shared.tool_openai import to_openai_function_tools
from shared.tool_registry import tools_for_phase
from shared.tool_wrapper import call_tool
from shared.trace import (
    active_recorder,
    active_replayer,
    reset_current_iteration,
    reset_current_phase,
    set_current_iteration,
    set_current_phase,
    tool_request_dict,
)
from shared.trace import _utcnow_iso as _trace_utcnow_iso

_logger = structlog.get_logger(__name__)

PHASE_ITERATION_CAP: dict[int, int] = {
    1: 3,    # intake: 1 LLM call typical; 3 covers retry-on-validation-failure
    2: 8,    # resolution: 4 lookup tools + advance; saw 3-4 in live testing
    3: 6,    # characterization: 2 tools + advance
    4: 6,    # strategy: 1 subsystem call + advance
    # 5 (Stage 7C Round 2, 2026-05-26): the deterministic prelude
    # (services/orchestrator/phase5_prelude.py) now runs design + scoring
    # + off-target search BEFORE the LLM agent fires; the agent's role
    # narrows to selection + rationale + optional CRISPRoffT lookup /
    # subsystem-query enrichment. Cap reduced 20 → 5 to match.
    5: 5,
    # 6 (Stage 7C Round 3, 2026-05-26): Phase 6 is now PURE CODE — no LLM,
    # no iteration cap. `_run_contextualization` runs the two subsystem
    # queries in parallel and assembles ContextualizationAdvance.
    # 7 (Stage 7C Round 3, 2026-05-26): Phase 7 is a small rationale-only
    # LLM pass. Cap retained for retry-on-validation-failure semantics;
    # `_run_rationale_pass` reads PHASE_RATIONALE_ITERATION_CAP locally.
}

PHASE_RATIONALE_ITERATION_CAP = 3

PHASE_TERMINATION_TOOL: dict[int, str] = {
    1: "terminate_out_of_scope",
    2: "terminate_resolution_failed",
    3: "terminate_characterization_failed",
    4: "terminate_no_viable_strategies",
    5: "terminate_no_viable_designs",
    # Phase 6 (Round 3): the synthetic terminate_contextualization_unavailable
    # event is recorded by the pure-code `_run_contextualization` when both
    # subsystems fail; no agent-callable termination tool entry needed.
    # Phase 7: no termination tool — rationale output IS the natural exit.
}

PHASE_ADVANCE_SCHEMA: dict[int, type[BaseModel]] = {
    1: IntakeAdvance,
    2: ResolutionAdvance,
    3: CharacterizationAdvance,
    4: StrategyAdvance,
    # Phase 5's per-sub-loop emits StrategyDesignSubResult; the parent
    # merges sub-results into DesignAdvance.
    5: StrategyDesignSubResult,
    # Phase 6 advance is built pure-code by `_run_contextualization`.
    # Phase 7 advance (RationaleAdvance) is validated inside
    # `_run_rationale_pass` directly; no entry needed in this dict.
}

PHASE_TERMINATION_SCHEMA: dict[int, type[TerminationOutput]] = {
    1: TerminateOutOfScope,
    2: TerminateResolutionFailed,
    3: TerminateCharacterizationFailed,
    4: TerminateNoViableStrategies,
    5: TerminateNoViableDesigns,
}

PHASE_PROMPT: dict[int, str] = {
    1: p_intake.SYSTEM_PROMPT,
    2: p_resolution.SYSTEM_PROMPT,
    3: p_characterization.SYSTEM_PROMPT,
    4: p_strategy.SYSTEM_PROMPT,
    5: p_design.SYSTEM_PROMPT,
    # Phase 6 has no prompt — pure-code dispatch.
    # Phase 7 uses `p_synthesis.SYSTEM_PROMPT` directly inside
    # `_run_rationale_pass` (not via `render_phase_prompt` since the
    # rationale pass has no tool catalog).
}

PHASE_NAME: dict[int, str] = {
    1: "intake",
    2: "resolution",
    3: "characterization",
    4: "strategy",
    5: "design",
    6: "contextualization",
    7: "synthesis",
}

# Copied from shared/subsystems/llm.py:_parse_json_payload — same salvage
# behavior (fence-strip + outermost-{...} slice). Inlined intentionally so
# the orchestrator does not depend on a private symbol in the subsystems
# package; if either copy gets a meaningful improvement, port the other.
_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


def _parse_json_payload(text: str) -> dict[str, Any]:
    """Salvage-parse `text` as a JSON object.

    Strict-mode `response_format=json_schema` should yield bare JSON; in
    practice Kimi K2.6 sometimes wraps it in a ```json``` fence (see the
    Stage-5 quirk note in CLAUDE.md). This helper strips that fence and
    falls back to slicing the outermost `{...}` if the model added prose.
    """
    candidate = text.strip()
    fence_match = _FENCE_RE.match(candidate)
    if fence_match:
        candidate = fence_match.group(1).strip()
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as exc:
        first = candidate.find("{")
        last = candidate.rfind("}")
        if first >= 0 and last > first:
            try:
                parsed = json.loads(candidate[first : last + 1])
            except json.JSONDecodeError:
                raise ValueError(
                    f"LLM output is not valid JSON: {exc}; raw={text[:500]!r}"
                ) from exc
        else:
            raise ValueError(
                f"LLM output is not valid JSON: {exc}; raw={text[:500]!r}"
            ) from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"Expected JSON object, got {type(parsed).__name__}")
    return parsed


@dataclass
class PhaseContext:
    """Accumulated structured outputs across the 7-phase pipeline.

    Each phase's advance result is recorded in its named slot. Termination
    and internal-error events land in `reasoning_trace` as plain dicts; the
    Stage-7 grader reads them alongside the phase logs.
    """

    query: str
    session_id: str
    intake: IntakeAdvance | None = None
    resolution: ResolutionAdvance | None = None
    characterization: CharacterizationAdvance | None = None
    strategy: StrategyAdvance | None = None
    design: DesignAdvance | None = None
    contextualization: ContextualizationAdvance | None = None
    # Stage 7C Round 3 (2026-05-26): `synthesis: SynthesisAdvance` was
    # replaced by `rationales: RationaleAdvance` — Phase 7 now carries only
    # the per-strategy comparative ranking rationale paragraphs; the rest of
    # the §7.1 TherapyProposal is built deterministically in
    # `response_assembly._build_therapy_proposal`.
    rationales: RationaleAdvance | None = None
    reasoning_trace: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PhaseAdvance:
    """The phase advanced normally; `payload` matches PHASE_ADVANCE_SCHEMA[phase]."""

    payload: BaseModel


@dataclass
class PhaseTerminated:
    """The phase fired its termination tool. `reason_code` is the tool name."""

    phase: int
    reason_code: str
    payload: TerminationOutput


@dataclass
class PhaseInternalError:
    """The phase failed internally — cap-hit, parse failure, validation failure."""

    phase: int
    detail: str


PhaseResult = PhaseAdvance | PhaseTerminated | PhaseInternalError


# ---------------------------------------------------------------------------
# Context rendering: prior phase outputs go into the user message
# ---------------------------------------------------------------------------


_CONTEXT_SLOTS: list[tuple[str, str]] = [
    ("intake", "intake"),
    ("resolution", "resolution"),
    ("characterization", "characterization"),
    ("strategy", "strategy"),
    ("design", "design"),
    ("contextualization", "contextualization"),
]


def _render_context_for_phase(context: PhaseContext, phase: int) -> str:
    """Emit a JSON-ish block of populated prior-phase outputs for the user message.

    Only non-None slots appear. Phase 1 has no priors so this returns "".
    """
    populated: dict[str, Any] = {}
    for attr, label in _CONTEXT_SLOTS:
        value = getattr(context, attr, None)
        if value is None:
            continue
        if isinstance(value, BaseModel):
            populated[label] = value.model_dump(mode="json")
        else:
            populated[label] = value
    if not populated:
        return ""
    body = json.dumps(populated, indent=2, sort_keys=False, default=str)
    return f"PRIOR PHASE OUTPUTS:\n{body}\n"


def _compose_user_message(
    *,
    context: PhaseContext,
    phase: int,
    extra: str | None,
) -> str:
    parts = [f"USER QUERY:\n{context.query}\n"]
    prior = _render_context_for_phase(context, phase)
    if prior:
        parts.append(prior)
    if extra:
        parts.append(extra)
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Trace helper — appends to context.reasoning_trace AND emits via structlog
# ---------------------------------------------------------------------------


def _trace(
    context: PhaseContext | None,
    logger: structlog.stdlib.BoundLogger,
    level: str,
    event: str,
    **fields: Any,
) -> None:
    """Record an event in `context.reasoning_trace` AND emit it via structlog.

    The `reasoning_trace` accumulation is what the response_assembly module
    copies into the public response (`TherapyProposal.reasoning_trace`,
    `Refusal.reasoning_trace`, `InternalError.reasoning_trace`); the
    structlog emission is the stdout trace humans + ops consume. Both must
    fire at every major pipeline event so the Stage-7 grader and the live
    operator see the same story.

    `context` may be None for events that fire before a PhaseContext exists
    (none currently — all event sites have a context — but the signature
    is kept defensive). Plain `list.append` is safe across asyncio tasks
    in CPython (the GIL serializes the append); Phase-5 fan-out sub-loops
    share the parent's trace without locking.
    """
    record: dict[str, Any] = {
        "event": event,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **fields,
    }
    if context is not None:
        context.reasoning_trace.append(record)
    log_method = getattr(logger, level)
    log_method(event, **fields)
    # SSE side-channel for /chat/stream (no-op if no emitter bound).
    # See shared/trace.py:emit_event.
    from shared.trace import emit_event as _emit_sse
    _emit_sse("pipeline_event", record)


# ---------------------------------------------------------------------------
# Single-phase ReAct loop
# ---------------------------------------------------------------------------


async def _dispatch_tool_call(
    tc: ToolCall, session: Session, context: PhaseContext
) -> GatewayMessage:
    """Run one tool call and return the corresponding role=tool message.

    Wraps every failure mode (unknown tool, phase-gate violation, schema
    violation, remote dispatch error) into a textual error payload so the
    LLM can recover within the same loop. Validation failures upstream of
    the dispatch (bad JSON args) also surface here.
    """
    # ---- Record/replay hook (Stage-7 dev infra) -----------------------
    # Single chokepoint for tool dispatch. See shared/trace.py module
    # docstring for the contract.
    _trace_request = tool_request_dict(
        tool_name=tc.name, arguments_json=tc.arguments_json or ""
    )
    _replayer = active_replayer()
    if _replayer is not None:
        cached = _replayer.consume(
            event_type="tool_call", request=_trace_request
        )
        return GatewayMessage.model_validate(cached)
    _recorder = active_recorder()
    _trace_started_iso: str | None = None
    _trace_start_perf: float | None = None
    if _recorder is not None:
        _trace_started_iso = _trace_utcnow_iso()
        _trace_start_perf = time.perf_counter()

    bound = _logger.bind(
        phase=session.phase,
        strategy_class=session.strategy_class,
        tool_name=tc.name,
        tool_call_id=tc.id,
    )
    def _maybe_record(msg: GatewayMessage) -> GatewayMessage:
        if _recorder is not None:
            assert _trace_start_perf is not None and _trace_started_iso is not None
            duration_ms = (time.perf_counter() - _trace_start_perf) * 1000.0
            _recorder.record_tool(
                request=_trace_request,
                response=msg,
                phase=session.phase,
                iteration=None,
                started_at_utc=_trace_started_iso,
                duration_ms=duration_ms,
            )
        return msg

    try:
        args = json.loads(tc.arguments_json) if tc.arguments_json else {}
    except json.JSONDecodeError as exc:
        _trace(
            context,
            bound,
            "warning",
            "tool_args_parse_failed",
            phase=session.phase,
            strategy_class=session.strategy_class,
            tool_name=tc.name,
            tool_call_id=tc.id,
            error=str(exc),
        )
        return _maybe_record(
            GatewayMessage(
                role="tool",
                tool_call_id=tc.id,
                content=json.dumps({"error": "args_not_json", "detail": str(exc)}),
            )
        )
    _trace(
        context,
        bound,
        "info",
        "tool_dispatch",
        phase=session.phase,
        strategy_class=session.strategy_class,
        tool_name=tc.name,
        tool_call_id=tc.id,
    )
    try:
        result = await call_tool(tc.name, args, session)
        content = result.model_dump_json()
    except (
        UnknownTool,
        PhaseGateViolation,
        StrategyGateViolation,
        RemoteDispatchError,
        ValidationError,
    ) as exc:
        _trace(
            context,
            bound,
            "warning",
            "tool_dispatch_failed",
            phase=session.phase,
            strategy_class=session.strategy_class,
            tool_name=tc.name,
            tool_call_id=tc.id,
            error=str(exc),
        )
        content = json.dumps({"error": type(exc).__name__, "detail": str(exc)})
    return _maybe_record(
        GatewayMessage(role="tool", tool_call_id=tc.id, content=content)
    )


def _assistant_tool_calls_message(turn: GatewayResponse) -> GatewayMessage:
    """Build the assistant-role context-history entry for the prior LLM turn.

    Wire-parity principle (Stage-6 Phase G fix): the assistant message we
    feed back on iteration N+1 carries the SAME fields the model emitted
    on iteration N — `tool_calls` natively (not JSON-serialized into
    `content`) and `reasoning_content` natively. Kimi K2.6 multi-turn
    tool-calling requires `reasoning_content` to be preserved per
    Moonshot docs; without it the provider raises an error. The gateway's
    `_render_message` translates the client-side flattened `tool_calls`
    shape into the OpenAI-native nested shape on the wire, and nulls
    `content` when tool_calls is present.
    """
    return GatewayMessage(
        role="assistant",
        # Empty string is OK on the Python side; the gateway's
        # `_render_message` nulls it on the wire when tool_calls is present.
        content=turn.content or "",
        tool_calls=turn.tool_calls,
        reasoning_content=turn.reasoning_content or None,
    )


async def run_phase(
    phase: Phase,
    *,
    context: PhaseContext,
    session: Session,
    backend: JSONChatBackend,
    extra_user_context: str | None = None,
) -> PhaseResult:
    """Run the ReAct loop for a single phase.

    Loop terminates on:
    - non-tool assistant message that parses+validates → PhaseAdvance
    - assistant tool_call to PHASE_TERMINATION_TOOL[phase]    → PhaseTerminated
    - iteration cap hit                                       → PhaseInternalError
    - advance validation failure twice in a row              → PhaseInternalError
    """
    system_prompt = render_phase_prompt(
        PHASE_PROMPT[phase], phase, session.strategy_class
    )
    user_message = _compose_user_message(
        context=context, phase=phase, extra=extra_user_context
    )

    specs = tools_for_phase(phase, session.strategy_class)
    tools_wire = to_openai_function_tools(specs) if specs else None

    messages: list[GatewayMessage] = [
        GatewayMessage(role="user", content=user_message),
    ]

    advance_schema = PHASE_ADVANCE_SCHEMA[phase]
    termination_tool_name = PHASE_TERMINATION_TOOL.get(phase)
    bound = _logger.bind(
        phase=phase,
        phase_name=PHASE_NAME[phase],
        strategy_class=session.strategy_class,
        session_id=session.session_id,
    )
    _trace(
        context,
        bound,
        "info",
        "phase_start",
        phase=phase,
        phase_name=PHASE_NAME[phase],
        strategy_class=session.strategy_class,
        session_id=session.session_id,
    )

    consecutive_validation_failures = 0
    _phase_token = set_current_phase(phase)

    # Stage 7C Round 3 (2026-05-26): the prior `phase_max_tokens` special-case
    # for Phase 6 + Phase 7 was deleted because both phases were lifted out
    # of the agent loop entirely — Phase 6 is now pure-code (no LLM) and
    # Phase 7 is a small rationale-only call in `_run_rationale_pass`. The
    # remaining agent-loop phases (1-5) all fit comfortably under
    # kimi_params.MAX_TOKENS.
    phase_max_tokens = kimi_params.MAX_TOKENS

    try:
        result = await _run_phase_loop_body(
            phase=phase,
            context=context,
            session=session,
            backend=backend,
            system_prompt=system_prompt,
            tools_wire=tools_wire,
            messages=messages,
            advance_schema=advance_schema,
            termination_tool_name=termination_tool_name,
            bound=bound,
            phase_max_tokens=phase_max_tokens,
        )
        return result
    finally:
        reset_current_phase(_phase_token)


async def _run_phase_loop_body(
    *,
    phase: Phase,
    context: PhaseContext,
    session: Session,
    backend: JSONChatBackend,
    system_prompt: str,
    tools_wire: list[dict] | None,
    messages: list[GatewayMessage],
    advance_schema: type[BaseModel],
    termination_tool_name: str | None,
    bound: structlog.stdlib.BoundLogger,
    phase_max_tokens: int,
) -> PhaseResult:
    """Phase loop body extracted so the caller can bracket with ContextVar
    set/reset for the trace recorder. Tags every per-iteration LLM call
    with `current_iteration()` so events.jsonl carries the (phase, iter)
    pair for downstream forensics.
    """
    consecutive_validation_failures = 0
    for iteration in range(1, PHASE_ITERATION_CAP[phase] + 1):
        _iter_token = set_current_iteration(iteration)
        try:
            response: GatewayResponse = await backend.chat(
                messages=messages,
                system=system_prompt,
                tools=tools_wire,
                tool_choice="auto" if tools_wire else None,
                temperature=kimi_params.TEMPERATURE,
                max_tokens=phase_max_tokens,
                conversation_id=session.session_id,
            )
        except Exception as exc:  # noqa: BLE001 — log + propagate as internal error
            _trace(
                context,
                bound,
                "error",
                "phase_llm_call_failed",
                phase=phase,
                iteration=iteration,
                error=str(exc),
            )
            return PhaseInternalError(
                phase=phase, detail=f"llm_call_failed: {exc}"
            )

        usage = response.usage.model_dump() if response.usage else None
        _trace(
            context,
            bound,
            "info",
            "phase_llm_call",
            phase=phase,
            iteration=iteration,
            usage=usage,
            has_tool_calls=bool(response.tool_calls),
            content_len=len(response.content or ""),
        )

        tool_calls = response.tool_calls or []
        if tool_calls:
            # Termination check: scan by name. If any tool_call hits the
            # phase's termination tool, dispatch it (to validate via the
            # registry round-trip) and return PhaseTerminated. Defensive:
            # warn if the model also called other tools in the same turn.
            termination_call: ToolCall | None = None
            other_calls: list[ToolCall] = []
            for tc in tool_calls:
                if termination_tool_name is not None and tc.name == termination_tool_name:
                    termination_call = tc
                else:
                    other_calls.append(tc)

            if termination_call is not None:
                if other_calls:
                    _trace(
                        context,
                        bound,
                        "warning",
                        "termination_mixed_with_other_tool_calls",
                        phase=phase,
                        other_tool_names=[t.name for t in other_calls],
                    )
                term_msg = await _dispatch_tool_call(
                    termination_call, session, context
                )
                # Parse the dispatched tool result and validate against
                # the phase's termination schema.
                try:
                    term_payload_raw = json.loads(term_msg.content)
                except json.JSONDecodeError:
                    return PhaseInternalError(
                        phase=phase,
                        detail="termination_tool_returned_non_json",
                    )
                if (
                    isinstance(term_payload_raw, dict)
                    and term_payload_raw.get("error")
                ):
                    return PhaseInternalError(
                        phase=phase,
                        detail=(
                            "termination_tool_dispatch_failed: "
                            f"{term_payload_raw.get('detail', '')}"
                        ),
                    )
                term_schema = PHASE_TERMINATION_SCHEMA[phase]
                try:
                    term_payload = term_schema.model_validate(term_payload_raw)
                except ValidationError as exc:
                    return PhaseInternalError(
                        phase=phase,
                        detail=f"termination_payload_validation_failed: {exc}",
                    )
                # NOTE: the `phase_terminated` trace event is recorded by
                # the run_pipeline driver via `_terminated_event` so the
                # event carries the validated termination payload (not just
                # the tool name). We only log to structlog here.
                bound.info(
                    "phase_terminated",
                    reason_code=termination_call.name,
                    iteration=iteration,
                )
                return PhaseTerminated(
                    phase=phase,
                    reason_code=termination_call.name,
                    payload=term_payload,
                )

            # Non-termination tool calls: dispatch all in parallel
            # (Decision 4 — Phase 6 multi-tool_calls + free parallelism
            # everywhere else).
            messages.append(_assistant_tool_calls_message(response))
            results = await asyncio.gather(
                *(_dispatch_tool_call(tc, session, context) for tc in tool_calls)
            )
            messages.extend(results)
            continue

        # No tool_calls: treat content as the phase's advance payload.
        try:
            payload_dict = _parse_json_payload(response.content)
            payload = advance_schema.model_validate(payload_dict)
        except (ValueError, ValidationError) as exc:
            consecutive_validation_failures += 1
            _trace(
                context,
                bound,
                "warning",
                "advance_payload_invalid",
                phase=phase,
                iteration=iteration,
                error=str(exc),
                consecutive_failures=consecutive_validation_failures,
            )
            if consecutive_validation_failures >= 2:
                return PhaseInternalError(
                    phase=phase, detail="advance_payload_validation_failed"
                )
            messages.append(
                GatewayMessage(role="assistant", content=response.content or "")
            )
            messages.append(
                GatewayMessage(
                    role="user",
                    content=(
                        "Your previous response failed validation against "
                        f"{advance_schema.__name__}: {exc}. Please re-emit a "
                        "valid JSON object matching the schema. Do not call "
                        "any tools; emit JSON only."
                    ),
                )
            )
            continue

        _trace(
            context,
            bound,
            "info",
            "phase_advance",
            phase=phase,
            phase_name=PHASE_NAME[phase],
            strategy_class=session.strategy_class,
            iteration=iteration,
        )
        return PhaseAdvance(payload=payload)

    _trace(
        context,
        bound,
        "warning",
        "phase_iteration_cap_hit",
        phase=phase,
        cap=PHASE_ITERATION_CAP[phase],
    )
    return PhaseInternalError(phase=phase, detail="phase_iteration_cap_hit")


# ---------------------------------------------------------------------------
# Multi-phase pipeline driver
# ---------------------------------------------------------------------------


def _record_trace(context: PhaseContext, event: dict[str, Any]) -> None:
    context.reasoning_trace.append(event)
    # SSE side-channel for /chat/stream (no-op if no emitter bound).
    from shared.trace import emit_event as _emit_sse
    _emit_sse("pipeline_event", event)


def _terminated_event(result: PhaseTerminated) -> dict[str, Any]:
    return {
        "event": "phase_terminated",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "phase": result.phase,
        "phase_name": PHASE_NAME[result.phase],
        "reason_code": result.reason_code,
        "payload": result.payload.model_dump(mode="json"),
    }


def _internal_error_event(result: PhaseInternalError) -> dict[str, Any]:
    return {
        "event": "phase_internal_error",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "phase": result.phase,
        "phase_name": PHASE_NAME[result.phase],
        "detail": result.detail,
    }


async def _run_design_for_strategy(
    *,
    strategy_class: StrategyClass,
    context: PhaseContext,
    backend: JSONChatBackend,
) -> PhaseResult:
    """Run one Phase-5 sub-loop pinned to a single strategy class.

    Stage 7C Round 2 (2026-05-26): runs the deterministic prelude
    (enumerate + score + off-target search) BEFORE the LLM call. The
    PreloadedCandidates payload + SystemCapabilities manifest are passed
    into the agent via `extra_user_context`; the agent narrows to
    selection + rationale + optional CRISPRoffT lookup / subsystem-query
    enrichment.
    """
    from phase5_prelude import run_phase5_prelude  # local import: avoid cycle at module load

    sub_session = Session(
        session_id=f"{context.session_id}::p5::{strategy_class}",
        phase=5,
        strategy_class=strategy_class,
    )

    target = _find_strategy_target(context, strategy_class)
    if target is None:
        _trace(
            context,
            _logger.bind(phase=5, strategy_class=strategy_class),
            "warning",
            "phase5_prelude_missing_target",
            strategy_class=strategy_class,
        )
        # Phase 4 contract violation: no target for this strategy. Emit a
        # synthetic PhaseAdvance carrying failed=true so the parent merge
        # records the failure cleanly.
        return PhaseAdvance(
            payload=StrategyDesignSubResult(
                strategy=strategy_class,
                cas_variant=None,
                candidate_guides=[],
                notes="phase4_missing_target_region: no StrategyTarget for this strategy",
                failed=True,
                failure_reason="phase4_missing_target_region",
            )
        )

    intake_variant = context.intake.variant if context.intake else None
    preloaded = await run_phase5_prelude(
        strategy=strategy_class,
        target=target,
        resolution=context.resolution,
        intake_variant=intake_variant,
        session=sub_session,
    )

    _trace(
        context,
        _logger.bind(phase=5, strategy_class=strategy_class),
        "info",
        "phase5_prelude_complete",
        strategy_class=strategy_class,
        cas_variant=preloaded.cas_variant,
        n_candidates=len(preloaded.candidates),
        n_notes=len(preloaded.prelude_notes),
    )

    extra = (
        "DETERMINISTIC PRELUDE RESULT (Phase 5 Round 2 architecture).\n"
        "Design + scoring + off-target search have ALREADY run for this strategy."
        " You do NOT call design_/score_/search_off_targets_ tools — they are"
        " not in your tool surface. Your job is selection + rationale.\n\n"
        f"strategy: {strategy_class}\n"
        f"cas_variant: {preloaded.cas_variant!r}\n"
        f"n_preloaded_candidates: {len(preloaded.candidates)}\n\n"
        "PRELOADED CANDIDATES (mirror these into candidate_guides[] with "
        "your selection ranking + optional CRISPRoffT priors enrichment):\n"
        f"{preloaded.model_dump_json(indent=2)}\n"
    )

    return await run_phase(
        5,
        context=context,
        session=sub_session,
        backend=backend,
        extra_user_context=extra,
    )


def _find_strategy_target(context: PhaseContext, strategy_class: StrategyClass) -> Any:
    """Locate the StrategyTarget for `strategy_class` from Phase 4's payload."""
    if context.strategy is None:
        return None
    for entry in context.strategy.per_strategy_targets:
        if entry.strategy == strategy_class:
            return entry
    return None


# ---------------------------------------------------------------------------
# Phase 6 — pure-code contextualization (Stage 7C Round 3, 2026-05-26)
# ---------------------------------------------------------------------------


async def _run_contextualization(
    *, context: PhaseContext, session_id: str
) -> ContextualizationAdvance | None:
    """Pure-code Phase 6 dispatch.

    Frames two natural-language questions deterministically from upstream
    phase outputs (disease + viable strategy classes) and runs the
    `query_delivery_subsystem` and `query_clinical_pipeline_subsystem` tools
    in parallel via `call_tool`. The two subsystem payloads come back as
    `SubsystemResult` objects which we model_dump into the
    `ContextualizationAdvance` dict slots.

    Returns:
      - `ContextualizationAdvance` when at least one subsystem returned a
        usable payload. The failing subsystem (if any) is nulled.
      - `None` when BOTH subsystems failed; the caller records a synthetic
        `terminate_contextualization_unavailable` event. Per
        `architecture-v2.md §3.3` this is a DEGRADED exit — the pipeline
        still proceeds to Phase 7 with the unavailable subsystems noted.

    Eliminates the 32768-max_tokens hack class that existed for Phase 6.
    """
    session = Session(session_id=session_id, phase=6)
    bound = _logger.bind(
        phase=6, phase_name="contextualization", session_id=session_id
    )
    _trace(
        context,
        bound,
        "info",
        "phase_start",
        phase=6,
        phase_name="contextualization",
        session_id=session_id,
    )

    disease = (context.intake.disease if context.intake else None) or "the indication"
    strategies = (
        [s.strategy for s in context.strategy.per_strategy_targets]
        if context.strategy is not None
        else []
    )
    strat_str = ", ".join(strategies) if strategies else "CRISPR"
    delivery_q = (
        f"For {disease} ({strat_str}): tissue accessibility, vehicle "
        "(LNP / AAV / ex-vivo electroporation / GalNAc-LNP), and the "
        "delivery bottleneck for the candidate strategies."
    )
    clinical_q = (
        f"Current clinical-trial status, recent approvals, and published "
        f"outcomes for CRISPR therapies targeting {disease} "
        f"({strat_str}). Anchor on the most recent published trial readouts."
    )

    args_d = SubsystemRequest(question=delivery_q)
    args_c = SubsystemRequest(question=clinical_q)

    for tname in ("query_delivery_subsystem", "query_clinical_pipeline_subsystem"):
        _trace(
            context,
            bound,
            "info",
            "tool_dispatch",
            phase=6,
            tool_name=tname,
        )

    results = await asyncio.gather(
        call_tool("query_delivery_subsystem", args_d, session),
        call_tool("query_clinical_pipeline_subsystem", args_c, session),
        return_exceptions=True,
    )
    d_result, c_result = results

    delivery_dict: dict[str, Any] | None = None
    clinical_dict: dict[str, Any] | None = None
    failed_subsystems: list[str] = []

    if isinstance(d_result, BaseException):
        failed_subsystems.append("delivery")
        _trace(
            context,
            bound,
            "warning",
            "tool_dispatch_failed",
            phase=6,
            tool_name="query_delivery_subsystem",
            error=repr(d_result),
        )
    else:
        delivery_dict = (
            d_result.model_dump(mode="json")
            if isinstance(d_result, BaseModel)
            else d_result
        )

    if isinstance(c_result, BaseException):
        failed_subsystems.append("clinical_pipeline")
        _trace(
            context,
            bound,
            "warning",
            "tool_dispatch_failed",
            phase=6,
            tool_name="query_clinical_pipeline_subsystem",
            error=repr(c_result),
        )
    else:
        clinical_dict = (
            c_result.model_dump(mode="json")
            if isinstance(c_result, BaseModel)
            else c_result
        )

    if delivery_dict is None and clinical_dict is None:
        # Degraded exit — record the synthetic termination event so
        # response_assembly._collect_degradation_notes surfaces a
        # phase6_contextualization_unavailable note on the TherapyProposal.
        synthetic = TerminateContextualizationUnavailable(
            degradation_note="both_subsystems_failed",
            unavailable_subsystems=["delivery", "clinical_pipeline"],
        )
        _record_trace(
            context,
            _terminated_event(
                PhaseTerminated(
                    phase=6,
                    reason_code="terminate_contextualization_unavailable",
                    payload=synthetic,
                )
            ),
        )
        return None

    payload = ContextualizationAdvance(
        delivery_assessment=delivery_dict,
        clinical_pipeline_assessment=clinical_dict,
    )
    _trace(
        context,
        bound,
        "info",
        "phase_advance",
        phase=6,
        phase_name="contextualization",
        iteration=1,
        partial=bool(failed_subsystems),
        failed_subsystems=failed_subsystems,
    )
    return payload


# ---------------------------------------------------------------------------
# Phase 7 — rationale-only LLM pass (Stage 7C Round 3, 2026-05-26)
# ---------------------------------------------------------------------------


def _build_rationale_digest(context: PhaseContext) -> dict[str, Any]:
    """Construct the small per-strategy digest fed to the rationale LLM.

    Keeps the input under ~10 KB by limiting per-guide carriage to the
    top-5 candidate guides per strategy and only the score signals that
    drive the four ranking axes (efficiency, precision, delivery,
    pipeline maturity). The full proposal is built deterministically by
    `response_assembly._build_therapy_proposal`; the rationale LLM only
    needs enough context to write the per-strategy paragraphs.
    """
    disease = context.intake.disease if context.intake else None
    digest_strategies: list[dict[str, Any]] = []
    if context.design is not None:
        for sub in context.design.per_strategy:
            guides_summary: list[dict[str, Any]] = []
            for g in sub.candidate_guides[:5]:
                if not isinstance(g, dict):
                    continue
                ot_pred = g.get("predicted_off_targets")
                guides_summary.append(
                    {
                        "spacer": g.get("spacer"),
                        "on_target_score_primary": g.get("on_target_score_primary"),
                        "on_target_score_independent": g.get(
                            "on_target_score_independent"
                        ),
                        "off_target_predicted_count": (
                            len(ot_pred) if isinstance(ot_pred, list) else None
                        ),
                    }
                )
            digest_strategies.append(
                {
                    "strategy": sub.strategy,
                    "cas_variant": sub.cas_variant,
                    "n_candidate_guides": len(sub.candidate_guides),
                    "failed": sub.failed,
                    "failure_reason": sub.failure_reason,
                    "notes": sub.notes,
                    "guides_top5_summary": guides_summary,
                }
            )
    delivery_answer: str | None = None
    clinical_answer: str | None = None
    if context.contextualization is not None:
        if context.contextualization.delivery_assessment:
            delivery_answer = context.contextualization.delivery_assessment.get(
                "answer"
            )
        if context.contextualization.clinical_pipeline_assessment:
            clinical_answer = (
                context.contextualization.clinical_pipeline_assessment.get("answer")
            )
    return {
        "disease": disease,
        "delivery_assessment_answer": delivery_answer,
        "clinical_pipeline_assessment_answer": clinical_answer,
        "candidate_strategies": digest_strategies,
    }


async def _run_rationale_pass(
    *,
    context: PhaseContext,
    session_id: str,
    backend: JSONChatBackend,
) -> RationaleAdvance | None:
    """Phase 7 small rationale-only LLM pass.

    Returns `RationaleAdvance` on success, `None` on failure (cap-hit,
    LLM error, or repeated validation failure). Failure is non-fatal —
    `response_assembly._collect_degradation_notes` surfaces the
    `phase7_rationale_pass_failed` note on the TherapyProposal.

    max_tokens=4096 since the output is bounded by N strategies × ~5
    sentences each (well under 5 KB). No tools.
    """
    session = Session(session_id=session_id, phase=7)
    bound = _logger.bind(
        phase=7, phase_name="synthesis", session_id=session_id
    )
    _trace(
        context,
        bound,
        "info",
        "phase_start",
        phase=7,
        phase_name="synthesis",
        session_id=session_id,
    )

    digest = _build_rationale_digest(context)
    user_message = (
        "STRATEGY DIGEST (rationale-only input — no other context needed):\n"
        f"{json.dumps(digest, indent=2, default=str)}\n"
    )
    messages: list[GatewayMessage] = [
        GatewayMessage(role="user", content=user_message)
    ]
    system_prompt = p_synthesis.SYSTEM_PROMPT
    consecutive_validation_failures = 0

    _phase_token = set_current_phase(7)
    try:
        for iteration in range(1, PHASE_RATIONALE_ITERATION_CAP + 1):
            _iter_token = set_current_iteration(iteration)
            try:
                response: GatewayResponse = await backend.chat(
                    messages=messages,
                    system=system_prompt,
                    tools=None,
                    tool_choice=None,
                    temperature=kimi_params.TEMPERATURE,
                    max_tokens=4096,
                    conversation_id=session.session_id,
                )
            except Exception as exc:  # noqa: BLE001
                _trace(
                    context,
                    bound,
                    "error",
                    "phase_llm_call_failed",
                    phase=7,
                    iteration=iteration,
                    error=str(exc),
                )
                return None
            finally:
                reset_current_iteration(_iter_token)

            usage = response.usage.model_dump() if response.usage else None
            _trace(
                context,
                bound,
                "info",
                "phase_llm_call",
                phase=7,
                iteration=iteration,
                usage=usage,
                has_tool_calls=bool(response.tool_calls),
                content_len=len(response.content or ""),
            )

            try:
                parsed = _parse_json_payload(response.content)
                payload = RationaleAdvance.model_validate(parsed)
            except (ValueError, ValidationError) as exc:
                consecutive_validation_failures += 1
                _trace(
                    context,
                    bound,
                    "warning",
                    "advance_payload_invalid",
                    phase=7,
                    iteration=iteration,
                    error=str(exc),
                    consecutive_failures=consecutive_validation_failures,
                )
                if consecutive_validation_failures >= 2:
                    return None
                messages.append(
                    GatewayMessage(
                        role="assistant", content=response.content or ""
                    )
                )
                messages.append(
                    GatewayMessage(
                        role="user",
                        content=(
                            "Your previous response failed validation against "
                            f"RationaleAdvance: {exc}. Re-emit a JSON object "
                            'with shape {"rationales": [{"strategy": <enum>, '
                            '"rationale": str}, ...]} — no fences, no prose.'
                        ),
                    )
                )
                continue

            _trace(
                context,
                bound,
                "info",
                "phase_advance",
                phase=7,
                phase_name="synthesis",
                iteration=iteration,
            )
            return payload

        _trace(
            context,
            bound,
            "warning",
            "phase_iteration_cap_hit",
            phase=7,
            cap=PHASE_RATIONALE_ITERATION_CAP,
        )
        return None
    finally:
        reset_current_phase(_phase_token)


async def run_pipeline(
    query: str,
    session_id: str,
    backend: JSONChatBackend,
) -> PhaseContext:
    """Drive phases 1 → 7 sequentially with Phase-5 parallel fan-out.

    Phase advancement: each successful PhaseAdvance writes into the
    corresponding `context.<phase_name>` slot. PhaseTerminated +
    PhaseInternalError short-circuit the pipeline and append an event to
    `context.reasoning_trace`. Phase 5 fans out per strategy via
    `asyncio.gather`; one sub-strategy failure does not block siblings,
    but ALL failures together → `terminate_no_viable_designs`.
    """
    context = PhaseContext(query=query, session_id=session_id)
    bound = _logger.bind(session_id=session_id)
    _trace(
        context,
        bound,
        "info",
        "pipeline_start",
        session_id=session_id,
        query=query[:200],
    )

    # --- Phase 1: Intake ---
    p1_session = Session(session_id=session_id, phase=1)
    p1 = await run_phase(1, context=context, session=p1_session, backend=backend)
    if isinstance(p1, PhaseTerminated):
        _record_trace(context, _terminated_event(p1))
        return context
    if isinstance(p1, PhaseInternalError):
        # Phase 1 cap-hit translates to out_of_scope per Decision 2.
        if p1.detail == "phase_iteration_cap_hit":
            synthetic = TerminateOutOfScope(
                reason="phase_1_iteration_cap_hit",
                redirection_guidance=(
                    "Intake could not converge on a scope assessment within "
                    f"{PHASE_ITERATION_CAP[1]} iterations; reformulate the query "
                    "as an explicit monogenic-disease CRISPR therapy question."
                ),
            )
            _record_trace(
                context,
                _terminated_event(
                    PhaseTerminated(
                        phase=1,
                        reason_code="terminate_out_of_scope",
                        payload=synthetic,
                    )
                ),
            )
            return context
        _record_trace(context, _internal_error_event(p1))
        return context
    assert isinstance(p1.payload, IntakeAdvance)
    context.intake = p1.payload

    # --- Phase 2: Resolution ---
    p2 = await run_phase(
        2,
        context=context,
        session=Session(session_id=session_id, phase=2),
        backend=backend,
    )
    if isinstance(p2, PhaseTerminated):
        _record_trace(context, _terminated_event(p2))
        return context
    if isinstance(p2, PhaseInternalError):
        _record_trace(context, _internal_error_event(p2))
        return context
    assert isinstance(p2.payload, ResolutionAdvance)
    context.resolution = p2.payload

    # --- Phase 3: Characterization ---
    p3 = await run_phase(
        3,
        context=context,
        session=Session(session_id=session_id, phase=3),
        backend=backend,
    )
    if isinstance(p3, PhaseTerminated):
        _record_trace(context, _terminated_event(p3))
        return context
    if isinstance(p3, PhaseInternalError):
        _record_trace(context, _internal_error_event(p3))
        return context
    assert isinstance(p3.payload, CharacterizationAdvance)
    context.characterization = p3.payload

    # --- Phase 4: Strategy ---
    p4 = await run_phase(
        4,
        context=context,
        session=Session(session_id=session_id, phase=4),
        backend=backend,
    )
    if isinstance(p4, PhaseTerminated):
        _record_trace(context, _terminated_event(p4))
        return context
    if isinstance(p4, PhaseInternalError):
        _record_trace(context, _internal_error_event(p4))
        return context
    assert isinstance(p4.payload, StrategyAdvance)
    context.strategy = p4.payload

    # --- Phase 5: Design (fan-out per viable strategy) ---
    strategies = list(context.strategy.viable_strategies)
    _trace(
        context,
        bound,
        "info",
        "phase5_fanout",
        strategies=strategies,
        count=len(strategies),
    )
    sub_results: list[PhaseResult | BaseException] = await asyncio.gather(
        *(
            _run_design_for_strategy(
                strategy_class=sc, context=context, backend=backend
            )
            for sc in strategies
        ),
        return_exceptions=True,
    )
    # Merge: one sub-strategy failure is non-fatal; all-failed → terminate.
    per_strategy: list[StrategyDesignSubResult] = []
    sub_failures: dict[StrategyClass, str] = {}
    for sc, sub in zip(strategies, sub_results, strict=True):
        if isinstance(sub, BaseException):
            sub_failures[sc] = f"sub_loop_exception: {sub!r}"
            _record_trace(
                context,
                {
                    "event": "phase5_substrategy_exception",
                    "strategy_class": sc,
                    "detail": repr(sub),
                },
            )
            continue
        if isinstance(sub, PhaseAdvance):
            payload = sub.payload
            assert isinstance(payload, StrategyDesignSubResult)
            if payload.failed:
                sub_failures[sc] = payload.failure_reason or "failed=true"
            per_strategy.append(payload)
        elif isinstance(sub, PhaseTerminated):
            # A sub-loop terminating is treated as a per-strategy failure;
            # the parent's terminate_no_viable_designs is the canonical
            # phase-5 termination tool.
            sub_failures[sc] = f"sub_loop_terminated: {sub.reason_code}"
            _record_trace(context, _terminated_event(sub))
        elif isinstance(sub, PhaseInternalError):
            sub_failures[sc] = f"sub_loop_internal_error: {sub.detail}"
            _record_trace(context, _internal_error_event(sub))

    successful = [p for p in per_strategy if not p.failed]
    if not successful:
        synthetic = TerminateNoViableDesigns(
            per_strategy_failures=sub_failures,
            summary=(
                "No strategy produced a viable design across "
                f"{len(strategies)} attempted strategies."
            ),
        )
        _record_trace(
            context,
            _terminated_event(
                PhaseTerminated(
                    phase=5,
                    reason_code="terminate_no_viable_designs",
                    payload=synthetic,
                )
            ),
        )
        return context
    context.design = DesignAdvance(per_strategy=per_strategy)

    # --- Phase 6: Contextualization (pure-code; Stage 7C Round 3) ---
    contextualization = await _run_contextualization(
        context=context, session_id=session_id
    )
    # contextualization may be None (DEGRADED — both subsystems failed); the
    # synthetic terminate event was already recorded inside _run_contextualization.
    # Per architecture-v2.md §3.3 the pipeline continues to Phase 7 regardless.
    context.contextualization = contextualization

    # --- Phase 7: Rationale-only LLM pass (Stage 7C Round 3) ---
    rationales = await _run_rationale_pass(
        context=context,
        session_id=session_id,
        backend=backend,
    )
    # rationales may be None on LLM failure / cap-hit; that is non-fatal
    # (the assembler still emits a TherapyProposal, just without
    # per-strategy `comparative_ranking_rationale` populated; the
    # `phase7_rationale_pass_failed` degradation note is surfaced via
    # response_assembly._collect_degradation_notes reading the trace).
    context.rationales = rationales
    if rationales is None:
        _record_trace(
            context,
            {
                "event": "phase7_rationale_pass_failed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "detail": (
                    "Phase 7 rationale-only LLM pass failed or hit cap; "
                    "TherapyProposal will ship without per-strategy rationale."
                ),
            },
        )

    _trace(
        context,
        bound,
        "info",
        "pipeline_complete",
        session_id=session_id,
    )
    return context


def new_session_id() -> str:
    """Generate a fresh session id (UUID4). Exposed for the Phase-F /query handler."""
    return uuid.uuid4().hex


__all__ = [
    "PHASE_ITERATION_CAP",
    "PHASE_TERMINATION_TOOL",
    "PHASE_ADVANCE_SCHEMA",
    "PHASE_TERMINATION_SCHEMA",
    "PHASE_PROMPT",
    "PHASE_NAME",
    "PhaseContext",
    "PhaseAdvance",
    "PhaseTerminated",
    "PhaseInternalError",
    "PhaseResult",
    "run_phase",
    "run_pipeline",
    "new_session_id",
]
