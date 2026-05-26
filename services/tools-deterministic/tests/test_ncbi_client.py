"""Tests for the NCBI E-utilities client."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import ncbi_client as ncbi_client_module
import pytest
from ncbi_client import NCBIClient

from shared.errors import RemoteDispatchError


class _Recorder:
    """Captures every `client.request(...)` call and returns scripted responses."""

    def __init__(self, scripted: list[httpx.Response | Exception]) -> None:
        self._scripted = list(scripted)
        self.calls: list[dict[str, Any]] = []

    async def request(
        self, method: str, url: str, *, params: dict[str, Any] | None = None
    ) -> httpx.Response:
        self.calls.append({"method": method, "url": url, "params": dict(params or {})})
        if not self._scripted:
            raise AssertionError("No scripted responses left")
        next_item = self._scripted.pop(0)
        if isinstance(next_item, Exception):
            raise next_item
        return next_item


def _ok(body: dict[str, Any]) -> httpx.Response:
    request = httpx.Request("GET", "http://test/")
    return httpx.Response(200, json=body, request=request)


def _err(status: int, text: str = "boom") -> httpx.Response:
    request = httpx.Request("GET", "http://test/")
    return httpx.Response(status, text=text, request=request)


@pytest.fixture(autouse=True)
def _zero_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """Collapse retry-backoff to 0 so retry tests run synchronously fast."""
    monkeypatch.setattr(ncbi_client_module, "_compute_backoff", lambda _attempt: 0.0)


@pytest.fixture(autouse=True)
def _fast_rate_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    """Disable the NCBI per-second token bucket for tests that don't probe it.

    The bucket-specific tests below override this with a lower rate to
    actually exercise the queueing behavior.
    """
    monkeypatch.setattr(ncbi_client_module, "_NCBI_REQS_PER_SECOND", 100000)


def _patch_http_client(monkeypatch: pytest.MonkeyPatch, recorder: _Recorder) -> None:
    monkeypatch.setattr(ncbi_client_module, "get_http_client", lambda: recorder)


def _make_client() -> NCBIClient:
    return NCBIClient(api_key="KEY", tool="crispros", email="dev@example.com")


async def test_auto_injects_auth_params_on_every_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([_ok({"esearchresult": {"count": "0", "idlist": []}})])
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    await client.esearch(db="clinvar", term="HBB")

    assert len(recorder.calls) == 1
    params = recorder.calls[0]["params"]
    assert params["api_key"] == "KEY"
    assert params["tool"] == "crispros"
    assert params["email"] == "dev@example.com"
    assert params["db"] == "clinvar"
    assert params["term"] == "HBB"
    assert params["retmode"] == "json"


async def test_retries_on_429_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder(
        [
            _err(429, "rate limited"),
            _err(429, "rate limited"),
            _err(429, "rate limited"),
            _ok({"result": {"uids": []}}),
        ]
    )
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    out = await client.esummary(db="clinvar", ids=["1"])

    assert out == {"result": {"uids": []}}
    assert len(recorder.calls) == 4


async def test_retries_on_503_then_raises_remote_dispatch_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([_err(503, "unavailable") for _ in range(4)])
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    with pytest.raises(RemoteDispatchError) as exc_info:
        await client.esearch(db="clinvar", term="x")
    assert exc_info.value.status_code == 503
    assert exc_info.value.tool_name == "ncbi_client"
    assert "unavailable" in exc_info.value.body_excerpt
    assert len(recorder.calls) == 4


async def test_non_retryable_4xx_raises_immediately(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([_err(400, "bad request")])
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    with pytest.raises(RemoteDispatchError) as exc_info:
        await client.esearch(db="clinvar", term="x")
    assert exc_info.value.status_code == 400
    assert len(recorder.calls) == 1


async def test_retries_on_transport_error_then_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder([httpx.ConnectError("boom") for _ in range(4)])
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    with pytest.raises(RemoteDispatchError) as exc_info:
        await client.esearch(db="clinvar", term="x")
    assert exc_info.value.status_code is None
    assert len(recorder.calls) == 4


def test_semaphore_caps_concurrency() -> None:
    client = NCBIClient(api_key="k", tool="crispros", email="dev@example.com", max_concurrent=10)
    assert isinstance(client._semaphore, asyncio.Semaphore)
    # asyncio.Semaphore exposes the remaining-permit count via _value pre-acquire.
    assert client._semaphore._value == 10


async def test_rate_bucket_queues_concurrent_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """20 concurrent calls at 8 req/sec should take at least (20-1)/8 = 2.375s."""
    import time

    # Override the autouse-fast-bucket back to the production rate of 8/sec.
    monkeypatch.setattr(ncbi_client_module, "_NCBI_REQS_PER_SECOND", 8)
    # Reset shared bucket so test starts from a clean state.
    ncbi_client_module.NCBIClient._rate_bucket = ncbi_client_module._RateBucket(8)

    recorder = _Recorder([_ok({"esearchresult": {"count": "0", "idlist": []}}) for _ in range(20)])
    _patch_http_client(monkeypatch, recorder)
    client = _make_client()

    start = time.perf_counter()
    await asyncio.gather(*(client.esearch(db="clinvar", term=str(i)) for i in range(20)))
    elapsed = time.perf_counter() - start

    assert len(recorder.calls) == 20
    # Floor for 20 calls at 8/sec is 19/8 = 2.375s; allow tiny scheduler slack.
    assert elapsed >= 2.25, f"bucket failed to throttle: elapsed={elapsed:.3f}s"
    # Upper bound sanity: shouldn't take wildly longer than 20/8 = 2.5s + slack.
    assert elapsed < 5.0, f"bucket over-throttled: elapsed={elapsed:.3f}s"

    # Reset the shared bucket back to a wide-open one so later tests aren't
    # accidentally throttled across test boundaries.
    ncbi_client_module.NCBIClient._rate_bucket = ncbi_client_module._RateBucket(100000)


async def test_retry_after_header_honored_on_429(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When NCBI returns 429 + Retry-After: 2, the client sleeps ~2s, not exp-backoff."""
    request = httpx.Request("GET", "http://test/")
    err_429 = httpx.Response(
        429,
        text='{"error":"API rate limit exceeded"}',
        headers={"Retry-After": "2"},
        request=request,
    )
    recorder = _Recorder([err_429, _ok({"esearchresult": {"count": "0", "idlist": []}})])
    _patch_http_client(monkeypatch, recorder)

    sleeps: list[float] = []

    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        # Don't actually wait — just yield to the loop.
        await real_sleep(0)

    monkeypatch.setattr(ncbi_client_module.asyncio, "sleep", _capture_sleep)

    client = _make_client()
    out = await client.esearch(db="clinvar", term="x")

    assert out == {"esearchresult": {"count": "0", "idlist": []}}
    assert len(recorder.calls) == 2
    # First sleep should be Retry-After (2s) +/- 20% jitter; should NOT be
    # the zero-backoff from `_compute_backoff` (which is patched to 0).
    assert len(sleeps) == 1
    assert 1.6 <= sleeps[0] <= 2.4, f"expected ~2s Retry-After honor, got {sleeps[0]}"


