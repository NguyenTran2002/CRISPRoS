"""Lazy in-process corpus loader for subsystem briefs.

Walks `source-briefs/<subsystem>/*.md`, parses each file via
`shared.schemas.source_brief.parse_markdown`, and returns a list of
`BriefDoc` records (document_id = the brief's `paper_id` per its frontmatter).

Caching is per-subsystem in a module-level dict: the first call for a
subsystem reads from disk, subsequent calls return the cached list. The
cache is process-scoped (so the FastAPI worker pays the disk + parse cost
once on first request, not on every query).

For tests, the briefs root resolves from the `SOURCE_BRIEFS_DIR` environment
variable when set, else from the repo-root `source-briefs/` directory
(derived from this module's path).
"""

from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from shared.schemas.source_brief import (
    SourceBriefMetadata,
    Subsystem,
    parse_markdown,
)
from shared.subsystems.types import SubsystemName

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BRIEFS_ROOT = REPO_ROOT / "source-briefs"


@dataclass(frozen=True)
class BriefDoc:
    """One subsystem corpus document.

    `document_id` matches `metadata.paper_id` (the filename stem); duplicated
    at the top level for callers that don't care about the full metadata.

    `body_markdown` is the ORIGINAL body markdown as on disk (preserved for
    backwards compatibility). `body_markdown_with_ids` is the body with
    stable per-unit IDs (`BIB01`, `AC01..`, `RO01..`, `AN01..`) injected at
    load time per the Decision-5 scheme — this is what the reader LLM sees.
    `unit_id_index` maps each ID to its unit's text (with inline `(p. N)`
    markers retained). `unit_pages` maps each ID to the set of integer page
    numbers parsed from the brief's own page markers WITHIN that unit's
    text — used downstream to validate LLM-cited pages.
    """

    document_id: str
    metadata: SourceBriefMetadata
    body_markdown: str
    # The next three default to empty so unit tests that build BriefDoc
    # by hand don't have to populate them; `load_corpus` always populates
    # them via `assign_unit_ids` for production reads.
    body_markdown_with_ids: str = ""
    unit_id_index: dict[str, str] = field(default_factory=dict)
    unit_pages: dict[str, frozenset[int]] = field(default_factory=dict)


# Subsystem-string ↔ Subsystem-enum bridge. The wire vocabulary uses
# underscores (per `SubsystemName` in types.py); the on-disk directory
# vocabulary uses hyphens (per the `Subsystem` enum).
_NAME_TO_ENUM: dict[str, Subsystem] = {
    "strategy_taxonomy": Subsystem.STRATEGY_TAXONOMY,
    "delivery": Subsystem.DELIVERY,
    "clinical_pipeline": Subsystem.CLINICAL_PIPELINE,
    # tolerate hyphenated form
    "strategy-taxonomy": Subsystem.STRATEGY_TAXONOMY,
    "clinical-pipeline": Subsystem.CLINICAL_PIPELINE,
}


def resolve_subsystem(name: str | Subsystem) -> Subsystem:
    if isinstance(name, Subsystem):
        return name
    try:
        return _NAME_TO_ENUM[name]
    except KeyError as exc:
        raise ValueError(f"Unknown subsystem name: {name!r}") from exc


def briefs_root() -> Path:
    override = os.environ.get("SOURCE_BRIEFS_DIR")
    if override:
        return Path(override)
    return DEFAULT_BRIEFS_ROOT


# ------------------------------------------------------------------
# Unit-ID injection (Decision 5)
# ------------------------------------------------------------------
#
# Walk the brief body, identify each "citable unit", assign a stable
# 2-digit ID per section, and return the transformed body + lookup
# dicts. Deterministic from file content + structure — same input
# bytes ⇒ same output IDs every time.
#
# Section -> prefix mapping:
#   Bibliographic                → BIB (single paragraph; always BIB01)
#   Atomic Claims                → AC  (one ID per `- ` bullet)
#   *Reorganization              → RO  (one ID per paragraph)
#   Analytical Notes             → AN  (one ID per `- ` bullet, or
#                                       per paragraph if no bullets)
#
# Citation marker regex: matches `(p. N)` / `pp. N-M` / `(Fig. X, p. N)` /
# `(§Methods, p. N)` / `(Table 2, p. N)` etc. The `(?:^|[^A-Za-z])`
# guard prevents matching mid-word (e.g. `op.cit`).

