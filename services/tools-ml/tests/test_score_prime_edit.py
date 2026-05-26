"""Tests for the PRIDICT2.0 pegRNA scoring endpoint.

The PRIDICT2.0 PyTorch model is mocked everywhere by default so the test
suite never needs torch installed.
"""

from __future__ import annotations

import math
from collections.abc import Iterator

import pridict2 as pridict2_module
import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_cache() -> Iterator[None]:
    pridict2_module.reset_pridict2_cache()
    yield
    pridict2_module.reset_pridict2_cache()


def _install_fake_model(
    monkeypatch: pytest.MonkeyPatch,
    *,
    logit_value: float,
) -> dict[str, int]:
    call_counts: dict[str, int] = {"score": 0}

    def _fake_score(spacer: str, pbs: str, rt_template: str, target_context: str) -> float:
        call_counts["score"] += 1
        return 1.0 / (1.0 + math.exp(-logit_value))

    monkeypatch.setattr(pridict2_module, "score_prime_edit", _fake_score)
    return call_counts


def test_happy_path(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_model(monkeypatch, logit_value=0.0)
    resp = client.post(
        "/tools/score_prime_edit",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pbs": "CTTCTCCTCAG",
            "rt_template": "TGAGGAGAAGTCTGCC",
            "target_context": "A" * 50,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["spacer"] == "GTAACGGCAGACTTCTCCTC"
    assert body["pbs"] == "CTTCTCCTCAG"
    assert body["rt_template"] == "TGAGGAGAAGTCTGCC"
    # sigmoid(0) == 0.5
    assert body["pridict_score"] == pytest.approx(0.5, abs=1e-9)
    assert body["e_pridict_chromatin_modifier"] is None
    assert body["model_id"] == "pridict2_v1"
    assert "placeholder_untrained_weights" in body["notes"]
    assert "e_pridict_chromatin_modifier_deferred_v1" in body["notes"]


def test_get_pridict2_model_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    monkeypatch.setattr(pridict2_module, "_model", sentinel)
    first = pridict2_module.get_pridict2_model()
    second = pridict2_module.get_pridict2_model()
    assert first is sentinel
    assert second is sentinel


def test_registration_present() -> None:
    """Tool registers into REGISTRY with phases={5} and prime_editing only."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_prime_edit" in REGISTRY
    spec = REGISTRY["score_prime_edit"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"prime_editing"})


def test_invalid_pbs_rejected(client: TestClient) -> None:
    """PBS shorter than 8 nt must 422."""
    resp = client.post(
        "/tools/score_prime_edit",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pbs": "AC",  # too short
            "rt_template": "TGAGGAGAAGTCTGCC",
            "target_context": "A" * 50,
        },
    )
    assert resp.status_code == 422


def test_invalid_spacer_rejected(client: TestClient) -> None:
    """Spacer with non-ACGT bases must 422."""
    resp = client.post(
        "/tools/score_prime_edit",
        json={
            "spacer": "NNNNNNNNNNNNNNNNNNNN",
            "pbs": "CTTCTCCTCAG",
            "rt_template": "TGAGGAGAAGTCTGCC",
            "target_context": "A" * 50,
        },
    )
    assert resp.status_code == 422


@pytest.mark.slow
def test_real_model_load_and_inference() -> None:
    """Opt-in: load the actual PRIDICT2.0 placeholder weights and run inference."""
    import importlib.util

    if importlib.util.find_spec("torch") is None:
        pytest.skip("torch not installed; skip real-model path")

    score = pridict2_module.score_prime_edit(
        spacer="GTAACGGCAGACTTCTCCTC",
        pbs="CTTCTCCTCAG",
        rt_template="TGAGGAGAAGTCTGCC",
        target_context="A" * 50,
    )
    assert 0.0 <= score <= 1.0
