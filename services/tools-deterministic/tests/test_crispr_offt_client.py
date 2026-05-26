"""Unit tests for the local-sqlite CRISPRoffT client.

Backed by the synthetic fixture at tests/fixtures/crispr_offt_fixture.sqlite
(5 rows; 4 BCL11A + 1 unrelated noise row). Exercises the graceful
degradation paths (db missing, empty table) plus the lookup happy path
and the gene/cell-type filters.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import crispr_offt_client

_FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "crispr_offt_fixture.sqlite"
)
_BCL11A_SPACER = "CTAACAGTTGCTTTTATCAC"


def _point_at_fixture(monkeypatch: pytest.MonkeyPatch, path: Path) -> None:
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(path))


def test_db_missing_returns_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _point_at_fixture(monkeypatch, tmp_path / "does_not_exist.sqlite")
    result = crispr_offt_client.lookup(_BCL11A_SPACER)
    assert result["entries"] == []
    assert result["total_db_hits"] == 0
    assert "crispr_offt_db_unavailable" in result["notes"]


def test_db_empty_table_returns_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Schema present but zero rows → same surface as missing db."""
    import sqlite3

    empty = tmp_path / "empty.sqlite"
    conn = sqlite3.connect(empty)
    conn.execute(
        """
        CREATE TABLE off_targets (
          id INTEGER PRIMARY KEY,
          spacer TEXT NOT NULL,
          off_target_sequence TEXT NOT NULL,
          chrom TEXT,
          pos INTEGER,
          detection_technique TEXT,
          cell_type TEXT,
          target_gene TEXT,
          source_pmid TEXT,
          is_experimentally_validated INTEGER NOT NULL,
          identity TEXT,
          mismatches INTEGER,
          bulges INTEGER
        );
        """
    )
    conn.commit()
    conn.close()

    _point_at_fixture(monkeypatch, empty)
    result = crispr_offt_client.lookup(_BCL11A_SPACER)
    assert result["entries"] == []
    assert result["total_db_hits"] == 0
    assert "crispr_offt_db_unavailable" in result["notes"]


def test_lookup_hit_returns_enriched_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fixture spacer hits 4 rows; identity/mismatches/bulges populated."""
    assert _FIXTURE.exists(), "fixture sqlite missing; rebuild with the loader"
    _point_at_fixture(monkeypatch, _FIXTURE)

    result = crispr_offt_client.lookup(_BCL11A_SPACER)
    assert result["notes"] == []
    assert result["total_db_hits"] == 4
    assert len(result["entries"]) == 4

    # Every BCL11A row has identity/mismatches/bulges populated.
    for entry in result["entries"]:
        assert entry["identity"] in {"ON", "OFF"}
        assert isinstance(entry["mismatches"], int)
        assert entry["mismatches"] >= 0
        assert isinstance(entry["bulges"], int)
        assert entry["bulges"] >= 0

    # Exactly one ON-target row (BCL11A enhancer site, perfect match).
    on_targets = [e for e in result["entries"] if e["identity"] == "ON"]
    assert len(on_targets) == 1
    assert on_targets[0]["mismatches"] == 0
    assert on_targets[0]["bulges"] == 0
    assert on_targets[0]["chrom"] == "chr2"

    # At least one OFF with mismatches > 0.
    off_with_mm = [
        e for e in result["entries"] if e["identity"] == "OFF" and e["mismatches"] > 0
    ]
    assert len(off_with_mm) >= 1


def test_target_gene_filter_narrows_results(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _FIXTURE.exists()
    _point_at_fixture(monkeypatch, _FIXTURE)

    result = crispr_offt_client.lookup(_BCL11A_SPACER, target_gene="BCL11A")
    assert result["notes"] == []
    # total_db_hits is spacer-wide (unfiltered); entries are gene-filtered.
    assert result["total_db_hits"] == 4
    # Fixture has 2 BCL11A rows + 1 MYC + 1 OTHER under this spacer.
    assert len(result["entries"]) == 2

    # Sanity-check that the unfiltered call has more entries (the filter
    # is doing something).
    unfiltered = crispr_offt_client.lookup(_BCL11A_SPACER)
    assert len(unfiltered["entries"]) > len(result["entries"])


def test_cell_type_filter_narrows_results(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _FIXTURE.exists()
    _point_at_fixture(monkeypatch, _FIXTURE)

    result = crispr_offt_client.lookup(_BCL11A_SPACER, cell_type="HEK293T")
    assert result["notes"] == []
    assert result["total_db_hits"] == 4
    assert len(result["entries"]) == 1
    assert result["entries"][0]["cell_type"] == "HEK293T"


def test_unrelated_spacer_returns_empty_no_unavailable_note(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DB is populated; an unrelated spacer just yields zero matches."""
    assert _FIXTURE.exists()
    _point_at_fixture(monkeypatch, _FIXTURE)

    result = crispr_offt_client.lookup("TTTTTTTTTTTTTTTTTTTT")
    assert result["entries"] == []
    assert result["total_db_hits"] == 0
    assert result["notes"] == []
