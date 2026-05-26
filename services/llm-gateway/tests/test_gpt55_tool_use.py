"""Live tool-calling canary against OpenAI GPT-5.5 (Stage 6 Phase A.7).

Mirror of `test_kimi_tool_use.py` against the OpenAI branch. Verifies
the gateway's `tools` / `tool_choice` surface returns parseable
`tool_calls` from a real GPT-5.5 model. Marked @pytest.mark.slow;
skipped when OPENAI_API_KEY is unset.

**Stage-6 live finding (2026-05-23):** OpenAI's `/v1/chat/completions`
endpoint rejects `function tools + reasoning_effort` for GPT-5.5 with
a hard 400: "Function tools with reasoning_effort are not supported
for gpt-5.5 in /v1/chat/completions. Please use /v1/responses instead."
This canary therefore omits `reasoning_effort` and verifies the
gateway's tool-call surface alone. Production use of GPT-5.5 with
tools + reasoning would require the gateway to switch to the
Responses API for GPT-5.5 (`uses_responses_api: True` is already a
hook in `model_registry.py`); see Stage-6 closeout.

CLAUDE.md's `reasoning_effort=medium` policy applies to Stage 4
extraction + Stage 7 Tier-2 grading — neither of which uses function
tools — so this canary's deviation does not contradict the policy.

Estimated cost: under $0.05 per run (a few hundred tokens at GPT-5.5
no-reasoning rates).
"""

from __future__ import annotations

import json
import os

import pytest

pytest.importorskip("openai")

from schemas import ChatMessage, ChatRequest  # noqa: E402
from service import complete_chat  # noqa: E402

pytestmark = pytest.mark.slow

requires_key = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set",
)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "echo",
            "description": (
                "Repeat back the user's text. Call this whenever the user "
                "says 'echo:' followed by text."
            ),
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
                "additionalProperties": False,
            },
        },
    }
]


@requires_key
@pytest.mark.asyncio
async def test_gpt55_tool_call_roundtrip() -> None:
    """Send 'Echo: hello world' and assert GPT-5.5 calls the echo tool."""
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="Echo: hello world")],
        system=(
            "You have one tool, `echo`. When the user prefixes a message "
            "with 'Echo:', call the `echo` tool with the remaining text."
        ),
        tools=TOOLS,
        tool_choice="auto",
        # reasoning_effort intentionally omitted — see module docstring.
        max_tokens=512,
    )
    resp = await complete_chat(req)

    assert resp.tool_calls, (
        f"expected at least one tool_call, got none. content={resp.content!r}"
    )
    tc = resp.tool_calls[0]
    assert tc.function.get("name") == "echo", (
        f"expected echo tool, got {tc.function.get('name')!r}"
    )
    raw_args = tc.function.get("arguments")
    assert isinstance(raw_args, str) and raw_args.strip(), (
        f"expected non-empty stringified JSON arguments, got {raw_args!r}"
    )
    parsed = json.loads(raw_args)
    assert isinstance(parsed, dict)
    assert "text" in parsed, f"parsed args missing 'text' key: {parsed!r}"

    assert resp.usage.prompt_tokens > 0
    assert resp.usage.cost_usd > 0
