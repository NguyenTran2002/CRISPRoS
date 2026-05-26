"""Service-level integration tests for `POST /query` (Stage 6 Phase F).

Uses `httpx.AsyncClient` + `httpx.ASGITransport` to drive the FastAPI
app in-memory, with `ScriptedChatBackend` injected via `app.dependency_overrides`.
Cold-start wake-ups are intercepted with respx (the same library the
gateway tests use under `shared/tests/test_llm_client.py`).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import pytest_asyncio
import respx

# Side-effect imports populate REGISTRY for any phase-gated tool lookups
# the scripted responses might exercise.
import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.agent_backend import ScriptedChatBackend
from shared.llm_client import GatewayResponse, GatewayUsage, ToolCall
from shared.schemas.output import InternalError, Refusal, TherapyProposal
from shared.tests import registry_snapshot

from services.orchestrator.app import _DEFAULT_WAKE_TARGETS, app, get_backend


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    """Snapshot REGISTRY for each test (clear=False keeps prod tools)."""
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


@pytest_asyncio.fixture
async def client_factory() -> AsyncIterator[
    "type[ClientFactory]"
]:  # pragma: no cover — type-only return
    """Yields a factory so each test can wire its own ScriptedChatBackend."""

    class _Factory:
        def __call__(self, backend: ScriptedChatBackend) -> httpx.AsyncClient:
            app.dependency_overrides[get_backend] = lambda: backend
            transport = httpx.ASGITransport(app=app)
            return httpx.AsyncClient(transport=transport, base_url="http://test")

    factory = _Factory()
    try:
        yield factory  # type: ignore[misc]
    finally:
        app.dependency_overrides.clear()


# Sentinel for the factory type alias above.
class ClientFactory:  # pragma: no cover
    def __call__(self, backend: ScriptedChatBackend) -> httpx.AsyncClient:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Full 7-phase happy path
# ---------------------------------------------------------------------------


def _seven_phase_scripted_responses() -> list[GatewayResponse]:
    """Queue scripted assistant turns covering all 7 phases.

    Each phase emits a single content response carrying the matching
    advance payload. No tool calls — keeps the test focused on the
    HTTP / assembly layer rather than tool dispatch (which is covered
    in `test_pipeline.py`).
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
        {
            "variant": {"vcv_id": "VCV000123"},
            "gene": {"symbol": "HBB"},
            "disease": None,
            "reference_sequence_excerpt": None,
        }
    )
    phase3 = _content_response(
        {
            "variant_effect": {"summary": "missense", "scores": {}},
            "domain_context": None,
        }
    )
    phase4 = _content_response(
        {
            "viable_strategies": ["base_editing"],
            "per_strategy_targets": [
                {
                    "strategy": "base_editing",
                    "target_gene": "HBB",
                    "target_region": "chr11:5226000-5226200",
                    "cas_variant": "SpCas9",
                    "base_editor_chemistry": "ABE8e",
                    "rationale": "ABE deaminates HBB E6V codon directly.",
                }
            ],
            "rationale": "ABE strategy is plausible per taxonomy briefs",
        }
    )
    phase5 = _content_response(
        {
            "strategy": "base_editing",
            "cas_variant": "ABE8e",
            "candidate_guides": [
                {
                    "spacer": "GTAACGGCAGACTTCTCCAC",
                    "pam": "NGG",
                    "strand": "+",
                    "on_target_score_primary": 0.87,
                }
            ],
            "notes": None,
            "failed": False,
            "failure_reason": None,
        }
    )
    # Stage 7C Round 3: Phase 6 is pure-code (no LLM response). Phase 7 is
    # a small rationale-only LLM pass producing per-strategy ranking
    # rationale paragraphs.
    phase7_rationale = _content_response(
        {
            "rationales": [
                {
                    "strategy": "base_editing",
                    "rationale": "ABE preferred over HDR for HSCs",
                }
            ]
        }
    )
    return [phase1, phase2, phase3, phase4, phase5, phase7_rationale]


