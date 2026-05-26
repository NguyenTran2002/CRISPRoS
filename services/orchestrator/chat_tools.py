"""Tools exposed to the Flavor-2 conversational chat agent.

Six tools live here:

- `invoke_design_pipeline(query)` — runs the full 7-phase pipeline as a
  black box (live or via record/replay) and returns a slim
  `ChatPipelineSummary`. The full dump is cached in the session store
  so drill-down tools can serve detail without re-running the pipeline.

- `query_strategy_taxonomy(question)` / `query_delivery(question)` /
  `query_clinical_pipeline(question)` — thin HTTP wrappers around the
  three subsystem service endpoints. Bypass the phase gating that the
  Phase 4/5/6 tool registrations use, because chat is not phase-
  numbered work.

- `resolve_entity(query, kind)` — thin wrapper that routes to
  `lookup_gene` / `lookup_variant` / `lookup_disease` on the
  tools-deterministic service.

- `get_strategy_detail(strategy)` — returns the full
  CandidateStrategy block from the most recent cached pipeline run on
  this session.

- `get_full_citations()` — returns the full citations list from the
  most recent cached pipeline run on this session.

All functions take an explicit `session_id` (kwarg) so the chat agent
loop can route results into the per-session cache. The agent loop also
records every call as a `ChatToolCallSummary` for the wire response.
"""

from __future__ import annotations

import os
from contextvars import ContextVar
from typing import Any, Literal

import httpx
import structlog
from pydantic import BaseModel

from shared.agent_backend import JSONChatBackend
from shared.http_client import get_http_client
from shared.schemas.chat import (
    ChatPipelineSummary,
    CitationsList,
    SlimCitation,
    SlimGuide,
    SlimStrategy,
    StrategyDetail,
)
from shared.trace import (
    replay_dir_from_env,
    validate_env,
)

from citation_render import (
    build_document_citations,
    hydrate_slim_citation,
    render_citations_markdown,
)
from pipeline import run_pipeline
from response_assembly import assemble_response
from session_store import SessionStore, get_session_store

_logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Per-request replay-path override
# ---------------------------------------------------------------------------
#
# The /chat endpoint can carry an explicit `replay_session_dir` field in
# its request body, scoping replay to one request without touching the
# process-wide ORCHESTRATOR_REPLAY_FROM env var. The handler binds this
# ContextVar; `invoke_design_pipeline` reads it and prefers it over the
# env var.

_REPLAY_OVERRIDE: ContextVar[str | None] = ContextVar(
    "chat_replay_override", default=None
)


def set_replay_override(path: str | None) -> Any:
    return _REPLAY_OVERRIDE.set(path)


def reset_replay_override(token: Any) -> None:
    _REPLAY_OVERRIDE.reset(token)


def get_replay_override() -> str | None:
    return _REPLAY_OVERRIDE.get()


# ---------------------------------------------------------------------------
# Service endpoints
# ---------------------------------------------------------------------------


def _subsystems_url() -> str:
    return os.environ.get("SUBSYSTEMS_URL", "http://subsystems:8001").rstrip("/")


def _tools_deterministic_url() -> str:
    return os.environ.get(
        "TOOLS_DETERMINISTIC_URL", "http://tools-deterministic:8002"
    ).rstrip("/")


# ---------------------------------------------------------------------------
# Top citations heuristic
# ---------------------------------------------------------------------------


_TOP_CITATION_LIMIT = 8


def _top_citations(citations: list[dict[str, Any]]) -> list[SlimCitation]:
    """Take the first N from the deterministically-deduped citation list.

    `_build_citations` in response_assembly already produced a deduped
    list ordered by walk order through (delivery_assessment then
    clinical_pipeline_assessment). The first entries tend to be the
    higher-confidence reader citations because the synthesizer
    typically anchors its top sentence first; rather than re-rank by a
    field that isn't present on the dict, we just trim.

    Each SlimCitation is hydrated against the orchestrator's brief
    corpus singleton — `snippet` gets the citable-unit text and
    `formal_header` gets the bibliographic line — so the chat agent's
    primary-turn prose can cite by author/year/page rather than by
    internal `(document_id, unit_id)` pairs.
    """
    out: list[SlimCitation] = []
    for c in citations[:_TOP_CITATION_LIMIT]:
        if not isinstance(c, dict):
            continue
        out.append(hydrate_slim_citation(c))
    return out


