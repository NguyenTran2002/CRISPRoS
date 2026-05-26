"""Front-end conversational agent loop for the Flavor-2 `/chat` endpoint.

One call to `respond(...)` drives a multi-iteration tool-call loop
against the chat backend (typically Kimi K2.6 via the gateway).

Each turn:
  1. Build messages = [prior conversation history] + [new user turn].
  2. Call `backend.chat(messages=, system=SYSTEM_PROMPT,
     tools=CHAT_TOOL_SCHEMAS)`.
  3. If the assistant emits tool_calls: dispatch each, append the
     assistant tool-call message + the corresponding tool-result
     messages, loop back to step 2.
  4. If the assistant emits text content: that's the prose reply.
     Return.

Cap iterations at MAX_ITERATIONS so a misbehaving model can't burn
unbounded budget. If we hit the cap, return whatever last text we got
(or a synthetic fallback if none).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import structlog

from shared.agent_backend import JSONChatBackend
from shared import kimi_params
from shared.llm_client import GatewayMessage, ToolCall
from shared.prompts.orchestrator.chat_agent import SYSTEM_PROMPT
from shared.schemas.chat import (
    ChatPipelineSummary,
    ChatToolCallSummary,
)
from shared.trace import emit_event as _emit_sse

from chat_tools import (
    CHAT_TOOL_SCHEMAS,
    get_full_citations,
    get_strategy_detail,
    invoke_design_pipeline,
    is_pipeline_invocation,
    query_clinical_pipeline,
    query_delivery,
    query_strategy_taxonomy,
    resolve_entity,
)
from session_store import SessionStore, get_session_store

_logger = structlog.get_logger(__name__)

# Cap the agent's per-turn loop. Each iteration is one LLM round-trip
# plus N tool dispatches. The chat agent typically resolves in 1-3
# iterations (no tool calls, or one tool call followed by prose).
# 8 is generous; if a turn legitimately needs more, the conversation can
# be split into multiple user turns.
MAX_ITERATIONS = 8


@dataclass
class ChatAgentResponse:
    text: str
    tool_calls: list[ChatToolCallSummary] = field(default_factory=list)
    pipeline_summary: ChatPipelineSummary | None = None


async def _dispatch_tool(
    *,
    name: str,
    arguments: dict[str, Any],
    session_id: str,
    backend: JSONChatBackend,
    store: SessionStore,
    user_message: str,
) -> tuple[Any, ChatPipelineSummary | None]:
    """Run one chat tool by name. Returns (result_payload, pipeline_summary)."""
    if name == "invoke_design_pipeline":
        # Always pass the user's verbatim message into the pipeline.
        # Phase 1 intake hashes the exact user content into its match
        # key for record/replay; any rewording by the chat agent breaks
        # replay against canonical recordings. Live runs also benefit —
        # Phase 1 parses intent from the user's literal wording.
        summary = await invoke_design_pipeline(
            query=user_message,
            session_id=session_id,
            backend=backend,
            store=store,
        )
        return summary.model_dump(mode="json"), summary
    if name == "query_strategy_taxonomy":
        return await query_strategy_taxonomy(str(arguments.get("question") or "")), None
    if name == "query_delivery":
        return await query_delivery(str(arguments.get("question") or "")), None
    if name == "query_clinical_pipeline":
        return await query_clinical_pipeline(str(arguments.get("question") or "")), None
    if name == "resolve_entity":
        return (
            await resolve_entity(
                query=str(arguments.get("query") or ""),
                kind=arguments.get("kind"),
            ),
            None,
        )
    if name == "get_strategy_detail":
        detail = await get_strategy_detail(
            strategy=str(arguments.get("strategy") or ""),
            session_id=session_id,
            store=store,
        )
        return detail.model_dump(mode="json"), None
    if name == "get_full_citations":
        cites = await get_full_citations(session_id=session_id, store=store)
        return cites.model_dump(mode="json"), None
    return {"ok": False, "error": "unknown_tool", "tool": name}, None


def _parse_arguments(tc: ToolCall) -> dict[str, Any]:
    """Parse a ToolCall's stringified JSON arguments; never raise."""
    try:
        parsed = json.loads(tc.arguments_json or "{}")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


