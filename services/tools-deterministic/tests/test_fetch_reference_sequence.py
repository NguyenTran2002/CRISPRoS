"""Tests for the fetch_reference_sequence tool and its remote-stub registration."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import tools.fetch_reference_sequence as fetch_module
from app import app
from fastapi.testclient import TestClient

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_text(name: str) -> str:
    return (_FIXTURES / name).read_text(encoding="utf-8")


class _StubNCBIClient:
    def __init__(self, *, efetch_response: str) -> None:
        self._response = efetch_response
        self.efetch_calls: list[dict[str, Any]] = []

    async def efetch(
        self,
        db: str,
        ids: list[str],
        rettype: str,
        retmode: str = "text",
        **extra_params: str | int,
    ) -> str:
        self.efetch_calls.append(
            {
                "db": db,
                "ids": list(ids),
                "rettype": rettype,
                "retmode": retmode,
                **extra_params,
            }
        )
        return self._response


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_stub(monkeypatch: pytest.MonkeyPatch, stub: _StubNCBIClient) -> None:
    monkeypatch.setattr(fetch_module, "get_ncbi_client", lambda: stub)


def test_happy_path_50nt_window_hbb(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(efetch_response=_load_text("hbb_50nt_window.fasta"))
    _install_stub(monkeypatch, stub)

    resp = client.post(
        "/tools/fetch_reference_sequence",
        json={
            "accession": "NC_000011.10",
            "start": 5226977,
            "end": 5227026,
            "strand": "+",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["accession"] == "NC_000011.10"
    assert body["start"] == 5226977
    assert body["end"] == 5227026
    assert body["strand"] == "+"
    assert body["assembly"] == "GRCh38.p14"
    assert len(body["sequence"]) == 50
    assert set(body["sequence"]) <= set("ACGTN")
    # Sequence in the fixture (HBB-region window) — verifies header stripping.
    assert body["sequence"] == "GTAACGGCAGACTTCTCCTCAGGAGTCAGATGCACCATGGTGCATCTGAC"

    call = stub.efetch_calls[0]
    assert call["db"] == "nuccore"
    assert call["ids"] == ["NC_000011.10"]
    assert call["rettype"] == "fasta"
    assert call["retmode"] == "text"
    assert call["seq_start"] == 5226977
    assert call["seq_stop"] == 5227026
    assert call["strand"] == 1


def test_end_before_start_returns_422(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(efetch_response="should-not-be-called")
    _install_stub(monkeypatch, stub)

    resp = client.post(
        "/tools/fetch_reference_sequence",
        json={"accession": "NC_000011.10", "start": 100, "end": 50},
    )
    assert resp.status_code == 422
    assert stub.efetch_calls == []


def test_window_over_100kb_returns_422(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(efetch_response="should-not-be-called")
    _install_stub(monkeypatch, stub)

    resp = client.post(
        "/tools/fetch_reference_sequence",
        json={"accession": "NC_000011.10", "start": 1, "end": 100_001},
    )
    assert resp.status_code == 422
    assert stub.efetch_calls == []


def test_unexpected_length_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RemoteDispatchError from the tool is caught by the app exception
    handler and rendered as a structured 502 response (see app.py's
    `_remote_dispatch_error_handler`). status_code=None (this is an
    internally-raised RemoteDispatchError on a length mismatch, not an
    upstream HTTP error) is mapped to wrapper 504 ("upstream unreachable").
    """
    # Asks for 50nt but the fixture returns only 10nt.
    stub = _StubNCBIClient(efetch_response=">NC_000011.10:1-10\nACGTACGTAC\n")
    _install_stub(monkeypatch, stub)

    with TestClient(app) as c:
        resp = c.post(
            "/tools/fetch_reference_sequence",
            json={
                "accession": "NC_000011.10",
                "start": 5226977,
                "end": 5227026,
                "strand": "+",
            },
        )
    assert resp.status_code == 504
    body = resp.json()
    assert body["tool"] == "ncbi_client"
    assert body["upstream_status"] is None
    assert body["detail"] == "upstream unreachable"


def test_minus_strand_passes_strand_2(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(efetch_response=_load_text("hbb_50nt_window.fasta"))
    _install_stub(monkeypatch, stub)

    resp = client.post(
        "/tools/fetch_reference_sequence",
        json={
            "accession": "NC_000011.10",
            "start": 5226977,
            "end": 5227026,
            "strand": "-",
        },
    )
    assert resp.status_code == 200
    assert stub.efetch_calls[0]["strand"] == 2


def test_remote_stub_registered_after_import_resolution_tools() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.resolution_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['fetch_reference_sequence']\n"
        "print(spec.endpoint_url)\n"
        "print(sorted(spec.phases))\n"
        "print(spec.handler is None)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = result.stdout.strip().splitlines()
    assert lines[0] == "http://tools-deterministic:8002/tools/fetch_reference_sequence"
    # Stage 7C (2026-05-25): fetch_reference_sequence is also exposed in
    # Phase 5 so base-editing sub-loops can fetch target_region_sequence
    # when only chrN:start-end coordinates were lifted in Phase 4.
    assert lines[1] == "[2, 5]"
    assert lines[2] == "True"
