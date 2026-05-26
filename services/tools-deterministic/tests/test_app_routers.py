"""Smoke test: all four Phase-2 tool routes are mounted under /tools/."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app import app
from fastapi import APIRouter
from fastapi.testclient import TestClient

from shared.errors import RemoteDispatchError


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def test_all_phase2_routes_mounted(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    paths = resp.json().get("paths", {})
    assert "/tools/lookup_variant" in paths
    assert "/tools/lookup_gene" in paths
    assert "/tools/lookup_disease" in paths
    assert "/tools/fetch_reference_sequence" in paths
    assert "/tools/lookup_uniprot_domains" in paths
    assert "/tools/design_prime_edit" in paths
    assert "/tools/search_off_targets_crispritz" in paths
    assert "/tools/lookup_validated_off_targets" in paths
    assert "/tools/design_epegrna_linker" in paths
    # Each is a POST endpoint.
    for path in (
        "/tools/lookup_variant",
        "/tools/lookup_gene",
        "/tools/lookup_disease",
        "/tools/fetch_reference_sequence",
        "/tools/lookup_uniprot_domains",
        "/tools/design_prime_edit",
        "/tools/search_off_targets_crispritz",
        "/tools/lookup_validated_off_targets",
        "/tools/design_epegrna_linker",
    ):
        assert "post" in paths[path], f"{path} missing POST method"


# --- RemoteDispatchError exception handler --------------------------------


_probe_router = APIRouter()


@_probe_router.get("/_probe/{status_str}")
async def _probe_endpoint(status_str: str) -> dict[str, str]:
    """Tiny probe route that raises RemoteDispatchError with a chosen status.

    Path param `status_str` is "none" -> status_code=None (transport
    error) or an int string -> that status_code.
    """
    status: int | None = None if status_str == "none" else int(status_str)
    raise RemoteDispatchError(
        tool_name="probe",
        endpoint_url="http://example/probe",
        status_code=status,
        body_excerpt="boom",
    )


# Mount once for the test session; idempotent if re-imported.
if not any(getattr(r, "path", "") == "/_probe/{status_str}" for r in app.routes):
    app.include_router(_probe_router)


@pytest.fixture
def probe_client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def test_upstream_429_becomes_503_with_retry_after(probe_client: TestClient) -> None:
    resp = probe_client.get("/_probe/429")
    assert resp.status_code == 503
    assert resp.headers.get("Retry-After") == "1"
    body = resp.json()
    assert body == {
        "tool": "probe",
        "upstream_status": 429,
        "detail": "upstream rate-limited",
    }


@pytest.mark.parametrize("upstream", [500, 502, 503, 504])
def test_upstream_5xx_becomes_502(probe_client: TestClient, upstream: int) -> None:
    resp = probe_client.get(f"/_probe/{upstream}")
    assert resp.status_code == 502
    assert "Retry-After" not in resp.headers
    body = resp.json()
    assert body == {
        "tool": "probe",
        "upstream_status": upstream,
        "detail": "upstream error",
    }


def test_upstream_transport_error_becomes_504(probe_client: TestClient) -> None:
    resp = probe_client.get("/_probe/none")
    assert resp.status_code == 504
    body = resp.json()
    assert body == {
        "tool": "probe",
        "upstream_status": None,
        "detail": "upstream unreachable",
    }


def test_upstream_other_status_becomes_502(probe_client: TestClient) -> None:
    # An off-the-wall upstream status (418) maps to wrapper 502 ("upstream error").
    resp = probe_client.get("/_probe/418")
    assert resp.status_code == 502
    body = resp.json()
    assert body["upstream_status"] == 418
    assert body["detail"] == "upstream error"
