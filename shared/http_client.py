"""Shared httpx.AsyncClient singleton with timeout from Settings.

Reads ONLY ``http_timeout_seconds`` from ``shared.config.Settings`` — which
under the per-service config split (see ``shared/config.py`` docstring) carries
no required fields. This module is therefore safe to import from any service
container, including ones that don't carry OMIM/NCBI credentials (e.g. the
orchestrator dispatching to ``tools-deterministic`` over the compose network).
"""

from __future__ import annotations

import httpx

from shared.config import get_settings

_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.http_timeout_seconds, connect=5.0)
        )
    return _client


async def aclose_http_client() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
