"""Citation hydration + rendering for the chat-agent surface.

The pipeline stores citations as bare `{document_id, unit_id, page}`
triples on `TherapyProposal.citations` (see
`services.orchestrator.response_assembly._build_citations`). To produce
publication-quality citation output for the chat agent, we dereference
each `unit_id` into its prose snippet and each `document_id` into a
human-readable bibliographic header — both pulled from the in-process
brief corpus (`shared.subsystems.corpus.load_corpus`).

Lookups are cached in a process-scoped singleton built on first call.
The corpus itself is already lazily cached inside `load_corpus`; we add
a flat `document_id → BriefDoc` index so per-citation lookups are O(1).

Three public entry points:
  - `hydrate_slim_citation(c)`     attaches snippet + formal_header to a SlimCitation
  - `build_document_citations(cs)` groups citations by document → list[DocumentCitations]
  - `render_citations_markdown(cs)` produces the pre-formatted markdown block
"""

from __future__ import annotations

import re
import threading
from typing import Any

import structlog

from shared.schemas.chat import DocumentCitations, SlimCitation
from shared.subsystems.corpus import BriefDoc, load_corpus

_logger = structlog.get_logger(__name__)

_SUBSYSTEMS: tuple[str, ...] = (
    "strategy_taxonomy",
    "delivery",
    "clinical_pipeline",
)

# Flat document_id → BriefDoc registry, lazily populated on first use.
# Briefs are unique by paper_id across subsystems (one paper one brief,
# even when cross-loaded — the corpus loader returns the same paper_id
# both times so a later-loaded subsystem overwrites silently with an
# identical doc).
_REGISTRY: dict[str, BriefDoc] | None = None
_REGISTRY_LOCK = threading.Lock()


def _registry() -> dict[str, BriefDoc]:
    global _REGISTRY
    if _REGISTRY is not None:
        return _REGISTRY
    with _REGISTRY_LOCK:
        if _REGISTRY is not None:
            return _REGISTRY
        flat: dict[str, BriefDoc] = {}
        for sub in _SUBSYSTEMS:
            try:
                for doc in load_corpus(sub):
                    flat[doc.document_id] = doc
            except FileNotFoundError as exc:
                # Tolerate missing subsystem dir in unit tests where the
                # full source-briefs/ tree isn't staged.
                _logger.warning(
                    "citation_render_corpus_missing",
                    subsystem=sub,
                    error=str(exc),
                )
        _REGISTRY = flat
        _logger.info("citation_render_registry_built", document_count=len(flat))
        return _REGISTRY


def reset_registry() -> None:
    """Test helper — drop the registry so a fresh SOURCE_BRIEFS_DIR loads."""
    global _REGISTRY
    with _REGISTRY_LOCK:
        _REGISTRY = None


def get_brief_doc(document_id: str) -> BriefDoc | None:
    """Public accessor — fetch a corpus doc by id, or None if absent.

    Used by the orchestrator's drill-down endpoints
    (`GET /session/.../source-brief/{document_id}`) to serve the brief's
    raw markdown body + formal bibliographic header without going through
    the chat-agent tool dispatch.
    """
    if not document_id:
        return None
    return _registry().get(document_id)


# ---------------------------------------------------------------------------
# Lookup helpers
# ---------------------------------------------------------------------------


# Strip the bullet's leading `ID: <prefix><NN> — ` scaffolding if it
# leaked through (assign_unit_ids stores the post-prefix content, but
# defense in depth — a doc parsed before the v2 scheme could still have
# the prefix in the unit text).
_ID_PREFIX_RE = re.compile(r"^ID:\s+[A-Z]+\d+\s+—\s+")


def _clean_snippet(text: str) -> str:
    return _ID_PREFIX_RE.sub("", text).strip()


def _lookup_snippet(document_id: str, unit_id: str) -> str | None:
    """Return the unit's prose text, or None if the lookup misses."""
    if not document_id or not unit_id:
        return None
    doc = _registry().get(document_id)
    if doc is None:
        return None
    raw = doc.unit_id_index.get(unit_id)
    if not raw:
        return None
    return _clean_snippet(raw)


