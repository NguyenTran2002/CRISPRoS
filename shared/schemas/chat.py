"""Schemas for the Flavor-2 conversational backend (`/chat` endpoint).

The chat agent is a turn-based conversation manager that calls a small
set of tools (`invoke_design_pipeline`, three direct
`query_*_subsystem` wrappers, `resolve_entity`, `get_strategy_detail`,
`get_full_citations`) and writes prose replies for the user.

`ChatPipelineSummary` is the SLIM shape returned by
`invoke_design_pipeline` as a tool result. The full `TherapyProposal`
lives in the session store; the agent drills in via
`get_strategy_detail` or `get_full_citations` when the user follows up.

`shared/schemas/output.py` (the canonical §7.1 TherapyProposal / Refusal /
InternalError) is intentionally untouched — this module is additive.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from shared.schemas.base import StrategyClass


# ---------------------------------------------------------------------------
# Slim summaries handed back to the chat agent as tool results
# ---------------------------------------------------------------------------


class SlimGuide(BaseModel):
    """Just enough to frame a top-guide sentence in the prose reply."""

    model_config = ConfigDict(extra="forbid")

    spacer: str | None = None
    pam: str | None = None
    on_target_score_primary: float | None = None
    n_off_targets: int = 0


class SlimStrategy(BaseModel):
    """One per-strategy slim summary surfaced to the chat agent.

    `n_guides` is the count; `top_guide` is the leader (highest primary
    on-target score) — kept small so the agent can frame a one-sentence
    description per strategy without bloating context. Full per-guide
    detail is available via `get_strategy_detail`.
    """

    model_config = ConfigDict(extra="forbid")

    strategy: StrategyClass
    cas_variant: str | None = None
    n_guides: int = 0
    top_guide: SlimGuide | None = None
    failed: bool = False
    failure_reason: str | None = None
    comparative_ranking_rationale: str | None = None


class SlimCitation(BaseModel):
    """A single citation entry surfaced to the chat agent.

    Mirrors the dict shape `_build_citations` emits onto
    TherapyProposal.citations, narrowed to the fields the agent prose
    layer actually uses.

    `formal_header` is the human-readable bibliographic line (authors,
    title, journal, year, vol:pages) dereferenced from the brief's
    `BIB01` unit at slim-summary build time. `snippet` is the
    citable-unit text (atomic claim, reader observation, or analyst
    note) dereferenced from the brief's `unit_id_index`. Both are
    populated by the orchestrator's corpus singleton; absent if the
    corpus lookup misses (the agent treats them as advisory).
    """

    model_config = ConfigDict(extra="forbid")

    document_id: str | None = None
    unit_id: str | None = None
    page: int | None = None
    snippet: str | None = None
    formal_header: str | None = None


class ChatPipelineSummary(BaseModel):
    """Slim view of a pipeline run, returned to the chat agent.

    Discriminated by `kind`. For `therapy_proposal` the slim payload
    carries the per-strategy summaries + the top citations + the
    degradation notes. For `refusal` the `refusal_*` fields are
    populated. For `internal_error` `error_detail` is populated.

    The full TherapyProposal (or Refusal / InternalError) is cached
    server-side keyed by session_id; the agent uses
    `get_strategy_detail` / `get_full_citations` to drill in.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["therapy_proposal", "refusal", "internal_error"]
    candidate_strategies: list[SlimStrategy] = Field(default_factory=list)
    top_citations: list[SlimCitation] = Field(default_factory=list)
    total_citation_count: int = 0
    degradation_notes: list[str] = Field(default_factory=list)
    refusal_phase: int | None = None
    refusal_reason_code: str | None = None
    refusal_reason_detail: str | None = None
    error_phase: int | None = None
    error_detail: str | None = None


# ---------------------------------------------------------------------------
# Drill-down tool result shapes
# ---------------------------------------------------------------------------


