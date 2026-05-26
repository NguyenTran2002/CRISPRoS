"""Tests for the subsystem corpus loader."""

from __future__ import annotations

import re

import pytest

from shared.schemas.source_brief import Subsystem
from shared.subsystems.corpus import (
    assign_unit_ids,
    clear_cache,
    load_corpus,
    resolve_subsystem,
)


# Expected per-subsystem counts as of Stage-3 corpus lock (verified manually
# against `ls source-briefs/<sub>/` — see CLAUDE.md Stage-3 status).
EXPECTED_COUNTS = {
    Subsystem.STRATEGY_TAXONOMY: 5,
    Subsystem.DELIVERY: 8,
    Subsystem.CLINICAL_PIPELINE: 16,
}


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    clear_cache()


@pytest.mark.parametrize(
    ("subsystem", "expected"),
    [(sub, count) for sub, count in EXPECTED_COUNTS.items()],
)
def test_load_corpus_count(subsystem: Subsystem, expected: int) -> None:
    docs = load_corpus(subsystem)
    assert len(docs) == expected


@pytest.mark.parametrize(
    "subsystem", list(EXPECTED_COUNTS),
)
def test_load_corpus_doc_shape(subsystem: Subsystem) -> None:
    docs = load_corpus(subsystem)
    assert docs, f"subsystem {subsystem.value} returned empty corpus"
    for doc in docs:
        # document_id is the filename stem (== paper_id frontmatter field)
        assert doc.document_id == doc.metadata.paper_id
        # body is non-empty markdown
        assert doc.body_markdown.strip()
        # metadata frontmatter has been parsed and the subsystem matches
        assert doc.metadata.subsystem == subsystem
        # verification flag survives parse (Stage-3 closeout: all True)
        assert doc.metadata.verified_by_human is True
        # source bibliographics survive
        assert doc.metadata.source_authors
        assert doc.metadata.source_year > 2000


def test_load_corpus_is_cached() -> None:
    first = load_corpus(Subsystem.STRATEGY_TAXONOMY)
    second = load_corpus(Subsystem.STRATEGY_TAXONOMY)
    # same list object — cache hit
    assert first is second


def test_load_corpus_sorted_by_document_id() -> None:
    docs = load_corpus(Subsystem.CLINICAL_PIPELINE)
    ids = [d.document_id for d in docs]
    assert ids == sorted(ids)


def test_resolve_subsystem_accepts_both_vocabularies() -> None:
    assert resolve_subsystem("strategy_taxonomy") == Subsystem.STRATEGY_TAXONOMY
    assert resolve_subsystem("strategy-taxonomy") == Subsystem.STRATEGY_TAXONOMY
    assert resolve_subsystem("delivery") == Subsystem.DELIVERY
    assert resolve_subsystem("clinical_pipeline") == Subsystem.CLINICAL_PIPELINE
    assert resolve_subsystem("clinical-pipeline") == Subsystem.CLINICAL_PIPELINE
    assert resolve_subsystem(Subsystem.DELIVERY) == Subsystem.DELIVERY


def test_resolve_subsystem_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        resolve_subsystem("ml_design")