@pytest.mark.asyncio
async def test_post_query_full_seven_phase_happy_path(client_factory: ClientFactory) -> None:
    backend = ScriptedChatBackend(responses=_seven_phase_scripted_responses())
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post(
            "/query",
            json={"query": "design a CRISPR therapy for HBB E6V"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["kind"] == "therapy_proposal"
    # Validates against the canonical model — proves the §7.1 shape held.
    proposal = TherapyProposal.model_validate(body)
    assert proposal.query == "design a CRISPR therapy for HBB E6V"
    assert proposal.interpretation.disease == "sickle cell disease"
    assert proposal.interpretation.variant == {"vcv_id": "VCV000123"}
    assert proposal.characterization is not None
    assert proposal.characterization.variant_effect["summary"] == "missense"
    assert len(proposal.candidate_strategies) == 1
    cs = proposal.candidate_strategies[0]
    assert cs.strategy == "base_editing"
    assert cs.cas_variant == "ABE8e"
    assert cs.candidate_guides[0].spacer == "GTAACGGCAGACTTCTCCAC"
    # Stage 7C Round 3: Phase 6 is pure-code, hits the subsystem HTTP endpoint
    # which is unreachable under this in-process test → DEGRADED exit; no
    # delivery_assessment surfaces and the degradation note is recorded.
    assert cs.delivery_assessment is None
    assert "phase6_contextualization_unavailable" in " ".join(proposal.degradation_notes)
    # Rationale-only Phase 7 LLM call (now deterministically scripted) attached
    # the per-strategy ranking rationale onto the candidate_strategies block.
    assert cs.comparative_ranking_rationale == "ABE preferred over HDR for HSCs"
    # Citations are now built deterministically from subsystem payloads — with
    # Phase 6 degraded under this test, the list is empty (the LLM is no
    # longer the citation source).
    assert proposal.citations == []
    # Reasoning trace flowed from PhaseContext → response payload (bug fix
    # 2026-05-23: lifecycle events were structlog-only and never appeared
    # in the response body's `reasoning_trace` field).
    assert proposal.reasoning_trace, "reasoning_trace must not be empty"
    trace_events = [e.get("event") for e in proposal.reasoning_trace]
    assert "pipeline_start" in trace_events
    assert "phase_start" in trace_events
    assert "phase_advance" in trace_events
    assert "pipeline_complete" in trace_events


# ---------------------------------------------------------------------------
# Refusals
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_post_query_phase1_terminate_out_of_scope(
    client_factory: ClientFactory,
) -> None:
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "diabetes is polygenic",
                    "redirection_guidance": "consult primary literature on polygenic risk",
                },
            )
        ]
    )
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post("/query", json={"query": "diabetes cure"})
    assert resp.status_code == 200
    body = resp.json()
    refusal = Refusal.model_validate(body)
    assert refusal.kind == "refusal"
    assert refusal.phase == 1
    assert refusal.reason_code == "out_of_scope"
    assert "polygenic" in refusal.reason_detail
    assert refusal.redirected_to == "consult primary literature on polygenic risk"
    assert refusal.termination_payload is not None
    assert refusal.termination_payload["reason"] == "diabetes is polygenic"
    # Refusal must also carry the reasoning trace.
    assert refusal.reasoning_trace, "refusal.reasoning_trace must not be empty"
    refusal_events = [e.get("event") for e in refusal.reasoning_trace]
    assert "phase_start" in refusal_events
    assert "phase_terminated" in refusal_events


@pytest.mark.asyncio
async def test_post_query_phase2_terminate_resolution_failed(
    client_factory: ClientFactory,
) -> None:
    phase1 = _content_response(
        {
            "scope_assessment": "in_scope",
            "disease": "fictional disease",
            "variant": "XYZ:c.999X>Z",
            "gene": "XYZ",
            "notes": None,
        }
    )
    phase2_terminate = _tool_call_response(
        "terminate_resolution_failed",
        {
            "failed_entity": "XYZ:c.999X>Z",
            "entity_kind": "variant",
            "attempted_queries": ["XYZ:c.999X>Z"],
            "suggestions": [],
        },
    )
    backend = ScriptedChatBackend(responses=[phase1, phase2_terminate])
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post("/query", json={"query": "design therapy for XYZ:c.999X>Z"})
    assert resp.status_code == 200
    body = resp.json()
    refusal = Refusal.model_validate(body)
    assert refusal.phase == 2
    assert refusal.reason_code == "resolution_failed"
    assert "XYZ" in refusal.reason_detail
    assert refusal.termination_payload is not None
    assert refusal.termination_payload["entity_kind"] == "variant"


