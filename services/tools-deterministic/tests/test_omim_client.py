"""Tests for the OMIM client retry + rate-bucket behavior."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
import omim_client as omim_client_module
import pytest
from omim_client import OMIMClient

from shared.errors import RemoteDispatchError


class _Recorder:
    def __init__(self, scripted: list[httpx.Response | Exception]) -> None:
        self._scripted = list(scripted)
        self.calls: list[dict[str, Any]] = []

    async def request(
        self, method: str, url: str, *, params: dict[str, Any] | None = None
    ) -> httpx.Response:
        self.calls.append({"method": method, "url": url, "params": dict(params or {})})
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
    monkeypatch.setattr(omim_client_module, "_compute_backoff", lambda _a: 0.0)


@pytest.fixture(autouse=True)
def _fast_rate_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    """Disable the OMIM per-second token bucket for tests that don't probe it.

    The bucket-specific test below overrides this with the production rate
    to actually exercise the queueing behavior.
    """
    monkeypatch.setattr(omim_client_module, "_OMIM_REQS_PER_SECOND", 100000)


def _patch_client(monkeypatch: pytest.MonkeyPatch, recorder: _Recorder) -> None:
    monkeypatch.setattr(omim_client_module, "get_http_client", lambda: recorder)


def _make_client() -> OMIMClient:
    return OMIMClient(api_key="KEY", base_url="http://omim.test")


async def test_search_auto_injects_auth_params(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_ok({"omim": {"searchResponse": {"totalResults": 0, "entryList": []}}})])
    _patch_client(monkeypatch, rec)

    await _make_client().search("Sickle cell")

    assert len(rec.calls) == 1
    params = rec.calls[0]["params"]
    assert params["apiKey"] == "KEY"
    assert params["format"] == "json"
    assert params["search"] == "Sickle cell"


async def test_retries_on_503_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"omim": {"entryList": []}}
    rec = _Recorder([_err(503, "unavail"), _err(503, "unavail"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().entry("603903")
    assert out == body
    assert len(rec.calls) == 3


async def test_retries_on_429_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    body = {"omim": {"entryList": []}}
    rec = _Recorder([_err(429, "rate limited"), _ok(body)])
    _patch_client(monkeypatch, rec)
    out = await _make_client().entry("603903")
    assert out == body
    assert len(rec.calls) == 2


async def test_retries_on_transport_error_then_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _Recorder([httpx.ConnectError("boom") for _ in range(4)])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await _make_client().search("x")
    assert exc_info.value.status_code is None
    assert len(rec.calls) == 4


async def test_non_retryable_4xx_raises_immediately(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _Recorder([_err(400, "bad request")])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await _make_client().search("x")
    assert exc_info.value.status_code == 400
    assert len(rec.calls) == 1


async def test_5xx_storm_exhausts_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    rec = _Recorder([_err(503, "unavail") for _ in range(4)])
    _patch_client(monkeypatch, rec)
    with pytest.raises(RemoteDispatchError) as exc_info:
        await _make_client().entry("603903")
    assert exc_info.value.status_code == 503
    assert exc_info.value.tool_name == "omim_client"
    assert len(rec.calls) == 4


async def test_rate_bucket_queues_concurrent_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """12 concurrent calls at 4 req/sec → wall-clock ≥ (12-1)/4 = 2.75s."""
    # Override the autouse-fast-bucket back to the production rate of 4/sec.
    monkeypatch.setattr(omim_client_module, "_OMIM_REQS_PER_SECOND", 4)
    # Reset shared bucket so test starts from a clean state.
    omim_client_module.OMIMClient._rate_bucket = omim_client_module._RateBucket(4)

    body = {"omim": {"searchResponse": {"totalResults": 0, "entryList": []}}}
    rec = _Recorder([_ok(body) for _ in range(12)])
    _patch_client(monkeypatch, rec)
    client = _make_client()

    start = time.perf_counter()
    await asyncio.gather(*(client.search(f"q{i}") for i in range(12)))
    elapsed = time.perf_counter() - start

    assert len(rec.calls) == 12
    # Floor for 12 calls at 4/sec is 11/4 = 2.75s; allow tiny scheduler slack.
    assert elapsed >= 2.6, f"bucket failed to throttle: elapsed={elapsed:.3f}s"
    # Upper bound sanity.
    assert elapsed < 5.0, f"bucket over-throttled: elapsed={elapsed:.3f}s"

    # Reset the shared bucket back to a wide-open one so later tests aren't
    # accidentally throttled across test boundaries.
    omim_client_module.OMIMClient._rate_bucket = omim_client_module._RateBucket(100000)
