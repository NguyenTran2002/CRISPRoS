"""Service-local configuration constants for the LLM gateway.

The Fireworks API key itself lives in `shared.config.Settings.fireworks_api_key`
so all services read it the same way. This module just exposes the small set
of Fireworks/Kimi-specific endpoint constants the gateway needs at runtime.
"""

from __future__ import annotations

from shared.config import get_settings

# OpenAI-compatible base URL for Fireworks AI. The OpenAI SDK then handles
# Chat Completions framing on top of this.
FIREWORKS_BASE_URL = "https://api.fireworks.ai/inference/v1"

# Real OpenAI base URL — used by the GPT-5.5 client for Stage 4 + Tier-2
# grading per docs/resources-v1.2.md §8.
OPENAI_BASE_URL = "https://api.openai.com/v1"

# Internal model id used by gateway clients (kept close to the MyLLM convention
# so the codebase reads consistently across projects).
KIMI_MODEL_ID = "moonshotai/kimi-k2.6"

# What Fireworks expects on the wire — distinct from the human-readable id above.
KIMI_WIRE_ID = "accounts/fireworks/models/kimi-k2p6"


def get_fireworks_api_key() -> str:
    """Return the Fireworks API key as a plain string, or raise if unset."""
    settings = get_settings()
    if settings.fireworks_api_key is None:
        raise RuntimeError(
            "FIREWORKS_API_KEY is not configured — set it in .env before "
            "calling the gateway's chat-completion routes for Fireworks models."
        )
    return settings.fireworks_api_key.get_secret_value()


def get_openai_api_key() -> str:
    """Return the OpenAI API key as a plain string, or raise if unset."""
    settings = get_settings()
    if settings.openai_api_key is None:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured — set it in .env before "
            "calling the gateway's chat-completion routes for OpenAI models."
        )
    return settings.openai_api_key.get_secret_value()