async def test_retry_after_missing_defaults_to_one_second(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """429 without a Retry-After header still gets a 1s default sleep."""
    request = httpx.Request("GET", "http://test/")
    err_429 = httpx.Response(429, text="throttled", request=request)
    recorder = _Recorder([err_429, _ok({"esearchresult": {"count": "0", "idlist": []}})])
    _patch_http_client(monkeypatch, recorder)

    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        await real_sleep(0)

    monkeypatch.setattr(ncbi_client_module.asyncio, "sleep", _capture_sleep)

    client = _make_client()
    await client.esearch(db="clinvar", term="x")
    assert len(sleeps) == 1
    assert 0.8 <= sleeps[0] <= 1.2, f"expected ~1s default, got {sleeps[0]}"


async def test_5xx_still_uses_exponential_backoff_not_retry_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """503 responses keep using `_compute_backoff` — Retry-After only for 429."""
    request = httpx.Request("GET", "http://test/")
    # Even if upstream sets Retry-After: 99 on a 503, we ignore it (NCBI
    # doesn't do this; this protects against contract drift).
    err_503 = httpx.Response(
        503,
        text="unavail",
        headers={"Retry-After": "99"},
        request=request,
    )
    recorder = _Recorder([err_503, _ok({"esearchresult": {"count": "0", "idlist": []}})])
    _patch_http_client(monkeypatch, recorder)

    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def _capture_sleep(duration: float) -> None:
        sleeps.append(duration)
        await real_sleep(0)

    monkeypatch.setattr(ncbi_client_module.asyncio, "sleep", _capture_sleep)

    client = _make_client()
    await client.esearch(db="clinvar", term="x")
    # `_compute_backoff` is monkeypatched to 0 by the autouse fixture, so
    # the captured sleep should be 0 (not 99 from the Retry-After header).
    assert len(sleeps) == 1
    assert sleeps[0] == 0.0


async def test_efetch_returns_text_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = httpx.Request("GET", "http://test/")
    fasta = ">seq\nACGT\n"
    response = httpx.Response(200, text=fasta, request=request)
    recorder = _Recorder([response])
    _patch_http_client(monkeypatch, recorder)

    client = _make_client()
    out = await client.efetch(
        db="nuccore", ids=["NC_000011.10"], rettype="fasta", seq_start=1, seq_stop=4
    )
    assert out == fasta
    params = recorder.calls[0]["params"]
    assert params["rettype"] == "fasta"
    assert params["retmode"] == "text"
    assert params["seq_start"] == 1
    assert params["seq_stop"] == 4
