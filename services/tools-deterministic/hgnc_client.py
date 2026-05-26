"""Tiny HGNC REST client.

HGNC has no auth and lenient published rate limits. We add a small retry
loop with exponential backoff to absorb transient 5xx / transport blips
(observed in production fan-out load); we do NOT retry 4xx — those are
real "no such symbol" results.
"""

from __future__ import annotations

import asyncio
import random
from typing import Any

import httpx
import structlog

from shared.errors import RemoteDispatchError
from shared.http_client import get_http_client

_logger = structlog.get_logger(__name__)
_BASE_URL = "https://rest.genenames.org"

_MAX_ATTEMPTS = 3
_BASE_BACKOFF_SECONDS = 0.5
_MAX_BACKOFF_SECONDS = 4.0
_RETRYABLE_STATUS = {500, 502, 503, 504}


def _compute_backoff(attempt: int) -> float:
    base: float = min(_BASE_BACKOFF_SECONDS * (2**attempt), _MAX_BACKOFF_SECONDS)
    jitter: float = base * 0.2 * (2 * random.random() - 1)
    return max(0.0, base + jitter)


async def fetch_hgnc_by_symbol(symbol: str) -> dict[str, Any] | None:
    """Return the first doc of `response.docs`, or None if no record.

    Retries up to `_MAX_ATTEMPTS` times on 5xx and transport errors with
    exponential backoff + jitter. 4xx responses raise immediately (those
    are real "not found"-style errors, not transient blips).
    """
    url = f"{_BASE_URL}/fetch/symbol/{symbol}"
    client = get_http_client()
    last_exc: Exception | None = None
    last_status: int | None = None
    last_body: str = ""
    response: httpx.Response | None = None

    for attempt in range(_MAX_ATTEMPTS + 1):
        response = None
        try:
            response = await client.request(
                "GET",
                url,
                headers={"Accept": "application/json"},
            )
        except httpx.RequestError as exc:
            last_exc = exc
            last_status = None
            last_body = str(exc)
            _logger.debug(
                "hgnc_request_transport_error",
                symbol=symbol,
                attempt=attempt,
                error=str(exc),
            )
        else:
            if response.status_code < 400:
                break
            last_status = response.status_code
            last_body = response.text
            if response.status_code not in _RETRYABLE_STATUS:
                raise RemoteDispatchError(
                    tool_name="hgnc_client",
                    endpoint_url=url,
                    status_code=last_status,
                    body_excerpt=last_body,
                )
            _logger.debug(
                "hgnc_request_retryable_status",
                symbol=symbol,
                attempt=attempt,
                status=response.status_code,
            )

        if attempt >= _MAX_ATTEMPTS:
            raise RemoteDispatchError(
                tool_name="hgnc_client",
                endpoint_url=url,
                status_code=last_status,
                body_excerpt=last_body if last_status is not None else str(last_exc),
            )
        await asyncio.sleep(_compute_backoff(attempt))

    assert response is not None  # loop only breaks on a successful response

    try:
        body: dict[str, Any] = response.json()
    except ValueError as exc:
        raise RemoteDispatchError(
            tool_name="hgnc_client",
            endpoint_url=url,
            status_code=response.status_code,
            body_excerpt=f"non-JSON response: {response.text[:200]}",
        ) from exc

    inner = body.get("response")
    if not isinstance(inner, dict):
        return None
    docs = inner.get("docs")
    if not isinstance(docs, list) or not docs:
        return None
    first = docs[0]
    if not isinstance(first, dict):
        return None
    _logger.debug("hgnc_fetch_ok", symbol=symbol)
    return first
