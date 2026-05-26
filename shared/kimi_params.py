"""Locked sampling parameters for Kimi K2.6 (moonshotai/kimi-k2.6 via Fireworks).

Source of truth for benchmark-correctness. These are the values Moonshot used
when benchmarking Kimi K2.6; running off-benchmark produces invisible quality
regressions (output looks normal but degrades on hard cases — agent loops,
multi-step tool use, structured reasoning).

Mirrors `MyLLM/backend/app/models/llm_models.py` K2.6 preset block. Any future
model added to this codebase MUST have its own param block — never share
sampling defaults across models. Reasoning models, especially, have
model-specific recommended params that change benchmark performance.

Wire-level reality for the 5 "stripped" params (top_k, min_p, presence_penalty,
frequency_penalty, repetition_penalty): Fireworks ignores/rejects these on
K2.6 today, so the gateway's `unsupported_params` strip keeps them off the
wire. The values below are recorded for documentation; the spec is the locked
intent even when the wire payload is shorter.
"""

from __future__ import annotations

from typing import Final

# Sent on every K2.6 call (conditional forwarding stays as a bandwidth
# optimization; the spec value is what's locked).
TEMPERATURE: Final[float] = 1.0
TOP_P: Final[float] = 0.95

# Stripped at the gateway by `unsupported_params` on the K2.6 model record —
# values recorded for documentation. Re-enabling these requires both schema
# changes AND removing them from `unsupported_params`; do not do this without
# confirming Fireworks accepts them on K2.6's OpenAI-compat shim.
TOP_K: Final[int] = 0
MIN_P: Final[float] = 0.0
PRESENCE_PENALTY: Final[float] = 0.0
FREQUENCY_PENALTY: Final[float] = 0.0
REPETITION_PENALTY: Final[float] = 1.0

# Maximum output tokens per call. Bumped to 32768 on 2026-05-26 after
# Case B pre-recording observed Phase 5 StrategyDesignSubResult emission
# hitting the prior 16384 cap on the TTR/NTLA-2001 shape (HBB worked fine;
# TTR's crispritz hit count blew the budget). 32768 gives Kimi K2.6 ample
# headroom for thinking + tool_calls + content in agent-loop turns and
# matches the previous Phase 6/7 special-case that Round 3 retired.
MAX_TOKENS: Final[int] = 32768
