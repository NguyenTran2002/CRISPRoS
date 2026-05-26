"""OMIM REST API client.

Auto-injects `apiKey` and `format=json`. Retries on 429/5xx with exponential
backoff (mirroring NCBIClient's curve — OMIM is sensitive to bursts).

Rate budget: per-second token bucket at `_OMIM_REQS_PER_SECOND = 4` requests
per second. OMIM doesn't publish a strict current per-second cap, but the
historical published limit was 4 req/sec; defense in depth on top of the
existing retry loop. Shared singleton means all callers auto-queue across
the process.

Defense-in-depth: `get_omim_client()` raises `RemoteDispatchError` immediately
if `OMIM_API_KEY` is empty, surfacing an actionable error at the first business
call rather than letting an upstream 401 leak through.
"""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx
import structlog

from shared.config import get_tools_deterministic_settings as get_settings
from shared.errors import RemoteDispatchError
from shared.http_client import get_http_client

_logger = structlog.get_logger(__name__)

_MAX_ATTEMPTS = 3
_BASE_BACKOFF_SECONDS = 0.5
_MAX_BACKOFF_SECONDS = 4.0
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}

# Per-second request budget shared by all callers within a single process.
# OMIM's historical published limit was 4 req/sec; current docs don't
# publish a number, so we stay conservative. Module-level so tests can
# monkey-patch to 10000 (effectively disable) for speed.
_OMIM_REQS_PER_SECOND = 4


class _RateBucket:
    """Asyncio token bucket — at most N requests per second, process-wide.

    Same shape as NCBIClient's bucket. Single-threaded under asyncio: an
    `asyncio.Lock` serializes the `acquire()` critical section so the floor
    check + timestamp update are atomic. The lock itself is held only for
    bookkeeping; the sleep happens after the lock is released so concurrent
    callers can queue without contending on the lock.
    """

    def __init__(self, rate_per_second: int) -> None:
        self._lock = asyncio.Lock()
        self._last_release: float = 0.0
        self._rate_per_second = rate_per_second

    async def acquire(self) -> None:
        # Re-read the module-level constant on every acquire so monkeypatch
        # in tests takes effect without re-instantiating the bucket.
        rate = max(1, _OMIM_REQS_PER_SECOND)
        min_gap = 1.0 / rate
        async with self._lock:
            now = time.monotonic()
            scheduled = max(now, self._last_release + min_gap)
            self._last_release = scheduled
            sleep_for = scheduled - now
        if sleep_for > 0:
            await asyncio.sleep(sleep_for)


class OMIMClient:
    """Async OMIM REST client."""

    # Shared across all OMIMClient instances in the process. OMIM throttles
    # by api_key, not by client instance, so the bucket must be process-wide.
    _rate_bucket: _RateBucket = _RateBucket(_OMIM_REQS_PER_SECOND)

    def __init__(self, *, api_key: str, base_url: str) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    async def search(self, query: str) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "search": query,
            "apiKey": self._api_key,
            "format": "json",
        }
        return await self._request_json("/api/entry/search", params)

    async def entry(
        self, mim_number: str, include: str = "geneMap,textSectionList"
    ) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "mimNumber": mim_number,
            "include": include,
            "apiKey": self._api_key,
            "format": "json",
        }
        return await self._request_json("/api/entry", params)

    async def _request_json(self, path: str, params: dict[str, str | int]) -> dict[str, Any]:
        client = get_http_client()
        url = f"{self._base_url}{path}"
        last_status: int | None = None
        last_body: str = ""
        last_exc: Exception | None = None
        for attempt in range(_MAX_ATTEMPTS + 1):
            try:
                # Bucket first, then HTTP. OMIM doesn't have an in-flight
                # semaphore (no historical contention pattern) — the bucket
                # alone is sufficient.
                await self._rate_bucket.acquire()
                response = await client.request("GET", url, params=params)
            except httpx.RequestError as exc:
                last_exc = exc
                last_status = None
                last_body = str(exc)
                _logger.debug(
                    "omim_request_transport_error",
                    path=path,
                    attempt=attempt,
                    error=str(exc),
                )
            else:
                if response.status_code < 400:
                    data: dict[str, Any] = response.json()
                    return data
                last_status = response.status_code
                last_body = response.text
                if response.status_code not in _RETRYABLE_STATUS:
                    raise RemoteDispatchError(
                        tool_name="omim_client",
                        endpoint_url=url,
                        status_code=last_status,
                        body_excerpt=last_body,
                    )
                _logger.debug(
                    "omim_request_retryable_status",
                    path=path,
                    attempt=attempt,
                    status=response.status_code,
                )

            if attempt >= _MAX_ATTEMPTS:
                break
            await asyncio.sleep(_compute_backoff(attempt))

        raise RemoteDispatchError(
            tool_name="omim_client",
            endpoint_url=url,
            status_code=last_status,
            body_excerpt=last_body if last_status is not None else str(last_exc),
        )


def _compute_backoff(attempt: int) -> float:
    base: float = min(_BASE_BACKOFF_SECONDS * (2**attempt), _MAX_BACKOFF_SECONDS)
    jitter: float = base * 0.2 * (2 * random.random() - 1)
    return max(0.0, base + jitter)


_client: OMIMClient | None = None


def get_omim_client() -> OMIMClient:
    """Lazy cached singleton sourcing credentials from shared.config.Settings.

    Raises `RemoteDispatchError` immediately if `OMIM_API_KEY` is empty — this
    surfaces a clear, actionable message at the first business call rather than
    a silent upstream 401.
    """
    global _client
    if _client is None:
        settings = get_settings()
        api_key = settings.omim_api_key.get_secret_value()
        base_url = str(settings.omim_api_base_url)
        if not api_key:
            raise RemoteDispatchError(
                tool_name="omim_client",
                endpoint_url=base_url,
                status_code=401,
                body_excerpt="Missing OMIM_API_KEY — register at https://omim.org/api",
            )
        _client = OMIMClient(api_key=api_key, base_url=base_url)
    return _client


def reset_omim_client_cache() -> None:
    """Test helper: drop the cached singleton."""
    global _client
    _client = None