class StrategyDetail(BaseModel):
    """Full per-strategy detail block (one entry from CandidateStrategy).

    Returned by `get_strategy_detail`. Carries the same fields as
    `shared.schemas.output.CandidateStrategy` but as a typed object so
    the agent can introspect / serialize cleanly. `available` is False
    when no proposal is cached or the requested strategy is not present
    in the cached proposal.
    """

    model_config = ConfigDict(extra="forbid")

    available: bool
    note: str | None = None
    strategy: StrategyClass | None = None
    cas_variant: str | None = None
    candidate_guides: list[dict[str, Any]] = Field(default_factory=list)
    delivery_assessment: dict[str, Any] | None = None
    clinical_pipeline_assessment: dict[str, Any] | None = None
    comparative_ranking_rationale: str | None = None
    notes: str | None = None
    failed: bool = False
    failure_reason: str | None = None


class DocumentCitations(BaseModel):
    """One source document's contribution to the citation list.

    `formal_header` is the human-readable bibliographic line dereferenced
    from the brief's `BIB01` unit (authors, title, journal, year, vol,
    pages, DOI as the brief author wrote it). `snippets` is the list of
    per-unit excerpts the pipeline cited from this document, each with
    its page anchor (None if the brief unit had no `(p. N)` marker).
    """

    model_config = ConfigDict(extra="forbid")

    document_id: str
    formal_header: str | None = None
    snippets: list[dict[str, Any]] = Field(default_factory=list)


class CitationsList(BaseModel):
    """All citations from the cached proposal, returned by `get_full_citations`.

    `citations` keeps the raw {document_id, unit_id, page} list for
    backwards compatibility / programmatic access. `citations_by_document`
    groups them by source and adds the formal bibliographic header +
    per-unit snippet text (dereferenced from the brief corpus's
    `unit_id_index`). `rendered_markdown` is a pre-formatted markdown
    block ready to emit verbatim to the user — the chat agent's prompt
    (v2+) instructs it to display this string as-is rather than re-render
    citations from the raw fields.
    """

    model_config = ConfigDict(extra="forbid")

    available: bool
    note: str | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    citations_by_document: list[DocumentCitations] = Field(default_factory=list)
    rendered_markdown: str | None = None


# ---------------------------------------------------------------------------
# /chat wire schemas
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    """Body for `POST /chat`."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, description="The user's chat message.")
    session_id: str | None = Field(
        default=None,
        description=(
            "Optional caller-provided session id. When omitted, a fresh "
            "UUID4 hex is generated server-side. Same session_id reuses "
            "the prior conversation history."
        ),
    )
    replay_session_dir: str | None = Field(
        default=None,
        description=(
            "Optional path inside the orchestrator container to a "
            "canonical /query recording directory. When set, "
            "invoke_design_pipeline replays from that recording instead "
            "of running the pipeline live. Used by the Conv-5 demo CLI "
            "to render the 4 eval cases in seconds. Overrides the "
            "ORCHESTRATOR_REPLAY_FROM env var for this request only."
        ),
    )


class ChatToolCallSummary(BaseModel):
    """One row in the per-turn tool-call audit list returned with the prose."""

    model_config = ConfigDict(extra="forbid")

    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    ok: bool = True
    error: str | None = None


class ChatResponse(BaseModel):
    """Wire shape returned by `POST /chat`."""

    model_config = ConfigDict(extra="forbid")

    session_id: str
    text: str = Field(description="The chat agent's prose reply.")
    tool_calls: list[ChatToolCallSummary] = Field(default_factory=list)
    pipeline_summary: ChatPipelineSummary | None = Field(
        default=None,
        description=(
            "Slim view of any pipeline run triggered this turn (kind + "
            "per-strategy summaries + top citations). None if no design "
            "pipeline ran this turn."
        ),
    )


__all__ = [
    "ChatPipelineSummary",
    "ChatRequest",
    "ChatResponse",
    "ChatToolCallSummary",
    "CitationsList",
    "DocumentCitations",
    "SlimCitation",
    "SlimGuide",
    "SlimStrategy",
    "StrategyDetail",
]
