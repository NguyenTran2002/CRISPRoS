"""Tests for shared.schemas.source_brief: metadata model + MD serialization."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from shared.schemas.source_brief import (
    LicenseTier,
    SourceBriefDocument,
    SourceBriefMetadata,
    Subsystem,
    count_citations,
    estimate_word_count,
    parse_markdown,
    render_markdown,
)


def _meta(**overrides) -> SourceBriefMetadata:
    base = dict(
        paper_id="frangoul-2024-exa-cel-severe-scd",
        subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title="Exa-cel for Severe SCD",
        source_authors=["Frangoul H", "Locatelli F"],
        source_year=2024,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2309676",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        extraction_date="2026-05-22",
        extraction_llm_id="moonshotai/kimi-k2.6",
        prompt_version="v1",
        verified_by_human=False,
        word_count=2500,
    )
    base.update(overrides)
    return SourceBriefMetadata(**base)


def test_metadata_happy_path() -> None:
    m = _meta()
    assert m.schema_version == "v1"
    assert m.subsystem == Subsystem.CLINICAL_PIPELINE


def test_metadata_rejects_bad_date() -> None:
    with pytest.raises(ValidationError):
        _meta(extraction_date="May 22, 2026")


def test_metadata_rejects_empty_authors() -> None:
    with pytest.raises(ValidationError):
        _meta(source_authors=[])


def test_metadata_rejects_bad_subsystem() -> None:
    with pytest.raises(ValidationError):
        SourceBriefMetadata(
            **{
                "paper_id": "x",
                "subsystem": "not-a-real-subsystem",  # type: ignore[arg-type]
                "source_title": "T",
                "source_authors": ["A"],
                "source_year": 2025,
                "source_venue": "V",
                "license_tier": "derivative_fair_use",
                "extraction_date": "2026-01-01",
                "extraction_llm_id": "x",
                "prompt_version": "v1",
                "verified_by_human": False,
                "word_count": 1,
            }
        )


def test_render_then_parse_roundtrip() -> None:
    body = (
        "## Bibliographic\n\n"
        "Frangoul H et al. *NEJM* 2024 (p. 1)\n\n"
        "## Atomic Claims\n\n"
        "- Claim 1 (p. 5)\n- Claim 2 (Fig. 2)\n"
    )
    doc = SourceBriefDocument(metadata=_meta(), body_markdown=body)
    rendered = render_markdown(doc)
    assert rendered.startswith("---\n")
    assert "schema_version: v1" in rendered
    assert "paper_id: frangoul-2024-exa-cel-severe-scd" in rendered

    parsed = parse_markdown(rendered)
    assert parsed.metadata == doc.metadata
    # Body normalized (trailing newline), but content preserved.
    assert "## Bibliographic" in parsed.body_markdown
    assert "(Fig. 2)" in parsed.body_markdown


def test_render_drops_none_fields() -> None:
    doc = SourceBriefDocument(metadata=_meta(source_doi=None), body_markdown="x")
    rendered = render_markdown(doc)
    assert "source_doi" not in rendered


def test_parse_missing_frontmatter_raises() -> None:
    with pytest.raises(ValueError, match="frontmatter"):
        parse_markdown("# just a markdown body, no frontmatter\n")


def test_parse_unclosed_frontmatter_raises() -> None:
    with pytest.raises(ValueError, match="closed"):
        parse_markdown("---\npaper_id: x\nsubsystem: delivery\n\nno close delim\n")


def test_estimate_word_count() -> None:
    assert estimate_word_count("a b c") == 3
    assert estimate_word_count("  one   two\nthree\n") == 3
    assert estimate_word_count("") == 0


def test_count_citations() -> None:
    body = (
        "Claim A (p. 5). Claim B (Fig. 2). Claim C (Table 1). Claim D [§Methods]. "
        "Claim E (pp. 10-12). §Discussion."
    )
    # Markers: (p. , (pp. , [§, Fig. , Table , §  → expect ≥6 hits
    n = count_citations(body)
    assert n >= 6
