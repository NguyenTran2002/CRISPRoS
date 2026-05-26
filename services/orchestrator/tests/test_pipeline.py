"""Unit tests for the Stage-6 orchestrator agent loop.

The loop is driven deterministically by `ScriptedChatBackend` (no gateway
required). The registry is populated by side-effect imports of the
production tool modules at the top of this file so phase-gated lookups
(`lookup_variant` etc.) resolve.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest

# Side-effect imports that populate the global REGISTRY with termination +
# resolution + characterization + design + subsystem tools. The orchestrator
# app does the same on startup; tests just mirror it.
import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.agent_backend import ScriptedChatBackend
from shared.llm_client import GatewayResponse, GatewayUsage, ToolCall
from shared.schemas.phase_outputs import (
    IntakeAdvance,
    ResolutionAdvance,
    StrategyDesignSubResult,
)
from shared.schemas.termination import TerminateOutOfScope
from shared.session import Session
from shared.tests import registry_snapshot
from shared.tool_registry import REGISTRY, ToolSpec

from pipeline import (
    PHASE_ITERATION_CAP,
    PhaseAdvance,
    PhaseContext,
    PhaseInternalError,
    PhaseTerminated,
    new_session_id,
    run_phase,
    run_pipeline,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    """Snapshot REGISTRY for each test. We use `clear=False` to keep the
    side-effect-imported production tools available by default; individual
    tests may register additional handlers (which are reverted on exit).
    """
    with registry_snapshot(clear=False):
        yield


def _usage() -> GatewayUsage:
    return GatewayUsage(
        prompt_tokens=10,
        completion_tokens=10,
        total_tokens=20,
        cost_usd=0.0,
    )


def _content_response(content: str | dict[str, Any]) -> GatewayResponse:
    if isinstance(content, dict):
        content = json.dumps(content)
    return GatewayResponse(
        model="test-model",
        content=content,
        reasoning_content="",
        usage=_usage(),
        tool_calls=None,
    )


def _tool_call_response(
    tool_name: str,
    arguments: dict[str, Any],
    call_id: str = "c1",
) -> GatewayResponse:
    return GatewayResponse(
        model="test-model",
        content="",
        reasoning_content="",
        usage=_usage(),
        tool_calls=[
            ToolCall(
                id=call_id,
                name=tool_name,
                arguments_json=json.dumps(arguments),
            )
        ],
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_phase1_advance_in_scope() -> None:
    backend = ScriptedChatBackend(
        responses=[
            _content_response(
                {
                    "scope_assessment": "in_scope",
                    "disease": "sickle cell disease",
                    "variant": "HBB:c.20A>T",
                    "gene": "HBB",
                    "notes": None,
                }
            )
        ]
    )
    context = PhaseContext(query="HBB E6V treatment plan", session_id="s1")
    result = await run_phase(
        1,
        context=context,
        session=Session(session_id="s1", phase=1),
        backend=backend,
    )
    assert isinstance(result, PhaseAdvance)
    assert isinstance(result.payload, IntakeAdvance)
    assert result.payload.disease == "sickle cell disease"
    assert result.payload.gene == "HBB"


@pytest.mark.asyncio
async def test_phase1_terminate_out_of_scope() -> None:
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "polygenic disease",
                    "redirection_guidance": "consult primary literature on polygenic risk",
                },
            )
        ]
    )
    context = PhaseContext(query="diabetes cure", session_id="s2")
    result = await run_phase(
        1,
        context=context,
        session=Session(session_id="s2", phase=1),
        backend=backend,
    )
    assert isinstance(result, PhaseTerminated)
    assert result.reason_code == "terminate_out_of_scope"
    assert isinstance(result.payload, TerminateOutOfScope)
    assert result.payload.reason == "polygenic disease"


@pytest.mark.asyncio
async def test_phase2_resolution_tool_call_then_advance() -> None:
    """Phase 2 dispatches `lookup_variant`, gets a result, then advances."""
    # Replace the remote-dispatched lookup_variant with a local stub for
    # this test. We mutate REGISTRY in place under the registry_snapshot
    # so the change is reverted on teardown.
    from shared.schemas.resolution import (
        ClinVarRecord,
        LookupVariantInput,
        LookupVariantOutput,
    )

    async def _stub(args: LookupVariantInput) -> LookupVariantOutput:
        return LookupVariantOutput(
            query=args.query,
            records=[
                ClinVarRecord(
                    vcv_id="VCV000123",
                    hgvs_canonical="NM_000518.5:c.20A>T",
                    gene_symbol="HBB",
                    classification="Pathogenic",
                    review_status="reviewed by expert panel",
                    last_evaluated="2024-01-01",
                    raw_clinvar_url="https://example.org/vcv/123",
                )
            ],
            total_hits=1,
        )

    existing = REGISTRY["lookup_variant"]
    REGISTRY["lookup_variant"] = ToolSpec(
        name=existing.name,
        description=existing.description,
        phases=existing.phases,
        strategy_classes=existing.strategy_classes,
        input_schema=existing.input_schema,
        output_schema=existing.output_schema,
        endpoint_url=None,
        handler=_stub,
    )

    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response("lookup_variant", {"query": "HBB:c.20A>T"}),
            _content_response(
                {
                    "variant": {"vcv_id": "VCV000123"},
                    "gene": None,
                    "disease": None,
                    "reference_sequence_excerpt": None,
                }
            ),
        ]
    )
    context = PhaseContext(query="HBB E6V", session_id="s3")
    context.intake = IntakeAdvance(
        scope_assessment="in_scope",
        disease="sickle cell disease",
        variant="HBB:c.20A>T",
        gene="HBB",
        notes=None,
    )
    result = await run_phase(
        2,
        context=context,
        session=Session(session_id="s3", phase=2),
        backend=backend,
    )
    assert isinstance(result, PhaseAdvance), result
    assert isinstance(result.payload, ResolutionAdvance)
    assert result.payload.variant == {"vcv_id": "VCV000123"}
    # Two backend calls: one tool, then one advance.
    assert len(backend.calls) == 2
    # Second call's message thread must contain a role=tool with the result.
    second_call_messages = backend.calls[1]["messages"]
    tool_msgs = [m for m in second_call_messages if m.role == "tool"]
    assert len(tool_msgs) == 1
    assert tool_msgs[0].tool_call_id == "c1"


@pytest.mark.asyncio
async def test_assistant_echo_carries_native_tool_calls_and_reasoning() -> None:
    """Wire-parity (Stage-6 Phase G): when the loop re-feeds a prior
    tool-calling assistant turn into context history, the resulting
    role=assistant GatewayMessage carries `tool_calls` natively (NOT
    JSON-serialized into `content`) and preserves `reasoning_content`
    (Kimi K2.6 multi-turn requirement per Moonshot docs).
    """
    from shared.schemas.resolution import (
        ClinVarRecord,
        LookupVariantInput,
        LookupVariantOutput,
    )

    async def _stub(args: LookupVariantInput) -> LookupVariantOutput:
        return LookupVariantOutput(
            query=args.query,
            records=[
                ClinVarRecord(
                    vcv_id="VCV000123",
                    hgvs_canonical="NM_000518.5:c.20A>T",
                    gene_symbol="HBB",
                    classification="Pathogenic",
                    review_status="reviewed by expert panel",
                    last_evaluated="2024-01-01",
                    raw_clinvar_url="https://example.org/vcv/123",
                )
            ],
            total_hits=1,
        )

    existing = REGISTRY["lookup_variant"]
    REGISTRY["lookup_variant"] = ToolSpec(
        name=existing.name,
        description=existing.description,
        phases=existing.phases,
        strategy_classes=existing.strategy_classes,
        input_schema=existing.input_schema,
        output_schema=existing.output_schema,
        endpoint_url=None,
        handler=_stub,
    )

    # Craft a tool-call response that ALSO carries reasoning_content so
    # we can assert it survives the round-trip into context history.
    turn1 = GatewayResponse(
        model="test-model",
        content="",
        reasoning_content="I should look up the variant first.",
        usage=_usage(),
        tool_calls=[
            ToolCall(
                id="call_z",
                name="lookup_variant",
                arguments_json=json.dumps({"query": "HBB:c.20A>T"}),
            )
        ],
    )
    turn2 = _content_response(
        {
            "variant": {"vcv_id": "VCV000123"},
            "gene": None,
            "disease": None,
            "reference_sequence_excerpt": None,
        }
    )
    backend = ScriptedChatBackend(responses=[turn1, turn2])
    context = PhaseContext(query="HBB", session_id="s_echo")
    context.intake = IntakeAdvance(
        scope_assessment="in_scope",
        disease="sickle cell disease",
        variant="HBB:c.20A>T",
        gene="HBB",
        notes=None,
    )
    result = await run_phase(
        2,
        context=context,
        session=Session(session_id="s_echo", phase=2),
        backend=backend,
    )
    assert isinstance(result, PhaseAdvance), result

    # The second backend call's message thread must contain an
    # assistant-role message echoing turn1's tool_calls + reasoning
    # NATIVELY (not as JSON in content).
    second_call_messages = backend.calls[1]["messages"]
    assistant_echoes = [m for m in second_call_messages if m.role == "assistant"]
    assert len(assistant_echoes) == 1, second_call_messages
    echo = assistant_echoes[0]
    assert echo.tool_calls is not None
    assert len(echo.tool_calls) == 1
    assert echo.tool_calls[0].id == "call_z"
    assert echo.tool_calls[0].name == "lookup_variant"
    assert echo.tool_calls[0].arguments_json == json.dumps({"query": "HBB:c.20A>T"})
    assert echo.reasoning_content == "I should look up the variant first."
    # Critically: content is NOT a JSON-serialized tool_calls payload.
    assert "tool_calls" not in echo.content  # was the OLD encoding


@pytest.mark.asyncio
async def test_phase_iteration_cap_hit() -> None:
    """Queue PHASE_ITERATION_CAP[1]+1 invalid responses; loop bails at cap."""
    # Phase 1's IntakeAdvance has required `scope_assessment` field, so
    # an empty `{}` will fail validation. Each invalid response either:
    # (a) is the first invalid → re-prompt + retry
    # (b) is the second consecutive invalid → bail
    # That returns InternalError after the second invalid response. To
    # actually test cap-hit we need each iteration to look "different
    # enough" — easiest is to alternate: invalid JSON parse (no retry
    # accumulation reset) vs. valid-shape-but-wrong-schema. But simpler:
    # we use a tool_call to an arbitrary-but-failing dispatch each
    # iteration, never advancing nor terminating, so consecutive_failures
    # never increments. We use the registered `lookup_disease` tool's
    # name (Phase 2) and let the call_tool phase-gate error feed back.
    # Actually Phase 1 has NO non-termination tools, so we have to take
    # a different approach: queue a response with a tool_call to a name
    # the model isn't supposed to use. The dispatch surfaces UnknownTool,
    # the loop appends a tool-result error, the model "tries again", and
    # so on. Use 8 tool_call responses to a fictional tool name.
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "nonexistent_tool", {"x": i}, call_id=f"c{i}"
            )
            for i in range(PHASE_ITERATION_CAP[1] + 1)
        ]
    )
    context = PhaseContext(query="x", session_id="s4")
    result = await run_phase(
        1,
        context=context,
        session=Session(session_id="s4", phase=1),
        backend=backend,
    )
    assert isinstance(result, PhaseInternalError)
    assert result.detail == "phase_iteration_cap_hit"
    # Should have consumed exactly PHASE_ITERATION_CAP[1] responses.
    assert len(backend.calls) == PHASE_ITERATION_CAP[1]


@pytest.mark.asyncio
async def test_phase_advance_validation_failure_retries_once() -> None:
    """First response malformed; second response valid; loop advances."""
    backend = ScriptedChatBackend(
        responses=[
            _content_response("this is not json at all"),
            _content_response(
                {
                    "scope_assessment": "in_scope",
                    "disease": "sickle cell disease",
                    "variant": None,
                    "gene": None,
                    "notes": None,
                }
            ),
        ]
    )
    context = PhaseContext(query="HBB", session_id="s5")
    result = await run_phase(
        1,
        context=context,
        session=Session(session_id="s5", phase=1),
        backend=backend,
    )
    assert isinstance(result, PhaseAdvance), result
    # Second call's message thread should include the validation-feedback
    # user message we appended.
    second_call_messages = backend.calls[1]["messages"]
    feedback_msgs = [
        m for m in second_call_messages
        if m.role == "user" and "failed validation" in m.content
    ]
    assert feedback_msgs, "expected a validation-feedback user message on retry"


@pytest.mark.asyncio
async def test_run_pipeline_phase1_terminates_returns_terminated_context() -> None:
    """Full pipeline run that terminates at Phase 1 leaves context.intake unset."""
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "not a CRISPR question",
                    "redirection_guidance": "see general medical resources",
                },
            )
        ]
    )
    context = await run_pipeline(
        query="how does aspirin work",
        session_id="s6",
        backend=backend,
    )
    assert context.intake is None
    assert context.rationales is None
    # The reasoning trace must contain exactly one phase_terminated event.
    terminated = [
        e for e in context.reasoning_trace if e.get("event") == "phase_terminated"
    ]
    assert len(terminated) == 1
    assert terminated[0]["reason_code"] == "terminate_out_of_scope"
    assert terminated[0]["phase"] == 1


@pytest.mark.asyncio
async def test_phase5_parallel_strategies_via_gather() -> None:
    """run_pipeline fans Phase 5 out over StrategyAdvance.viable_strategies."""
    # We script the entire pipeline: phases 1-4 + phase 5 (two strategies)
    # + phase 6 + phase 7. Phase 5's two sub-loops each emit a content
    # response; we tag them with conversation_id (which the loop sets to
    # session.session_id, which we per-strategy set to include the
    # strategy name) so we can prove both fired.
    phase1 = _content_response(
        {
            "scope_assessment": "in_scope",
            "disease": "sickle cell disease",
            "variant": "HBB:c.20A>T",
            "gene": "HBB",
            "notes": None,
        }
    )
    phase2 = _content_response(
        {"variant": None, "gene": None, "disease": None, "reference_sequence_excerpt": None}
    )
    # Phase 3: characterization needs `variant_effect` dict.
    phase3 = _content_response(
        {
            "variant_effect": {"summary": "missense", "scores": {}},
            "domain_context": None,
        }
    )
    # Phase 4: list viable_strategies = [nhej, hdr].
    phase4 = _content_response(
        {
            "viable_strategies": ["nhej", "hdr"],
            "per_strategy_targets": [
                {
                    "strategy": "nhej",
                    "target_gene": "HBB",
                    "target_region": "chr11:5226000-5226200",
                    "cas_variant": "SpCas9",
                    "base_editor_chemistry": None,
                    "rationale": "BCL11A enhancer disruption analog (stub).",
                },
                {
                    "strategy": "hdr",
                    "target_gene": "HBB",
                    "target_region": "chr11:5226000-5226200",
                    "cas_variant": "SpCas9",
                    "base_editor_chemistry": None,
                    "rationale": "Direct correction of E6V codon (stub).",
                },
            ],
            "rationale": "both NHEJ and HDR are plausible per taxonomy briefs",
        }
    )
    # Phase 5: two sub-loop responses, one per strategy. The order in
    # which they're consumed by ScriptedChatBackend is not deterministic
    # under asyncio.gather, so both must be valid StrategyDesignSubResult
    # payloads.
    phase5_nhej = _content_response(
        {
            "strategy": "nhej",
            "cas_variant": "SpCas9",
            "candidate_guides": [],
            "notes": None,
            "failed": False,
            "failure_reason": None,
        }
    )
    phase5_hdr = _content_response(
        {
            "strategy": "hdr",
            "cas_variant": "SpCas9",
            "candidate_guides": [],
            "notes": None,
            "failed": False,
            "failure_reason": None,
        }
    )
    # Stage 7C Round 3: Phase 6 is pure-code (no LLM response); Phase 7 is
    # a rationale-only LLM pass producing RationaleAdvance.
    phase7_rationale = _content_response(
        {
            "rationales": [
                {"strategy": "nhej", "rationale": "NHEJ rationale stub for ranking."},
                {"strategy": "hdr", "rationale": "HDR rationale stub for ranking."},
            ]
        }
    )
    backend = ScriptedChatBackend(
        responses=[phase1, phase2, phase3, phase4, phase5_nhej, phase5_hdr, phase7_rationale]
    )
    context = await run_pipeline(
        query="HBB E6V",
        session_id="s7",
        backend=backend,
    )
    # Two Phase-5 calls fired, distinguishable by conversation_id.
    p5_calls = [
        c for c in backend.calls
        if c.get("conversation_id", "").startswith("s7::p5::")
    ]
    assert len(p5_calls) == 2
    strategies_called = sorted(c["conversation_id"].split("::")[-1] for c in p5_calls)
    assert strategies_called == ["hdr", "nhej"]

    assert context.design is not None
    assert {p.strategy for p in context.design.per_strategy} == {"nhej", "hdr"}
    # Phase 7 rationale pass populated (or None if degraded — but the
    # scripted phase7_rationale response should have been consumed).
    assert context.rationales is not None
    assert {r.strategy for r in context.rationales.rationales} == {"nhej", "hdr"}


@pytest.mark.asyncio
async def test_phase1_populates_reasoning_trace_with_lifecycle_events() -> None:
    """A minimal Phase-1 run must accumulate `phase_start` + `phase_llm_call`
    + `phase_advance` into `context.reasoning_trace`.

    This pins the bug fix where lifecycle events were structlog-only and
    never landed in the response payload's `reasoning_trace` field.
    """
    backend = ScriptedChatBackend(
        responses=[
            _content_response(
                {
                    "scope_assessment": "in_scope",
                    "disease": "sickle cell disease",
                    "variant": "HBB:c.20A>T",
                    "gene": "HBB",
                    "notes": None,
                }
            )
        ]
    )
    context = PhaseContext(query="HBB E6V", session_id="s_trace")
    result = await run_phase(
        1,
        context=context,
        session=Session(session_id="s_trace", phase=1),
        backend=backend,
    )
    assert isinstance(result, PhaseAdvance)
    events = [e.get("event") for e in context.reasoning_trace]
    assert "phase_start" in events
    assert "phase_llm_call" in events
    assert "phase_advance" in events
    # Every recorded event must carry a timestamp.
    for e in context.reasoning_trace:
        assert "timestamp" in e, e


@pytest.mark.asyncio
async def test_run_pipeline_full_trace_contains_major_events() -> None:
    """A full 7-phase happy path must accumulate the major lifecycle events
    so the response payload's `reasoning_trace` is meaningful.
    """
    phase1 = _content_response(
        {
            "scope_assessment": "in_scope",
            "disease": "sickle cell disease",
            "variant": "HBB:c.20A>T",
            "gene": "HBB",
            "notes": None,
        }
    )
    phase2 = _content_response(
        {"variant": None, "gene": None, "disease": None, "reference_sequence_excerpt": None}
    )
    phase3 = _content_response(
        {
            "variant_effect": {"summary": "missense", "scores": {}},
            "domain_context": None,
        }
    )
    phase4 = _content_response(
        {
            "viable_strategies": ["nhej"],
            "per_strategy_targets": [
                {
                    "strategy": "nhej",
                    "target_gene": "HBB",
                    "target_region": "chr11:5226000-5226200",
                    "cas_variant": "SpCas9",
                    "base_editor_chemistry": None,
                    "rationale": "stub",
                }
            ],
            "rationale": "stub",
        }
    )
    phase5 = _content_response(
        {
            "strategy": "nhej",
            "cas_variant": "SpCas9",
            "candidate_guides": [],
            "notes": None,
            "failed": False,
            "failure_reason": None,
        }
    )
    # Stage 7C Round 3: Phase 6 is pure-code (no scripted LLM response).
    # The pure-code path may fail under tests (no HTTP); the graceful
    # degraded path records `terminate_contextualization_unavailable`
    # and continues to Phase 7. Phase 7 is a rationale-only LLM pass.
    phase7_rationale = _content_response(
        {
            "rationales": [
                {"strategy": "nhej", "rationale": "stub rationale for trace test."}
            ]
        }
    )
    backend = ScriptedChatBackend(
        responses=[phase1, phase2, phase3, phase4, phase5, phase7_rationale]
    )
    context = await run_pipeline(
        query="HBB E6V",
        session_id="s_full_trace",
        backend=backend,
    )
    events = [e.get("event") for e in context.reasoning_trace]
    # Major lifecycle events the Stage-7 grader will key on:
    assert "pipeline_start" in events
    assert "phase5_fanout" in events
    assert "pipeline_complete" in events
    # phase_start fires once per phase (still 7 phases since pure-code
    # Phase 6 and rationale-pass Phase 7 both emit phase_start).
    assert events.count("phase_start") == 7
    # phase_advance fires for phases 1-5 + Phase 7; Phase 6 fires either
    # phase_advance (when at least one subsystem responded) OR
    # phase_terminated (degraded, both failed). Under tests with no HTTP
    # mocks, Phase 6 degrades → 6 phase_advance events expected.
    advance_count = events.count("phase_advance")
    assert advance_count in (6, 7), (
        f"expected 6 (degraded P6) or 7 phase_advance events, got {advance_count}"
    )


def test_new_session_id_returns_unique_hex() -> None:
    a = new_session_id()
    b = new_session_id()
    assert a != b
    assert len(a) == 32 and len(b) == 32


# ---------------------------------------------------------------------------
# Stage 7C Round 3 — pure-code Phase 6 (_run_contextualization)
# ---------------------------------------------------------------------------


def _stub_subsystem(name: str, output: Any) -> None:
    """Replace `name` (a subsystem tool) in REGISTRY with a local handler
    returning `output` (a SubsystemResult). Raises if output is an
    Exception class — used to simulate dispatch failure."""
    existing = REGISTRY[name]

    async def _handler(args):  # noqa: ANN001
        if isinstance(output, BaseException):
            raise output
        return output

    REGISTRY[name] = ToolSpec(
        name=existing.name,
        description=existing.description,
        phases=existing.phases,
        strategy_classes=existing.strategy_classes,
        input_schema=existing.input_schema,
        output_schema=existing.output_schema,
        endpoint_url=None,
        handler=_handler,
    )


def _seeded_context() -> PhaseContext:
    """Build a PhaseContext with intake + strategy populated for Phase 6 framing."""
    from shared.schemas.phase_outputs import StrategyAdvance, StrategyTarget
    from shared.schemas.base import StrategyClass

    ctx = PhaseContext(query="HBB E6V", session_id="ctx-test")
    ctx.intake = IntakeAdvance(
        scope_assessment="in_scope",
        disease="sickle cell disease",
        variant="HBB:c.20A>T",
        gene="HBB",
        notes=None,
    )
    ctx.strategy = StrategyAdvance(
        viable_strategies=["hdr"],  # type: ignore[list-item]
        per_strategy_targets=[
            StrategyTarget(
                strategy="hdr",  # type: ignore[arg-type]
                target_gene="HBB",
                target_region="chr11:5226000-5226200",
                cas_variant="SpCas9",
                base_editor_chemistry=None,
                rationale="stub",
            )
        ],
        rationale="stub",
    )
    return ctx


@pytest.mark.asyncio
async def test_run_contextualization_both_subsystems_succeed() -> None:
    """Both subsystems return SubsystemResult → ContextualizationAdvance with
    both dict slots populated; trace carries phase_start + 2 tool_dispatch +
    phase_advance."""
    from shared.subsystems.types import SubsystemResult
    from pipeline import _run_contextualization

    delivery_result = SubsystemResult(
        subsystem="delivery",
        question="q",
        answer="ex-vivo electroporation is the established path",
        citations=[
            {"document_id": "doc-a", "unit_id": "AC01", "page": 12},
        ],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=8,
        confidence="high",
    )
    clinical_result = SubsystemResult(
        subsystem="clinical_pipeline",
        question="q",
        answer="exa-cel approved 2023",
        citations=[
            {"document_id": "doc-b", "unit_id": "AC03", "page": 1652},
        ],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=16,
        confidence="high",
    )
    _stub_subsystem("query_delivery_subsystem", delivery_result)
    _stub_subsystem("query_clinical_pipeline_subsystem", clinical_result)

    ctx = _seeded_context()
    payload = await _run_contextualization(context=ctx, session_id="ctx-test")
    assert payload is not None
    assert payload.delivery_assessment is not None
    assert payload.clinical_pipeline_assessment is not None
    assert payload.delivery_assessment["answer"].startswith("ex-vivo")
    events = [e.get("event") for e in ctx.reasoning_trace]
    assert "phase_start" in events
    assert events.count("tool_dispatch") == 2
    assert "phase_advance" in events


@pytest.mark.asyncio
async def test_run_contextualization_one_subsystem_fails_partial_advance() -> None:
    """One subsystem fails → partial ContextualizationAdvance + tool_dispatch_failed event."""
    from shared.subsystems.types import SubsystemResult
    from pipeline import _run_contextualization

    delivery_result = SubsystemResult(
        subsystem="delivery",
        question="q",
        answer="answer",
        citations=[],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=0,
        total_document_count=8,
        confidence="medium",
    )
    _stub_subsystem("query_delivery_subsystem", delivery_result)
    _stub_subsystem(
        "query_clinical_pipeline_subsystem",
        RuntimeError("simulated clinical subsystem failure"),
    )

    ctx = _seeded_context()
    payload = await _run_contextualization(context=ctx, session_id="ctx-test")
    assert payload is not None
    assert payload.delivery_assessment is not None
    assert payload.clinical_pipeline_assessment is None
    events = [e.get("event") for e in ctx.reasoning_trace]
    assert "tool_dispatch_failed" in events
    assert "phase_advance" in events


@pytest.mark.asyncio
async def test_run_contextualization_both_subsystems_fail_degraded_exit() -> None:
    """Both subsystems fail → returns None; synthetic
    terminate_contextualization_unavailable event recorded."""
    from pipeline import _run_contextualization

    _stub_subsystem(
        "query_delivery_subsystem",
        RuntimeError("simulated delivery failure"),
    )
    _stub_subsystem(
        "query_clinical_pipeline_subsystem",
        RuntimeError("simulated clinical failure"),
    )

    ctx = _seeded_context()
    payload = await _run_contextualization(context=ctx, session_id="ctx-test")
    assert payload is None
    terminated = [
        e for e in ctx.reasoning_trace if e.get("event") == "phase_terminated"
    ]
    assert len(terminated) == 1
    assert terminated[0]["reason_code"] == "terminate_contextualization_unavailable"
    assert terminated[0]["phase"] == 6


# ---------------------------------------------------------------------------
# Stage 7C Round 3 — Phase 7 rationale-only pass (_run_rationale_pass)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_rationale_pass_happy_path() -> None:
    """One scripted LLM turn with a valid RationaleAdvance → returns advance."""
    from pipeline import _run_rationale_pass
    from shared.schemas.phase_outputs import DesignAdvance

    ctx = _seeded_context()
    ctx.design = DesignAdvance(
        per_strategy=[
            StrategyDesignSubResult(
                strategy="hdr",  # type: ignore[arg-type]
                cas_variant="SpCas9",
                candidate_guides=[],
            )
        ]
    )

    backend = ScriptedChatBackend(
        responses=[
            _content_response(
                {
                    "rationales": [
                        {
                            "strategy": "hdr",
                            "rationale": "HDR rationale (stub).",
                        }
                    ]
                }
            )
        ]
    )
    payload = await _run_rationale_pass(
        context=ctx, session_id="ctx-test", backend=backend
    )
    assert payload is not None
    assert len(payload.rationales) == 1
    assert payload.rationales[0].strategy == "hdr"
    events = [e.get("event") for e in ctx.reasoning_trace]
    assert "phase_start" in events
    assert "phase_llm_call" in events
    assert "phase_advance" in events


@pytest.mark.asyncio
async def test_run_rationale_pass_validation_failure_retries_then_succeeds() -> None:
    """Invalid first response triggers retry-on-validation-failure feedback;
    valid second response advances."""
    from pipeline import _run_rationale_pass
    from shared.schemas.phase_outputs import DesignAdvance

    ctx = _seeded_context()
    ctx.design = DesignAdvance(
        per_strategy=[
            StrategyDesignSubResult(
                strategy="hdr",  # type: ignore[arg-type]
                cas_variant="SpCas9",
                candidate_guides=[],
            )
        ]
    )
    backend = ScriptedChatBackend(
        responses=[
            _content_response({"not_the_right_shape": True}),
            _content_response(
                {
                    "rationales": [
                        {"strategy": "hdr", "rationale": "stub."}
                    ]
                }
            ),
        ]
    )
    payload = await _run_rationale_pass(
        context=ctx, session_id="ctx-test", backend=backend
    )
    assert payload is not None
    assert len(payload.rationales) == 1


@pytest.mark.asyncio
async def test_run_rationale_pass_llm_failure_returns_none() -> None:
    """LLM call raising → returns None (non-fatal; caller surfaces note)."""
    from pipeline import _run_rationale_pass

    class _FailingBackend:
        async def chat(self, **_kw):  # noqa: ANN003
            raise RuntimeError("simulated gateway failure")

    ctx = _seeded_context()
    payload = await _run_rationale_pass(
        context=ctx,
        session_id="ctx-test",
        backend=_FailingBackend(),  # type: ignore[arg-type]
    )
    assert payload is None
    events = [e.get("event") for e in ctx.reasoning_trace]
    assert "phase_llm_call_failed" in events
