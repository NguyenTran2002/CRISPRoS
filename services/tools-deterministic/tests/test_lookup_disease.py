"""Tests for the lookup_disease tool and its remote-stub registration."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import omim_client as omim_client_module
import pytest
import tools.lookup_disease as lookup_disease_module
from app import app
from fastapi.testclient import TestClient
from pydantic import SecretStr

from shared.config import Settings, get_settings, reset_settings_cache
from shared.errors import RemoteDispatchError

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (_FIXTURES / name).open(encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


class _StubOMIMClient:
    def __init__(
        self,
        *,
        search_response: dict[str, Any] | None,
        entry_response: dict[str, Any] | None = None,
    ) -> None:
        self._search = search_response
        self._entry = entry_response
        self.search_calls: list[str] = []
        self.entry_calls: list[str] = []

    async def search(self, query: str) -> dict[str, Any]:
        self.search_calls.append(query)
        if self._search is None:
            raise AssertionError("search should not have been called")
        return self._search

    async def entry(
        self, mim_number: str, include: str = "geneMap,textSectionList"
    ) -> dict[str, Any]:
        self.entry_calls.append(mim_number)
        if self._entry is None:
            raise AssertionError("entry should not have been called")
        return self._entry


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_stub(monkeypatch: pytest.MonkeyPatch, stub: _StubOMIMClient) -> None:
    monkeypatch.setattr(lookup_disease_module, "get_omim_client", lambda: stub)


def test_happy_path_sickle_cell(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubOMIMClient(
        search_response=_load_fixture("omim_search_sickle.json"),
        entry_response=_load_fixture("omim_entry_sickle.json"),
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_disease", json={"query": "Sickle cell anemia"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "Sickle cell anemia"
    assert body["mim_number"] == "603903"
    assert body["preferred_title"] == "SICKLE CELL ANEMIA"
    assert "SICKLE CELL DISEASE" in body["alternative_titles"]
    assert "HEMOGLOBIN S DISEASE" in body["alternative_titles"]
    assert body["gene_associations"] == [
        {
            "gene_symbol": "HBB",
            "gene_mim": "141900",
            "inheritance": "Autosomal recessive",
            "phenotype_mim": "603903",
        }
    ]
    assert body["summary_excerpt"] is not None
    assert "Sickle cell anemia" in body["summary_excerpt"]
    assert len(body["summary_excerpt"]) <= 500
    assert stub.search_calls == ["Sickle cell anemia"]
    assert stub.entry_calls == ["603903"]


def test_no_results_returns_all_none(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    stub = _StubOMIMClient(
        search_response={
            "omim": {
                "searchResponse": {
                    "totalResults": 0,
                    "entryList": [],
                }
            }
        },
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_disease", json={"query": "no-such-disease"})
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "query": "no-such-disease",
        "mim_number": None,
        "preferred_title": None,
        "alternative_titles": [],
        "gene_associations": [],
        "summary_excerpt": None,
    }
    assert stub.entry_calls == []


def test_summary_excerpt_capped_at_500_chars(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    long_text = "X" * 1200
    entry = {
        "omim": {
            "entryList": [
                {
                    "entry": {
                        "mimNumber": 603903,
                        "titles": {
                            "preferredTitle": "X",
                            "alternativeTitles": "",
                        },
                        "geneMap": {"phenotypeMapList": []},
                        "textSectionList": [
                            {
                                "textSection": {
                                    "textSectionName": "description",
                                    "textSectionContent": long_text,
                                }
                            }
                        ],
                    }
                }
            ]
        }
    }
    stub = _StubOMIMClient(
        search_response=_load_fixture("omim_search_sickle.json"),
        entry_response=entry,
    )
    _install_stub(monkeypatch, stub)

    resp = client.post("/tools/lookup_disease", json={"query": "x"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary_excerpt"] is not None
    assert len(body["summary_excerpt"]) == 500
    assert body["summary_excerpt"] == "X" * 500


def test_missing_omim_api_key_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    omim_client_module.reset_omim_client_cache()

    fake_settings = Settings.model_construct(
        omim_api_key=SecretStr(""),
        omim_api_base_url=get_settings().omim_api_base_url,
        ncbi_api_key=SecretStr("dummy"),
        ncbi_tool="crispros",
        ncbi_email="dev@example.com",
        fireworks_api_key=None,
        google_api_key=None,
        anthropic_api_key=None,
        http_timeout_seconds=30.0,
    )
    monkeypatch.setattr(omim_client_module, "get_settings", lambda: fake_settings)

    try:
        with pytest.raises(RemoteDispatchError) as exc_info:
            omim_client_module.get_omim_client()
        assert exc_info.value.tool_name == "omim_client"
        assert exc_info.value.status_code == 401
        assert "Missing OMIM_API_KEY" in exc_info.value.body_excerpt
    finally:
        omim_client_module.reset_omim_client_cache()
        reset_settings_cache()


def test_remote_stub_registered_after_import_resolution_tools() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.resolution_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['lookup_disease']\n"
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
    assert lines[0] == "http://tools-deterministic:8002/tools/lookup_disease"
    assert lines[1] == "[2]"
    assert lines[2] == "True"
