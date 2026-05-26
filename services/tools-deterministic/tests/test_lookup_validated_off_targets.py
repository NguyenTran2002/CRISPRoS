"""Tests for /tools/lookup_validated_off_targets.

Uses a hand-authored fixture sqlite at a tmp path; no real CRISPRoffT
download. Schema mirrors `vendor/crispr_offt/SCHEMA.sql`.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from app import app
from fastapi.testclient import TestClient

_SCHEMA = (
    Path(__file__).resolve().parents[1] / "vendor" / "crispr_offt" / "SCHEMA.sql"
).read_text()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _make_db(path: Path, rows: list[tuple[Any, ...]]) -> None:
    conn = sqlite3.connect(path)
    conn.executescript(_SCHEMA)
    conn.executemany(
        """INSERT INTO off_targets
        (spacer, off_target_sequence, chrom, pos, detection_technique,
         cell_type, target_gene, source_pmid, is_experimentally_validated,
         identity, mismatches, bulges)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    conn.commit()
    conn.close()


# A small canonical fixture: BCL11A spacer and a few off-targets,
# plus a noise row for an unrelated spacer to verify filtering.
_BCL11A_SPACER = "GAGTCCGAGCAGAAGAAGAA"
_OTHER_SPACER = "ACGTACGTACGTACGTACGT"

_FIXTURE_ROWS = [
    (
        _BCL11A_SPACER,
        "GAGTCCGAGCAGAAGAAGAAAGG",
        "chr2",
        60490100,
        "GUIDE-seq",
        "HSPC",
        "BCL11A",
        "PMID:30323224",
        1,
        "ON",
        0,
        0,
    ),
    (
        _BCL11A_SPACER,
        "GAGTCCGAGCAGAAGAAGAATGG",
        "chr5",
        120031245,
        "CIRCLE-seq",
        "HEK293T",
        "BCL11A",
        "PMID:28505167",
        1,
        "OFF",
        1,
        0,
    ),
    (
        _BCL11A_SPACER,
        "GAGCCCGAGCAGAAGAAGAATGG",
        "chr12",
        8742300,
        "DISCOVER-seq",
        "HSPC",
        "MYC",
        "PMID:31819259",
        1,
        "OFF",
        2,
        1,
    ),
    (
        _OTHER_SPACER,
        "ACGTACGTACGTACGTACGTAGG",
        "chr1",
        100,
        "GUIDE-seq",
        "HEK293T",
        "FAKE",
        "PMID:0",
        1,
        "ON",
        0,
        0,
    ),
]


def test_happy_path_returns_matches(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "crispr_offt.sqlite"
    _make_db(db, _FIXTURE_ROWS)
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(db))

    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": _BCL11A_SPACER},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["spacer"] == _BCL11A_SPACER
    assert body["target_gene"] is None
    assert body["total_db_hits"] == 3
    assert len(body["entries"]) == 3
    techniques = {e["detection_technique"] for e in body["entries"]}
    assert techniques == {"GUIDE-seq", "CIRCLE-seq", "DISCOVER-seq"}
    assert all(e["is_experimentally_validated"] for e in body["entries"])
    assert body["notes"] == []

    # New CRISPRoffT fields surface through the HTTP boundary.
    identities = {e["identity"] for e in body["entries"]}
    assert identities == {"ON", "OFF"}
    on_entries = [e for e in body["entries"] if e["identity"] == "ON"]
    assert len(on_entries) == 1
    assert on_entries[0]["mismatches"] == 0
    assert on_entries[0]["bulges"] == 0
    off_with_bulge = [
        e for e in body["entries"]
        if e["identity"] == "OFF" and e["bulges"] == 1
    ]
    assert len(off_with_bulge) == 1
    assert off_with_bulge[0]["mismatches"] == 2


def test_missing_db_returns_unavailable_note(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(tmp_path / "does_not_exist.sqlite"))
    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": _BCL11A_SPACER},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["entries"] == []
    assert body["total_db_hits"] == 0
    assert "crispr_offt_db_unavailable" in body["notes"]


def test_empty_db_returns_unavailable_note(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Schema present but zero rows: same surface as missing db."""
    db = tmp_path / "empty.sqlite"
    _make_db(db, [])
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(db))
    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": _BCL11A_SPACER},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["entries"] == []
    assert body["total_db_hits"] == 0
    assert "crispr_offt_db_unavailable" in body["notes"]


def test_no_match_returns_empty_no_unavailable_note(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "crispr_offt.sqlite"
    _make_db(db, _FIXTURE_ROWS)
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(db))

    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": "TTTTTTTTTTTTTTTTTTTT"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["entries"] == []
    assert body["total_db_hits"] == 0
    assert body["notes"] == []  # db is populated, just no spacer match


def test_filter_by_target_gene_narrows_results(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "crispr_offt.sqlite"
    _make_db(db, _FIXTURE_ROWS)
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(db))

    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": _BCL11A_SPACER, "target_gene": "MYC"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["target_gene"] == "MYC"
    assert len(body["entries"]) == 1
    # total_db_hits is the spacer-wide count, not narrowed by target_gene.
    assert body["total_db_hits"] == 3


def test_filter_by_cell_type_narrows_results(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = tmp_path / "crispr_offt.sqlite"
    _make_db(db, _FIXTURE_ROWS)
    monkeypatch.setenv("CRISPR_OFFT_DB_PATH", str(db))

    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": _BCL11A_SPACER, "cell_type": "HEK293T"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_db_hits"] == 3
    assert len(body["entries"]) == 1
    assert body["entries"][0]["cell_type"] == "HEK293T"


def test_invalid_spacer_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/lookup_validated_off_targets",
        json={"spacer": "short"},
    )
    assert resp.status_code == 422


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY, tools_for_phase

    assert "lookup_validated_off_targets" in REGISTRY
    spec = REGISTRY["lookup_validated_off_targets"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr", "base_editing", "prime_editing"})
    pe_tools = {t.name for t in tools_for_phase(5, "prime_editing")}
    assert "lookup_validated_off_targets" in pe_tools
    rna_tools = {t.name for t in tools_for_phase(5, "rna_editing")}
    assert "lookup_validated_off_targets" not in rna_tools
