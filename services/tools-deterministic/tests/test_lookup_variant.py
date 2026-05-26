"""Tests for the lookup_variant tool and its remote-stub registration."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import tools.lookup_variant as lookup_variant_module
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
        esearch_response: dict[str, Any],
        esummary_response: dict[str, Any] | None = None,
    ) -> None:
        self._esearch = esearch_response
        self._esummary = esummary_response
        self.esearch_calls: list[dict[str, Any]] = []
        self.esummary_calls: list[dict[str, Any]] = []

    async def esearch(self, db: str, term: str, retmax: int = 5) -> dict[str, Any]:
        self.esearch_calls.append({"db": db, "term": term, "retmax": retmax})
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


def _install_stub(monkeypatch: pytest.MonkeyPatch, stub: _StubNCBIClient) -> None:
    monkeypatch.setattr(lookup_variant_module, "get_ncbi_client", lambda: stub)


def test_happy_path_hbb_e6v(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=_load_fixture("clinvar_esummary_hbb_e6v.json"),
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "HBB E6V"
    assert body["total_hits"] == 1
    assert len(body["records"]) == 1
    record = body["records"][0]
    assert record["vcv_id"] == "VCV000017580"
    assert record["gene_symbol"] == "HBB"
    assert record["classification"] == "Pathogenic"
    assert record["review_status"] == ("criteria provided, multiple submitters, no conflicts")
    assert record["last_evaluated"] == "2024-06-01"
    assert record["hgvs_canonical"] == "NM_000518.5(HBB):c.20A>T (p.Glu7Val)"
    assert record["raw_clinvar_url"] == "https://www.ncbi.nlm.nih.gov/clinvar/variation/17580/"
    assert stub.esearch_calls == [{"db": "clinvar", "term": "HBB E6V", "retmax": 5}]
    assert stub.esummary_calls == [{"db": "clinvar", "ids": ["17580"]}]


def test_no_hits_returns_empty_records(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubNCBIClient(
        esearch_response={"esearchresult": {"count": "0", "idlist": []}},
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "no-such-variant"})
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"query": "no-such-variant", "records": [], "total_hits": 0}
    assert stub.esummary_calls == []


def test_defensive_parse_missing_clinical_significance(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    minimal_summary = {
        "result": {
            "uids": ["17580"],
            "17580": {
                "uid": "17580",
                "accession": "VCV000017580",
                "variation_set": [
                    {
                        "variation_name": "NM_000518.5(HBB):c.20A>T",
                        "genes": [{"symbol": "HBB"}],
                    }
                ],
            },
        }
    }
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=minimal_summary,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    body = resp.json()
    record = body["records"][0]
    assert record["classification"] is None
    assert record["review_status"] is None
    assert record["last_evaluated"] is None
    assert record["vcv_id"] == "VCV000017580"
    assert record["gene_symbol"] == "HBB"


def test_modern_shape_top_level_genes_and_germline_classification(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Modern NCBI ClinVar esummary shape: top-level `genes` + `germline_classification`."""
    modern_summary = {
        "result": {
            "uids": ["17580"],
            "17580": {
                "uid": "17580",
                "accession": "VCV000017580",
                "title": "NM_000518.5(HBB):c.20A>T (p.Glu7Val) AND Sickle cell anemia",
                "genes": [
                    {"symbol": "HBB", "geneid": "3043", "strand": "-1"}
                ],
                "germline_classification": {
                    "description": "Pathogenic",
                    "review_status": "reviewed by expert panel",
                    "last_evaluated": "2023/05/01",
                },
                "oncogenicity_classification": {
                    "description": "Not oncogenic",
                    "review_status": "no assertion",
                    "last_evaluated": "2022/01/01",
                },
            },
        }
    }
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=modern_summary,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    record = resp.json()["records"][0]
    assert record["gene_symbol"] == "HBB"
    assert record["classification"] == "Pathogenic"
    assert record["review_status"] == "reviewed by expert panel"
    assert record["last_evaluated"] == "2023/05/01"
    # title-derived HGVS (variation_set absent), split on " AND ".
    assert record["hgvs_canonical"] == "NM_000518.5(HBB):c.20A>T (p.Glu7Val)"
    assert record["vcv_id"] == "VCV000017580"


