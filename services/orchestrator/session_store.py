"""In-memory per-session store for the Flavor-2 conversational backend.

Holds two things per `session_id`:

1. The chat-agent conversation history (list[GatewayMessage]) so the
   next turn can build on the prior context.
2. The most recent full pipeline payload (TherapyProposal | Refusal |
   InternalError dump) keyed by session_id, so the `get_strategy_detail`
   and `get_full_citations` drill-down tools can serve the agent without
   re-running the pipeline.

This is the demo-grade implementation: pure in-process dict, no TTL, no
persistence across orchestrator restart. Cap on history length protects
against runaway context bloat in long conversations.

For multi-replica / production use, swap to Redis (or a similar
out-of-process store). The interface is async to keep that migration a
drop-in.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from shared.llm_client import GatewayMessage

# Soft cap on per-session history length. The chat agent loop trims to
# this many messages (most recent kept) before each turn. 200 is well
# above the typical 5-20 turn demo dialogue and below the gateway's
# 262K context budget.
DEFAULT_MAX_HISTORY = 200


class SessionStore:
    """Per-session conversation history + cached pipeline payload.

    All methods are async to keep the swap-to-Redis path single-edit.
    The in-process implementation just guards mutations with an
    `asyncio.Lock` so concurrent `/chat` requests under the same
    session_id serialize cleanly.
    """

    def __init__(self, max_history: int = DEFAULT_MAX_HISTORY) -> None:
        self._history: dict[str, list[GatewayMessage]] = {}
        # Cached full pipeline payload (model_dump dict) per session.
        # Populated when `invoke_design_pipeline` runs; consumed by
        # `get_strategy_detail` / `get_full_citations`.
        self._proposal: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        self._max_history = max_history

    @staticmethod
    def new_session_id() -> str:
        return f"sess-{uuid.uuid4().hex[:12]}"

    async def load_history(self, session_id: str) -> list[GatewayMessage]:
        async with self._lock:
            return list(self._history.get(session_id, []))

    async def save_history(
        self, session_id: str, history: list[GatewayMessage]
    ) -> None:
        async with self._lock:
            if len(history) > self._max_history:
                # Always keep messages from index 0 (any seeded system /
                # priming) intact; the loop never seeds extras, so a
                # simple tail-trim is correct here.
                history = history[-self._max_history :]
            self._history[session_id] = list(history)

    async def cache_proposal(
        self, session_id: str, proposal: dict[str, Any]
    ) -> None:
        """Cache the full TherapyProposal / Refusal / InternalError dump."""
        async with self._lock:
            self._proposal[session_id] = proposal

    async def get_proposal(self, session_id: str) -> dict[str, Any] | None:
        async with self._lock:
            return self._proposal.get(session_id)

    async def clear(self, session_id: str) -> None:
        async with self._lock:
            self._history.pop(session_id, None)
            self._proposal.pop(session_id, None)


# Module-level singleton — instantiated lazily so tests can substitute.
_STORE: SessionStore | None = None


def get_session_store() -> SessionStore:
    global _STORE
    if _STORE is None:
        _STORE = SessionStore()
    return _STORE


def reset_session_store_for_tests() -> None:
    """Reset the module-level store. Test-only helper."""
    global _STORE
    _STORE = None


__all__ = [
    "DEFAULT_MAX_HISTORY",
    "SessionStore",
    "get_session_store",
    "reset_session_store_for_tests",
]
