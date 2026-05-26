"""Tests for the lookup_uniprot_domains tool and its remote-stub registration."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import tools.lookup_uniprot_domains as lookup_uniprot_module
from app import app
from fastapi.testclient import TestClient

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (_FIXTURES / name).open(encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


class _StubUniprotClient:
    def __init__(
        self,
        *,
        search_response: dict[str, Any] | None = None,
        entry_response: dict[str, Any] | None = None,
    ) -> None:
        self._search = search_response
        self._entry = entry_response
        self.search_calls: list[str] = []
        self.entry_calls: list[str] = []

    async def search_by_gene(self, gene_symbol: str) -> dict[str, Any] | None:
        self.search_calls.append(gene_symbol)
        return self._search

    async def fetch_entry(self, accession: str) -> dict[str, Any] | None:
        self.entry_calls.append(accession)
        return self._entry


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_stub(monkeypatch: pytest.MonkeyPatch, stub: _StubUniprotClient) -> None:
    monkeypatch.setattr(lookup_uniprot_module, "get_uniprot_client", lambda: stub)


def test_resolve_by_gene_symbol_hbb(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubUniprotClient(
        search_response=_load_fixture("uniprot_search_hbb.json")["results"][0],
        entry_response=_load_fixture("uniprot_entry_hbb.json"),
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_uniprot_domains", json={"gene_symbol": "HBB"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["uniprot_id"] == "P68871"
    assert body["recommended_name"] == "Hemoglobin subunit beta"
    assert body["length"] == 147
    assert len(body["domains"]) >= 1
    # Globin domain present
    domain_names = {d["name"] for d in body["domains"]}
    assert "Globin" in domain_names
    # "Chain" features are NOT included.
    assert all(d["feature_type"] != "Chain" for d in body["domains"])
    # No position filter requested → features_at_position is None.
    assert body["features_at_position"] is None
    assert stub.search_calls == ["HBB"]
    assert stub.entry_calls == ["P68871"]


def test_resolve_by_uniprot_id_skips_search(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = _StubUniprotClient(
        search_response=None,  # must not be called
        entry_response=_load_fixture("uniprot_entry_hbb.json"),
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_uniprot_domains", json={"uniprot_id": "P68871"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["uniprot_id"] == "P68871"
    assert body["recommended_name"] == "Hemoglobin subunit beta"
    assert stub.search_calls == []  # search endpoint never invoked
    assert stub.entry_calls == ["P68871"]


def test_unresolved_gene_returns_all_none(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = _StubUniprotClient(search_response=None, entry_response=None)
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_uniprot_domains", json={"gene_symbol": "NOSUCHGENE"})
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "uniprot_id": None,
        "recommended_name": None,
        "length": None,
        "domains": [],
        "features_at_position": None,
    }
    assert stub.entry_calls == []  # never fetched


def test_protein_position_filter(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubUniprotClient(
        search_response=_load_fixture("uniprot_search_hbb.json")["results"][0],
        entry_response=_load_fixture("uniprot_entry_hbb.json"),
    )
    _install_stub(monkeypatch, stub)

    # Position 7 should overlap Globin (4..147) but not the Region (50..90) or
    # the single-residue Binding site at 64.
    resp = client.post(
        "/tools/lookup_uniprot_domains",
        json={"gene_symbol": "HBB", "protein_position": 7},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["features_at_position"] is not None
    overlapping_names = {f["name"] for f in body["features_at_position"]}
    assert "Globin" in overlapping_names
    assert "Heme binding pocket" not in overlapping_names
    assert "Heme distal binding site" not in overlapping_names


def test_protein_position_filter_no_overlap(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = _StubUniprotClient(
        search_response=_load_fixture("uniprot_search_hbb.json")["results"][0],
        entry_response=_load_fixture("uniprot_entry_hbb.json"),
    )
    _install_stub(monkeypatch, stub)

    resp = client.post(
        "/tools/lookup_uniprot_domains",
        json={"gene_symbol": "HBB", "protein_position": 99999},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["features_at_position"] == []


def test_remote_stub_registered_after_import_characterization_tools() -> None:
    """Importing shared.characterization_tools side-effects lookup_uniprot_domains into REGISTRY."""
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.characterization_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['lookup_uniprot_domains']\n"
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
    assert lines[0] == "http://tools-deterministic:8002/tools/lookup_uniprot_domains"
    assert lines[1] == "[3]"
    assert lines[2] == "True"
