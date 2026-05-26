"""Lazy AsyncOpenAI clients targeting Fireworks AI and OpenAI.

Both clients are created on first business request, never at module import
or `/healthz`. This keeps cold starts cheap per CLAUDE.md healthz
discipline.

`aclose_clients()` is called from the FastAPI lifespan's `finally` so the
underlying httpx pools are released cleanly during graceful shutdown and
between test runs.
"""

from __future__ import annotations

from openai import AsyncOpenAI

from config import (
    FIREWORKS_BASE_URL,
    OPENAI_BASE_URL,
    get_fireworks_api_key,
    get_openai_api_key,
)

_fireworks_client: AsyncOpenAI | None = None
_openai_client: AsyncOpenAI | None = None


def get_async_client() -> AsyncOpenAI:
    """Return a cached AsyncOpenAI client bound to Fireworks AI."""
    global _fireworks_client
    if _fireworks_client is None:
        _fireworks_client = AsyncOpenAI(
            api_key=get_fireworks_api_key(),
            base_url=FIREWORKS_BASE_URL,
        )
    return _fireworks_client


def get_openai_client() -> AsyncOpenAI:
    """Return a cached AsyncOpenAI client bound to the real OpenAI API."""
    global _openai_client
    if _openai_client is None:
        _openai_client = AsyncOpenAI(
            api_key=get_openai_api_key(),
            base_url=OPENAI_BASE_URL,
        )
    return _openai_client


async def aclose_clients() -> None:
    """Close all cached clients and drop them. Safe to call when none exist."""
    global _fireworks_client, _openai_client
    if _fireworks_client is not None:
        await _fireworks_client.close()
        _fireworks_client = None
    if _openai_client is not None:
        await _openai_client.close()
        _openai_client = None


# Backwards-compatible alias for the single-client world. Routes.py / tests
# that called aclose_client() now hit the multi-client closer.
aclose_client = aclose_clients


def _extract_cached_tokens(usage_obj) -> int:
    """Pull `prompt_tokens_details.cached_tokens` from an OpenAI-shaped usage object.

    Returns 0 when the field is absent. Both Fireworks K2.6 and OpenAI
    GPT-5.5 expose this — Fireworks via KV cache hit-rate, OpenAI via the
    discounted-cache pricing tier.
    """
    if usage_obj is None:
        return 0
    details = getattr(usage_obj, "prompt_tokens_details", None)
    if details is None:
        return 0
    val = getattr(details, "cached_tokens", 0)
    return int(val) if val else 0