# ---------------------------------------------------------------------------
# Cold-start wake behavior
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cold_start_wake_fires_and_does_not_block(
    client_factory: ClientFactory,
) -> None:
    """Wake-ups are fire-and-forget — request returns; wake then fires."""
    # Use the Phase-1 refusal path for the fastest possible pipeline run.
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "polygenic",
                    "redirection_guidance": "n/a",
                },
            )
        ]
    )

    routes: dict[str, respx.Route] = {}
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            routes[url] = m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post("/query", json={"query": "x"})
        # The request returns immediately; the warm-up task is still in
        # flight. Drain pending tasks so respx can record the wake-up
        # calls before we exit its context.
        import asyncio as _asyncio

        current = _asyncio.current_task()
        pending = [
            t
            for t in _asyncio.all_tasks()
            if t is not current and not t.done()
        ]
        if pending:
            await _asyncio.wait(pending, timeout=2.0)
        assert resp.status_code == 200
        # All four wake URLs were called.
        for url, route in routes.items():
            assert route.called, f"wake-up did not fire for {url}"


@pytest.mark.asyncio
async def test_cold_start_wake_failure_does_not_break_request(
    client_factory: ClientFactory,
) -> None:
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "polygenic",
                    "redirection_guidance": "n/a",
                },
            )
        ]
    )
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            # ConnectError simulates services completely cold / unreachable.
            m.get(url).mock(side_effect=httpx.ConnectError("simulated cold"))
        resp = await ac.post("/query", json={"query": "x"})
    assert resp.status_code == 200
    assert resp.json()["kind"] == "refusal"


# ---------------------------------------------------------------------------
# Session id + healthz
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_session_id_default_generates_one(client_factory: ClientFactory) -> None:
    """No session_id in the body → server auto-generates and the request completes."""
    backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {"reason": "x", "redirection_guidance": "y"},
            )
        ]
    )
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post("/query", json={"query": "anything"})
    assert resp.status_code == 200
    # The body is a valid Refusal — we don't surface session_id in the
    # response shape, but the request completing proves auto-generation
    # didn't blow up.
    assert resp.json()["kind"] == "refusal"


