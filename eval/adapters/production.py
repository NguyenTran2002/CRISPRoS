"""Production-system adapter — POST http://localhost:8080/query.

Thin httpx wrapper around the orchestrator's `POST /query` endpoint.
Returns the raw response dict (matches `OrchestratorResponse.model_dump()`
shape — discriminated by `kind`).

The orchestrator does its own fire-and-forget backend wake-up + 7-phase
pipeline internally, so this adapter is intentionally simple: it sends
the query, waits, returns.
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

ORCHESTRATOR_URL = os.environ.get("ORCHESTRATOR_URL", "http://localhost:8080")
DEFAULT_TIMEOUT_SECONDS = 1800.0  # 30 min — Phase 5 fans out across up to 4
# strategy classes and each sub-loop may hit its per-phase iteration cap (20)
# retrying tools that hit known degradations (design_sgrnas transcript lookup
# is a deferred v2 item). The original 10-min cap killed the run mid-Phase-5
# during Stage 7 closeout (2026-05-25) before the agent reached its own
# in-pipeline degradation handling.


class ProductionCallResult(dict):
    """Dict subclass that carries side-channel wall-time + raw response.

    Stays dict-compatible so callers can `result["kind"]` directly while
    also accessing `result.wall_seconds` and `result.error`.
    """

    wall_seconds: float = 0.0
    error: str | None = None


async def call_production(
    prompt_text: str,
    *,
    session_id: str | None = None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    orchestrator_url: str | None = None,
) -> ProductionCallResult:
    """POST the prompt to the orchestrator; return the parsed response.

    On HTTP error or timeout, returns a result with `kind="internal_error"`
    and `error` populated. Caller decides whether to retry — Stage 7 spec
    does not require automatic retry on production calls (the orchestrator
    is internally robust and the wall-time budget is per-case anyway).
    """
    url = (orchestrator_url or ORCHESTRATOR_URL).rstrip("/") + "/query"
    body: dict[str, Any] = {"query": prompt_text}
    if session_id is not None:
        body["session_id"] = session_id

    start = time.monotonic()
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds, connect=10.0)
        ) as client:
            resp = await client.post(url, json=body)
    except httpx.TimeoutException as exc:
        out = ProductionCallResult(
            kind="internal_error",
            phase=0,
            detail=f"adapter_timeout: {exc}",
            reasoning_trace=[],
        )
        out.wall_seconds = time.monotonic() - start
        out.error = "TIMEOUT"
        return out
    except httpx.RequestError as exc:
        out = ProductionCallResult(
            kind="internal_error",
            phase=0,
            detail=f"adapter_transport: {exc}",
            reasoning_trace=[],
        )
        out.wall_seconds = time.monotonic() - start
        out.error = "TRANSPORT"
        return out

    wall = time.monotonic() - start
    if resp.status_code != 200:
        out = ProductionCallResult(
            kind="internal_error",
            phase=0,
            detail=f"http_{resp.status_code}: {resp.text[:500]}",
            reasoning_trace=[],
        )
        out.wall_seconds = wall
        out.error = f"HTTP_{resp.status_code}"
        return out

    payload = resp.json()
    out = ProductionCallResult(payload)
    out.wall_seconds = wall
    out.error = None
    return out


__all__ = ["ProductionCallResult", "call_production", "ORCHESTRATOR_URL"]
