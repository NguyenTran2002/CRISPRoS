"""Orchestrator service — Stage 6.

`POST /query` runs the 7-phase pipeline (`services.orchestrator.pipeline.run_pipeline`)
and returns one of three §7 response shapes (TherapyProposal, Refusal,
InternalError), discriminated by `kind`.

On every request the service fires fire-and-forget warm-up pings against
all four backend services (subsystems / tools-deterministic / tools-ml /
llm-gateway) per the "Cold-start mitigation strategy" locked in CLAUDE.md.
Those tasks are non-blocking — the main pipeline may already be on its
way when wake-ups complete, which is fine because services initialize
lazily on first business request anyway.

The endpoint depends on a `JSONChatBackend` via FastAPI's dependency
injection so tests can substitute a `ScriptedChatBackend`.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import structlog
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

import shared.characterization_tools  # noqa: F401 -- side-effect: registers Phase-3 characterization remote stubs
import shared.design_tools  # noqa: F401 -- side-effect: registers Phase-5 design remote stubs
import shared.resolution_tools  # noqa: F401 -- side-effect: registers Phase-2 resolution remote stubs
import shared.subsystem_tools  # noqa: F401 -- side-effect: registers Phase-4/6 subsystem wrapper tools
import shared.termination_tools  # noqa: F401 -- side-effect: registers Phase 1-6 termination tools
from shared.agent_backend import GatewayChatBackend, JSONChatBackend
from shared.http_client import aclose_http_client, get_http_client
from shared.logging import configure_logging
from shared.trace import (
    Recorder,
    Replayer,
    record_dir_from_env,
    replay_dir_from_env,
    reset_active_recorder,
    reset_active_replayer,
    reset_event_emitter,
    set_active_recorder,
    set_active_replayer,
    set_event_emitter,
    validate_env,
)

from chat_agent import respond as chat_respond
from chat_tools import (
    get_full_citations as chat_get_full_citations,
    get_strategy_detail as chat_get_strategy_detail,
    reset_replay_override,
    set_replay_override,
)
from citation_render import get_brief_doc
from pipeline import run_pipeline
from response_assembly import assemble_response
from session_store import SessionStore, get_session_store
from shared.schemas.chat import ChatRequest, ChatResponse

configure_logging()

# Fails the app fast if both ORCHESTRATOR_RECORD_DIR and
# ORCHESTRATOR_REPLAY_FROM are set (mutually exclusive modes). The same
# check fires per-request inside `query()` so a test that flips the env
# vars after import still sees the validation error.
validate_env()

_logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Cold-start wake-up
# ---------------------------------------------------------------------------

# Default targets match `docker-compose.yml` service names (the production
# topology). Cloud Run overrides each via env var so the orchestrator can
# point at deployed sibling URLs without code changes.
_DEFAULT_WAKE_TARGETS: list[str] = [
    os.environ.get("SUBSYSTEMS_URL", "http://subsystems:8001") + "/healthz",
    os.environ.get("TOOLS_DETERMINISTIC_URL", "http://tools-deterministic:8002") + "/healthz",
    os.environ.get("TOOLS_ML_URL", "http://tools-ml:8003") + "/healthz",
    os.environ.get("LLM_GATEWAY_URL", "http://llm-gateway:8004") + "/healthz",
]


async def _safe_get(client: httpx.AsyncClient, url: str) -> None:
    """One warm-up GET. Errors swallowed — wake-up is best-effort."""
    try:
        await client.get(url, timeout=5.0)
    except (httpx.HTTPError, httpx.RequestError, asyncio.TimeoutError):
        # Best-effort warm-up; downstream cold start is acceptable per
        # CLAUDE.md "Cold-start mitigation strategy" (pipeline is
        # 60-180s end-to-end regardless).
        pass


async def _warm_backends(targets: list[str] | None = None) -> None:
    """Fire-and-forget warm-up pings to all backend services.

    Returns when the last warm-up completes; the caller spawns this
    inside `asyncio.create_task` so the main pipeline does not wait.
    Failures are absorbed individually by `_safe_get`.
    """
    client = get_http_client()
    urls = targets if targets is not None else _DEFAULT_WAKE_TARGETS
    await asyncio.gather(
        *(_safe_get(client, url) for url in urls), return_exceptions=True
    )


# ---------------------------------------------------------------------------
# Backend dependency
# ---------------------------------------------------------------------------

# Module-level singleton — instantiated in lifespan, served via `get_backend`.
_BACKEND: JSONChatBackend | None = None


def get_backend() -> JSONChatBackend:
    """FastAPI dependency that yields the orchestrator's chat backend.

    Tests override this via `app.dependency_overrides[get_backend]` to
    inject a `ScriptedChatBackend` without hitting the gateway.
    """
    if _BACKEND is None:  # pragma: no cover — lifespan always populates
        raise RuntimeError("orchestrator backend not initialized")
    return _BACKEND


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    global _BACKEND
    _BACKEND = GatewayChatBackend()
    try:
        yield
    finally:
        await aclose_http_client()


app = FastAPI(title="CRISPRoS orchestrator", version="0.1.0", lifespan=lifespan)


# CORS — the Vite dev server runs at http://localhost:5173 (mapped by the
# `frontend` compose service). The browser hits the orchestrator at host
# port 8080 directly; without CORS the preflight on /chat/stream fails.
# We allow_origins=["*"] for v1 demo — there's no auth surface to protect.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=False,
)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


class QueryRequest(BaseModel):
    """Body for `POST /query`."""

    query: str = Field(min_length=1, description="The user's CRISPR therapy question.")
    session_id: str | None = Field(
        default=None,
        description=(
            "Optional caller-provided session id. When omitted, a fresh "
            "UUID4 hex is generated server-side."
        ),
    )


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    """Dependency-free liveness probe.

    CLAUDE.md "Healthz endpoint discipline": no DB, no model load, no
    external API calls. The cold-start wake strategy pings this on
    every sibling service, so any work done here becomes a self-
    inflicted cold-start tax.
    """
    return {"status": "ok"}


@app.post("/query")
async def query(
    req: QueryRequest,
    backend: JSONChatBackend = Depends(get_backend),
) -> dict:
    """Run the 7-phase pipeline against `req.query`.

    Returns one of TherapyProposal / Refusal / InternalError, serialized
    as a JSON object with `kind` as the discriminator. We return the
    dict directly (rather than typing the return as the discriminated
    union) because FastAPI's OpenAPI rendering of discriminated unions
    requires extra plumbing the v1 schema does not need; callers branch
    on `kind` and the server-side `assemble_response` enforces the
    contract.
    """
    session_id = req.session_id or f"sess-{uuid.uuid4().hex[:12]}"
    # Fire-and-forget — does NOT block the response.
    asyncio.create_task(_warm_backends())
    bound = _logger.bind(session_id=session_id)
    bound.info("query_received", query_len=len(req.query))

    # --- Record/replay binding (per-request, ContextVar-scoped) --------
    # Recorder + Replayer are mutually exclusive (validate_env enforces at
    # startup AND per-request); at most one of these tokens is set on any
    # given request. Env vars are re-read per request so tests can flip
    # them with monkeypatch.setenv without restarting the app.
    validate_env()
    record_dir = record_dir_from_env()
    replay_from = replay_dir_from_env()
    rec_token = rep_token = None
    recorder: Recorder | None = None
    if record_dir is not None:
        recorder = Recorder(record_dir, query=req.query)
        rec_token = set_active_recorder(recorder)
        bound.info(
            "record_session_started",
            session_dir=str(recorder.session_dir),
        )
    elif replay_from is not None:
        replayer = Replayer(replay_from)
        rep_token = set_active_replayer(replayer)
        bound.info(
            "replay_session_loaded",
            session_dir=str(replayer.session_dir),
            event_count=len(replayer.events),
        )

    try:
        context = await run_pipeline(req.query, session_id, backend)
        response = assemble_response(context, req.query)
        bound.info("query_complete", kind=response.kind)
        payload = response.model_dump()
        if recorder is not None:
            recorder.finalize(final_response=payload)
        return payload
    finally:
        if rec_token is not None:
            reset_active_recorder(rec_token)
        if rep_token is not None:
            reset_active_replayer(rep_token)


# ---------------------------------------------------------------------------
# /chat — Flavor 2 conversational backend
# ---------------------------------------------------------------------------


def get_chat_session_store() -> SessionStore:
    """FastAPI dependency that yields the orchestrator's chat session store.

    Tests override via `app.dependency_overrides[get_chat_session_store]`.
    """
    return get_session_store()


@app.post("/chat")
async def chat(
    req: ChatRequest,
    backend: JSONChatBackend = Depends(get_backend),
    store: SessionStore = Depends(get_chat_session_store),
) -> dict:
    """Conversational front-end on top of the 7-phase pipeline.

    The chat agent decides whether the user's question needs the full
    design pipeline (`invoke_design_pipeline`), a direct subsystem
    query (educational / comparison), an entity lookup, or a polite
    refusal. Conversation history is per-session-id (in-memory).

    Returns ChatResponse (session_id, text prose reply, tool_calls
    audit list, optional ChatPipelineSummary when the design pipeline
    ran this turn).
    """
    session_id = req.session_id or SessionStore.new_session_id()
    # Same fire-and-forget warm-up posture as /query — if the chat agent
    # ends up calling invoke_design_pipeline this turn, the backends are
    # already warm by the time the dispatch lands.
    asyncio.create_task(_warm_backends())
    bound = _logger.bind(session_id=session_id, endpoint="chat")
    bound.info("chat_received", msg_len=len(req.message))

    history = await store.load_history(session_id)
    replay_token = None
    if req.replay_session_dir is not None:
        replay_token = set_replay_override(req.replay_session_dir)
        bound.info("chat_replay_override_set", path=req.replay_session_dir)
    try:
        agent_response = await chat_respond(
            user_message=req.message,
            history=history,
            session_id=session_id,
            backend=backend,
            store=store,
        )
    finally:
        if replay_token is not None:
            reset_replay_override(replay_token)
    response = ChatResponse(
        session_id=session_id,
        text=agent_response.text,
        tool_calls=agent_response.tool_calls,
        pipeline_summary=agent_response.pipeline_summary,
    )
    bound.info(
        "chat_complete",
        text_len=len(response.text),
        tool_calls=len(response.tool_calls),
        pipeline_invoked=response.pipeline_summary is not None,
    )
    return response.model_dump(mode="json")


# ---------------------------------------------------------------------------
# /chat/stream — SSE companion to /chat
# ---------------------------------------------------------------------------
#
# Same ChatRequest body + same chat-agent loop, but the response is a
# text/event-stream that surfaces pipeline + chat-agent events live.
# /chat stays as the non-streaming JSON endpoint for eval scripts +
# back-compat. The two endpoints share chat_respond() — the SSE side-
# channel is a ContextVar emitter installed before launching the agent
# task so pipeline._trace() and chat_agent emit through it transparently.


@app.post("/chat/stream")
async def chat_stream(
    req: ChatRequest,
    backend: JSONChatBackend = Depends(get_backend),
    store: SessionStore = Depends(get_chat_session_store),
) -> StreamingResponse:
    session_id = req.session_id or SessionStore.new_session_id()
    asyncio.create_task(_warm_backends())
    bound = _logger.bind(session_id=session_id, endpoint="chat_stream")
    bound.info("chat_stream_received", msg_len=len(req.message))

    # asyncio.Queue is the bridge between the chat-agent task (producer)
    # and the SSE generator (consumer). Unbounded for v1 — pipeline emits
    # ~60 events on a full run; replay emits ~20; both well under any
    # reasonable cap.
    queue: asyncio.Queue[tuple[str | None, dict | None]] = asyncio.Queue()

    def _emit(event_type: str, payload: dict) -> None:
        """Sync emitter — pipeline._trace and chat_agent call this.

        put_nowait is safe because the queue is unbounded; we never block
        the producer.
        """
        try:
            queue.put_nowait((event_type, payload))
        except asyncio.QueueFull:  # pragma: no cover — defensive (unbounded)
            pass

    async def _run_agent() -> None:
        history = await store.load_history(session_id)
        replay_token = None
        if req.replay_session_dir is not None:
            replay_token = set_replay_override(req.replay_session_dir)
            bound.info("chat_stream_replay_override_set", path=req.replay_session_dir)
        try:
            agent_response = await chat_respond(
                user_message=req.message,
                history=history,
                session_id=session_id,
                backend=backend,
                store=store,
            )
            final_response = ChatResponse(
                session_id=session_id,
                text=agent_response.text,
                tool_calls=agent_response.tool_calls,
                pipeline_summary=agent_response.pipeline_summary,
            )
            _emit("chat_complete", final_response.model_dump(mode="json"))
        except Exception as exc:  # pragma: no cover — defensive
            bound.exception("chat_stream_error")
            _emit(
                "chat_error",
                {"error": f"{type(exc).__name__}: {exc}"},
            )
        finally:
            if replay_token is not None:
                reset_replay_override(replay_token)
            # Sentinel: tells the SSE generator the producer is done.
            await queue.put((None, None))

    async def _sse_generator() -> AsyncIterator[bytes]:
        # Install the emitter on THIS asyncio task's context BEFORE the
        # child agent task is created — create_task snapshots context
        # at creation, so the child inherits the emitter.
        emit_token = set_event_emitter(_emit)
        try:
            agent_task = asyncio.create_task(_run_agent())
            try:
                while True:
                    event_type, payload = await queue.get()
                    if event_type is None:
                        break
                    frame = {"event": event_type, **(payload or {})}
                    yield f"data: {json.dumps(frame, default=str)}\n\n".encode("utf-8")
                yield b"data: [DONE]\n\n"
            finally:
                # Ensure the agent task completes (it should already be done
                # by the time the sentinel fires, but defensive).
                if not agent_task.done():
                    agent_task.cancel()
                    try:
                        await agent_task
                    except (asyncio.CancelledError, Exception):  # pragma: no cover
                        pass
        finally:
            reset_event_emitter(emit_token)
        bound.info("chat_stream_complete")

    return StreamingResponse(
        _sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            # nginx / Cloud Run buffer responses by default; the magic
            # X-Accel-Buffering: no header disables that for SSE.
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# /replay/{case_id} + /admin/session-state — cached demo-chip plumbing
# ---------------------------------------------------------------------------
#
# Chip-click flow: the frontend fetches a cached SSE event sequence from
# /replay/{case_id} instead of hitting /chat/stream live. To make typed
# follow-ups (e.g. "list citations") work after a cached chip turn, the
# /replay handler ALSO re-hydrates the in-memory SessionStore from a
# sibling `session_state.json` cache file. That snapshot is captured at
# record time via /admin/session-state/{session_id} (below).
#
# The cache pair lives at:
#   data/chat_recordings_canonical/case-<id>-via-chat/
#     ├── sse_events.json     # frame array for frontend replay
#     └── session_state.json  # {history, proposal} for backend seeding
# Both gitignored; both regenerated together by scripts/record_chat_sse.py.

_REPLAY_CHIP_IDS: frozenset[str] = frozenset("abcdefghi")
_REPLAY_ROOT = Path("/data/chat_recordings_canonical")


@app.get("/admin/session-state/{session_id}")
async def get_session_state(
    session_id: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """Dump the SessionStore entry for `session_id` as JSON.

    Used by `scripts/record_chat_sse.py` to capture the chat history +
    cached proposal AFTER a chip recording so /replay can re-hydrate it
    for typed follow-ups. Returns 404 if the session has neither history
    nor a cached proposal.
    """
    history = await store.load_history(session_id)
    proposal = await store.get_proposal(session_id)
    if not history and proposal is None:
        raise HTTPException(status_code=404, detail="session not found")
    return JSONResponse(
        {
            "history": [m.model_dump(mode="json") for m in history],
            "proposal": proposal,
        }
    )


def _rewrite_session_id(events: list[dict], new_session_id: str) -> list[dict]:
    """Replace any `session_id` field on each cached event with `new_session_id`.

    Only `chat_turn_start`, `chat_turn_complete`, and `chat_complete` carry
    this field on the wire today, but we rewrite by presence rather than
    by event name so future event additions inherit the contract without
    code changes here.
    """
    out: list[dict] = []
    for evt in events:
        if isinstance(evt, dict) and "session_id" in evt:
            out.append({**evt, "session_id": new_session_id})
        else:
            out.append(evt)
    return out


@app.get("/replay/{case_id}")
async def replay_events(
    case_id: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """Return the cached SSE event array for a canonical chip, after
    seeding the backend SessionStore so typed follow-ups have context.

    Whitelisted to chips a-h. Returns 404 if the case id is unknown OR
    the SSE cache file is missing. A missing `session_state.json` is
    tolerated (logged as a warning) — the events are still served, but
    follow-ups will see an empty session like before.
    """
    if case_id not in _REPLAY_CHIP_IDS:
        raise HTTPException(status_code=404, detail="unknown case")
    case_dir = _REPLAY_ROOT / f"case-{case_id}-via-chat"
    sse_path = case_dir / "sse_events.json"
    if not sse_path.is_file():
        raise HTTPException(status_code=404, detail="cache not present")
    try:
        events = json.loads(sse_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        _logger.exception("replay_read_failed", case_id=case_id)
        raise HTTPException(status_code=500, detail=f"cache unreadable: {exc}") from exc

    # Mint a fresh per-click session_id so concurrent demo viewers don't
    # collide on each other's state. The fresh id is rewritten into every
    # event that carries `session_id` so the frontend ends up tracking it.
    fresh_session_id = SessionStore.new_session_id()

    state_path = case_dir / "session_state.json"
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text())
            history_raw = state.get("history", [])
            proposal = state.get("proposal")
            from shared.llm_client import GatewayMessage  # local: avoid import cycle at module load

            history = [GatewayMessage(**m) for m in history_raw]
            await store.save_history(fresh_session_id, history)
            if proposal is not None:
                await store.cache_proposal(fresh_session_id, proposal)
            _logger.info(
                "replay_session_seeded",
                case_id=case_id,
                session_id=fresh_session_id,
                history_len=len(history),
                has_proposal=proposal is not None,
            )
        except (OSError, json.JSONDecodeError, Exception) as exc:
            _logger.warning(
                "replay_session_seed_failed",
                case_id=case_id,
                error=f"{type(exc).__name__}: {exc}",
            )
    else:
        _logger.warning(
            "replay_session_state_missing",
            case_id=case_id,
            hint="re-run scripts/record_chat_sse.py to capture session_state.json",
        )

    return JSONResponse(_rewrite_session_id(events, fresh_session_id))


# ---------------------------------------------------------------------------
# /session/{sid}/... — deterministic drill-down endpoints for the chat UI
# ---------------------------------------------------------------------------
#
# The chat UI renders a "control panel" of buttons under every assistant
# message whose turn included a pipeline run. Clicking a button opens a
# modal populated by one of these GET endpoints — no LLM in the loop, no
# Kimi sampling variance, no extra cost. The data comes from the same
# in-process SessionStore + brief corpus singleton the chat agent's
# `get_full_citations` / `get_strategy_detail` tools already read; we
# just expose them on the HTTP surface so the frontend can call them
# directly without going through `chat_respond`.


@app.get("/session/{session_id}/citations")
async def session_citations(
    session_id: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """Full hydrated citation list for the session's cached proposal.

    Returns the same `CitationsList` shape that the chat agent's
    `get_full_citations` tool emits (raw triples + grouped-by-document +
    pre-rendered markdown). 404 when no proposal is cached.
    """
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="no_pipeline_run_for_session")
    result = await chat_get_full_citations(session_id=session_id, store=store)
    return JSONResponse(result.model_dump(mode="json"))


@app.get("/session/{session_id}/strategy/{strategy_kind}")
async def session_strategy_detail(
    session_id: str,
    strategy_kind: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """Full per-strategy block from the session's cached proposal.

    `strategy_kind` is one of {nhej, hdr, base_editing, prime_editing,
    rna_editing}. 404 when no proposal is cached or the strategy isn't
    in the cached proposal's `candidate_strategies` list.
    """
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="no_pipeline_run_for_session")
    result = await chat_get_strategy_detail(
        strategy=strategy_kind, session_id=session_id, store=store
    )
    if not result.available:
        raise HTTPException(
            status_code=404,
            detail=result.note or f"strategy={strategy_kind} not in cached proposal",
        )
    return JSONResponse(result.model_dump(mode="json"))


def _cited_document_ids(proposal: dict) -> list[str]:
    """Extract the unique document_ids cited by the cached proposal.

    Preserves first-seen order so the UI list mirrors the citation walk
    order produced by `_build_citations`.
    """
    citations = proposal.get("citations")
    if not isinstance(citations, list):
        return []
    seen: set[str] = set()
    out: list[str] = []
    for c in citations:
        if not isinstance(c, dict):
            continue
        doc = c.get("document_id")
        if isinstance(doc, str) and doc and doc not in seen:
            seen.add(doc)
            out.append(doc)
    return out


@app.get("/session/{session_id}/source-briefs")
async def session_source_briefs_list(
    session_id: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """List the source briefs the cached proposal drew on.

    Returns one entry per unique cited document_id, each carrying the
    formal bibliographic header + the structured metadata fields
    (title, year, authors, venue, doi, subsystem). The full body of a
    brief is served by the sibling /source-brief/{document_id} route.
    404 when no proposal is cached.
    """
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="no_pipeline_run_for_session")
    docs = []
    for doc_id in _cited_document_ids(proposal):
        brief = get_brief_doc(doc_id)
        if brief is None:
            docs.append(
                {
                    "document_id": doc_id,
                    "formal_header": None,
                    "title": None,
                    "year": None,
                    "authors": [],
                    "venue": None,
                    "doi": None,
                    "subsystem": None,
                    "in_corpus": False,
                }
            )
            continue
        meta = brief.metadata
        docs.append(
            {
                "document_id": doc_id,
                "formal_header": brief.unit_id_index.get("BIB01"),
                "title": meta.source_title,
                "year": meta.source_year,
                "authors": list(meta.source_authors),
                "venue": meta.source_venue,
                "doi": meta.source_doi,
                "subsystem": meta.subsystem.value,
                "in_corpus": True,
            }
        )
    return JSONResponse({"briefs": docs})


@app.get("/session/{session_id}/source-brief/{document_id}")
async def session_source_brief(
    session_id: str,
    document_id: str,
    store: SessionStore = Depends(get_chat_session_store),
) -> JSONResponse:
    """Return one source brief's raw body markdown + structured metadata.

    Access is gated on the cached proposal — the requested document_id
    must appear in the proposal's citation list. This keeps the endpoint
    from doubling as a generic corpus reader (the corpus is licensed
    derivative content; we surface only what the user just saw cited).
    404 when no proposal is cached, when the brief isn't cited, or when
    the brief isn't in the loaded corpus.
    """
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="no_pipeline_run_for_session")
    if document_id not in _cited_document_ids(proposal):
        raise HTTPException(
            status_code=404,
            detail=f"document_id={document_id!r} not cited by cached proposal",
        )
    brief = get_brief_doc(document_id)
    if brief is None:
        raise HTTPException(
            status_code=404,
            detail=f"document_id={document_id!r} not in corpus",
        )
    meta = brief.metadata
    return JSONResponse(
        {
            "document_id": document_id,
            "formal_header": brief.unit_id_index.get("BIB01"),
            "body_markdown": brief.body_markdown,
            "title": meta.source_title,
            "year": meta.source_year,
            "authors": list(meta.source_authors),
            "venue": meta.source_venue,
            "doi": meta.source_doi,
            "subsystem": meta.subsystem.value,
        }
    )
