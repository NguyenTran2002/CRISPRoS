"""Shared utilities for fetchers: error wrapping + JSON GET helper."""

from __future__ import annotations

from typing import Any

import httpx

from shared.http_client import get_http_client


class FetcherError(Exception):
    """Raised when a fetcher cannot retrieve the requested resource.

    Distinguishes between `not_found` (the resource genuinely doesn't
    exist in the source) and `transient` (network/5xx errors that may
    succeed on retry).
    """

    def __init__(self, message: str, *, code: str):
        super().__init__(message)
        self.code = code


async def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> Any:
    """Helper: GET → parsed JSON, with consistent error mapping.

    Maps 404 → FetcherError(code='not_found'),
         5xx → FetcherError(code='transient'),
         everything else non-2xx → FetcherError(code='http_error').
    Network failures (httpx.RequestError) raise FetcherError(code='network').
    """
    client = get_http_client()
    try:
        resp = await client.get(url, params=params, headers=headers, timeout=timeout)
    except httpx.RequestError as exc:
        raise FetcherError(f"Network error fetching {url}: {exc}", code="network") from exc

    if resp.status_code == 404:
        raise FetcherError(f"{url} → 404", code="not_found")
    if 500 <= resp.status_code < 600:
        raise FetcherError(
            f"{url} → {resp.status_code} (transient)", code="transient"
        )
    if not (200 <= resp.status_code < 300):
        raise FetcherError(
            f"{url} → {resp.status_code}: {resp.text[:300]}", code="http_error"
        )

    try:
        return resp.json()
    except ValueError as exc:
        raise FetcherError(
            f"{url} returned non-JSON body: {resp.text[:200]}", code="bad_payload"
        ) from exc


async def get_text(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> str:
    client = get_http_client()
    try:
        resp = await client.get(url, params=params, headers=headers, timeout=timeout)
    except httpx.RequestError as exc:
        raise FetcherError(f"Network error fetching {url}: {exc}", code="network") from exc
    if resp.status_code == 404:
        raise FetcherError(f"{url} → 404", code="not_found")
    if not (200 <= resp.status_code < 300):
        raise FetcherError(f"{url} → {resp.status_code}", code="http_error")
    return resp.text
