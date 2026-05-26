"""Tests for the UniProt client retry behavior."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
import uniprot_client as uniprot_client_module
from uniprot_client import UniprotClient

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
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "params": dict(params or {}),
                "headers": dict(headers or {}),
            }
        )
        if not self._scripted:
            raise AssertionError("No scripted responses left")
        nxt = self._scripted.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


def _ok(body: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json=body, request=httpx.Request("GET", "http://test/"))


def _err(
    status: int, text: str = "boom", headers: dict[str, str] | None = None
) -> httpx.Response:
    return httpx.Response(
        status,
        text=text,
        headers=headers,
        request=httpx.Request("GET", "http://test/"),
    )


@pytest.fixture(autouse=True)
def _zero_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(uniprot_client_module, "_compute_backoff", lambda _a: 0.0)


def _patch_client(monkeypatch: pytest.MonkeyPatch, recorder: _Recorder) -> None:
    monkeypatch.setattr(uniprot_client_module, "get_http_client", lambda: recorder)


def _make_client() -> UniprotClient:
    return UniprotClient()


async def test_search_by_gene_returns_first_hit(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([_ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().search_by_gene("HBB")
    assert out == {"primaryAccession": "P68871"}
    assert len(rec.calls) == 1


async def test_fetch_entry_returns_body(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"primaryAccession": "P68871", "sequence": {"length": 147}}
    rec = _Recorder([_ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().fetch_entry("P68871")
    assert out == body
    assert len(rec.calls) == 1


async def test_fetch_entry_404_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    """404 on fetch_entry is a real "not found" — return None, do NOT retry."""
    rec = _Recorder([_err(404, "not found")])
    _patch_client(monkeypatch, rec)
    out = await _make_client().fetch_entry("NOPE12345")
    assert out is None
    assert len(rec.calls) == 1


async def test_retries_on_503_twice_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Spec test: 503 + 503 + 200 → 3 total calls, final success."""
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([_err(503, "unavail"), _err(503, "unavail"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().search_by_gene("HBB")
    assert out == {"primaryAccession": "P68871"}
    assert len(rec.calls) == 3


async def test_retries_on_transport_error_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([httpx.ConnectError("boom"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().search_by_gene("HBB")
    assert out is not None
    assert len(rec.calls) == 2


async def test_does_not_retry_on_404_for_search(monkeypatch: pytest.MonkeyPatch) -> None:
    """search_by_gene does NOT pass `allow_404` — a 404 surfaces as RemoteDispatchError."""
    rec = _Recorder([_err(404, "not found")])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await _make_client().search_by_gene("NOPE")
    assert exc_info.value.status_code == 404
    assert len(rec.calls) == 1


async def test_does_not_retry_on_400(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(400, "bad")])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError):
        await _make_client().fetch_entry("X")
    assert len(rec.calls) == 1


async def test_5xx_storm_exhausts_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(503, "unavail") for _ in range(4)])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await _make_client().search_by_gene("HBB")
    assert exc_info.value.status_code == 503
    assert exc_info.value.tool_name == "uniprot_client"
    assert len(rec.calls) == 4  # 1 + _MAX_ATTEMPTS=3


async def test_retry_after_header_honored_on_429(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """429 + Retry-After: 2 → sleep ~2s (not exp-backoff)."""
    err_429 = _err(429, "rate limited", headers={"Retry-After": "2"})
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([err_429, _ok(body)])
    _patch_client(monkeypatch, rec)

    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        await real_sleep(0)

    monkeypatch.setattr(uniprot_client_module.asyncio, "sleep", _capture_sleep)

    out = await _make_client().search_by_gene("HBB")
    assert out is not None
    assert len(rec.calls) == 2
    # Single sleep: Retry-After ~2s +/- 20% jitter (NOT the zero backoff).
    assert len(sleeps) == 1
    assert 1.6 <= sleeps[0] <= 2.4, f"expected ~2s Retry-After honor, got {sleeps[0]}"


async def test_retry_after_missing_defaults_to_one_second(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    err_429 = _err(429, "throttled")
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([err_429, _ok(body)])
    _patch_client(monkeypatch, rec)

    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        await real_sleep(0)

    monkeypatch.setattr(uniprot_client_module.asyncio, "sleep", _capture_sleep)

    await _make_client().search_by_gene("HBB")
    assert len(sleeps) == 1
    assert 0.8 <= sleeps[0] <= 1.2, f"expected ~1s default, got {sleeps[0]}"


async def test_5xx_uses_exponential_backoff_not_retry_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """503 keeps using `_compute_backoff` — Retry-After only for 429."""
    err_503 = _err(503, "unavail", headers={"Retry-After": "99"})
    body = {"results": [{"primaryAccession": "P68871"}]}
    rec = _Recorder([err_503, _ok(body)])
    _patch_client(monkeypatch, rec)

    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        await real_sleep(0)

    monkeypatch.setattr(uniprot_client_module.asyncio, "sleep", _capture_sleep)

    await _make_client().search_by_gene("HBB")
    # `_compute_backoff` is patched to 0 by the autouse fixture.
    assert len(sleeps) == 1
    assert sleeps[0] == 0.0
