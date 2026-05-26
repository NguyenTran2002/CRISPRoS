"""Tests for the gnomAD GraphQL client."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import gnomad_client as gnomad_client_module
import httpx
import pytest
from gnomad_client import GnomadClient

from shared.errors import RemoteDispatchError

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (_FIXTURES / name).open(encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


class _Recorder:
    """Captures every `client.post(...)` and returns scripted responses."""

    def __init__(self, scripted: list[httpx.Response | Exception]) -> None:
        self._scripted = list(scripted)
        self.calls: list[dict[str, Any]] = []

    async def post(
        self,
        url: str,
        *,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        self.calls.append({"url": url, "json": json, "headers": headers})
        if not self._scripted:
            raise AssertionError("No scripted responses left")
        nxt = self._scripted.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


def _ok(body: dict[str, Any]) -> httpx.Response:
    return httpx.Response(
        200, json=body, request=httpx.Request("POST", "https://gnomad.broadinstitute.org/api")
    )


def _err(status: int, text: str = "boom") -> httpx.Response:
    return httpx.Response(
        status,
        text=text,
        request=httpx.Request("POST", "https://gnomad.broadinstitute.org/api"),
    )


def _patch_http_client(monkeypatch: pytest.MonkeyPatch, recorder: _Recorder) -> None:
    monkeypatch.setattr(gnomad_client_module, "get_http_client", lambda: recorder)


async def test_variant_with_constraint_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    body = _load_fixture("gnomad_hbb_e6v.json")
    recorder = _Recorder([_ok(body)])
    _patch_http_client(monkeypatch, recorder)

    client = GnomadClient()
    out = await client.variant_with_constraint(
        gene_symbol="HBB",
        transcript_id="ENST00000335295",
        protein_consequence="p.Glu7Val",
    )

    assert out is not None
    assert out["gene_symbol"] == "HBB"
    assert out["transcript_id"] == "ENST00000335295"
    assert out["alphamissense"] == {"value": 0.987, "flags": ["likely_pathogenic"]}
    assert out["constraint"] == {"pli": 0.05, "loeuf": 1.83, "mis_z": 1.21, "syn_z": -0.42}

    # The query was POSTed with our query + variables.
    assert len(recorder.calls) == 1
    sent = recorder.calls[0]["json"]
    assert sent is not None
    assert "VariantWithConstraint" in sent["query"]
    assert sent["variables"] == {"gene": "HBB"}


async def test_transport_error_becomes_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([httpx.ConnectError("dns failure")])
    _patch_http_client(monkeypatch, recorder)

    client = GnomadClient()
    with pytest.raises(RemoteDispatchError) as exc_info:
        await client.variant_with_constraint(
            gene_symbol="HBB",
            transcript_id=None,
            protein_consequence="p.Glu7Val",
        )
    assert exc_info.value.tool_name == "gnomad_client"
    assert exc_info.value.status_code is None
    assert "dns failure" in exc_info.value.body_excerpt


async def test_5xx_becomes_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([_err(503, "service unavailable")])
    _patch_http_client(monkeypatch, recorder)

    client = GnomadClient()
    with pytest.raises(RemoteDispatchError) as exc_info:
        await client.variant_with_constraint(
            gene_symbol="HBB",
            transcript_id=None,
            protein_consequence="p.Glu7Val",
        )
    assert exc_info.value.tool_name == "gnomad_client"
    assert exc_info.value.status_code == 503
    assert "service unavailable" in exc_info.value.body_excerpt
