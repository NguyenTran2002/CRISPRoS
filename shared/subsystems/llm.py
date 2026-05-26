"""Thin LLM-client wrapper used by the subsystem runtime.

Wraps `shared.llm_client.chat()` (the only LLM swap point per
`docs/architecture-v2.md §8.2 / §8.5`) into a single `call_json()` method
that:

1. Sends one chat completion to the gateway (Kimi K2.6 by default), with
   `response_format` set to OpenAI-style strict-mode `json_schema` when a
   schema is provided.
2. Parses the response as JSON.
3. Retries once on transient `GatewayError` codes (TIMEOUT, TRANSPORT,
   RATE_LIMIT, UPSTREAM) with a short backoff.

Strict-mode obviates the previous JSON-parse-retry-with-reinforcement path
(canary-verified 2026-05-23 against Fireworks + Kimi K2.6 with the real
`ReaderOutput` shape — nullable fields, nested array, Literal enum). The
gateway enforces structure server-side; the prompt only needs to convey
meaning of each field.

The runtime injects this client into `query_subsystem` so tests can swap
in a fake without monkey-patching the module.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from typing import Any, Protocol

from shared import kimi_params
from shared.json_schema import patch_schema_for_strict_mode
from shared.llm_client import (
    GatewayError,
    GatewayMessage,
    GatewayResponse,
    chat,
)

_TRANSIENT_CODES = frozenset({"TIMEOUT", "TRANSPORT", "RATE_LIMIT", "UPSTREAM"})

# Strict-mode response_format is best-effort upstream. Kimi K2.6 has been
# observed to wrap responses in ```json``` fences even with strict mode set
# (2026-05-23 live integration: ~10/24 reader calls in the delivery +
# clinical-pipeline suites emitted fenced JSON). Strip them as
# defense-in-depth before json.loads.
_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


class JSONLLMClient(Protocol):
    """Minimal protocol the subsystem runtime depends on. Test fakes implement
    only this method."""

    async def call_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict | None = None,
        temperature: float = kimi_params.TEMPERATURE,
        top_p: float = kimi_params.TOP_P,
        max_tokens: int = kimi_params.MAX_TOKENS,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        ...


@dataclass
class LLMClient:
    """Gateway-backed implementation of `JSONLLMClient`.

    Instantiated cheaply (no I/O); the underlying `httpx.AsyncClient` is
    cached inside `shared.llm_client`. One instance per process is plenty;
    a process-cached factory below makes that pattern explicit.
    """

    backoff_seconds: float = 1.0
    transient_retries: int = 1

    async def call_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict | None = None,
        temperature: float = kimi_params.TEMPERATURE,
        top_p: float = kimi_params.TOP_P,
        max_tokens: int = kimi_params.MAX_TOKENS,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        response_format: dict | None = None
        if schema is not None:
            patched = patch_schema_for_strict_mode(schema)
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": _schema_name(patched),
                    "schema": patched,
                    "strict": True,
                },
            }

        last_error: Exception | None = None
        for attempt in range(self.transient_retries + 1):
            try:
                content = await self._chat_text(
                    system=system,
                    user=user,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    conversation_id=conversation_id,
                    response_format=response_format,
                )
                break
            except GatewayError as exc:
                last_error = exc
                if exc.code not in _TRANSIENT_CODES or attempt >= self.transient_retries:
                    raise
                await asyncio.sleep(self.backoff_seconds * (attempt + 1))
        else:  # pragma: no cover — the loop always breaks or raises
            raise last_error  # type: ignore[misc]

        return _parse_json_payload(content)

    async def _chat_text(
        self,
        *,
        system: str,
        user: str,
        temperature: float,
        top_p: float,
        max_tokens: int,
        conversation_id: str | None,
        response_format: dict | None,
    ) -> str:
        resp: GatewayResponse = await chat(
            messages=[GatewayMessage(role="user", content=user)],
            system=system,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
            reasoning_enabled=True,
            conversation_id=conversation_id,
            response_format=response_format,
        )
        return resp.content


def _parse_json_payload(text: str) -> dict[str, Any]:
    """Parse `text` as a JSON object. Raise ValueError on failure.

    Under strict-mode `response_format=json_schema`, the provider *should*
    return bare JSON. In practice Kimi K2.6 sometimes wraps the body in
    a ```json``` markdown fence anyway; strip those before parsing. Also
    handles the case where the model emits prose before/after the JSON
    object by slicing to the outermost `{...}`.
    """
    candidate = text.strip()
    fence_match = _FENCE_RE.match(candidate)
    if fence_match:
        candidate = fence_match.group(1).strip()
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as exc:
        # Last-resort salvage: slice to the outermost {...}.
        first = candidate.find("{")
        last = candidate.rfind("}")
        if first >= 0 and last > first:
            try:
                parsed = json.loads(candidate[first : last + 1])
            except json.JSONDecodeError:
                raise ValueError(
                    f"LLM output is not valid JSON: {exc}; raw={text[:500]!r}"
                ) from exc
        else:
            raise ValueError(
                f"LLM output is not valid JSON: {exc}; raw={text[:500]!r}"
            ) from exc
    if not isinstance(parsed, dict):
        raise ValueError(
            f"LLM output is not a JSON object (got {type(parsed).__name__}); "
            f"raw={text[:500]!r}"
        )
    return parsed


def _schema_name(schema: dict) -> str:
    """Best-effort schema name for the json_schema wire field.

    Pydantic puts the model name under `title`; fall back to a stable
    default so we always emit something.
    """
    title = schema.get("title")
    if isinstance(title, str) and title:
        return title
    return "Response"


_PROCESS_CLIENT: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Process-cached factory. One LLMClient per worker process."""
    global _PROCESS_CLIENT
    if _PROCESS_CLIENT is None:
        _PROCESS_CLIENT = LLMClient()
    return _PROCESS_CLIENT


def reset_llm_client() -> None:
    """Test helper — drop the process-cached client."""
    global _PROCESS_CLIENT
    _PROCESS_CLIENT = None


__all__ = [
    "JSONLLMClient",
    "LLMClient",
    "get_llm_client",
    "patch_schema_for_strict_mode",
    "reset_llm_client",
]
