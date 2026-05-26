"""Smoke test: the characterize_variant_effect route is mounted under /tools/."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def test_characterize_variant_effect_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/characterize_variant_effect" in paths
    assert "post" in paths["/tools/characterize_variant_effect"]


def test_score_off_targets_cfd_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_off_targets_cfd" in paths
    assert "post" in paths["/tools/score_off_targets_cfd"]


def test_score_off_targets_deep_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_off_targets_deep" in paths
    assert "post" in paths["/tools/score_off_targets_deep"]


def test_design_sgrnas_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/design_sgrnas" in paths
    assert "post" in paths["/tools/design_sgrnas"]


def test_score_on_target_primary_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_on_target_primary" in paths
    assert "post" in paths["/tools/score_on_target_primary"]


def test_score_rna_on_target_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_rna_on_target" in paths
    assert "post" in paths["/tools/score_rna_on_target"]


def test_score_on_target_independent_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_on_target_independent" in paths
    assert "post" in paths["/tools/score_on_target_independent"]


def test_design_base_edit_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/design_base_edit" in paths
    assert "post" in paths["/tools/design_base_edit"]


def test_score_prime_edit_route_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/score_prime_edit" in paths
    assert "post" in paths["/tools/score_prime_edit"]
