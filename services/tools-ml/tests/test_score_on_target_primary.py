"""Tests for /tools/score_on_target_primary."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
import r_bridge
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_fake_r(monkeypatch: pytest.MonkeyPatch, response: dict[str, Any]) -> dict[str, int]:
    counter = {"calls": 0}

    def _fake_call_r_script(script_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        counter["calls"] += 1
        assert script_name == "score_on_target_primary"
        return response

    monkeypatch.setattr(r_bridge, "call_r_script", _fake_call_r_script)
    return counter


def test_happy_path_deepspcas9(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_r(monkeypatch, {"score": 0.73, "score_scale": "zero_to_one"})
    resp = client.post(
        "/tools/score_on_target_primary",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pam": "AGG",
            "target_context": "A" * 4 + "GTAACGGCAGACTTCTCCTC" + "AGG" + "TTT",  # 30 nt
            "cas_variant": "SpCas9",
            "scorer_choice": "deepspcas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cas_variant"] == "SpCas9"
    assert body["scorer_choice"] == "deepspcas9"
    assert body["score"] == pytest.approx(0.73)
    assert body["score_scale"] == "zero_to_one"


def test_rfxcas13d_scorer_choice_round_trips(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_r(monkeypatch, {"score": 1.42, "score_scale": "z_score"})
    resp = client.post(
        "/tools/score_on_target_primary",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTCAA",  # 22 nt for RfxCas13d
            "pam": "NNN",  # placeholder; RNA Cas13d does not use a DNA PAM
            "target_context": "G" * 35,
            "cas_variant": "RfxCas13d",
            "scorer_choice": "rfxcas13d",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["scorer_choice"] == "rfxcas13d"
    assert body["cas_variant"] == "RfxCas13d"
    assert body["score"] == pytest.approx(1.42)
    assert body["score_scale"] == "z_score"


def test_invalid_cas_variant_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/score_on_target_primary",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pam": "AGG",
            "target_context": "A" * 30,
            "cas_variant": "Cpf1",  # not in the Literal set
            "scorer_choice": "deepspcas9",
        },
    )
    assert resp.status_code == 422


@pytest.mark.slow
def test_real_rscript_deepspcas9_returns_real_score() -> None:
    """Opt-in: invoke the real Rscript subprocess against crisprScore.

    Regression test for the 2026-05-25 fix: prior to the rewrite, the R
    script passed a data.frame to getXxxScores() and failed with
    `is.character(sequences) is not TRUE` on every call, plus referenced
    `getCRISPRonScores` / `getRfxCas13dScores` which are not exported by
    the installed crisprScore. The fix routes the SpCas9 sequence-only
    requests (deepspcas9 / deephf / crispron) to RuleSet1 (pure R, no
    Python toolchain bootstrap needed).

    Skips when `Rscript` is not available on PATH (host dev environments
    without the tools-ml R stack installed; the container always has it).
    """
    import importlib.util
    import shutil

    if shutil.which("Rscript") is None:
        pytest.skip("Rscript not on PATH; this test must run inside tools-ml container")
    if importlib.util.find_spec("r_bridge") is None:
        pytest.skip("r_bridge module not importable in this env")

    import r_bridge  # type: ignore[import-not-found]

    result = r_bridge.call_r_script(
        "score_on_target_primary",
        {
            "spacer": "GTAACGGCAGACTTCTCCTC",
            "pam": "AGG",
            "target_context": "AAAA" + "GTAACGGCAGACTTCTCCTC" + "AGG" + "TTT",
            "cas_variant": "SpCas9",
            "scorer_choice": "deepspcas9",
        },
    )
    assert "error" not in result, result
    assert "score" in result and isinstance(result["score"], int | float)
    assert result["score_scale"] == "zero_to_one"
    # RuleSet1 emits scores in [0, 1] by construction.
    assert 0.0 <= float(result["score"]) <= 1.0


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_on_target_primary" in REGISTRY
    spec = REGISTRY["score_on_target_primary"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr", "rna_editing"})
