"""Frontier+search baseline — GPT-5.5 @ medium with hosted `web_search`.

Per `docs/gpt-5.5-notes-v1.md §8`: Responses API (NOT Chat Completions),
`reasoning={"effort": "medium"}` (nested object), `tools=[{"type":
"web_search"}]` with NO `allowed_domains` (open web), 15-min httpx
timeout, parallelism cap 4.

Pricing reference (gpt-5.5-notes §8.6):
  $0.10/call tool fee (incl invisible sub-searches)
  $0.04/call search-content tokens (8k input @ $5/M)
  $0.06/call typical prompt+answer
  ≈ $0.20/call ballpark
"""

from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass, field
from typing import Any

from openai import AsyncOpenAI

DEFAULT_TIMEOUT_SECONDS = 900.0  # 15 minutes per gpt-5.5-notes §8.4
MODEL_ID = "gpt-5.5"

# Per-call price ballpark for budget reporting; the dashboard remains
# the source of truth for real-money cost.
ESTIMATED_TOOL_FEE_USD = 0.10
ESTIMATED_SEARCH_CONTENT_USD = 0.04  # 8k tokens @ $5/M
INPUT_RATE_USD_PER_MTOK = 5.00
OUTPUT_RATE_USD_PER_MTOK = 30.00


@dataclass
class BaselineCallResult:
    test_case_id: str
    prompt_text: str
    answer_text: str = ""
    citations: list[dict[str, Any]] = field(default_factory=list)
    web_search_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    cached_tokens: int = 0
    estimated_cost_usd: float = 0.0
    wall_seconds: float = 0.0
    error: str | None = None
    attempts: int = 1


def _client(timeout_seconds: float) -> AsyncOpenAI:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY env var is required for baseline calls")
    return AsyncOpenAI(api_key=api_key, timeout=timeout_seconds)


def _extract_answer_and_citations(response: Any) -> tuple[str, list[dict], int]:
    """Walk response.output per §8.3 — collect message text + url_citation
    annotations + web_search_call count."""
    answer_parts: list[str] = []
    citations: list[dict[str, Any]] = []
    search_calls = 0
    for item in getattr(response, "output", []) or []:
        itype = getattr(item, "type", None)
        if itype == "web_search_call":
            search_calls += 1
        elif itype == "message":
            for content_part in getattr(item, "content", []) or []:
                if getattr(content_part, "type", None) == "output_text":
                    answer_parts.append(getattr(content_part, "text", "") or "")
                    for ann in getattr(content_part, "annotations", []) or []:
                        if getattr(ann, "type", None) == "url_citation":
                            citations.append({
                                "url": getattr(ann, "url", ""),
                                "title": getattr(ann, "title", ""),
                                "start_index": getattr(ann, "start_index", None),
                                "end_index": getattr(ann, "end_index", None),
                            })
    return "".join(answer_parts), citations, search_calls


def _estimate_cost(
    *, prompt_tokens: int, completion_tokens: int, reasoning_tokens: int, web_search_calls: int
) -> float:
    input_cost = (prompt_tokens / 1_000_000.0) * INPUT_RATE_USD_PER_MTOK
    output_cost = ((completion_tokens + reasoning_tokens) / 1_000_000.0) * OUTPUT_RATE_USD_PER_MTOK
    tool_cost = web_search_calls * (ESTIMATED_TOOL_FEE_USD + ESTIMATED_SEARCH_CONTENT_USD)
    return round(input_cost + output_cost + tool_cost, 6)


async def call_baseline(
    *,
    test_case_id: str,
    prompt_text: str,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = 2,
) -> BaselineCallResult:
    """Call GPT-5.5 Responses API with hosted web_search; return parsed result.

    Uses **streaming** to keep the connection alive across long web_search
    sweeps. Long-prompt queries on this account empirically trigger 10-15
    invisible web_search sub-calls; the non-streaming endpoint terminates
    at ~180s of edge idle time (OpenAI infrastructure default), so the
    final `response.completed` event never arrives and the SDK raises
    `APIConnectionError: Connection error`. Streaming avoids this by
    sending heartbeat events as each tool call completes.

    Retries APIConnectionError + timeout-like errors up to `max_retries`
    times with exponential backoff (60s, 120s).
    """
    result = BaselineCallResult(test_case_id=test_case_id, prompt_text=prompt_text)
    client = _client(timeout_seconds)
    attempt = 0
    last_error: str | None = None
    start = time.monotonic()
    try:
        while attempt <= max_retries:
            attempt += 1
            result.attempts = attempt
            try:
                final_response: Any | None = None
                async with client.responses.stream(
                    model=MODEL_ID,
                    reasoning={"effort": "medium"},
                    tools=[{"type": "web_search"}],
                    input=prompt_text,
                    timeout=timeout_seconds,
                ) as stream:
                    async for _ in stream:
                        # Drain events to keep the connection alive; the
                        # SDK accumulates the full response internally.
                        pass
                    final_response = await stream.get_final_response()
            except Exception as exc:  # noqa: BLE001 - SDK errors are heterogeneous
                last_error = f"{type(exc).__name__}: {exc}"
                exc_str = str(exc).lower()
                exc_name = type(exc).__name__.lower()
                retryable = (
                    "timeout" in exc_str
                    or "connection" in exc_str
                    or "apiconnection" in exc_name
                )
                if retryable and attempt <= max_retries:
                    await asyncio.sleep(60 * attempt)
                    continue
                result.error = last_error
                break
            else:
                assert final_response is not None
                answer, citations, search_calls = _extract_answer_and_citations(final_response)
                usage = getattr(final_response, "usage", None)
                if usage is not None:
                    result.prompt_tokens = int(getattr(usage, "input_tokens", 0) or 0)
                    result.completion_tokens = int(getattr(usage, "output_tokens", 0) or 0)
                    details = getattr(usage, "output_tokens_details", None)
                    if details is not None:
                        result.reasoning_tokens = int(
                            getattr(details, "reasoning_tokens", 0) or 0
                        )
                    in_details = getattr(usage, "input_tokens_details", None)
                    if in_details is not None:
                        result.cached_tokens = int(
                            getattr(in_details, "cached_tokens", 0) or 0
                        )
                result.answer_text = answer
                result.citations = citations
                result.web_search_calls = search_calls
                result.estimated_cost_usd = _estimate_cost(
                    prompt_tokens=result.prompt_tokens,
                    completion_tokens=result.completion_tokens,
                    reasoning_tokens=result.reasoning_tokens,
                    web_search_calls=result.web_search_calls,
                )
                result.error = None
                break
        else:
            result.error = last_error or "max_retries_exceeded"
    finally:
        result.wall_seconds = time.monotonic() - start
        await client.close()
    return result


__all__ = ["BaselineCallResult", "call_baseline", "MODEL_ID"]