async def respond(
    *,
    user_message: str,
    history: list[GatewayMessage],
    session_id: str,
    backend: JSONChatBackend,
    store: SessionStore | None = None,
) -> ChatAgentResponse:
    """Run one chat turn — possibly with multiple tool dispatches.

    `history` is the prior-turn conversation (user / assistant /
    tool-result messages). The new user message is appended before the
    first backend call. On return, the caller serializes the updated
    history back to the session store.
    """
    store = store or get_session_store()
    messages: list[GatewayMessage] = list(history)
    messages.append(GatewayMessage(role="user", content=user_message))

    tool_calls_summary: list[ChatToolCallSummary] = []
    pipeline_summary: ChatPipelineSummary | None = None
    final_text = ""

    bound = _logger.bind(session_id=session_id)
    bound.info("chat_turn_start", history_len=len(history), msg_len=len(user_message))
    _emit_sse(
        "chat_turn_start",
        {"session_id": session_id, "history_len": len(history), "msg_len": len(user_message)},
    )

    for iteration in range(MAX_ITERATIONS):
        bound.debug("chat_iteration", iteration=iteration, msg_count=len(messages))
        _emit_sse("chat_llm_call_start", {"iteration": iteration})
        response = await backend.chat(
            messages=messages,
            system=SYSTEM_PROMPT,
            tools=CHAT_TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=kimi_params.TEMPERATURE,
            conversation_id=f"chat::{session_id}",
            max_tokens=kimi_params.MAX_TOKENS,
        )
        _emit_sse(
            "chat_llm_response",
            {
                "iteration": iteration,
                "tool_call_count": len(response.tool_calls) if response.tool_calls else 0,
                "reasoning_content": response.reasoning_content or "",
                "content_preview": (response.content or "")[:400],
            },
        )

        if response.tool_calls:
            # Echo the assistant tool-call turn back into context so the
            # following tool-result messages link via tool_call_id.
            assistant_echo = GatewayMessage(
                role="assistant",
                content=response.content or "",
                tool_calls=list(response.tool_calls),
                reasoning_content=response.reasoning_content or None,
            )
            messages.append(assistant_echo)

            for tc in response.tool_calls:
                args = _parse_arguments(tc)
                summary_row = ChatToolCallSummary(
                    name=tc.name, arguments=args, ok=True
                )
                _emit_sse(
                    "chat_tool_dispatch_start",
                    {
                        "iteration": iteration,
                        "tool_call_id": tc.id,
                        "tool_name": tc.name,
                        "arguments": args,
                    },
                )
                try:
                    result, maybe_pipeline = await _dispatch_tool(
                        name=tc.name,
                        arguments=args,
                        session_id=session_id,
                        backend=backend,
                        store=store,
                        user_message=user_message,
                    )
                except Exception as exc:  # pragma: no cover — defensive
                    bound.exception("chat_tool_dispatch_error", tool=tc.name)
                    summary_row.ok = False
                    summary_row.error = f"{type(exc).__name__}: {exc}"
                    result = {"ok": False, "error": "dispatch_exception", "detail": str(exc)}
                    maybe_pipeline = None
                if maybe_pipeline is not None and is_pipeline_invocation(tc.name):
                    pipeline_summary = maybe_pipeline
                tool_calls_summary.append(summary_row)
                # Truncate result preview to keep SSE frames small.
                try:
                    _preview = json.dumps(result, default=str)[:600]
                except (TypeError, ValueError):
                    _preview = str(result)[:600]
                _emit_sse(
                    "chat_tool_dispatch_result",
                    {
                        "iteration": iteration,
                        "tool_call_id": tc.id,
                        "tool_name": tc.name,
                        "ok": summary_row.ok,
                        "error": summary_row.error,
                        "result_preview": _preview,
                    },
                )
                # Feed the tool result back into the loop so the model
                # can incorporate it into its next assistant turn.
                messages.append(
                    GatewayMessage(
                        role="tool",
                        content=json.dumps(result, default=str),
                        tool_call_id=tc.id,
                    )
                )
            # Loop: model gets the tool results, produces next turn.
            continue

        # No tool calls — assistant produced its final prose reply.
        final_text = response.content or ""
        messages.append(
            GatewayMessage(
                role="assistant",
                content=final_text,
                reasoning_content=response.reasoning_content or None,
            )
        )
        break
    else:
        # Cap-hit. Surface a graceful synthetic reply rather than empty.
        bound.warning("chat_iteration_cap_hit", cap=MAX_ITERATIONS)
        final_text = (
            "I ran into an internal loop limit while answering — could you "
            "rephrase or narrow the question? (chat agent iteration cap hit)"
        )
        messages.append(GatewayMessage(role="assistant", content=final_text))

    # Persist updated history (drops the seeded system prompt; we re-issue
    # it from SYSTEM_PROMPT on every turn).
    await store.save_history(session_id, messages)

    bound.info(
        "chat_turn_complete",
        tool_calls=len(tool_calls_summary),
        text_len=len(final_text),
        pipeline_invoked=pipeline_summary is not None,
    )
    _emit_sse(
        "chat_turn_complete",
        {
            "session_id": session_id,
            "text_len": len(final_text),
            "tool_call_count": len(tool_calls_summary),
            "pipeline_invoked": pipeline_summary is not None,
        },
    )
    return ChatAgentResponse(
        text=final_text,
        tool_calls=tool_calls_summary,
        pipeline_summary=pipeline_summary,
    )


__all__ = ["ChatAgentResponse", "MAX_ITERATIONS", "respond"]
