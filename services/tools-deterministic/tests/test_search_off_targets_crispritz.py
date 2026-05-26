"""Tests for /tools/search_off_targets_crispritz.

CRISPRitz is invoked as a subprocess; tests mock `subprocess.run` at the
client module level and feed canned TSV output. No real binary runs.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import crispritz_client
import pytest
from app import app
from fastapi.testclient import TestClient

_FIXTURE_TSV = (Path(__file__).parent / "fixtures" / "crispritz_output_sample.tsv").read_text()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _make_completed(
    *, returncode: int = 0, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["crispritz.py"], returncode=returncode, stdout=stdout, stderr=stderr
    )


def _install_fake_subprocess(
    monkeypatch: pytest.MonkeyPatch,
    tsv_payload: str,
    *,
    returncode: int = 0,
    stderr: str = "",
) -> dict[str, Any]:
    """Patch subprocess.run inside crispritz_client to:
    1. Write `tsv_payload` to <output_prefix>.targets.txt (path discovered
       from argv) so the parser can read it back.
    2. Return a CompletedProcess with the supplied returncode/stderr.
    """
    captured: dict[str, Any] = {"calls": 0, "argv": None}

    def _fake_run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        captured["calls"] += 1
        captured["argv"] = argv
        # Argv shape: [crispritz_bin, "search", genome_index, pam_file,
        # guide_file, output_prefix, "-mm", ..., "-bDNA", ..., "-bRNA", ...]
        # Grab `output_prefix` (5th positional after the binary name).
        # We tolerate either crispritz.py or python+script forms.
        output_prefix: str | None = None
        for i, tok in enumerate(argv):
            if tok == "search" and i + 4 < len(argv):
                output_prefix = argv[i + 4]
                break
        if output_prefix is not None and returncode == 0:
            Path(output_prefix + ".targets.txt").write_text(tsv_payload)
        return _make_completed(returncode=returncode, stderr=stderr)

    monkeypatch.setattr("crispritz_client.subprocess.run", _fake_run)
    # Force the client into "real binary mode" by unsetting the placeholder env.
    monkeypatch.setenv("CRISPRITZ_GENOME_INDEX", "/data/grch38_index")
    monkeypatch.setenv("CRISPRITZ_BIN", "crispritz.py")
    return captured


# ---------------------------------------------------------------------------


def test_happy_path_parses_fixture_tsv(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    counter = _install_fake_subprocess(monkeypatch, _FIXTURE_TSV)

    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={
            "spacer": "GAGTCCGAGCAGAAGAAGAA",
            "pam": "NGG",
            "max_mismatches": 4,
            "max_dna_bulges": 1,
            "max_rna_bulges": 1,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert counter["calls"] == 1
    assert body["spacer"] == "GAGTCCGAGCAGAAGAAGAA"
    assert body["pam"] == "NGG"
    assert len(body["sites"]) == 4
    # Sorted ascending by mismatches.
    mms = [s["mismatches"] for s in body["sites"]]
    assert mms == sorted(mms)
    # Spot-check the first (zero-mismatch) site.
    s0 = body["sites"][0]
    assert s0["chrom"] == "chr19"
    assert s0["pos"] == 45412050
    assert s0["strand"] == "+"
    assert s0["mismatches"] == 0
    assert s0["dna_bulges"] == 0
    assert s0["rna_bulges"] == 0
    assert s0["pam"] == "AGG"
    # Bulge encoding: row with `DNA` bulge_type carries dna_bulges=1, rna=0
    dna_bulge = next(s for s in body["sites"] if s["dna_bulges"] == 1)
    assert dna_bulge["rna_bulges"] == 0
    rna_bulge = next(s for s in body["sites"] if s["rna_bulges"] == 1)
    assert rna_bulge["dna_bulges"] == 0


def test_empty_results_returns_empty_sites(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    header = (
        "Bulge type\tCrispr\tDNA\tChromosome\tPosition\tCluster Position\t"
        "Direction\tMismatches\tBulge Size\tTotal\tPAM gen\n"
    )
    _install_fake_subprocess(monkeypatch, header)
    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={"spacer": "GAGTCCGAGCAGAAGAAGAA", "pam": "NGG"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["sites"] == []


def test_subprocess_failure_surfaces_remote_dispatch_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_subprocess(monkeypatch, "", returncode=2, stderr="genome index corrupted")
    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={"spacer": "GAGTCCGAGCAGAAGAAGAA", "pam": "NGG"},
    )
    # Endpoint translates RemoteDispatchError into HTTP 500 with body
    # carrying tool_name + status_code; assert the surface is recognizable.
    assert resp.status_code == 500
    body = resp.json()
    assert "crispritz" in body["detail"].lower()


def test_placeholder_mode_returns_empty_with_note(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When CRISPRITZ_GENOME_INDEX points at the placeholder path, the
    client short-circuits and never invokes subprocess."""
    called = {"n": 0}

    def _should_not_run(*args: Any, **kwargs: Any) -> Any:
        called["n"] += 1
        raise AssertionError("subprocess.run should not be invoked in placeholder mode")

    monkeypatch.setattr("crispritz_client.subprocess.run", _should_not_run)
    monkeypatch.setenv("CRISPRITZ_GENOME_INDEX", crispritz_client.PLACEHOLDER_INDEX_PATH)

    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={"spacer": "GAGTCCGAGCAGAAGAAGAA", "pam": "NGG"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["sites"] == []
    assert "placeholder_index_active" in body["notes"]
    assert called["n"] == 0


def test_binary_missing_returns_placeholder_note(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If the crispritz binary is missing from PATH, surface a structured
    note rather than crashing."""

    def _missing(*args: Any, **kwargs: Any) -> Any:
        raise FileNotFoundError("crispritz.py")

    monkeypatch.setattr("crispritz_client.subprocess.run", _missing)
    monkeypatch.setenv("CRISPRITZ_GENOME_INDEX", "/data/grch38_index")
    monkeypatch.setenv("CRISPRITZ_BIN", "crispritz.py")

    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={"spacer": "GAGTCCGAGCAGAAGAAGAA", "pam": "NGG"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["sites"] == []
    assert "v1_placeholder_crispritz_not_installed" in body["notes"]


def test_invalid_spacer_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={"spacer": "GAGTCC", "pam": "NGG"},
    )
    assert resp.status_code == 422


_FIXTURE_TSV_10COL = (
    # CRISPRitz 2.6.6 output format (10 columns, no `PAM gen`).
    # Parser must derive PAM from trailing chars of DNA based on
    # count of trailing Ns in the Crispr/crRNA column.
    "#Bulge type\tcrRNA\tDNA\tChromosome\tPosition\t"
    "Cluster Position\tDirection\tMismatches\tBulge Size\tTotal\n"
    "X\tGTAACGGCAGACTTCTCCTCNNN\tGTAACGGCAGACTTCTCCTCAGG\t"
    "chr11\t5226981\t5226981\t+\t0\t0\t0\n"
    "X\tGTAACGGCAGACTTCTCCTCNNN\tGcAAaGGCAGACTTtTCCTCAGG\t"
    "chr6\t11370393\t11370393\t-\t3\t0\t3\n"
)


def test_parser_handles_10col_crispritz_2_6_6_format(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression test for 2026-05-25 bug: CRISPRitz 2.6.6 emits
    10-column .targets.txt (dropped the legacy `PAM gen` column).
    Parser must derive PAM from trailing chars of DNA column based on
    count of trailing Ns in the crRNA column. Without this, every
    match row was silently dropped by `if len(cols) < 11: continue`."""
    counter = _install_fake_subprocess(monkeypatch, _FIXTURE_TSV_10COL)

    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pam": "NGG",
            "max_mismatches": 3,
            "max_dna_bulges": 0,
            "max_rna_bulges": 0,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert counter["calls"] == 1
    assert len(body["sites"]) == 2, body
    # Both should have PAM derived correctly (AGG = NGG-compatible).
    pams = sorted(s["pam"] for s in body["sites"])
    assert pams == ["AGG", "AGG"]
    # Sequence excludes the PAM.
    seqs = sorted(s["sequence"] for s in body["sites"])
    assert "GTAACGGCAGACTTCTCCTC" in seqs
    # Sort order: ascending mismatches; chr11 0-mm hit comes first.
    assert body["sites"][0]["chrom"] == "chr11"
    assert body["sites"][0]["mismatches"] == 0


def test_argv_includes_output_type_flag(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """crispritz.py search requires an output-type flag {-r,-p,-t} or
    exits 0 with "Please select an output" and writes no targets file.
    Regression test for the 2026-05-25 bug discovered while verifying
    the arm64 GRCh38 index — the wrapper invocation was missing -r and
    every real call returned notes=['no_targets_file_emitted']."""
    counter = _install_fake_subprocess(monkeypatch, _FIXTURE_TSV)

    resp = client.post(
        "/tools/search_off_targets_crispritz",
        json={
            "spacer": "GAGTCCGAGCAGAAGAAGAA",
            "pam": "NGG",
            "max_mismatches": 4,
            "max_dna_bulges": 0,
            "max_rna_bulges": 0,
        },
    )
    assert resp.status_code == 200, resp.text
    argv = counter["argv"]
    assert argv is not None
    assert "-r" in argv, (
        "crispritz invocation must include an output-type flag; "
        f"got argv={argv}"
    )


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401  -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "search_off_targets_crispritz" in REGISTRY
    spec = REGISTRY["search_off_targets_crispritz"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr", "base_editing", "prime_editing"})
    # rna_editing is NOT in the strategy gating.
    assert "rna_editing" not in spec.strategy_classes
