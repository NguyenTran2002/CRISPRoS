"""Tests for /tools/design_sgrnas.

The R bridge is mocked at the tool-module level so no test invokes
Rscript.
"""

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
        assert script_name == "design_sgrnas"
        assert payload["gene_symbol"]
        return response

    monkeypatch.setattr(r_bridge, "call_r_script", _fake_call_r_script)
    return counter


def test_happy_path_returns_sgrna_candidates(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    counter = _install_fake_r(
        monkeypatch,
        {
            "sgrnas": [
                {
                    "spacer": "GTAACGGCAGACTTCTCCTC",
                    "pam": "AGG",
                    "strand": "+",
                    "chrom": "chr2",
                    "start": 60490100,
                    "end": 60490119,
                    "target_context": "ACGTACGTACGTACGTGTAACGGCAGACTTCTCCTCAGG",
                },
            ],
            "note": None,
        },
    )
    resp = client.post(
        "/tools/design_sgrnas",
        json={
            "gene_symbol": "BCL11A",
            "target_region": "chr2:60490000-60495000",
            "pam_pattern": "NGG",
            "cas_variant": "SpCas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["gene_symbol"] == "BCL11A"
    assert body["pam_pattern"] == "NGG"
    assert body["cas_variant"] == "SpCas9"
    assert len(body["sgrnas"]) == 1
    assert body["sgrnas"][0]["spacer"] == "GTAACGGCAGACTTCTCCTC"
    assert body["sgrnas"][0]["strand"] == "+"
    assert counter["calls"] == 1


def test_invalid_pam_pattern_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/design_sgrnas",
        json={
            "gene_symbol": "BCL11A",
            "pam_pattern": "NAG",  # not in the literal set
            "cas_variant": "SpCas9",
        },
    )
    assert resp.status_code == 422


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "design_sgrnas" in REGISTRY
    spec = REGISTRY["design_sgrnas"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"nhej", "hdr"})
