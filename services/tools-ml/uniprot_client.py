"""Tiny UniProt REST client (tools-ml copy).

A near-duplicate of `services/tools-deterministic/uniprot_client.py`, with one
extra helper: `fetch_canonical_sequence(gene_symbol)` returns just the protein
sequence string for the first reviewed human hit. The duplication is an
intentional v1 trade-off (acceptable per CLAUDE.md) — if the two clients
diverge meaningfully in v2 we'll consolidate then.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import structlog

from shared.errors import RemoteDispatchError
from shared.http_client import get_http_client

_logger = structlog.get_logger(__name__)


class UniprotClient:
    """Async UniProt REST client.

    Polite rate cap via an asyncio.Semaphore (default 10 concurrent). No
    retries; UniProt is generally fast and we surface transient failures via
    RemoteDispatchError.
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
        Includes the canonical sequence so callers can avoid a second round trip.
        """
        params = {
            "query": f"gene:{gene_symbol} AND organism_id:9606 AND reviewed:true",
            "format": "json",
            "size": "1",
            "fields": "accession,protein_name,length,sequence",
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
        client = get_http_client()
        async with self._semaphore:
            try:
                response = await client.request(
                    "GET",
                    url,
                    headers={"Accept": "application/json"},
                )
            except httpx.RequestError as exc:
                raise RemoteDispatchError(
                    tool_name="uniprot_client",
                    endpoint_url=url,
                    status_code=None,
                    body_excerpt=str(exc),
                ) from exc

        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise RemoteDispatchError(
                tool_name="uniprot_client",
                endpoint_url=url,
                status_code=response.status_code,
                body_excerpt=response.text,
            )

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

    async def fetch_canonical_sequence(self, gene_symbol: str) -> str | None:
        """Return the canonical reviewed-human protein sequence for `gene_symbol`.

        Walks search_by_gene → fetch_entry → entry["sequence"]["value"]. Returns
        None if any step fails to yield a sequence.
        """
        hit = await self.search_by_gene(gene_symbol)
        if hit is None:
            return None
        # The search response carries sequence.value when requested in `fields`.
        seq_str = _extract_sequence_value(hit)
        if seq_str is not None:
            return seq_str
        # Fallback: fetch the full entry by accession.
        accession = _coerce_optional_str(hit.get("primaryAccession"))
        if accession is None:
            return None
        entry = await self.fetch_entry(accession)
        if entry is None:
            return None
        return _extract_sequence_value(entry)

    async def _get_json(self, url: str, *, params: dict[str, str] | None = None) -> dict[str, Any]:
        client = get_http_client()
        async with self._semaphore:
            try:
                response = await client.request(
                    "GET",
                    url,
                    params=params,
                    headers={"Accept": "application/json"},
                )
            except httpx.RequestError as exc:
                raise RemoteDispatchError(
                    tool_name="uniprot_client",
                    endpoint_url=url,
                    status_code=None,
                    body_excerpt=str(exc),
                ) from exc

        if response.status_code >= 400:
            raise RemoteDispatchError(
                tool_name="uniprot_client",
                endpoint_url=url,
                status_code=response.status_code,
                body_excerpt=response.text,
            )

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


def _extract_sequence_value(entry: dict[str, Any]) -> str | None:
    seq = entry.get("sequence")
    if not isinstance(seq, dict):
        return None
    value = seq.get("value")
    if isinstance(value, str) and value:
        return value
    return None


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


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