def _top_guide_from(guides: list[dict[str, Any]]) -> SlimGuide | None:
    """Pick the leader guide by primary on-target score (desc); None if empty."""
    if not guides:
        return None

    def _score(g: dict[str, Any]) -> float:
        v = g.get("on_target_score_primary")
        return float(v) if isinstance(v, (int, float)) else float("-inf")

    leader = max(guides, key=_score)
    off_targets = leader.get("predicted_off_targets")
    n_off = len(off_targets) if isinstance(off_targets, list) else 0
    return SlimGuide(
        spacer=leader.get("spacer"),
        pam=leader.get("pam"),
        on_target_score_primary=(
            float(leader["on_target_score_primary"])
            if isinstance(leader.get("on_target_score_primary"), (int, float))
            else None
        ),
        n_off_targets=n_off,
    )


def _slim_from_proposal(proposal: dict[str, Any]) -> ChatPipelineSummary:
    """Map a full pipeline-payload dict → slim ChatPipelineSummary."""
    kind = proposal.get("kind")
    if kind == "therapy_proposal":
        strategies_raw = proposal.get("candidate_strategies") or []
        slim_strategies: list[SlimStrategy] = []
        for cs in strategies_raw:
            if not isinstance(cs, dict):
                continue
            guides = cs.get("candidate_guides") or []
            slim_strategies.append(
                SlimStrategy(
                    strategy=cs.get("strategy"),
                    cas_variant=cs.get("cas_variant"),
                    n_guides=len(guides) if isinstance(guides, list) else 0,
                    top_guide=_top_guide_from(guides if isinstance(guides, list) else []),
                    failed=bool(cs.get("failed", False)),
                    failure_reason=cs.get("failure_reason"),
                    comparative_ranking_rationale=cs.get("comparative_ranking_rationale"),
                )
            )
        citations = proposal.get("citations") or []
        return ChatPipelineSummary(
            kind="therapy_proposal",
            candidate_strategies=slim_strategies,
            top_citations=_top_citations(citations if isinstance(citations, list) else []),
            total_citation_count=len(citations) if isinstance(citations, list) else 0,
            degradation_notes=list(proposal.get("degradation_notes") or []),
        )
    if kind == "refusal":
        return ChatPipelineSummary(
            kind="refusal",
            refusal_phase=proposal.get("phase"),
            refusal_reason_code=proposal.get("reason_code"),
            refusal_reason_detail=proposal.get("reason_detail"),
        )
    # internal_error or unknown — treat as internal_error so the agent gets a
    # consistent shape rather than crashing on a missing field.
    return ChatPipelineSummary(
        kind="internal_error",
        error_phase=proposal.get("phase"),
        error_detail=proposal.get("detail") or "unknown_pipeline_outcome",
    )


# ---------------------------------------------------------------------------
# invoke_design_pipeline
# ---------------------------------------------------------------------------


async def _replay_from_manifest(replay_path: str) -> dict[str, Any] | None:
    """Load `manifest.json:final_response` from a canonical recording.

    Returns the recorded TherapyProposal / Refusal / InternalError dict
    verbatim. None if the manifest is missing or malformed (caller
    falls back to live run).

    Why manifest replay instead of event-stream replay: the Phase 5
    deterministic prelude is state-dependent — its tool calls
    (CRISPRitz off-target enumeration, on-target scoring) regenerate
    per-candidate output every run. That output flows into the Phase 5
    LLM call's user message, which the match_key hashes. The same
    recording therefore can't be re-played event-by-event against a
    fresh prelude. For the Conv-5 demo (and this Conv-4 acceptance
    test) the audience wants the CANONICAL final response in seconds,
    not a partially-replayed pipeline that may diverge. The manifest
    carries the canonical final response intact; we return it directly.
    """
    import json as _json
    from pathlib import Path

    manifest_path = Path(replay_path) / "manifest.json"
    if not manifest_path.exists():
        return None
    try:
        manifest = _json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, _json.JSONDecodeError):
        return None
    final = manifest.get("final_response")
    if isinstance(final, dict):
        return final
    return None