def test_legacy_shape_nested_genes_and_clinical_significance(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Legacy shape: genes nested in variation_set[]; classification under clinical_significance."""
    legacy_summary = {
        "result": {
            "uids": ["17580"],
            "17580": {
                "uid": "17580",
                "accession": "VCV000017580",
                "variation_set": [
                    {
                        "variation_name": "NM_000518.5(HBB):c.20A>T (p.Glu7Val)",
                        "canonical_spdi": "NC_000011.10:5227021:T:A",
                        "genes": [{"symbol": "HBB", "geneid": "3043"}],
                    }
                ],
                "clinical_significance": {
                    "description": "Pathogenic",
                    "review_status": "criteria provided, multiple submitters, no conflicts",
                    "last_evaluated": "2024-06-01",
                },
            },
        }
    }
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=legacy_summary,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    record = resp.json()["records"][0]
    assert record["gene_symbol"] == "HBB"
    assert record["classification"] == "Pathogenic"
    assert record["review_status"] == "criteria provided, multiple submitters, no conflicts"
    assert record["last_evaluated"] == "2024-06-01"
    assert record["hgvs_canonical"] == "NM_000518.5(HBB):c.20A>T (p.Glu7Val)"


def test_hybrid_shape_prefers_top_level_genes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When entry has BOTH top-level genes and variation_set[].genes, pick top-level."""
    hybrid_summary = {
        "result": {
            "uids": ["17580"],
            "17580": {
                "uid": "17580",
                "accession": "VCV000017580",
                "genes": [{"symbol": "HBB", "geneid": "3043"}],
                "variation_set": [
                    {
                        "variation_name": "NM_000518.5(HBB):c.20A>T (p.Glu7Val)",
                        "genes": [{"symbol": "HBB_LEGACY_STALE", "geneid": "9999"}],
                    }
                ],
                "germline_classification": {
                    "description": "Pathogenic",
                    "review_status": "reviewed by expert panel",
                    "last_evaluated": "2023/05/01",
                },
            },
        }
    }
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=hybrid_summary,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    record = resp.json()["records"][0]
    # Must come from top-level genes, NOT from variation_set[0].genes.
    assert record["gene_symbol"] == "HBB"
    assert record["classification"] == "Pathogenic"


def test_missing_all_optional_fields_returns_none_gracefully(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Entry with no genes, no classification dicts, no variation_set: graceful None."""
    minimal_summary = {
        "result": {
            "uids": ["17580"],
            "17580": {
                "uid": "17580",
                "accession": "VCV000017580",
            },
        }
    }
    stub = _StubNCBIClient(
        esearch_response=_load_fixture("clinvar_esearch_hbb_e6v.json"),
        esummary_response=minimal_summary,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_variant", json={"query": "HBB E6V"})
    assert resp.status_code == 200
    record = resp.json()["records"][0]
    assert record["vcv_id"] == "VCV000017580"
    assert record["gene_symbol"] is None
    assert record["classification"] is None
    assert record["review_status"] is None
    assert record["last_evaluated"] is None
    assert record["hgvs_canonical"] is None
    assert record["raw_clinvar_url"] == "https://www.ncbi.nlm.nih.gov/clinvar/variation/17580/"


def test_remote_stub_registered_after_import_resolution_tools() -> None:
    """Importing shared.resolution_tools side-effects lookup_variant into REGISTRY.

    Runs in a subprocess so it cannot inherit registry state.
    """
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.resolution_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['lookup_variant']\n"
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
    assert lines[0] == "http://tools-deterministic:8002/tools/lookup_variant"
    assert lines[1] == "[2]"
    assert lines[2] == "True"
