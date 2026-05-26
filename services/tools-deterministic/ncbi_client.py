"""Shared NCBI E-utilities client.

Used by Phase-2 resolution tools (lookup_variant, lookup_gene, fetch_reference_sequence)
hosted in this service. Handles auth-param injection, concurrency capping, and
retry/backoff for transient failures.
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

_DEFAULT_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_MAX_ATTEMPTS = 3
_BASE_BACKOFF_SECONDS = 0.5
_MAX_BACKOFF_SECONDS = 4.0
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}

# Per-second request budget shared by all callers within a single process.
# NCBI's api_key budget is 10 req/sec; we target 8 to leave a 2-req/sec
# safety margin for retry-after-backoff bursts. Module-level so tests can
# monkey-patch to 10000 (effectively disable) for speed.
_NCBI_REQS_PER_SECOND = 8


class _RateBucket:
    """Asyncio token bucket — at most N requests per second, process-wide.

    Single-threaded under asyncio: an `asyncio.Lock` serializes the
    `acquire()` critical section so the floor check + timestamp update
    are atomic. The lock itself is held only for the bookkeeping; the
    sleep happens after the lock is released so concurrent callers can
    queue without contending on the lock.
    """

    def __init__(self, rate_per_second: int) -> None:
        self._lock = asyncio.Lock()
        # Last-release timestamp floor (monotonic seconds).
        self._last_release: float = 0.0
        self._rate_per_second = rate_per_second

    async def acquire(self) -> None:
        # Re-read the module-level constant on every acquire so monkeypatch
        # in tests takes effect without re-instantiating the bucket.
        rate = max(1, _NCBI_REQS_PER_SECOND)
        min_gap = 1.0 / rate
        async with self._lock:
            now = time.monotonic()
            scheduled = max(now, self._last_release + min_gap)
            # Reserve our slot now so the next caller queues against our
            # scheduled release time, then sleep AFTER releasing the lock
            # so concurrent waiters can each get their reservation while
            # the prior caller is sleeping.
            self._last_release = scheduled
            sleep_for = scheduled - now
        if sleep_for > 0:
            await asyncio.sleep(sleep_for)


class NCBIClient:
    """Async E-utilities client with NCBI auth and rate-limit/retry handling."""

    # Shared across all NCBIClient instances in the process. The bucket
    # must be process-wide because NCBI throttles by api_key, not by
    # client instance.
    _rate_bucket: _RateBucket = _RateBucket(_NCBI_REQS_PER_SECOND)

    def __init__(
        self,
        *,
        api_key: str,
        tool: str,
        email: str,
        base_url: str = _DEFAULT_BASE_URL,
        max_concurrent: int = 10,
    ) -> None:
        self._api_key = api_key
        self._tool = tool
        self._email = email
        self._base_url = base_url.rstrip("/")
        self._semaphore = asyncio.Semaphore(max_concurrent)

    def _auth_params(self) -> dict[str, str]:
        return {
            "api_key": self._api_key,
            "tool": self._tool,
            "email": self._email,
        }

    async def esearch(self, db: str, term: str, retmax: int = 5) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "db": db,
            "term": term,
            "retmax": retmax,
            "retmode": "json",
            **self._auth_params(),
        }
        return await self._request_json("GET", "/esearch.fcgi", params)

    async def esummary(self, db: str, ids: list[str]) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "db": db,
            "id": ",".join(ids),
            "retmode": "json",
            **self._auth_params(),
        }
        return await self._request_json("GET", "/esummary.fcgi", params)

    async def efetch(
        self,
        db: str,
        ids: list[str],
        rettype: str,
        retmode: str = "text",
        **extra_params: str | int,
    ) -> str:
        params: dict[str, str | int] = {
            "db": db,
            "id": ",".join(ids),
            "rettype": rettype,
            "retmode": retmode,
            **self._auth_params(),
            **extra_params,
        }
        return await self._request_text("GET", "/efetch.fcgi", params)

    async def _request_json(
        self, method: str, path: str, params: dict[str, str | int]
    ) -> dict[str, Any]:
        response = await self._request(method, path, params)
        data: dict[str, Any] = response.json()
        return data

    async def _request_text(self, method: str, path: str, params: dict[str, str | int]) -> str:
        response = await self._request(method, path, params)
        return response.text

    async def _request(
        self, method: str, path: str, params: dict[str, str | int]
    ) -> httpx.Response:
        client = get_http_client()
        url = f"{self._base_url}{path}"
        last_exc: Exception | None = None
        last_status: int | None = None
        last_body: str = ""
        last_retry_after: float | None = None
        for attempt in range(_MAX_ATTEMPTS + 1):
            try:
                # Order: rate-bucket -> in-flight semaphore -> HTTP.
                # Bucket throttles request rate (req/sec); semaphore caps
                # concurrent in-flight count. Both are defense in depth.
                await self._rate_bucket.acquire()
                async with self._semaphore:
                    response = await client.request(method, url, params=params)
            except httpx.RequestError as exc:
                last_exc = exc
                last_status = None
                last_body = str(exc)
                last_retry_after = None
                _logger.debug(
                    "ncbi_request_transport_error",
                    path=path,
                    attempt=attempt,
                    error=str(exc),
                )
            else:
                if response.status_code < 400:
                    return response
                last_status = response.status_code
                last_body = response.text
                if response.status_code == 429:
                    last_retry_after = _parse_retry_after(
                        response.headers.get("Retry-After")
                    )
                else:
                    last_retry_after = None
                if response.status_code not in _RETRYABLE_STATUS:
                    raise RemoteDispatchError(
                        tool_name="ncbi_client",
                        endpoint_url=url,
                        status_code=last_status,
                        body_excerpt=last_body,
                    )
                _logger.debug(
                    "ncbi_request_retryable_status",
                    path=path,
                    attempt=attempt,
                    status=response.status_code,
                    retry_after=last_retry_after,
                )

            if attempt >= _MAX_ATTEMPTS:
                break
            if last_status == 429 and last_retry_after is not None:
                await asyncio.sleep(_jitter_retry_after(last_retry_after))
            else:
                await asyncio.sleep(_compute_backoff(attempt))

        raise RemoteDispatchError(
            tool_name="ncbi_client",
            endpoint_url=url,
            status_code=last_status,
            body_excerpt=last_body if last_status is not None else str(last_exc),
        )


def _compute_backoff(attempt: int) -> float:
    base: float = min(_BASE_BACKOFF_SECONDS * (2**attempt), _MAX_BACKOFF_SECONDS)
    jitter: float = base * 0.2 * (2 * random.random() - 1)
    return max(0.0, base + jitter)


def _parse_retry_after(value: str | None) -> float:
    """Parse NCBI Retry-After header. NCBI sends integer seconds; default 1.0."""
    if value is None:
        return 1.0
    try:
        parsed = float(value.strip())
    except (ValueError, AttributeError):
        return 1.0
    if parsed <= 0:
        return 1.0
    return parsed


def _jitter_retry_after(seconds: float) -> float:
    """Apply +/-20% jitter around the Retry-After hint."""
    jitter = seconds * 0.2 * (2 * random.random() - 1)
    return max(0.0, seconds + jitter)


_client: NCBIClient | None = None


def get_ncbi_client() -> NCBIClient:
    """Lazy cached singleton sourcing credentials from shared.config.Settings."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = NCBIClient(
            api_key=settings.ncbi_api_key.get_secret_value(),
            tool=settings.ncbi_tool,
            email=settings.ncbi_email,
        )
    return _client


def reset_ncbi_client_cache() -> None:
    """Test helper: drop the cached singleton."""
    global _client
    _client = None