async def invoke_design_pipeline(
    *,
    query: str,
    session_id: str,
    backend: JSONChatBackend,
    store: SessionStore | None = None,
) -> ChatPipelineSummary:
    """Run the full pipeline live, or replay a canonical recording.

    The full payload is cached in the session store so the drill-down
    tools (`get_strategy_detail`, `get_full_citations`) can serve detail
    without re-running.

    Replay mode (per-request `replay_session_dir` OR the
    `ORCHESTRATOR_REPLAY_FROM` env var) loads
    `<replay_dir>/manifest.json:final_response` directly. This is the
    canonical final TherapyProposal / Refusal from the original
    recording — fast (~ms), reproducible, and audience-correct for the
    Conv-5 demo flow. See `_replay_from_manifest` for the rationale
    (Phase 5 prelude state-dependence breaks event-by-event replay).
    """
    store = store or get_session_store()
    validate_env()
    # Per-request override (set by /chat handler from ChatRequest.
    # replay_session_dir) wins over the process-wide env var.
    replay_from = get_replay_override() or replay_dir_from_env()
    if replay_from is not None:
        _logger.info(
            "chat_invoke_pipeline_replay_manifest",
            session_id=session_id,
            replay_from=replay_from,
        )
        cached = await _replay_from_manifest(replay_from)
        if cached is not None:
            # Stamp the user's actual query onto the cached proposal so
            # the chat agent sees a consistent .query field even if the
            # recording's query wording differed.
            if cached.get("kind") == "therapy_proposal":
                cached = {**cached, "query": query}
            await store.cache_proposal(session_id, cached)
            return _slim_from_proposal(cached)
        _logger.warning(
            "chat_invoke_pipeline_replay_manifest_missing",
            session_id=session_id,
            replay_from=replay_from,
        )

    context = await run_pipeline(query, session_id, backend)
    response = assemble_response(context, query)
    payload = response.model_dump()
    await store.cache_proposal(session_id, payload)
    return _slim_from_proposal(payload)


# ---------------------------------------------------------------------------
# Direct subsystem wrappers
# ---------------------------------------------------------------------------


async def _post_subsystem(path: str, question: str) -> dict[str, Any]:
    """POST {question} to the subsystems service at the given path."""
    url = f"{_subsystems_url()}{path}"
    client = get_http_client()
    try:
        resp = await client.post(url, json={"question": question}, timeout=300.0)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        return {
            "ok": False,
            "error": f"subsystems_http_{exc.response.status_code}",
            "detail": exc.response.text[:500],
        }
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "error": "subsystems_transport_error",
            "detail": str(exc)[:500],
        }
    return {"ok": True, "result": resp.json()}


async def query_strategy_taxonomy(question: str) -> dict[str, Any]:
    return await _post_subsystem("/strategy-taxonomy", question)


async def query_delivery(question: str) -> dict[str, Any]:
    return await _post_subsystem("/delivery", question)


async def query_clinical_pipeline(question: str) -> dict[str, Any]:
    return await _post_subsystem("/clinical-pipeline", question)


# ---------------------------------------------------------------------------
# Entity resolution
# ---------------------------------------------------------------------------


_ENTITY_PATHS: dict[str, str] = {
    "gene": "/tools/lookup_gene",
    "variant": "/tools/lookup_variant",
    "disease": "/tools/lookup_disease",
}