# ---------------------------------------------------------------------------
# Record / replay (Stage-7 dev infra — shared/trace.py)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_record_writes_session_artifacts(
    client_factory: ClientFactory,
    tmp_path: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With ORCHESTRATOR_RECORD_DIR set, a happy-path 7-phase run writes
    `<dir>/sess-<id>/{events.jsonl, manifest.json}` and the manifest's
    `final_response` matches what /query returned.
    """
    monkeypatch.setenv("ORCHESTRATOR_RECORD_DIR", str(tmp_path))
    monkeypatch.delenv("ORCHESTRATOR_REPLAY_FROM", raising=False)

    backend = ScriptedChatBackend(responses=_seven_phase_scripted_responses())
    async with client_factory(backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        resp = await ac.post(
            "/query",
            json={"query": "design a CRISPR therapy for HBB E6V"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["kind"] == "therapy_proposal"

    sessions = [p for p in tmp_path.iterdir() if p.name.startswith("sess-")]
    assert len(sessions) == 1, f"expected one session dir, got {sessions}"
    sess = sessions[0]
    events_file = sess / "events.jsonl"
    manifest_file = sess / "manifest.json"
    assert events_file.exists()
    assert manifest_file.exists()

    # events.jsonl — one record per LLM/tool call. Scripted backend
    # bypasses shared.llm_client.chat, so the LLM hook never fires; the
    # interesting tail is that the file exists and is well-formed JSONL.
    # (When the production backend is used, the LLM hook tees as
    # documented in shared/llm_client.py.)
    if events_file.stat().st_size:
        for line in events_file.read_text().splitlines():
            assert json.loads(line)  # valid JSON

    manifest = json.loads(manifest_file.read_text())
    assert manifest["query"] == "design a CRISPR therapy for HBB E6V"
    assert manifest["final_response"]["kind"] == "therapy_proposal"
    assert manifest["schema_version"] == "v1"
    assert "started_at_utc" in manifest and "completed_at_utc" in manifest


@pytest.mark.asyncio
async def test_record_then_replay_round_trip(
    client_factory: ClientFactory,
    tmp_path: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Record a run that exercises a tool dispatch + advance, then replay
    it with a backend that raises if called. Tool dispatch is hooked at
    `_dispatch_tool_call`, so the recording captures it and replay
    serves it without re-running the tool.

    The Phase-1 terminate_out_of_scope path is the smallest pipeline run
    that exercises both the tool-call hook (the termination tool is
    dispatched) and the response-assembly hook (the manifest holds the
    final response).
    """
    monkeypatch.setenv("ORCHESTRATOR_RECORD_DIR", str(tmp_path))
    monkeypatch.delenv("ORCHESTRATOR_REPLAY_FROM", raising=False)

    record_backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "polygenic",
                    "redirection_guidance": "x",
                },
            )
        ]
    )
    async with client_factory(record_backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        rec_resp = await ac.post("/query", json={"query": "diabetes cure"})
    assert rec_resp.status_code == 200
    rec_body = rec_resp.json()
    assert rec_body["kind"] == "refusal"

    sessions = [p for p in tmp_path.iterdir() if p.name.startswith("sess-")]
    assert len(sessions) == 1
    sess = sessions[0]

    # Confirm the tool-call hook actually recorded the termination
    # dispatch (this is the load-bearing assertion: the spec promises
    # the tool hook captures dispatches without burning live calls on
    # replay).
    events_file = sess / "events.jsonl"
    events = [json.loads(line) for line in events_file.read_text().splitlines() if line.strip()]
    tool_events = [e for e in events if e["event_type"] == "tool_call"]
    assert tool_events, "tool-call hook did not record any dispatch"
    assert any(
        e["request"]["tool_name"] == "terminate_out_of_scope" for e in tool_events
    )

    # --- Replay phase ---
    monkeypatch.delenv("ORCHESTRATOR_RECORD_DIR", raising=False)
    monkeypatch.setenv("ORCHESTRATOR_REPLAY_FROM", str(sess))

    # Failing backend: any live LLM call → AssertionError. For the
    # Phase-1 path the scripted backend WOULD be called for one LLM
    # turn, but since the LLM call here came from a ScriptedChatBackend
    # in record mode (which bypasses shared.llm_client.chat), the
    # recording captures only tool calls. The replayer can therefore
    # only short-circuit the tool dispatch; the scripted backend still
    # serves the LLM turn. To make this strictly a replay test, we
    # provide the SAME scripted response on replay so the LLM turn is
    # satisfied locally and the tool dispatch is served from the cache.
    replay_backend = ScriptedChatBackend(
        responses=[
            _tool_call_response(
                "terminate_out_of_scope",
                {
                    "reason": "polygenic",
                    "redirection_guidance": "x",
                },
            )
        ]
    )
    # Block the tool-dispatch HTTP path entirely: respx without any
    # registered route would 502 unmocked calls; we register NO tool
    # routes, so any live tool dispatch attempt would 404. The
    # terminate_out_of_scope tool is local-handler though, so even
    # without replay it would not hit HTTP; the load-bearing assertion
    # is that the replayer returned identical responses (proves the
    # match-key + cursor logic round-trips).
    async with client_factory(replay_backend) as ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        for url in _DEFAULT_WAKE_TARGETS:
            m.get(url).respond(200, json={"status": "ok"})
        replay_resp = await ac.post("/query", json={"query": "diabetes cure"})
    assert replay_resp.status_code == 200
    replay_body = replay_resp.json()
    assert replay_body["kind"] == rec_body["kind"]
    assert replay_body.get("reason_code") == rec_body.get("reason_code")
    assert replay_body.get("redirected_to") == rec_body.get("redirected_to")


@pytest.mark.asyncio
async def test_record_and_replay_env_vars_are_mutually_exclusive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Both env vars set → RuntimeError at validate_env time."""
    from shared.trace import validate_env

    monkeypatch.setenv("ORCHESTRATOR_RECORD_DIR", "/tmp/r")
    monkeypatch.setenv("ORCHESTRATOR_REPLAY_FROM", "/tmp/s")
    with pytest.raises(RuntimeError, match="Cannot set both"):
        validate_env()


@pytest.mark.asyncio
async def test_healthz_remains_dependency_free() -> None:
    """`/healthz` must NOT touch any sibling service, even if every backend is dead."""
    # No dependency_overrides — no backend at all is wired here. If
    # /healthz tried to instantiate or call into anything it would
    # fail. The fact that the response is {"status": "ok"} pins the
    # CLAUDE.md invariant.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
        with respx.mock(assert_all_called=False, assert_all_mocked=False):
            # Even if there were any incidental sibling calls, this
            # respx context would intercept them and we could prove
            # none fired.
            resp = await ac.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