def test_load_corpus_missing_dir_raises(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SOURCE_BRIEFS_DIR", str(tmp_path))
    clear_cache()
    with pytest.raises(FileNotFoundError):
        load_corpus(Subsystem.DELIVERY)


# ----------------------------------------------------------------------
# Decision 5 — unit-ID injection
# ----------------------------------------------------------------------

_ID_RE = re.compile(r"^(BIB|AC|RO|AN)\d{2}$")


_SYNTHETIC_BRIEF = """## Bibliographic

Author A, Author B. 2024. *Journal* 1(1):1-10.

## Atomic Claims

- First claim (p. 12).
- Second claim with a range (pp. 14-16).
- Third claim with no page marker.

## Strategy-Mapping Reorganization

**First theme.** A paragraph about something
that wraps across two lines (p. 12).

**Second theme.** Another paragraph (Fig. 1, p. 15).

## Analytical Notes

- Editorial: a note (§Discussion, p. 20).
- Editorial: another note.
"""


def test_assign_unit_ids_deterministic() -> None:
    a_body, a_idx, a_pages = assign_unit_ids(_SYNTHETIC_BRIEF)
    b_body, b_idx, b_pages = assign_unit_ids(_SYNTHETIC_BRIEF)
    assert a_body == b_body
    assert a_idx == b_idx
    assert a_pages == b_pages


def test_assign_unit_ids_synthetic_shape() -> None:
    body, idx, pages = assign_unit_ids(_SYNTHETIC_BRIEF)
    # Expected IDs
    assert set(idx) == {
        "BIB01",
        "AC01", "AC02", "AC03",
        "RO01", "RO02",
        "AN01", "AN02",
    }
    # Section heading lines preserved verbatim.
    assert "## Bibliographic" in body
    assert "## Atomic Claims" in body
    assert "## Strategy-Mapping Reorganization" in body
    assert "## Analytical Notes" in body
    # Every ID appears in the transformed body with the agreed prefix.
    for uid in idx:
        assert f"ID: {uid} —" in body
    # Bullet markers are replaced; an `- First claim` no longer exists.
    assert "- First claim" not in body
    # Bullet content preserved.
    assert "ID: AC01 — First claim (p. 12)." in body
    # Range citation: AC02 should contain 14, 15, 16.
    assert pages["AC02"] == frozenset({14, 15, 16})
    # Single page citation: AC01 has only 12.
    assert pages["AC01"] == frozenset({12})
    # No marker: AC03 has empty frozenset.
    assert pages["AC03"] == frozenset()
    # Reorganization paragraph with figure-and-page: RO02 has 15.
    assert pages["RO02"] == frozenset({15})
    # Analytical notes with §Discussion, p. 20: AN01 has 20.
    assert pages["AN01"] == frozenset({20})
    # AN02 has no page marker.
    assert pages["AN02"] == frozenset()


@pytest.mark.parametrize("subsystem", list(EXPECTED_COUNTS))
def test_all_briefs_populate_ids(subsystem: Subsystem) -> None:
    docs = load_corpus(subsystem)
    for doc in docs:
        assert doc.unit_id_index, (
            f"{doc.document_id}: unit_id_index is empty"
        )
        assert doc.unit_pages.keys() == doc.unit_id_index.keys()
        for uid in doc.unit_id_index:
            assert _ID_RE.match(uid), (
                f"{doc.document_id}: bad ID format {uid!r}"
            )
        # body_markdown_with_ids contains a marker for every ID.
        for uid in doc.unit_id_index:
            assert f"ID: {uid} —" in doc.body_markdown_with_ids, (
                f"{doc.document_id}: marker missing for {uid}"
            )
        # Original body untouched.
        assert "ID: " not in doc.body_markdown, (
            f"{doc.document_id}: original body unexpectedly contains 'ID: '"
        )


def _ids_with_prefix(doc, prefix: str) -> list[str]:
    return sorted(uid for uid in doc.unit_id_index if uid.startswith(prefix))


@pytest.mark.parametrize("subsystem", list(EXPECTED_COUNTS))
def test_per_section_id_sequence_no_gaps(subsystem: Subsystem) -> None:
    docs = load_corpus(subsystem)
    doc = docs[0]
    bib_ids = _ids_with_prefix(doc, "BIB")
    ac_ids = _ids_with_prefix(doc, "AC")
    ro_ids = _ids_with_prefix(doc, "RO")
    an_ids = _ids_with_prefix(doc, "AN")
    # Exactly one Bibliographic paragraph (uniform across the corpus).
    assert bib_ids == ["BIB01"], f"{doc.document_id}: bib_ids={bib_ids}"
    # Per-prefix sequences are dense from 01.
    for prefix, ids in (("AC", ac_ids), ("RO", ro_ids), ("AN", an_ids)):
        if not ids:
            continue
        expected = [f"{prefix}{i:02d}" for i in range(1, len(ids) + 1)]
        assert ids == expected, (
            f"{doc.document_id}: {prefix} sequence has gaps: {ids}"
        )


def test_section_delimiter_assigns_correct_prefix() -> None:
    body, idx, _pages = assign_unit_ids(_SYNTHETIC_BRIEF)
    # The first bullet under Atomic Claims must be AC01, not AN01.
    assert "ID: AC01 — First claim" in body
    # The first bullet under Analytical Notes must be AN01.
    assert "ID: AN01 — Editorial: a note" in body


@pytest.mark.parametrize(
    "subsystem",
    list(EXPECTED_COUNTS),
    ids=lambda s: s.value,
)
def test_reorg_name_variants_all_map_to_ro(subsystem: Subsystem) -> None:
    """Strategy-Mapping / Delivery-Vehicle / Trial-Status all yield RO IDs."""
    docs = load_corpus(subsystem)
    doc = docs[0]
    assert any(uid.startswith("RO") for uid in doc.unit_id_index), (
        f"{doc.document_id}: no RO ids found"
    )


def test_locatelli_has_44_atomic_claims() -> None:
    """Max-bullet smoke test (per CLAUDE.md: locatelli is the corpus max)."""
    docs = load_corpus(Subsystem.CLINICAL_PIPELINE)
    locatelli = next(
        d for d in docs if d.document_id == "locatelli-2024-exa-cel-tdt-thalassemia"
    )
    ac_ids = _ids_with_prefix(locatelli, "AC")
    assert ac_ids == [f"AC{i:02d}" for i in range(1, 45)]


def test_frangoul_methods_page_parsed() -> None:
    """A real brief's known page marker shows up in unit_pages."""
    docs = load_corpus(Subsystem.CLINICAL_PIPELINE)
    frangoul = next(
        d for d in docs if d.document_id == "frangoul-2024-exa-cel-severe-scd"
    )
    # Find the AC unit that mentions NCT03745287 — it cites (§Methods, p. 1650).
    matches = [
        uid
        for uid, text in frangoul.unit_id_index.items()
        if uid.startswith("AC") and "NCT03745287" in text
    ]
    assert matches, "expected an AC unit citing NCT03745287"
    for uid in matches:
        assert 1650 in frangoul.unit_pages[uid], (
            f"{uid}: pages={frangoul.unit_pages[uid]}"
        )


def test_pp_range_parsed_in_real_brief() -> None:
    """The musunuru-2025 brief has `pp. 2240-2241` in two RO paragraphs."""
    docs = load_corpus(Subsystem.CLINICAL_PIPELINE)
    musunuru = next(
        d for d in docs if d.document_id == "musunuru-2025-k-abe-cps1-baby-kj"
    )
    hits = [
        uid
        for uid, pages in musunuru.unit_pages.items()
        if {2240, 2241}.issubset(pages)
    ]
    assert hits, "expected at least one unit covering pp. 2240-2241"


def test_original_body_preserved_against_disk() -> None:
    """`body_markdown` is the on-disk body, untouched by ID injection."""
    docs = load_corpus(Subsystem.STRATEGY_TAXONOMY)
    for doc in docs:
        # Quick invariants: original starts with `## Bibliographic`,
        # transformed starts with `## Bibliographic` too (heading lines
        # are passed through verbatim).
        assert doc.body_markdown.lstrip().startswith("## Bibliographic")
        assert doc.body_markdown_with_ids.lstrip().startswith("## Bibliographic")
        # No ID prefix in the original.
        assert "ID: BIB01" not in doc.body_markdown
        assert "ID: AC01" not in doc.body_markdown
        # Transformed body has BIB01 (every brief has one Bibliographic paragraph).
        assert "ID: BIB01 —" in doc.body_markdown_with_ids