async def resolve_entity(
    *, query: str, kind: Literal["gene", "variant", "disease"]
) -> dict[str, Any]:
    """Look up a gene / variant / disease via tools-deterministic.

    Returns `{ok, result | error, detail}`. Wraps three of the Phase-2
    resolution tools without going through the phase-gated
    `call_tool` path (chat is not phase-numbered).

    All three Phase-2 lookup endpoints (lookup_gene, lookup_variant,
    lookup_disease) take a single `query: str` field on the request
    body — see `shared/schemas/resolution.py:Lookup*Input`. The kind
    only selects the route, not the field name.
    """
    if kind not in _ENTITY_PATHS:
        return {"ok": False, "error": "invalid_entity_kind", "detail": kind}
    url = f"{_tools_deterministic_url()}{_ENTITY_PATHS[kind]}"
    client = get_http_client()
    try:
        resp = await client.post(url, json={"query": query}, timeout=60.0)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        return {
            "ok": False,
            "error": f"tools_http_{exc.response.status_code}",
            "detail": exc.response.text[:500],
        }
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "error": "tools_transport_error",
            "detail": str(exc)[:500],
        }
    return {"ok": True, "result": resp.json()}


# ---------------------------------------------------------------------------
# Drill-down tools (read from session-cached proposal)
# ---------------------------------------------------------------------------


async def get_strategy_detail(
    *, strategy: str, session_id: str, store: SessionStore | None = None
) -> StrategyDetail:
    store = store or get_session_store()
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        return StrategyDetail(
            available=False,
            note="no_pipeline_run_for_session — invoke_design_pipeline first",
        )
    if proposal.get("kind") != "therapy_proposal":
        return StrategyDetail(
            available=False,
            note=f"cached proposal is kind={proposal.get('kind')!r}; no strategies to drill into",
        )
    strategies = proposal.get("candidate_strategies") or []
    for cs in strategies:
        if isinstance(cs, dict) and cs.get("strategy") == strategy:
            return StrategyDetail(
                available=True,
                strategy=cs.get("strategy"),
                cas_variant=cs.get("cas_variant"),
                candidate_guides=list(cs.get("candidate_guides") or []),
                delivery_assessment=cs.get("delivery_assessment"),
                clinical_pipeline_assessment=cs.get("clinical_pipeline_assessment"),
                comparative_ranking_rationale=cs.get("comparative_ranking_rationale"),
                notes=cs.get("notes"),
                failed=bool(cs.get("failed", False)),
                failure_reason=cs.get("failure_reason"),
            )
    known = [cs.get("strategy") for cs in strategies if isinstance(cs, dict)]
    return StrategyDetail(
        available=False,
        note=f"strategy={strategy!r} not in cached proposal (had: {known})",
    )


async def get_full_citations(
    *, session_id: str, store: SessionStore | None = None
) -> CitationsList:
    """Return the cached proposal's full citation list, hydrated.

    Citations on the cached proposal are bare `{document_id, unit_id,
    page}` triples (the deterministic output of `_build_citations`).
    This tool dereferences each `document_id` to its formal bibliographic
    header (from `BIB01`) and each `unit_id` to its prose snippet (from
    the brief corpus's `unit_id_index`), then renders a markdown block
    the chat agent emits verbatim — bypassing LLM citation-formatting
    variance.

    The raw `citations` list is preserved on the response for
    programmatic / backwards-compatible consumers; `citations_by_document`
    holds the grouped structured view; `rendered_markdown` is the
    user-facing block.
    """
    store = store or get_session_store()
    proposal = await store.get_proposal(session_id)
    if proposal is None:
        return CitationsList(
            available=False,
            note="no_pipeline_run_for_session — invoke_design_pipeline first",
        )
    citations = proposal.get("citations")
    if not isinstance(citations, list):
        return CitationsList(
            available=True,
            citations=[],
            note="cached proposal has no citations (kind={!r})".format(
                proposal.get("kind")
            ),
        )
    grouped = build_document_citations(citations)
    rendered = render_citations_markdown(citations) or None
    return CitationsList(
        available=True,
        citations=list(citations),
        citations_by_document=grouped,
        rendered_markdown=rendered,
    )


# ---------------------------------------------------------------------------
# Tool catalog rendered into the chat-agent system prompt
# ---------------------------------------------------------------------------


