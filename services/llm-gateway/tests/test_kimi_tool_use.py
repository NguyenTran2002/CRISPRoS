"""Live tool-calling canary against Fireworks Kimi K2.6 (Stage 6 Phase A.6).

Verifies that the gateway's `tools` / `tool_choice` surface returns
parseable `tool_calls` from a real Kimi K2.6 model. Marked
@pytest.mark.slow so it is excluded from the default test run; skipped
when FIREWORKS_API_KEY is unset.

The canary uses a trivial `echo` function-tool plus a prompt that
deliberately invites a tool call ("Echo: hello world"). We do not
assert the model echoes the exact text — Kimi may rephrase — only
that:

  - the model returned at least one tool call,
  - the call targets the `echo` tool,
  - `function.arguments` parses as JSON and has the expected `text` key.

This is the production-stack mirror of the GPT-5.5 canary in
`test_gpt55_adapter.py::test_gpt55_live_canary`.

Estimated cost: well under $0.01 per run (a few hundred tokens).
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
    not os.environ.get("FIREWORKS_API_KEY"),
    reason="FIREWORKS_API_KEY not set",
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
async def test_kimi_tool_call_roundtrip() -> None:
    """Send 'Echo: hello world' and assert Kimi calls the echo tool."""
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="Echo: hello world")],
        system=(
            "You have one tool, `echo`. When the user prefixes a message "
            "with 'Echo:', call the `echo` tool with the remaining text."
        ),
        tools=TOOLS,
        tool_choice="auto",
        reasoning_enabled=False,
        max_tokens=256,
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