_SECTION_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
_BULLET_RE = re.compile(r"^-\s+")
_PAGE_RE = re.compile(
    r"(?:^|[^A-Za-z])p\.\s*(\d+)|pp\.\s*(\d+)\s*-\s*(\d+)"
)


def _section_prefix(heading: str) -> str | None:
    """Map a section heading (text after `## `) to its ID prefix.

    Returns None for headings we don't index (none currently — but the
    state machine treats unknown headings as a section reset).
    """
    h = heading.strip()
    if h == "Bibliographic":
        return "BIB"
    if h == "Atomic Claims":
        return "AC"
    if h.endswith("Reorganization"):
        return "RO"
    if h == "Analytical Notes":
        return "AN"
    return None


def _extract_pages(text: str) -> frozenset[int]:
    """Parse `(p. N)` and `(pp. N-M)` markers within a unit's text."""
    pages: set[int] = set()
    for match in _PAGE_RE.finditer(text):
        single, start, end = match.groups()
        if single is not None:
            pages.add(int(single))
        elif start is not None and end is not None:
            lo, hi = int(start), int(end)
            if lo <= hi:
                pages.update(range(lo, hi + 1))
            else:
                # Defensive: backwards range — just include both endpoints.
                pages.update({lo, hi})
    return frozenset(pages)


def assign_unit_ids(
    body_markdown: str,
) -> tuple[str, dict[str, str], dict[str, frozenset[int]]]:
    """Walk the brief body, assign sequential 2-digit IDs per section,
    return ``(transformed_body, unit_id_index, unit_pages)``.

    Deterministic: same input bytes -> same output IDs every time.

    Within bulleted sections (AC, AN): each ``^- `` line starts a new unit.
    Continuation lines (indented with 2+ spaces) belong to the same unit.

    Within paragraph sections (BIB, RO): units are paragraphs separated by
    one or more blank lines. Leading/trailing blanks in the section are
    skipped.

    Section name (`## ...`) lines are preserved unchanged.
    """
    lines = body_markdown.splitlines(keepends=False)
    out_lines: list[str] = []
    unit_id_index: dict[str, str] = {}
    unit_pages: dict[str, frozenset[int]] = {}

    # State: which prefix are we under, and which counter is next.
    current_prefix: str | None = None
    counter: int = 0

    # When inside a paragraph section (BIB / RO), we accumulate the
    # paragraph's lines before emitting (so we can prepend the ID to the
    # first line and capture the full paragraph text for the index).
    paragraph_buf: list[str] = []
    paragraph_section: bool = False

    def flush_paragraph() -> None:
        """Emit the buffered paragraph with its ID prefix."""
        nonlocal counter, paragraph_buf
        if not paragraph_buf:
            return
        # Strip trailing blank lines from the buffer (shouldn't happen
        # given how we accumulate, but defensive).
        while paragraph_buf and paragraph_buf[-1].strip() == "":
            paragraph_buf.pop()
        if not paragraph_buf:
            return
        counter += 1
        assert current_prefix is not None
        uid = f"{current_prefix}{counter:02d}"
        prefix_str = f"ID: {uid} — "
        first = paragraph_buf[0]
        out_lines.append(prefix_str + first)
        out_lines.extend(paragraph_buf[1:])
        text = "\n".join(paragraph_buf)
        unit_id_index[uid] = text
        unit_pages[uid] = _extract_pages(text)
        paragraph_buf = []

    def reset_section(new_prefix: str | None) -> None:
        nonlocal current_prefix, counter, paragraph_section
        # Flush any in-flight paragraph from the previous section first.
        if paragraph_section:
            flush_paragraph()
        current_prefix = new_prefix
        counter = 0
        # Paragraph mode for BIB / RO; bullet mode for AC / AN.
        paragraph_section = new_prefix in {"BIB", "RO"}

    # Bullet-mode state: we buffer the in-flight bullet so its
    # continuation lines (if any) join the text content captured in
    # unit_id_index / unit_pages.
    bullet_buf: list[str] = []

    def flush_bullet() -> None:
        nonlocal counter, bullet_buf
        if not bullet_buf:
            return
        counter += 1
        assert current_prefix is not None
        uid = f"{current_prefix}{counter:02d}"
        prefix_str = f"ID: {uid} — "
        # The first line starts with `- `; strip that marker, then
        # prepend the ID prefix.
        first = bullet_buf[0]
        # Strip the leading `- ` marker.
        first_stripped = _BULLET_RE.sub("", first, count=1)
        out_lines.append(prefix_str + first_stripped)
        # Continuation lines (indented) emit verbatim.
        out_lines.extend(bullet_buf[1:])
        # Text content for the index: bullet body without the `- ` marker.
        text_parts = [first_stripped] + bullet_buf[1:]
        text = "\n".join(text_parts)
        unit_id_index[uid] = text
        unit_pages[uid] = _extract_pages(text)
        bullet_buf = []

    for raw in lines:
        # Section heading?
        heading_match = _SECTION_HEADING_RE.match(raw)
        if heading_match:
            # Close any in-flight unit before switching.
            if paragraph_section:
                flush_paragraph()
            else:
                flush_bullet()
            new_prefix = _section_prefix(heading_match.group(1))
            reset_section(new_prefix)
            out_lines.append(raw)
            continue

        # Outside any indexed section: emit verbatim.
        if current_prefix is None:
            out_lines.append(raw)
            continue

        if paragraph_section:
            if raw.strip() == "":
                # Blank line: end of current paragraph (if any).
                flush_paragraph()
                out_lines.append(raw)
            else:
                paragraph_buf.append(raw)
        else:
            # Bullet section: a `- ` line starts a new bullet; an
            # indented line (>=2 spaces) is a continuation; a blank
            # line ends the current bullet; any other non-blank line
            # also ends the current bullet and emits verbatim.
            if _BULLET_RE.match(raw):
                flush_bullet()
                bullet_buf.append(raw)
            elif raw.strip() == "":
                flush_bullet()
                out_lines.append(raw)
            elif raw.startswith("  "):
                # Continuation of the current bullet.
                if bullet_buf:
                    bullet_buf.append(raw)
                else:
                    # Stray indented line with no bullet in flight —
                    # emit verbatim.
                    out_lines.append(raw)
            else:
                # Non-bullet, non-blank, non-indented line inside a
                # bullet section: flush and emit verbatim.
                flush_bullet()
                out_lines.append(raw)

    # End of file: flush any in-flight unit.
    if paragraph_section:
        flush_paragraph()
    else:
        flush_bullet()

    # Preserve a trailing newline if the original had one.
    transformed = "\n".join(out_lines)
    if body_markdown.endswith("\n") and not transformed.endswith("\n"):
        transformed += "\n"

    return transformed, unit_id_index, unit_pages