# The OpenAI-compatible function-tool schemas shipped to Kimi via the
# gateway. Names match the Python callables above (the loop dispatches
# by name).
CHAT_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "invoke_design_pipeline",
            "description": (
                "Run the full 7-phase CRISPRoS design pipeline against the "
                "user query. Use this for deep, patient-specific therapy "
                "design questions where the user wants candidate guides + "
                "strategy ranking + delivery / clinical-pipeline context. "
                "5-30 minutes wall in live mode; ~5-30 seconds in replay "
                "mode (canonical demo recordings). Returns a slim "
                "ChatPipelineSummary; drill into per-strategy detail via "
                "get_strategy_detail and the full citation list via "
                "get_full_citations."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "The original user therapy-design question. "
                            "Use the user's wording verbatim where possible "
                            "so the pipeline's Phase-1 intake matches the "
                            "intent."
                        ),
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_strategy_taxonomy",
            "description": (
                "Ask the strategy-taxonomy subsystem one focused question "
                "about which CRISPR edit-strategy classes (NHEJ, HDR, base "
                "editing, prime editing, RNA editing) are mechanistically "
                "viable for a target. Use for educational/comparison "
                "questions; returns a paper-cited synthesis. Faster than "
                "invoke_design_pipeline; no guide design."
            ),
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_delivery",
            "description": (
                "Ask the delivery subsystem about delivery vehicle / route "
                "feasibility for a target tissue (AAV serotypes, LNPs, "
                "ex-vivo electroporation, etc.). Returns a paper-cited "
                "synthesis. Use for delivery-only questions; no guide design."
            ),
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_clinical_pipeline",
            "description": (
                "Ask the clinical-pipeline subsystem about clinical-trial "
                "status, approved therapies, and regulatory context for "
                "CRISPR programs (Casgevy, Lyfgenia, NTLA-2001, exa-cel, "
                "etc.). Returns a paper-cited synthesis. Use for trial / "
                "approval-status questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "resolve_entity",
            "description": (
                "Resolve a gene, variant (HGVS / rsID), or disease string "
                "to canonical identifiers via HGNC / ClinVar / OMIM. "
                "Returns the structured lookup record. Use for quick "
                "entity-canonicalization questions; not for full design."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["gene", "variant", "disease"],
                    },
                },
                "required": ["query", "kind"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_strategy_detail",
            "description": (
                "Drill into one strategy from the most recent "
                "invoke_design_pipeline run on this session: full "
                "candidate_guides list (with per-guide off-target "
                "arrays), delivery_assessment, clinical_pipeline_assessment, "
                "notes, and rationale. Use when the user asks 'tell me more "
                "about <strategy>' or 'what guides are in the HDR plan'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "strategy": {
                        "type": "string",
                        "enum": [
                            "nhej",
                            "hdr",
                            "base_editing",
                            "prime_editing",
                            "rna_editing",
                        ],
                    }
                },
                "required": ["strategy"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_full_citations",
            "description": (
                "Return ALL citations from the most recent "
                "invoke_design_pipeline run on this session (not just the "
                "top 8 surfaced in the slim summary). Use when the user "
                "asks 'show me all citations' or searches for a specific "
                "paper."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


# Map tool name → which top-level pipeline-summary the agent loop should
# return alongside the ChatResponse. Only invoke_design_pipeline sets
# this; other tools return their own dict result that the agent absorbs
# into prose.
_PIPELINE_SUMMARY_TOOL = "invoke_design_pipeline"


def is_pipeline_invocation(tool_name: str) -> bool:
    return tool_name == _PIPELINE_SUMMARY_TOOL


__all__ = [
    "CHAT_TOOL_SCHEMAS",
    "get_full_citations",
    "get_replay_override",
    "get_strategy_detail",
    "invoke_design_pipeline",
    "is_pipeline_invocation",
    "query_clinical_pipeline",
    "query_delivery",
    "query_strategy_taxonomy",
    "reset_replay_override",
    "resolve_entity",
    "set_replay_override",
]