def _lookup_formal_header(document_id: str) -> str | None:
    """Return the formal bibliographic line from `BIB01`, or None."""
    if not document_id:
        return None
    doc = _registry().get(document_id)
    if doc is None:
        return None
    raw = doc.unit_id_index.get("BIB01")
    if not raw:
        return None
    return _clean_snippet(raw)


# ---------------------------------------------------------------------------
# SlimCitation hydration (used by chat_tools._top_citations)
# ---------------------------------------------------------------------------


def hydrate_slim_citation(c: dict[str, Any]) -> SlimCitation:
    """Build a SlimCitation from a raw citation dict, attaching snippet
    + formal_header from the corpus when available."""
    document_id = c.get("document_id") if isinstance(c.get("document_id"), str) else None
    unit_id = c.get("unit_id") if isinstance(c.get("unit_id"), str) else None
    page = c.get("page") if isinstance(c.get("page"), int) else None
    snippet = c.get("snippet") if isinstance(c.get("snippet"), str) else None
    if not snippet and document_id and unit_id:
        snippet = _lookup_snippet(document_id, unit_id)
    formal_header = _lookup_formal_header(document_id) if document_id else None
    return SlimCitation(
        document_id=document_id,
        unit_id=unit_id,
        page=page,
        snippet=snippet,
        formal_header=formal_header,
    )


# ---------------------------------------------------------------------------
# Grouped citations + markdown rendering (used by get_full_citations)
# ---------------------------------------------------------------------------


def _normalize_citation(c: Any) -> dict[str, Any] | None:
    if not isinstance(c, dict):
        return None
    doc = c.get("document_id")
    unit = c.get("unit_id")
    if not isinstance(doc, str) or not doc:
        return None
    if not isinstance(unit, str) or not unit:
        return None
    page = c.get("page") if isinstance(c.get("page"), int) else None
    return {"document_id": doc, "unit_id": unit, "page": page}


def build_document_citations(
    citations: list[Any],
) -> list[DocumentCitations]:
    """Group citations by document, dereference snippets + headers.

    Preserves first-seen document order (matches the deterministic order
    `_build_citations` produces by walking delivery_assessment then
    clinical_pipeline_assessment). Within each document, preserves
    first-seen unit order — the natural narrative order of the cited
    units in the synthesis pass.
    """
    by_doc: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for raw in citations:
        c = _normalize_citation(raw)
        if c is None:
            continue
        doc = c["document_id"]
        if doc not in by_doc:
            by_doc[doc] = []
            order.append(doc)
        # BIB01 promotes to the section header; never appears as a bullet.
        if c["unit_id"] == "BIB01":
            continue
        snippet = _lookup_snippet(doc, c["unit_id"])
        by_doc[doc].append(
            {
                "unit_id": c["unit_id"],
                "page": c["page"],
                "snippet": snippet,
            }
        )
    return [
        DocumentCitations(
            document_id=doc,
            formal_header=_lookup_formal_header(doc),
            snippets=by_doc[doc],
        )
        for doc in order
    ]


def _render_one_document(d: DocumentCitations) -> str:
    """Render one document's section in the markdown block."""
    header = d.formal_header or d.document_id
    lines = [f"**{header}**"]
    if not d.snippets:
        # Document was cited via BIB only (e.g., the briefing references
        # the paper as a whole). Surface the header but skip bullets.
        return lines[0]
    for s in d.snippets:
        snippet = s.get("snippet")
        page = s.get("page")
        if snippet:
            quote = snippet.replace("\n", " ").strip()
            anchor = f"p. {page} — " if isinstance(page, int) else ""
            lines.append(f"  - {anchor}{quote}")
        else:
            # No snippet text resolved — fall back to a bare page anchor
            # so the user still sees what was cited.
            anchor = f"p. {page}" if isinstance(page, int) else "(unspecified location)"
            lines.append(f"  - {anchor}")
    return "\n".join(lines)


def render_citations_markdown(citations: list[Any]) -> str:
    """Pre-rendered markdown block ready to emit verbatim.

    Empty string if the citation list is empty (the chat agent prompt
    then knows to fall back to plain prose).
    """
    grouped = build_document_citations(citations)
    if not grouped:
        return ""
    sections = [_render_one_document(d) for d in grouped]
    return "\n\n".join(sections)


__all__ = [
    "build_document_citations",
    "get_brief_doc",
    "hydrate_slim_citation",
    "render_citations_markdown",
    "reset_registry",
]
