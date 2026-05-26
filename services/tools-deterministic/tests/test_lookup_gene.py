"""Tests for the lookup_gene tool and its remote-stub registration."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import tools.lookup_gene as lookup_gene_module
from app import app
from fastapi.testclient import TestClient

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (_FIXTURES / name).open(encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


class _StubNCBIClient:
    def __init__(
        self,
        *,
        esearch_response: dict[str, Any] | None = None,
        esummary_response: dict[str, Any] | None = None,
    ) -> None:
        self._esearch = esearch_response
        self._esummary = esummary_response
        self.esearch_calls: list[dict[str, Any]] = []
        self.esummary_calls: list[dict[str, Any]] = []

    async def esearch(self, db: str, term: str, retmax: int = 5) -> dict[str, Any]:
        self.esearch_calls.append({"db": db, "term": term, "retmax": retmax})
        if self._esearch is None:
            raise AssertionError("esearch should not have been called")
        return self._esearch

    async def esummary(self, db: str, ids: list[str]) -> dict[str, Any]:
        self.esummary_calls.append({"db": db, "ids": list(ids)})
        if self._esummary is None:
            raise AssertionError("esummary should not have been called")
        return self._esummary


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_ncbi_stub(monkeypatch: pytest.MonkeyPatch, stub: _StubNCBIClient) -> None:
    monkeypatch.setattr(lookup_gene_module, "get_ncbi_client", lambda: stub)


def _install_hgnc_stub(
    monkeypatch: pytest.MonkeyPatch,
    response: dict[str, Any] | None,
    *,
    record_calls: list[str] | None = None,
) -> None:
    async def _fake(symbol: str) -> dict[str, Any] | None:
        if record_calls is not None:
            record_calls.append(symbol)
        return response

    monkeypatch.setattr(lookup_gene_module, "fetch_hgnc_by_symbol", _fake)


def test_happy_path_bcl11a(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    ncbi = _StubNCBIClient(
        esearch_response=_load_fixture("gene_esearch_bcl11a.json"),
        esummary_response=_load_fixture("gene_esummary_bcl11a.json"),
    )
    _install_ncbi_stub(monkeypatch, ncbi)

    hgnc_doc = _load_fixture("hgnc_bcl11a.json")["response"]["docs"][0]
    hgnc_calls: list[str] = []
    _install_hgnc_stub(monkeypatch, hgnc_doc, record_calls=hgnc_calls)

    resp = client.post("/tools/lookup_gene", json={"query": "BCL11A"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "BCL11A"
    assert body["ncbi_gene_id"] == "53335"
    assert body["hgnc_id"] == "HGNC:13221"
    assert body["hgnc_symbol"] == "BCL11A"
    # Paralog discipline.
    assert body["hgnc_symbol"] != "BCL11B"
    assert body["mane_select_transcript"] is not None
    assert body["mane_select_transcript"].startswith("NM_")
    assert body["description"] == "BAF chromatin remodeling complex subunit BCL11A"
    assert body["chromosome"] == "2"
    assert body["type_of_gene"] == "Official"
    assert "EVI9" in body["aliases"]
    assert ncbi.esearch_calls == [
        {"db": "gene", "term": "BCL11A[Sym] AND human[Organism]", "retmax": 1}
    ]
    assert ncbi.esummary_calls == [{"db": "gene", "ids": ["53335"]}]
    assert hgnc_calls == ["BCL11A"]


def test_unresolved_gene_returns_all_none(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    ncbi = _StubNCBIClient(
        esearch_response={"esearchresult": {"count": "0", "idlist": []}},
    )
    _install_ncbi_stub(monkeypatch, ncbi)
    _install_hgnc_stub(monkeypatch, None)

    resp = client.post("/tools/lookup_gene", json={"query": "NOSUCHGENE"})
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "query": "NOSUCHGENE",
        "ncbi_gene_id": None,
        "hgnc_id": None,
        "hgnc_symbol": None,
        "aliases": [],
        "description": None,
        "chromosome": None,
        "type_of_gene": None,
        "mane_select_transcript": None,
    }
    assert ncbi.esummary_calls == []


def test_hgnc_no_record_returns_ncbi_only(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    ncbi = _StubNCBIClient(
        esearch_response=_load_fixture("gene_esearch_bcl11a.json"),
        esummary_response=_load_fixture("gene_esummary_bcl11a.json"),
    )
    _install_ncbi_stub(monkeypatch, ncbi)
    _install_hgnc_stub(monkeypatch, None)

    resp = client.post("/tools/lookup_gene", json={"query": "BCL11A"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ncbi_gene_id"] == "53335"
    assert body["hgnc_id"] is None
    assert body["hgnc_symbol"] is None
    assert body["mane_select_transcript"] is None
    assert body["description"] == "BAF chromatin remodeling complex subunit BCL11A"


def test_numeric_query_skips_esearch(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    ncbi = _StubNCBIClient(
        esearch_response=None,
        esummary_response=_load_fixture("gene_esummary_bcl11a.json"),
    )
    _install_ncbi_stub(monkeypatch, ncbi)
    hgnc_doc = _load_fixture("hgnc_bcl11a.json")["response"]["docs"][0]
    _install_hgnc_stub(monkeypatch, hgnc_doc)

    resp = client.post("/tools/lookup_gene", json={"query": "53335"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ncbi_gene_id"] == "53335"
    assert body["hgnc_symbol"] == "BCL11A"
    assert ncbi.esearch_calls == []
    assert ncbi.esummary_calls == [{"db": "gene", "ids": ["53335"]}]


def test_remote_stub_registered_after_import_resolution_tools() -> None:
    """Importing shared.resolution_tools side-effects lookup_gene into REGISTRY."""
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.resolution_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['lookup_gene']\n"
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
    assert lines[0] == "http://tools-deterministic:8002/tools/lookup_gene"
    assert lines[1] == "[2]"
    assert lines[2] == "True"
