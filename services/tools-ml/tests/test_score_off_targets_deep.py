"""Tests for the CRISPR-M deep off-target scoring endpoint.

The CRISPR-M PyTorch model is mocked everywhere by default so the test
suite never needs torch installed. The single `@pytest.mark.slow` test
exercises the real loader path -- opt in via `pytest -m slow` after
`pip install torch --index-url https://download.pytorch.org/whl/cpu`.
"""

from __future__ import annotations

from collections.abc import Iterator

import crispr_m as crispr_m_module
import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_cache() -> Iterator[None]:
    crispr_m_module.reset_crispr_m_cache()
    yield
    crispr_m_module.reset_crispr_m_cache()


def _install_fake_model(
    monkeypatch: pytest.MonkeyPatch,
    *,
    logit_value: float,
) -> dict[str, int]:
    """Patch the crispr_m module so the route runs without torch installed.

    The route layer calls `crispr_m.score_off_target` inside an
    `asyncio.to_thread`; we replace the whole function with a pure-Python
    sigmoid so no torch tensor is ever materialized. The returned counter
    lets callers assert call frequency.
    """
    import math

    call_counts: dict[str, int] = {"score": 0}

    def _fake_score(spacer: str, off_target_site: str) -> float:
        call_counts["score"] += 1
        return 1.0 / (1.0 + math.exp(-logit_value))

    monkeypatch.setattr(crispr_m_module, "score_off_target", _fake_score)
    return call_counts


def test_happy_path_returns_normalized_score(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_model(monkeypatch, logit_value=2.0)
    resp = client.post(
        "/tools/score_off_targets_deep",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "off_target_site": "GTAACGGCAGACTTCTCCTC",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["spacer"] == "GTAACGGCAGACTTCTCCTC"
    assert body["off_target_site"] == "GTAACGGCAGACTTCTCCTC"
    assert body["pam"] is None
    assert 0.0 <= body["crispr_m_score"] <= 1.0
    # sigmoid(2.0) ~= 0.8808
    assert body["crispr_m_score"] == pytest.approx(0.8807970779, rel=1e-6)
    assert body["model_id"] == "crispr_m_v1"
    # Real trained weights vendored 2026-05-24; placeholder flag must be absent.
    assert "placeholder_untrained_weights" not in body["notes"]


def test_get_crispr_m_model_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sentinel object placed in `_model` is returned on every call without
    re-loading from disk."""
    sentinel = object()
    monkeypatch.setattr(crispr_m_module, "_model", sentinel)
    first = crispr_m_module.get_crispr_m_model()
    second = crispr_m_module.get_crispr_m_model()
    assert first is sentinel
    assert second is sentinel
    assert first is second


def test_bulge_encoding_round_trip_flags_note(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A 21-nt off-target with a '-' (DNA bulge) passes the schema and reaches
    the inference path; the response notes the bulge encoding."""
    _install_fake_model(monkeypatch, logit_value=0.0)
    resp = client.post(
        "/tools/score_off_targets_deep",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "off_target_site": "GTAACGG-CAGACTTCTCCTC",  # 21 chars w/ a dash
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "dna_bulge_encoded" in body["notes"]
    assert "length_mismatch_handled_via_zero_padding" in body["notes"]
    # sigmoid(0) == 0.5
    assert body["crispr_m_score"] == pytest.approx(0.5, abs=1e-9)


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_off_targets_deep" in REGISTRY
    spec = REGISTRY["score_off_targets_deep"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr", "base_editing", "prime_editing"})


def test_invalid_input_rejected(client: TestClient) -> None:
    """Spacer must be 20-nt ACGT; reject shorter strings."""
    resp = client.post(
        "/tools/score_off_targets_deep",
        json={"spacer": "ACGT", "off_target_site": "A" * 20},
    )
    assert resp.status_code == 422


def test_off_target_with_lowercase_acgtn_accepted(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Schema permits lowercase + N in the off-target site."""
    _install_fake_model(monkeypatch, logit_value=0.5)
    resp = client.post(
        "/tools/score_off_targets_deep",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "off_target_site": "gtaacggnagacttctcctc",
        },
    )
    assert resp.status_code == 200, resp.text


@pytest.mark.slow
def test_real_model_load_and_inference(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opt-in: load the actual CRISPR-M placeholder weights and run inference.

    Requires torch installed in the test environment. Skipped by default
    via the `-m 'not slow'` deselection in pyproject.
    """
    import importlib.util

    if importlib.util.find_spec("torch") is None:
        pytest.skip("torch not installed; skip real-model path")

    score = crispr_m_module.score_off_target(
        spacer="GTAACGGCAGACTTCTCCTC",
        off_target_site="GTAACGGCAGACTTCTCCTC",
    )
    assert 0.0 <= score <= 1.0
