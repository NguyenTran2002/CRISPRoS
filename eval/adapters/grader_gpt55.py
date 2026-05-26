"""Tier 2 grader — GPT-5.5 @ reasoning_effort=medium via the llm-gateway.

Per `docs/gpt-5.5-notes-v1.md §7`: reuse the gateway, don't duplicate
adapter logic. We POST to `/v1/chat/completions` with `model="gpt-5.5"`
+ `reasoning_effort="medium"` + strict-JSON `response_format`.

The grader prompt is narrow per §6: binary entailment of (claim, gold
field) pair. No "verify"/"look up" verbs in the prompt — those invite
the grader's own identifier hallucinations.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Literal

import httpx

from shared import gpt55_params

LLM_GATEWAY_URL = os.environ.get("LLM_GATEWAY_URL", "http://localhost:8084")
DEFAULT_TIMEOUT_SECONDS = 300.0  # 5 min per RESUME spec

Verdict = Literal["ENTAILS", "CONTRADICTS", "NOT_MENTIONED"]


_GRADER_SYSTEM_PROMPT = """\
You are a strict binary-entailment grader for a CRISPR therapy reasoning
system. You will be given an AGENT_RESPONSE (a structured JSON answer
from a CRISPR-design agent) and a GOLD_FACT (a single ground-truth
key-value pair drawn from an authoritative source, with a verbatim
provenance quote).

Your task: judge whether the agent's response ENTAILS the gold fact.

Return exactly one of three verdicts:

- ENTAILS:        The agent's response makes a claim that, taken as
                  written, asserts or directly implies the gold fact's
                  key-value relationship. Implicit entailment counts as
                  long as a reasonable expert reader would agree the
                  fact is conveyed.
- CONTRADICTS:    The agent's response makes a claim that is
                  incompatible with the gold fact (e.g., wrong target
                  gene, wrong editing modality, wrong approval date).
- NOT_MENTIONED:  The agent's response neither asserts nor contradicts
                  the gold fact — the field is simply absent or
                  unaddressed.

Do NOT verify or look up identifiers (NCT, DOI, PMID, VCV) yourself.
Compare the agent's claim against the gold value as provided. Do NOT
reason about what the correct value "should" be — the gold field is
authoritative for this grading.

Respond with a JSON object containing exactly two fields:
  {"verdict": "ENTAILS"|"CONTRADICTS"|"NOT_MENTIONED",
   "brief_reason": "<one-sentence rationale, <30 words>"}
No preamble. No chain-of-thought. JSON only.
"""


_GRADER_USER_TEMPLATE = """\
GOLD_FACT
---------
field_key:   {field_key}
field_value: {field_value}
provenance:  {provenance_source} ({provenance_url})
quote:       {provenance_quote}

AGENT_RESPONSE
--------------
{agent_response_json}

Grade the agent's response on the gold fact above. Return JSON.
"""


_GRADER_RESPONSE_SCHEMA: dict[str, Any] = {
    "name": "binary_entailment_verdict",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["verdict", "brief_reason"],
        "properties": {
            "verdict": {
                "type": "string",
                "enum": ["ENTAILS", "CONTRADICTS", "NOT_MENTIONED"],
            },
            "brief_reason": {"type": "string"},
        },
    },
}


@dataclass
class GraderCall:
    """Single grader-call record for the cost ledger."""

    test_case_id: str
    gold_record_id: str
    gold_field_key: str
    verdict: Verdict | None
    brief_reason: str = ""
    error: str | None = None
    wall_seconds: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0
    attempts: int = 1


_FENCE_RE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


def _strip_fence(text: str) -> str:
    t = text.strip()
    m = _FENCE_RE.match(t)
    return m.group(1).strip() if m else t


async def grade_one(
    *,
    test_case_id: str,
    gold_record_id: str,
    gold_field_key: str,
    gold_field_value: Any,
    provenance_source: str,
    provenance_url: str,
    provenance_quote: str,
    agent_response_json: str,
    client: httpx.AsyncClient | None = None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> GraderCall:
    """Run a single binary-entailment grade. Returns a GraderCall record.

    Network/parse errors yield `verdict=None`, `error` populated. Caller
    aggregates: only `verdict == "ENTAILS"` counts as pass.
    """
    user_msg = _GRADER_USER_TEMPLATE.format(
        field_key=gold_field_key,
        field_value=json.dumps(gold_field_value, ensure_ascii=False),
        provenance_source=provenance_source,
        provenance_url=provenance_url,
        provenance_quote=provenance_quote,
        agent_response_json=agent_response_json,
    )
    body = {
        "model": "gpt-5.5",
        "system": _GRADER_SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_msg}],
        "reasoning_effort": gpt55_params.REASONING_EFFORT,
        "max_tokens": gpt55_params.MAX_TOKENS,
        "reasoning_enabled": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": _GRADER_RESPONSE_SCHEMA,
        },
    }
    url = LLM_GATEWAY_URL.rstrip("/") + "/v1/chat/completions"
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds, connect=10.0)
        )

    record = GraderCall(
        test_case_id=test_case_id,
        gold_record_id=gold_record_id,
        gold_field_key=gold_field_key,
        verdict=None,
    )
    start = time.monotonic()
    try:
        resp = await client.post(url, json=body, timeout=timeout_seconds)
        if resp.status_code != 200:
            record.error = f"HTTP_{resp.status_code}: {resp.text[:200]}"
            return record
        data = resp.json()
        usage = data.get("usage", {}) or {}
        record.prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
        record.completion_tokens = int(usage.get("completion_tokens", 0) or 0)
        record.cached_tokens = int(usage.get("cached_tokens", 0) or 0)
        record.reasoning_tokens = int(usage.get("reasoning_tokens", 0) or 0)
        record.cost_usd = float(usage.get("cost_usd", 0.0) or 0.0)
        content = data.get("content", "") or ""
        parsed = json.loads(_strip_fence(content))
        v = parsed.get("verdict")
        if v not in ("ENTAILS", "CONTRADICTS", "NOT_MENTIONED"):
            record.error = f"bad_verdict: {v!r}"
            return record
        record.verdict = v
        record.brief_reason = str(parsed.get("brief_reason", ""))[:500]
    except httpx.TimeoutException as exc:
        record.error = f"TIMEOUT: {exc}"
    except httpx.RequestError as exc:
        record.error = f"TRANSPORT: {exc}"
    except (json.JSONDecodeError, ValueError) as exc:
        record.error = f"PARSE: {exc}"
    except Exception as exc:  # noqa: BLE001 - last-line safety
        record.error = f"UNKNOWN: {exc}"
    finally:
        record.wall_seconds = time.monotonic() - start
        if own_client:
            await client.aclose()
    return record


__all__ = [
    "GraderCall",
    "Verdict",
    "grade_one",
    "LLM_GATEWAY_URL",
]
