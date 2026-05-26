"""Locked sampling parameters for OpenAI GPT-5.5 (gpt-5.5 via OpenAI API).

Source of truth for benchmark-correctness. Per CLAUDE.md "Locked LLM
choices" (2026-05-23): GPT-5.5 at `reasoning_effort=medium` is the
locked default for ALL CRISPRoS GPT-5.5 work — Stage 4 gold-layer
extraction, Stage 7 Tier-2 grading, and any future GPT-5.5 use.
`xhigh` was deprecated 2026-05-23 after empirical instability under
load.

GPT-5.5 is a reasoning model: temperature/top_p are overridden by the
internal reasoning loop. Only `reasoning_effort` and `max_tokens`
(actually `max_completion_tokens` on the wire — see service.py) are
load-bearing.

Mirrors `MyLLM/backend/app/models/llm_models.py` GPT-5.5 preset.
"""

from __future__ import annotations

from typing import Final

# Locked reasoning effort. Deprecation history: `xhigh` was used for Stage 4
# extraction before the 2026-05-23 retrospective (OpenAI's xhigh
# structured-output endpoint disconnected >70% of calls at concurrency 6).
REASONING_EFFORT: Final[str] = "medium"

# Maximum output tokens per call. Locked at 16384 to allow GPT-5.5 ample
# room for reasoning + structured output in Stage-4 extraction batches
# and Stage-7 Tier-2 grading. OpenAI's API translates this to
# `max_completion_tokens` for the GPT-5 family — see
# services/llm-gateway/service.py:_build_request_params.
MAX_TOKENS: Final[int] = 16384
