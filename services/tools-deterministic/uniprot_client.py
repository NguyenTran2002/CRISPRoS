"""Tiny UniProt REST client.

UniProt has no auth and lenient rate limits, so we don't need a per-second
token bucket — the in-process `asyncio.Semaphore(max_concurrent=10)` cap is
enough. We DO retry transient failures (5xx / 429 / transport) with the same
exponential-backoff shape as NCBIClient and HGNCClient; 429 honors the
`Retry-After` header. 4xx (except 429) raises immediately — those are real
"not found"-style errors, not transient blips.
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

_MAX_ATTEMPTS = 3
_BASE_BACKOFF_SECONDS = 0.5
_MAX_BACKOFF_SECONDS = 4.0
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def _compute_backoff(attempt: int) -> float:
    base: float = min(_BASE_BACKOFF_SECONDS * (2**attempt), _MAX_BACKOFF_SECONDS)
    jitter: float = base * 0.2 * (2 * random.random() - 1)
    return max(0.0, base + jitter)


def _parse_retry_after(value: str | None) -> float:
    """Parse Retry-After header as integer seconds; default 1.0 on missing/bad."""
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


class UniprotClient:
    """Async UniProt REST client.

    Polite rate cap via an asyncio.Semaphore (default 10 concurrent). Retries
    up to `_MAX_ATTEMPTS` times on 5xx / 429 / transport errors with
    exponential backoff + jitter; 429 specifically honors the `Retry-After`
    header.
    """

    def __init__(
        self,
        *,
        base_url: str = "https://rest.uniprot.org",
        max_concurrent: int = 10,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def search_by_gene(self, gene_symbol: str) -> dict[str, Any] | None:
        """Return the first reviewed human hit for `gene_symbol`, or None.

        Query: gene:<symbol> AND organism_id:9606 AND reviewed:true, size=1.
        """
        params = {
            "query": f"gene:{gene_symbol} AND organism_id:9606 AND reviewed:true",
            "format": "json",
            "size": "1",
            "fields": "accession,protein_name,length",
        }
        url = f"{self._base_url}/uniprotkb/search"
        body = await self._get_json(url, params=params)
        results = body.get("results")
        if not isinstance(results, list) or not results:
            return None
        first = results[0]
        if not isinstance(first, dict):
            return None
        _logger.debug("uniprot_search_ok", gene_symbol=gene_symbol)
        return first

    async def fetch_entry(self, accession: str) -> dict[str, Any] | None:
        """Return the full UniProt entry JSON for `accession`, or None if 404."""
        url = f"{self._base_url}/uniprotkb/{accession}.json"
        response = await self._request_with_retry(url, params=None, allow_404=True)
        if response is None:
            return None
        try:
            body: dict[str, Any] = response.json()
        except ValueError as exc:
            raise RemoteDispatchError(
                tool_name="uniprot_client",
                endpoint_url=url,
                status_code=response.status_code,
                body_excerpt=f"non-JSON response: {response.text[:200]}",
            ) from exc
        _logger.debug("uniprot_entry_ok", accession=accession)
        return body

    async def _get_json(self, url: str, *, params: dict[str, str] | None = None) -> dict[str, Any]:
        response = await self._request_with_retry(url, params=params, allow_404=False)
        # `allow_404=False` means `response` is never None on success path.
        assert response is not None
        try:
            body: dict[str, Any] = response.json()
        except ValueError as exc:
            raise RemoteDispatchError(
                tool_name="uniprot_client",
                endpoint_url=url,
                status_code=response.status_code,
                body_excerpt=f"non-JSON response: {response.text[:200]}",
            ) from exc
        return body

    async def _request_with_retry(
        self,
        url: str,
        *,
        params: dict[str, str] | None,
        allow_404: bool,
    ) -> httpx.Response | None:
        """Issue a GET with retry-on-transient. Returns the successful response,
        or None when `allow_404=True` and the upstream returned 404.

        Mirrors the NCBI/HGNC pattern: 5xx/429/transport retried with exp-backoff;
        429 honors Retry-After; non-retryable 4xx raises immediately.
        """
        client = get_http_client()
        last_exc: Exception | None = None
        last_status: int | None = None
        last_body: str = ""
        last_retry_after: float | None = None

        for attempt in range(_MAX_ATTEMPTS + 1):
            try:
                async with self._semaphore:
                    response = await client.request(
                        "GET",
                        url,
                        params=params,
                        headers={"Accept": "application/json"},
                    )
            except httpx.RequestError as exc:
                last_exc = exc
                last_status = None
                last_body = str(exc)
                last_retry_after = None
                _logger.debug(
                    "uniprot_request_transport_error",
                    url=url,
                    attempt=attempt,
                    error=str(exc),
                )
            else:
                if response.status_code < 400:
                    return response
                if allow_404 and response.status_code == 404:
                    return None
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
                        tool_name="uniprot_client",
                        endpoint_url=url,
                        status_code=last_status,
                        body_excerpt=last_body,
                    )
                _logger.debug(
                    "uniprot_request_retryable_status",
                    url=url,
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
            tool_name="uniprot_client",
            endpoint_url=url,
            status_code=last_status,
            body_excerpt=last_body if last_status is not None else str(last_exc),
        )


_singleton: UniprotClient | None = None


def get_uniprot_client() -> UniprotClient:
    global _singleton
    if _singleton is None:
        _singleton = UniprotClient()
    return _singleton


def reset_uniprot_client_cache() -> None:
    """Test helper: drop the cached singleton."""
    global _singleton
    _singleton = None
