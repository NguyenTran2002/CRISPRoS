"""Tests for /tools/score_rna_on_target."""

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
        assert script_name == "score_rna_on_target"
        assert payload["spacer"]
        return response

    monkeypatch.setattr(r_bridge, "call_r_script", _fake_call_r_script)
    return counter


def test_happy_path_returns_rfx_cas13d_score(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_fake_r(monkeypatch, {"rfx_cas13d_score": 0.84})
    resp = client.post(
        "/tools/score_rna_on_target",
        json={
            "spacer": "GTAACGGCAGACTTCTCCTCAA",  # 22 nt
            "target_transcript_context": "A" * 35,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["spacer"] == "GTAACGGCAGACTTCTCCTCAA"
    assert body["rfx_cas13d_score"] == pytest.approx(0.84)
    assert body["model_id"] == "rfx_cas13d_v1"


def test_spacer_length_validator_rejects_short(client: TestClient) -> None:
    resp = client.post(
        "/tools/score_rna_on_target",
        json={
            "spacer": "GTAACGG",  # 7 nt, well below the 22-23 nt range
            "target_transcript_context": "A" * 35,
        },
    )
    assert resp.status_code == 422


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "score_rna_on_target" in REGISTRY
    spec = REGISTRY["score_rna_on_target"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"rna_editing"})
