"""Tests for the characterize_variant_effect facade and its remote-stub registration."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import esm2 as esm2_module
import ml_tools.characterize_variant_effect as facade_module
import pytest
from app import app
from fastapi.testclient import TestClient

_FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Minimal HBB canonical sequence (UniProt P68871; public, freely usable).
_HBB_SEQUENCE = (
    "MVHLTPEEKSAVTALWGKVNVDEVGGEALGRLLVVYPWTQRFFESFGDLSTPDAVMGNPKVKAHGKKVLG"
    "AFSDGLAHLDNLKGTFATLSELHCDKLHVDPENFRLLGNVLVCVLAHHFGKEFTPPVQAAYQKVVAGVAN"
    "ALAHKYH"
)


def _load_fixture(name: str) -> dict[str, Any]:
    with (_FIXTURES / name).open(encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


class _StubGnomadClient:
    def __init__(self, *, response: dict[str, Any] | None) -> None:
        self._response = response
        self.calls: list[dict[str, Any]] = []

    async def variant_with_constraint(
        self,
        *,
        gene_symbol: str,
        transcript_id: str | None,
        protein_consequence: str,
    ) -> dict[str, Any] | None:
        self.calls.append(
            {
                "gene_symbol": gene_symbol,
                "transcript_id": transcript_id,
                "protein_consequence": protein_consequence,
            }
        )
        return self._response


class _StubUniprotClient:
    def __init__(self, *, sequence: str | None) -> None:
        self._sequence = sequence
        self.calls: list[str] = []

    async def fetch_canonical_sequence(self, gene_symbol: str) -> str | None:
        self.calls.append(gene_symbol)
        return self._sequence


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_stubs(
    monkeypatch: pytest.MonkeyPatch,
    *,
    gnomad: _StubGnomadClient,
    uniprot: _StubUniprotClient,
) -> None:
    monkeypatch.setattr(facade_module, "get_gnomad_client", lambda: gnomad)
    monkeypatch.setattr(facade_module, "get_uniprot_client", lambda: uniprot)


def _stub_esm2(monkeypatch: pytest.MonkeyPatch, *, returns: float = 1.2345) -> dict[str, Any]:
    """Replace compute_variant_llr so no real model loads."""
    captured: dict[str, Any] = {}

    def fake_compute(
        *,
        protein_sequence: str,
        position: int,
        wildtype_aa: str,
        variant_aa: str,
    ) -> float:
        captured["protein_sequence"] = protein_sequence
        captured["position"] = position
        captured["wildtype_aa"] = wildtype_aa
        captured["variant_aa"] = variant_aa
        return returns

    monkeypatch.setattr(facade_module, "compute_variant_llr", fake_compute)
    # Make sure no test path ever hits the real loader by accident.
    monkeypatch.setattr(esm2_module, "get_esm2_model", lambda: (object(), object()))
    return captured


def _hbb_gnomad_block() -> dict[str, Any]:
    """Build the parsed gnomAD block (post-client) the way the facade expects."""
    return {
        "alphamissense": {"value": 0.987, "flags": ["likely_pathogenic"]},
        "constraint": {"pli": 0.05, "loeuf": 1.83, "mis_z": 1.21, "syn_z": -0.42},
        "transcript_id": "ENST00000335295",
        "gene_symbol": "HBB",
    }


def test_happy_path_hbb_glu7val(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    gnomad = _StubGnomadClient(response=_hbb_gnomad_block())
    uniprot = _StubUniprotClient(sequence=_HBB_SEQUENCE)
    _install_stubs(monkeypatch, gnomad=gnomad, uniprot=uniprot)
    captured = _stub_esm2(monkeypatch, returns=1.2345)

    resp = client.post(
        "/tools/characterize_variant_effect",
        json={
            "hgvs_p": "p.Glu7Val",
            "gene_symbol": "HBB",
            "transcript_id": "ENST00000335295",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    # AlphaMissense populated and classified.
    assert body["alphamissense"] is not None
    assert body["alphamissense"]["am_pathogenicity"] == 0.987
    assert body["alphamissense"]["am_class"] == "likely_pathogenic"
    assert body["alphamissense"]["transcript_id"] == "ENST00000335295"

    # gnomAD constraint populated.
    assert body["gnomad_constraint"] is not None
    assert body["gnomad_constraint"]["pli"] == 0.05
    assert body["gnomad_constraint"]["loeuf"] == 1.83
    assert body["gnomad_constraint"]["gene_symbol"] == "HBB"

    # ESM-2 populated with the stubbed LLR.
    assert body["esm2"] is not None
    assert body["esm2"]["llr"] == 1.2345
    assert body["esm2"]["model_id"] == "facebook/esm2_t33_650M_UR50D"

    # LoGoFunc deferred, caveat included, query echoed.
    assert body["logofunc"] is None
    assert body["deferred_components"] == ["logofunc"]
    assert "In-silico predictions only" in body["in_silico_caveat"]
    assert "62-67%" in body["in_silico_caveat"]
    assert "97.5%" in body["in_silico_caveat"]
    assert body["query"]["hgvs_p"] == "p.Glu7Val"
    assert body["query"]["gene_symbol"] == "HBB"

    # The ESM stub got the parsed inputs.
    assert captured["wildtype_aa"] == "E"
    assert captured["variant_aa"] == "V"
    assert captured["position"] == 7
    assert captured["protein_sequence"] == _HBB_SEQUENCE

    # Downstream clients got the right args.
    assert gnomad.calls == [
        {
            "gene_symbol": "HBB",
            "transcript_id": "ENST00000335295",
            "protein_consequence": "p.Glu7Val",
        }
    ]
    assert uniprot.calls == ["HBB"]


def test_unparseable_hgvs_p_returns_422(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    gnomad = _StubGnomadClient(response=None)
    uniprot = _StubUniprotClient(sequence=None)
    _install_stubs(monkeypatch, gnomad=gnomad, uniprot=uniprot)
    _stub_esm2(monkeypatch)

    resp = client.post(
        "/tools/characterize_variant_effect",
        json={"hgvs_p": "p.foo", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 422
    # Neither downstream client should have been consulted: parse fails first.
    assert gnomad.calls == []
    assert uniprot.calls == []


def test_gnomad_no_variant_match_yields_none_alphamissense(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # gnomAD returned constraint but no variant match: alphamissense=None,
    # constraint still populated.
    gnomad_block = {
        "alphamissense": None,
        "constraint": {"pli": 0.05, "loeuf": 1.83, "mis_z": 1.21, "syn_z": -0.42},
        "transcript_id": "ENST00000335295",
        "gene_symbol": "HBB",
    }
    gnomad = _StubGnomadClient(response=gnomad_block)
    uniprot = _StubUniprotClient(sequence=_HBB_SEQUENCE)
    _install_stubs(monkeypatch, gnomad=gnomad, uniprot=uniprot)
    _stub_esm2(monkeypatch)

    resp = client.post(
        "/tools/characterize_variant_effect",
        json={"hgvs_p": "p.Glu7Val", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["alphamissense"] is None
    assert body["gnomad_constraint"] is not None
    assert body["gnomad_constraint"]["pli"] == 0.05
    # ESM-2 still ran successfully on the available sequence.
    assert body["esm2"] is not None


def test_uniprot_no_sequence_yields_none_esm2(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    gnomad = _StubGnomadClient(response=_hbb_gnomad_block())
    uniprot = _StubUniprotClient(sequence=None)
    _install_stubs(monkeypatch, gnomad=gnomad, uniprot=uniprot)
    _stub_esm2(monkeypatch)

    resp = client.post(
        "/tools/characterize_variant_effect",
        json={"hgvs_p": "p.Glu7Val", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["esm2"] is None
    # gnomAD-derived fields are unaffected.
    assert body["alphamissense"] is not None
    assert body["gnomad_constraint"] is not None


def test_remote_stub_registered_after_import_characterization_tools() -> None:
    """Importing shared.characterization_tools registers characterize_variant_effect."""
    repo_root = Path(__file__).resolve().parents[3]
    script = (
        "import shared.characterization_tools  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        "spec = REGISTRY['characterize_variant_effect']\n"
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
    assert lines[0] == "http://tools-ml:8003/tools/characterize_variant_effect"
    assert lines[1] == "[3]"
    assert lines[2] == "True"
