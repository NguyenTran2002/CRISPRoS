"""Tests for the CFD off-target scoring endpoint."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _score(
    client: TestClient,
    *,
    spacer: str,
    off_target_site: str,
    pam: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, str] = {"spacer": spacer, "off_target_site": off_target_site}
    if pam is not None:
        payload["pam"] = pam
    resp = client.post("/tools/score_off_targets_cfd", json=payload)
    assert resp.status_code == 200, resp.text
    body: dict[str, Any] = resp.json()
    return body


def test_perfect_match_scores_one(client: TestClient) -> None:
    spacer = "GTAACGGCAGACTTCTCCTC"
    body = _score(client, spacer=spacer, off_target_site=spacer)
    assert body["cfd_score"] == pytest.approx(1.0)
    assert body["n_mismatches"] == 0


def test_all_mismatch_scores_low(client: TestClient) -> None:
    spacer = "AAAAAAAAAAAAAAAAAAAA"
    off = "GGGGGGGGGGGGGGGGGGGG"
    body = _score(client, spacer=spacer, off_target_site=off)
    assert body["n_mismatches"] == 20
    assert 0.0 <= body["cfd_score"] <= 0.5


def test_pam_proximal_mismatch_lower_than_distal(client: TestClient) -> None:
    """A single mismatch at the PAM-proximal (3') end should reduce CFD more
    than the same nucleotide change at the PAM-distal (5') end. This is the
    position-weighting behavior of the Doench 2016 matrix."""
    spacer = "GTAACGGCAGACTTCTCCTC"

    # Position 1 (PAM-distal) mismatch: change first base G -> A
    # Spacer base = G, off-target base = A -> key (1, rG:dT) factor = 0.785714286
    off_distal = "A" + spacer[1:]
    body_distal = _score(client, spacer=spacer, off_target_site=off_distal)
    assert body_distal["n_mismatches"] == 1

    # Position 20 (PAM-proximal) mismatch: change last base C -> G
    # Spacer base = C, off-target base = G -> key (20, rC:dC) factor = 0.0
    off_proximal = spacer[:19] + "G"
    body_proximal = _score(client, spacer=spacer, off_target_site=off_proximal)
    assert body_proximal["n_mismatches"] == 1

    assert body_proximal["cfd_score"] < body_distal["cfd_score"]


def test_pam_term_canonical_vs_noncanonical(client: TestClient) -> None:
    """PAM=AGG (canonical NGG) should score higher than PAM=AAA."""
    spacer = "GTAACGGCAGACTTCTCCTC"
    # Use a single mismatch so the score isn't pinned at the boundary.
    off = "A" + spacer[1:]
    canonical = _score(client, spacer=spacer, off_target_site=off, pam="AGG")
    noncanonical = _score(client, spacer=spacer, off_target_site=off, pam="AAA")
    assert canonical["cfd_score"] > noncanonical["cfd_score"]
    assert noncanonical["cfd_score"] == 0.0


def test_score_within_bounds(client: TestClient) -> None:
    body = _score(
        client,
        spacer="GTAACGGCAGACTTCTCCTC",
        off_target_site="GTAAAGGCAGACTTCTCCTC",  # one mid-position mismatch
    )
    assert 0.0 <= body["cfd_score"] <= 1.0


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported.

    Stage 7C Round 2: tool is in REGISTRY (callable by the deterministic
    prelude) but NOT in the Phase 5 agent surface allowlist.
    """
    import shared.design_tools  # noqa: F401  -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_off_targets_cfd" in REGISTRY
    spec = REGISTRY["score_off_targets_cfd"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr", "base_editing", "prime_editing"})


def test_invalid_input_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/score_off_targets_cfd",
        json={"spacer": "ACGT", "off_target_site": "A" * 20},
    )
    assert resp.status_code == 422


def test_doench_2016_anchor_case(client: TestClient) -> None:
    """Doench 2016 Online Methods p. 12 worked example:

    'an rG:dA mismatch at position 7 coupled with an rC:dT mismatch at
    position 10 receives a CFD score of 0.57 × 0.87 = 0.50.'

    Reverse the matrix-key convention to construct the spacer / off-target
    pair that produces both mismatches:
      - matrix key (pos, rX:dY) means spacer base = X, protospacer-binding
        DNA base = Y, so off-target genomic base = complement(Y)
      - (7, rG:dA) → spacer pos 7 = G, off-target pos 7 = T (complement of A)
      - (10, rC:dT) → spacer pos 10 = C, off-target pos 10 = A (complement of T)

    Anchors the Stage-2 CFD matrix replacement (commit replacing the prior
    Stage-2-author-time matrix that drifted from STable 19 on 204/240 cells).
    """
    # Build a spacer that matches everywhere except positions 7 and 10:
    # AAAAAA + G + AA + C + AAAAAAAAAA  (20 nt)
    spacer = "AAAAAAGAACAAAAAAAAAA"
    # Off-target with rG:dA @ pos 7 and rC:dT @ pos 10:
    # AAAAAA + T + AA + A + AAAAAAAAAA  (20 nt)
    off = "AAAAAATAAAAAAAAAAAAA"

    # Use a canonical NGG PAM so PAM_FACTORS["GG"] = 1.0 (no PAM penalty
    # contribution; isolates the mismatch product).
    body = _score(client, spacer=spacer, off_target_site=off, pam="GGG")

    assert body["n_mismatches"] == 2
    # 0.571428571 × 0.866666667 × 1.0 ≈ 0.4952
    assert body["cfd_score"] == pytest.approx(0.4952, abs=0.001)
