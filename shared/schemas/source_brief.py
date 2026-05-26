"""Pydantic schema + markdown serialization for source briefs.

A source brief on disk is a single markdown file at
`source-briefs/<subsystem>/<paper-id>.md` per `docs/architecture-v2.md` §3.6.
Each file is YAML frontmatter (parsed into `SourceBriefMetadata`) followed
by markdown body sections (Bibliographic / Atomic Claims / Reorganization /
Analytical Notes). The reader/synthesizer wiring in Stage 5 will load these
files and pass `body_markdown` as the `content` field of the corpus document
model.

This module owns:
- The Pydantic metadata schema (`SourceBriefMetadata`)
- Markdown serializer/parser (`render_markdown` / `parse_markdown`)
- Subsystem + license enum types shared with the manifest

We deliberately do NOT parse the body markdown into structured fields. The
LLM produces freeform markdown under our section template; readers consume
it as text. Schema validation is restricted to the metadata block so the
authoring pipeline doesn't have to parse-then-render LLM markdown.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator


class LicenseTier(str, Enum):
    CC_BY_REDISTRIBUTABLE = "cc_by_redistributable"
    DERIVATIVE_FAIR_USE = "derivative_fair_use"
    RUNTIME_ONLY = "runtime_only"
    USER_SESSION = "user_session"


class Subsystem(str, Enum):
    STRATEGY_TAXONOMY = "strategy-taxonomy"
    DELIVERY = "delivery"
    CLINICAL_PIPELINE = "clinical-pipeline"


SCHEMA_VERSION = "v1"


class SourceBriefMetadata(BaseModel):
    """YAML frontmatter block.

    Field order in YAML output matches declaration order here.
    """

    schema_version: Literal["v1"] = SCHEMA_VERSION
    paper_id: str = Field(description="Filename stem, e.g. 'frangoul-2024-exa-cel-severe-scd'")
    subsystem: Subsystem
    source_title: str
    source_authors: list[str]
    source_year: int
    source_venue: str
    source_doi: str | None = None
    license_tier: LicenseTier
    extraction_date: str = Field(description="ISO-8601 YYYY-MM-DD")
    extraction_llm_id: str = Field(description="e.g. 'moonshotai/kimi-k2.6'")
    prompt_version: str = Field(description="Versioned prompt identifier, e.g. 'v1'")
    verified_by_human: bool
    word_count: int = Field(ge=0)
    source_page_count: int | None = None
    source_word_count_estimate: int | None = None

    @field_validator("extraction_date")
    @classmethod
    def _check_iso_date(cls, v: str) -> str:
        date.fromisoformat(v)  # raises ValueError if malformed
        return v

    @field_validator("source_authors")
    @classmethod
    def _check_nonempty_authors(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("source_authors must not be empty")
        return v


class SourceBriefDocument(BaseModel):
    metadata: SourceBriefMetadata
    body_markdown: str


FRONTMATTER_DELIM = "---"


def render_markdown(doc: SourceBriefDocument) -> str:
    """Serialize document to a markdown file with YAML frontmatter.

    Layout::

        ---
        schema_version: v1
        paper_id: ...
        ...
        ---

        <body_markdown>
    """
    fm_dict = doc.metadata.model_dump(mode="json", exclude_none=True)
    fm_yaml = yaml.safe_dump(
        fm_dict, sort_keys=False, allow_unicode=True, default_flow_style=False
    )
    body = doc.body_markdown.lstrip("\n").rstrip() + "\n"
    return f"{FRONTMATTER_DELIM}\n{fm_yaml}{FRONTMATTER_DELIM}\n\n{body}"


def parse_markdown(text: str) -> SourceBriefDocument:
    """Inverse of `render_markdown`. Raises ValueError on missing frontmatter."""
    stripped = text.lstrip()
    if not stripped.startswith(FRONTMATTER_DELIM):
        raise ValueError("Brief is missing YAML frontmatter delimiter '---'")
    rest = stripped[len(FRONTMATTER_DELIM):].lstrip("\n")
    end = rest.find(f"\n{FRONTMATTER_DELIM}")
    if end < 0:
        raise ValueError("Brief frontmatter is not closed with '---'")
    fm_yaml = rest[:end]
    body = rest[end + len(FRONTMATTER_DELIM) + 1:].lstrip("\n").rstrip() + "\n"
    fm_dict = yaml.safe_load(fm_yaml) or {}
    metadata = SourceBriefMetadata.model_validate(fm_dict)
    return SourceBriefDocument(metadata=metadata, body_markdown=body)


def estimate_word_count(text: str) -> int:
    """Whitespace-split word count; markdown punctuation included as-is."""
    return len(text.split())


CITATION_MARKERS = ("(p. ", "(pp. ", "[§", "Fig.", "Figure ", "Table ", "Suppl.", "§")


def count_citations(body: str) -> int:
    """Cheap citation density check. Counts occurrences of common markers."""
    return sum(body.count(m) for m in CITATION_MARKERS)