# Process-scoped cache. Keyed by (root_path, subsystem) so an env-var change
# between tests (rare) doesn't return stale data.
_CACHE: dict[tuple[str, Subsystem], list[BriefDoc]] = {}
_CACHE_LOCK = threading.Lock()


def load_corpus(subsystem: str | Subsystem) -> list[BriefDoc]:
    """Load (and cache) the brief corpus for one subsystem.

    Returns docs sorted by `document_id` for deterministic iteration; the
    parallel-readers gather doesn't care about order but tests and logging
    are simpler with a stable ordering.
    """
    sub = resolve_subsystem(subsystem)
    root = briefs_root()
    key = (str(root), sub)
    with _CACHE_LOCK:
        if key in _CACHE:
            return _CACHE[key]
        sub_dir = root / sub.value
        if not sub_dir.is_dir():
            raise FileNotFoundError(
                f"Brief corpus directory missing: {sub_dir}"
            )
        docs: list[BriefDoc] = []
        for path in sorted(sub_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            parsed = parse_markdown(text)
            transformed, unit_id_index, unit_pages = assign_unit_ids(
                parsed.body_markdown
            )
            docs.append(
                BriefDoc(
                    document_id=parsed.metadata.paper_id,
                    metadata=parsed.metadata,
                    body_markdown=parsed.body_markdown,
                    body_markdown_with_ids=transformed,
                    unit_id_index=unit_id_index,
                    unit_pages=unit_pages,
                )
            )
        _CACHE[key] = docs
        return docs


def clear_cache() -> None:
    """Test helper — drop the in-process cache so a different SOURCE_BRIEFS_DIR
    can be exercised in the same process."""
    with _CACHE_LOCK:
        _CACHE.clear()


__all__ = [
    "BriefDoc",
    "SubsystemName",
    "assign_unit_ids",
    "briefs_root",
    "clear_cache",
    "load_corpus",
    "resolve_subsystem",
]
