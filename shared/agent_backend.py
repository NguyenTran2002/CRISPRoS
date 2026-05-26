"""Pluggable chat backend protocol for the Stage-6 agent loop.

The agent loop (services/orchestrator/pipeline.py — Phase E) calls one
of these to get the next assistant turn (content or tool_calls).
Production uses `GatewayChatBackend` (thin wrapper around
`shared.llm_client.chat`). Tests use `ScriptedChatBackend` (yields
canned responses from a queue) so the loop can be exercised
deterministically without touching the gateway.

The Protocol surface intentionally narrows `shared.llm_client.chat()` to
the subset the agent loop needs: no `response_format` (the loop uses
`tools` instead of strict-mode JSON-schema), no `reasoning_enabled`
(always default on for the orchestrator). `max_tokens` is pinned by the
orchestrator via `shared.kimi_params.MAX_TOKENS` and threaded through;
the Protocol accepts it as `int | None = None` for backward
compatibility. Adding new knobs later means widening both the Protocol
and both implementations together.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from shared.llm_client import GatewayMessage, GatewayResponse


@runtime_checkable
class JSONChatBackend(Protocol):
    """Protocol the agent loop depends on.

    Two implementations live in this module:
      - `GatewayChatBackend` (production, hits the gateway)
      - `ScriptedChatBackend` (test, yields canned responses)

    `@runtime_checkable` so tests can `isinstance(b, JSONChatBackend)`.
    """

    async def chat(
        self,
        *,
        messages: list[GatewayMessage],
        system: str | None,
        tools: list[dict] | None,
        tool_choice: str | dict | None,
        temperature: float,
        conversation_id: str | None,
        max_tokens: int | None = None,
    ) -> GatewayResponse:
        ...


class GatewayChatBackend:
    """Production backend — thin wrapper around `shared.llm_client.chat()`.

    No retry / no logging here; those live one layer up in the agent loop
    (per the Phase-D dispatcher, Decision 7).
    """

    async def chat(
        self,
        *,
        messages: list[GatewayMessage],
        system: str | None,
        tools: list[dict] | None,
        tool_choice: str | dict | None,
        temperature: float,
        conversation_id: str | None,
        max_tokens: int | None = None,
    ) -> GatewayResponse:
        from shared.llm_client import chat

        return await chat(
            messages=messages,
            system=system,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            conversation_id=conversation_id,
            max_tokens=max_tokens,
        )


class ScriptedChatBackend:
    """Yields pre-canned `GatewayResponse` objects from a queue, one per call.

    Tests construct one with `ScriptedChatBackend(responses=[r1, r2, r3])`
    and assert that the agent loop produces the expected behavior given
    those responses. Each `.chat()` call pops the next response off the
    front of the queue. If the queue is empty, raises `RuntimeError` so
    test misconfiguration surfaces loudly rather than hanging or
    silently misbehaving.

    The backend also records every call's kwargs in `.calls` (public, no
    underscore) so tests can assert what the agent loop sent.
    """

    def __init__(self, responses: list[GatewayResponse]) -> None:
        self._responses: list[GatewayResponse] = list(responses)
        self.calls: list[dict] = []

    async def chat(
        self,
        *,
        messages: list[GatewayMessage],
        system: str | None,
        tools: list[dict] | None,
        tool_choice: str | dict | None,
        temperature: float,
        conversation_id: str | None,
        max_tokens: int | None = None,
    ) -> GatewayResponse:
        self.calls.append(
            {
                "messages": messages,
                "system": system,
                "tools": tools,
                "tool_choice": tool_choice,
                "temperature": temperature,
                "conversation_id": conversation_id,
                "max_tokens": max_tokens,
            }
        )
        if not self._responses:
            raise RuntimeError(
                "ScriptedChatBackend exhausted: agent loop called .chat() "
                f"more times than there are queued responses "
                f"({len(self.calls)}-th call)."
            )
        return self._responses.pop(0)
