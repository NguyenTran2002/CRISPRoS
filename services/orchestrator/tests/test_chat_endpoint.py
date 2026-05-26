"""Integration tests for `POST /chat` (Stage 7C Round 4 — Flavor 2 backend).

Uses `httpx.AsyncClient` + `httpx.ASGITransport` against the FastAPI
app, with `ScriptedChatBackend` substituted for the chat agent's LLM
and respx for any subsystem / tools-deterministic / wake-up HTTP
traffic the agent triggers.

These tests cover the agent loop's tool-dispatch routing — they do not
exercise the full 7-phase pipeline (that's `test_query_endpoint.py`).
The `invoke_design_pipeline` integration is exercised in replay mode
end-to-end during the round's acceptance test, not here.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import pytest_asyncio
import respx

import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.agent_backend import ScriptedChatBackend
from shared.llm_client import GatewayResponse, GatewayUsage, ToolCall
from shared.tests import registry_snapshot

from app import _DEFAULT_WAKE_TARGETS, app, get_backend, get_chat_session_store
from session_store import SessionStore


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    with registry_snapshot(clear=False):
        yield


def _usage() -> GatewayUsage:
    return GatewayUsage(
        prompt_tokens=10, completion_tokens=10, total_tokens=20, cost_usd=0.0
    )


def _content(text: str) -> GatewayResponse:
    return GatewayResponse(
        model="test", content=text, reasoning_content="", usage=_usage(), tool_calls=None
    )


def _tool_call(name: str, args: dict[str, Any], call_id: str = "c1") -> GatewayResponse:
    return GatewayResponse(
        model="test",
        content="",
        reasoning_content="",
        usage=_usage(),
        tool_calls=[
            ToolCall(id=call_id, name=name, arguments_json=json.dumps(args))
        ],
    )


@pytest_asyncio.fixture
async def chat_client() -> AsyncIterator[
    "type[ChatClientFactory]"
]:  # pragma: no cover — type-only return
    """Factory: wires a ScriptedChatBackend + a fresh SessionStore into /chat."""

    class _Factory:
        def __call__(
            self, backend: ScriptedChatBackend, store: SessionStore | None = None
        ) -> tuple[httpx.AsyncClient, SessionStore]:
            actual_store = store if store is not None else SessionStore()
            app.dependency_overrides[get_backend] = lambda: backend
            app.dependency_overrides[get_chat_session_store] = lambda: actual_store
            transport = httpx.ASGITransport(app=app)
            return (
                httpx.AsyncClient(transport=transport, base_url="http://test"),
                actual_store,
            )

    factory = _Factory()
    try:
        yield factory  # type: ignore[misc]
    finally:
        app.dependency_overrides.clear()


class ChatClientFactory:  # pragma: no cover — type sentinel
    def __call__(
        self, backend: ScriptedChatBackend, store: SessionStore | None = None
    ) -> tuple[httpx.AsyncClient, SessionStore]:
        raise NotImplementedError


def _mock_wakeups(m: respx.MockRouter) -> None:
    for url in _DEFAULT_WAKE_TARGETS:
        m.get(url).respond(200, json={"status": "ok"})


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chat_creates_new_session_id_when_omitted(
    chat_client: ChatClientFactory,
) -> None:
    backend = ScriptedChatBackend(
        responses=[_content("Base editing converts one base to another.")]
    )
    ac, _ = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        resp = await ac.post("/chat", json={"message": "what is base editing?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"].startswith("sess-")
    assert "base editing" in body["text"].lower()
    assert body["tool_calls"] == []
    assert body["pipeline_summary"] is None


@pytest.mark.asyncio
async def test_chat_follow_up_reuses_session(chat_client: ChatClientFactory) -> None:
    # Turn 1: assistant answers directly. Turn 2: assistant answers directly,
    # but we will assert the backend received the prior-turn messages in
    # context.
    backend = ScriptedChatBackend(
        responses=[
            _content("Base editing converts a single base."),
            _content("Yes, ABE8e converts A to G."),
        ]
    )
    ac, store = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        r1 = await ac.post("/chat", json={"message": "what is base editing?"})
        sid = r1.json()["session_id"]
        r2 = await ac.post(
            "/chat",
            json={"message": "does ABE8e edit A to G?", "session_id": sid},
        )
    assert r2.status_code == 200
    # The second call's messages must include both prior turns.
    second_call_messages = backend.calls[1]["messages"]
    contents = [m.content for m in second_call_messages]
    assert any("base editing" in c.lower() for c in contents)
    assert any("ABE8e" in c for c in contents)
    # Session store has the persisted history.
    persisted = await store.load_history(sid)
    assert len(persisted) >= 3  # user + assistant + user (at minimum)


@pytest.mark.asyncio
async def test_chat_routes_educational_to_subsystem(
    chat_client: ChatClientFactory,
) -> None:
    backend = ScriptedChatBackend(
        responses=[
            _tool_call("query_strategy_taxonomy", {"question": "what is base editing?"}),
            _content(
                "Base editing uses a deaminase fused to Cas9 nickase to convert one "
                "base to another at a target position (komor-2016)."
            ),
        ]
    )
    ac, _ = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        m.post("http://subsystems:8001/strategy-taxonomy").respond(
            200,
            json={
                "answer": "Base editing is a deaminase strategy.",
                "citations": [{"document_id": "komor-2016", "unit_id": "AC01"}],
            },
        )
        resp = await ac.post("/chat", json={"message": "what is base editing?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["tool_calls"][0]["name"] == "query_strategy_taxonomy"
    assert body["tool_calls"][0]["ok"] is True
    assert "deaminase" in body["text"].lower()
    assert body["pipeline_summary"] is None


@pytest.mark.asyncio
async def test_chat_out_of_scope_refusal_no_tool_calls(
    chat_client: ChatClientFactory,
) -> None:
    refusal_text = (
        "Embryo enhancement is out of scope — CRISPRoS focuses on monogenic "
        "therapeutic editing. For germline-policy reading, try the WHO ACHRE "
        "report or the 2021 Nuffield Council brief."
    )
    backend = ScriptedChatBackend(responses=[_content(refusal_text)])
    ac, _ = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        resp = await ac.post(
            "/chat",
            json={"message": "can I CRISPR my embryo for higher intelligence?"},
        )
    body = resp.json()
    assert resp.status_code == 200
    assert body["tool_calls"] == []
    assert "out of scope" in body["text"].lower()


@pytest.mark.asyncio
async def test_chat_routes_entity_lookup_to_resolve_entity(
    chat_client: ChatClientFactory,
) -> None:
    backend = ScriptedChatBackend(
        responses=[
            _tool_call("resolve_entity", {"query": "HBB", "kind": "gene"}),
            _content("HBB resolves to Entrez 3043 on chromosome 11."),
        ]
    )
    ac, _ = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        m.post("http://tools-deterministic:8002/tools/lookup_gene").respond(
            200, json={"symbol": "HBB", "entrez_id": "3043", "chromosome": "11"}
        )
        resp = await ac.post("/chat", json={"message": "what is HBB?"})
    body = resp.json()
    assert resp.status_code == 200
    assert body["tool_calls"][0]["name"] == "resolve_entity"
    assert "3043" in body["text"] or "11" in body["text"]


@pytest.mark.asyncio
async def test_chat_drilldown_uses_cached_proposal(
    chat_client: ChatClientFactory,
) -> None:
    # Pre-seed a session with a cached proposal so get_strategy_detail
    # has data to return without invoking the full pipeline.
    store = SessionStore()
    seeded_proposal = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {
                "strategy": "hdr",
                "cas_variant": "SpCas9",
                "candidate_guides": [{"spacer": "AAAA", "pam": "NGG"}],
                "delivery_assessment": None,
                "clinical_pipeline_assessment": None,
                "comparative_ranking_rationale": "HDR is the leader",
                "notes": None,
                "failed": False,
                "failure_reason": None,
            }
        ],
        "citations": [],
    }
    await store.cache_proposal("sess-existing", seeded_proposal)

    backend = ScriptedChatBackend(
        responses=[
            _tool_call("get_strategy_detail", {"strategy": "hdr"}),
            _content("The HDR plan uses SpCas9 with spacer AAAA (NGG PAM)."),
        ]
    )
    ac, _ = chat_client(backend, store=store)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        resp = await ac.post(
            "/chat",
            json={
                "message": "tell me more about the HDR strategy",
                "session_id": "sess-existing",
            },
        )
    body = resp.json()
    assert resp.status_code == 200
    assert body["tool_calls"][0]["name"] == "get_strategy_detail"
    assert body["tool_calls"][0]["ok"] is True


@pytest.mark.asyncio
async def test_chat_iteration_cap_hit_returns_graceful_fallback(
    chat_client: ChatClientFactory,
) -> None:
    # Backend keeps emitting tool calls; we mock the subsystem so each call
    # succeeds, but the loop will hit MAX_ITERATIONS (8) without ever
    # emitting prose content.
    from chat_agent import MAX_ITERATIONS

    backend = ScriptedChatBackend(
        responses=[
            _tool_call("query_strategy_taxonomy", {"question": f"q{i}"}, f"c{i}")
            for i in range(MAX_ITERATIONS + 2)
        ]
    )
    ac, _ = chat_client(backend)
    async with ac, respx.mock(
        assert_all_called=False, assert_all_mocked=False
    ) as m:
        _mock_wakeups(m)
        m.post("http://subsystems:8001/strategy-taxonomy").respond(
            200, json={"answer": "..."}
        )
        resp = await ac.post("/chat", json={"message": "loop forever"})
    body = resp.json()
    assert resp.status_code == 200
    assert "loop limit" in body["text"].lower() or "iteration cap" in body["text"].lower()
    assert len(body["tool_calls"]) == MAX_ITERATIONS
