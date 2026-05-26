"""Tests for the HGNC client retry behavior."""

from __future__ import annotations

from typing import Any

import hgnc_client as hgnc_client_module
import httpx
import pytest
from hgnc_client import fetch_hgnc_by_symbol

from shared.errors import RemoteDispatchError


class _Recorder:
    def __init__(self, scripted: list[httpx.Response | Exception]) -> None:
        self._scripted = list(scripted)
        self.calls: list[dict[str, Any]] = []

    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        self.calls.append({"method": method, "url": url, "headers": dict(headers or {})})
        if not self._scripted:
            raise AssertionError("No scripted responses left")
        nxt = self._scripted.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


def _ok(body: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json=body, request=httpx.Request("GET", "http://test/"))


def _err(status: int, text: str = "boom") -> httpx.Response:
    return httpx.Response(status, text=text, request=httpx.Request("GET", "http://test/"))


@pytest.fixture(autouse=True)
def _zero_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hgnc_client_module, "_compute_backoff", lambda _a: 0.0)


def _patch_client(monkeypatch: pytest.MonkeyPatch, recorder: _Recorder) -> None:
    monkeypatch.setattr(hgnc_client_module, "get_http_client", lambda: recorder)


async def test_returns_first_doc_on_200(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"response": {"docs": [{"hgnc_id": "HGNC:4827", "symbol": "HBB"}]}}
    rec = _Recorder([_ok(body)])
    _patch_client(monkeypatch, rec)
    out = await fetch_hgnc_by_symbol("HBB")
    assert out == {"hgnc_id": "HGNC:4827", "symbol": "HBB"}
    assert len(rec.calls) == 1


async def test_retries_on_503_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"response": {"docs": [{"hgnc_id": "HGNC:4827", "symbol": "HBB"}]}}
    rec = _Recorder([_err(503, "unavailable"), _err(503, "unavailable"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await fetch_hgnc_by_symbol("HBB")
    assert out is not None
    assert out["symbol"] == "HBB"
    assert len(rec.calls) == 3


async def test_retries_on_transport_error_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = {"response": {"docs": [{"hgnc_id": "HGNC:4827", "symbol": "HBB"}]}}
    rec = _Recorder([httpx.ConnectError("boom"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await fetch_hgnc_by_symbol("HBB")
    assert out is not None
    assert len(rec.calls) == 2


async def test_does_not_retry_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(404, "no such symbol")])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await fetch_hgnc_by_symbol("NOPE")
    assert exc_info.value.status_code == 404
    # Single call, no retry.
    assert len(rec.calls) == 1


async def test_does_not_retry_on_400(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(400, "bad")])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError):
        await fetch_hgnc_by_symbol("X")
    assert len(rec.calls) == 1


async def test_5xx_storm_exhausts_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(503, "unavail") for _ in range(4)])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await fetch_hgnc_by_symbol("HBB")
    assert exc_info.value.status_code == 503
    assert len(rec.calls) == 4  # 1 + _MAX_ATTEMPTS=3


async def test_empty_docs_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_ok({"response": {"docs": []}})])
    _patch_client(monkeypatch, rec)
    assert await fetch_hgnc_by_symbol("X") is None


async def test_missing_response_key_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_ok({"unexpected": "shape"})])
    _patch_client(monkeypatch, rec)
    assert await fetch_hgnc_by_symbol("X") is None
