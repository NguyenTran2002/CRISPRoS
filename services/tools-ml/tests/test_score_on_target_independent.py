"""Tests for the DeepMEns independent on-target scoring endpoint.

The DeepMEns PyTorch model is mocked everywhere by default so the test
suite never needs torch installed. The single `@pytest.mark.slow` test
exercises the real loader path -- opt in via `pytest -m slow` after
`pip install torch --index-url https://download.pytorch.org/whl/cpu`.
"""

from __future__ import annotations

import math
from collections.abc import Iterator

import deepmens as deepmens_module
import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_cache() -> Iterator[None]:
    deepmens_module.reset_deepmens_cache()
    yield
    deepmens_module.reset_deepmens_cache()


def _install_fake_model(
    monkeypatch: pytest.MonkeyPatch,
    *,
    logit_value: float,
) -> dict[str, int]:
    call_counts: dict[str, int] = {"score": 0}

    def _fake_score(spacer: str, target_context: str) -> float:
        call_counts["score"] += 1
        return 1.0 / (1.0 + math.exp(-logit_value))

    monkeypatch.setattr(deepmens_module, "score_on_target", _fake_score)
    return call_counts


def test_happy_path_returns_normalized_score(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_model(monkeypatch, logit_value=1.0)
    resp = client.post(
        "/tools/score_on_target_independent",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "target_context": "A" * 30,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["spacer"] == "GTAACGGCAGACTTCTCCTC"
    assert 0.0 <= body["score"] <= 1.0
    # sigmoid(1.0) ~= 0.7310585786
    assert body["score"] == pytest.approx(0.7310585786, rel=1e-6)
    assert body["score_scale"] == "zero_to_one"
    assert body["scorer_id"] == "deepmens_v1"
    # Real trained weights vendored 2026-05-24; placeholder flag must be absent.
    assert "placeholder_untrained_weights" not in body["notes"]


def test_get_deepmens_model_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sentinel object placed in `_model` is returned on every call without
    re-loading from disk."""
    sentinel = object()
    monkeypatch.setattr(deepmens_module, "_model", sentinel)
    first = deepmens_module.get_deepmens_model()
    second = deepmens_module.get_deepmens_model()
    assert first is sentinel
    assert second is sentinel


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_on_target_independent" in REGISTRY
    spec = REGISTRY["score_on_target_independent"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr"})


def test_invalid_spacer_rejected(client: TestClient) -> None:
    """Spacer must be 20-nt ACGT; reject shorter strings."""
    resp = client.post(
        "/tools/score_on_target_independent",
        json={"spacer": "ACGT", "target_context": "A" * 30},
    )
    assert resp.status_code == 422


def test_short_target_context_rejected(client: TestClient) -> None:
    """target_context must be ≥30 nt."""
    resp = client.post(
        "/tools/score_on_target_independent",
        json={"spacer": "GTAACGGCAGACTTCTCCTC", "target_context": "A" * 10},
    )
    assert resp.status_code == 422


@pytest.mark.slow
def test_real_model_load_and_inference() -> None:
    """Opt-in: load the actual DeepMEns placeholder weights and run inference."""
    import importlib.util

    if importlib.util.find_spec("torch") is None:
        pytest.skip("torch not installed; skip real-model path")

    score = deepmens_module.score_on_target(spacer="GTAACGGCAGACTTCTCCTC", target_context="A" * 30)
    assert 0.0 <= score <= 1.0
