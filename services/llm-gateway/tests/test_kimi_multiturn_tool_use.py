"""Targeted multi-turn tool-call investigation against Fireworks Kimi K2.6.

Hypothesis under test (per litellm #26156, open-webui #23175): dropping
`reasoning_content` from assistant tool-call messages breaks multi-turn
tool calling on Fireworks-hosted Kimi K2.6. Our Stage-6 orchestrator
pipeline currently serializes assistant `tool_calls` into the message's
`content` as JSON text and does not pass `reasoning_content` back — this
test confirms whether that pattern degrades model behavior.

The test bypasses `services/llm-gateway/service.py` entirely and calls
the Fireworks OpenAI-compat endpoint directly via the OpenAI SDK. This
keeps the experiment honest — we're probing PROVIDER behavior, not our
gateway code path.

Three sub-tests (one per variant). Each runs the same two-turn sequence:

  Turn 1: ask the model to look up HBB gene + HBB E6V variant. Expect
          tool_calls(lookup_variant, lookup_gene).
  Turn 2: append the assistant turn + fake tool results, ask the model
          to summarize what it found. Expect either another tool_call
          OR a coherent text summary that names HBB and E6V.

The variants differ ONLY in how the turn-1 assistant message is
re-encoded for turn 2:

  - variant_a_pipeline_workaround:
      content = JSON-serialized tool_calls (what our pipeline does now)
      tool_calls = OMITTED
      reasoning_content = OMITTED

  - variant_b_native_tool_calls_no_reasoning:
      content = None / ""
      tool_calls = native list[ToolCall] passed through
      reasoning_content = OMITTED

  - variant_c_native_tool_calls_with_reasoning:
      content = None / ""
      tool_calls = native list[ToolCall] passed through
      reasoning_content = the model's own reasoning_content from turn 1

All three are marked @pytest.mark.slow and skipped without
FIREWORKS_API_KEY. Each PRINTS the turn-2 result rather than asserting
on it — the goal is human inspection to identify which encoding
produces coherent behavior. The hard assertion is just "turn 1 emitted
tool_calls" so we know the experiment ran.

Estimated cost: ~$0.02 across all three variants.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pytest

from shared import kimi_params

pytest.importorskip("openai")
from openai import AsyncOpenAI  # noqa: E402

pytestmark = pytest.mark.slow

requires_key = pytest.mark.skipif(
    not os.environ.get("FIREWORKS_API_KEY"),
    reason="FIREWORKS_API_KEY not set",
)


_FIREWORKS_BASE_URL = "https://api.fireworks.ai/inference/v1"
_MODEL = "accounts/fireworks/models/kimi-k2p6"


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_variant",
            "description": (
                "Look up the ClinVar record for a specific variant (HGVS or "
                "rsID). Call once per variant token to obtain allele ID, "
                "review status, and pathogenicity classification."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "variant": {
                        "type": "string",
                        "description": "HGVS expression or rsID",
                    }
                },
                "required": ["variant"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_gene",
            "description": (
                "Resolve a gene alias or symbol to the HGNC-canonical "
                "symbol with NCBI Gene ID and MANE Select transcript."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "gene": {
                        "type": "string",
                        "description": "Gene symbol or alias",
                    }
                },
                "required": ["gene"],
                "additionalProperties": False,
            },
        },
    },
]

_SYSTEM = (
    "You are a resolution agent. You have two tools: lookup_variant and "
    "lookup_gene. When the user names a gene + variant, call BOTH tools "
    "in a single message before answering. After receiving the tool "
    "results, summarize what you found in 2-3 sentences naming the gene "
    "symbol and variant token."
)

_USER = "Resolve HBB and the variant HBB E6V (c.20A>T)."


def _fake_tool_result(tool_name: str, args_json: str) -> str:
    """Construct a believable canned response for a tool call.

    Kept loose; the model just needs SOME ground-truth-shaped payload."""
    args = json.loads(args_json) if args_json else {}
    if tool_name == "lookup_variant":
        return json.dumps(
            {
                "variant": args.get("variant", "HBB:c.20A>T"),
                "vcv_id": "VCV000015333",
                "canonical_hgvs": "NM_000518.5:c.20A>T",
                "review_status": "reviewed by expert panel",
                "classification": "Pathogenic",
            }
        )
    if tool_name == "lookup_gene":
        return json.dumps(
            {
                "symbol": "HBB",
                "ncbi_gene_id": 3043,
                "mane_select": "NM_000518.5",
                "chromosome": "11p15.4",
            }
        )
    return json.dumps({"note": f"stub result for {tool_name}"})


async def _turn_one(client: AsyncOpenAI) -> Any:
    """Run turn 1: prompt → expect tool_calls. Return the raw message."""
    resp = await client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": _USER},
        ],
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=1024,
    )
    msg = resp.choices[0].message
    return msg


def _print_turn(label: str, msg: Any) -> None:
    """Print a turn's content + tool_calls + reasoning summary for inspection."""
    content = getattr(msg, "content", None) or ""
    tcs = getattr(msg, "tool_calls", None) or []
    rc = getattr(msg, "reasoning_content", None) or ""
    print(f"\n[{label}]")
    print(f"  content (len={len(content)}): {content[:200]!r}")
    print(f"  tool_calls ({len(tcs)}):")
    for tc in tcs:
        fn = tc.function
        print(f"    - {fn.name}({fn.arguments})")
    print(f"  reasoning_content (len={len(rc)}): {rc[:200]!r}")


async def _run_turn_two(
    client: AsyncOpenAI,
    assistant_msg_dict: dict[str, Any],
    turn1_msg: Any,
) -> Any:
    """Run turn 2 with the given assistant-message dict + canned tool results."""
    tool_results: list[dict[str, Any]] = []
    for tc in turn1_msg.tool_calls or []:
        tool_results.append(
            {
                "role": "tool",
                "tool_call_id": tc.id,
                "content": _fake_tool_result(tc.function.name, tc.function.arguments),
            }
        )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": _SYSTEM},
        {"role": "user", "content": _USER},
        assistant_msg_dict,
        *tool_results,
    ]
    resp = await client.chat.completions.create(
        model=_MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=1024,
    )
    return resp.choices[0].message


@requires_key
@pytest.mark.asyncio
async def test_multiturn_variant_a_pipeline_workaround() -> None:
    """Variant A: encode turn-1 tool_calls as JSON-stringified content.

    This mirrors what services/orchestrator/pipeline.py does TODAY when
    appending the prior assistant turn into the next iteration's messages.
    Hypothesis: this confuses Kimi K2.6 because the model expects native
    `tool_calls` + `reasoning_content`, not stringified JSON in `content`.
    """
    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    turn1 = await _turn_one(client)
    _print_turn("variant_a turn 1", turn1)
    assert turn1.tool_calls, (
        f"turn 1 produced no tool_calls — experiment unable to run. "
        f"content={turn1.content!r}"
    )

    tool_calls_serialized = [
        {
            "id": tc.id,
            "type": tc.type,
            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
        }
        for tc in turn1.tool_calls
    ]
    assistant_workaround = {
        "role": "assistant",
        "content": json.dumps({"tool_calls": tool_calls_serialized}),
    }
    turn2 = await _run_turn_two(client, assistant_workaround, turn1)
    _print_turn("variant_a turn 2", turn2)


@requires_key
@pytest.mark.asyncio
async def test_multiturn_variant_b_native_no_reasoning() -> None:
    """Variant B: native tool_calls but reasoning_content dropped."""
    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    turn1 = await _turn_one(client)
    _print_turn("variant_b turn 1", turn1)
    assert turn1.tool_calls

    assistant_native = {
        "role": "assistant",
        "content": turn1.content,
        "tool_calls": [
            {
                "id": tc.id,
                "type": tc.type,
                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
            }
            for tc in turn1.tool_calls
        ],
    }
    turn2 = await _run_turn_two(client, assistant_native, turn1)
    _print_turn("variant_b turn 2", turn2)


@requires_key
@pytest.mark.asyncio
async def test_multiturn_variant_c_native_with_reasoning() -> None:
    """Variant C: native tool_calls + reasoning_content passthrough."""
    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    turn1 = await _turn_one(client)
    _print_turn("variant_c turn 1", turn1)
    assert turn1.tool_calls

    assistant_full = {
        "role": "assistant",
        "content": turn1.content,
        "tool_calls": [
            {
                "id": tc.id,
                "type": tc.type,
                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
            }
            for tc in turn1.tool_calls
        ],
    }
    reasoning = getattr(turn1, "reasoning_content", None)
    if reasoning:
        assistant_full["reasoning_content"] = reasoning

    turn2 = await _run_turn_two(client, assistant_full, turn1)
    _print_turn("variant_c turn 2", turn2)


# ---------------------------------------------------------------------------
# Variant D — faithful Phase-2 reproduction
# ---------------------------------------------------------------------------
#
# Variants A/B/C disproved the reasoning_content-passthrough hypothesis with a
# SHORT prompt + 2-tool surface. Variant D pulls in the production Phase 2
# system prompt, the full 5-tool gate (lookup_variant / lookup_gene /
# lookup_disease / fetch_reference_sequence / terminate_resolution_failed),
# and the pipeline-shaped user message (USER QUERY + serialized
# IntakeAdvance) to test whether the production setup itself is what
# produces the Phase G stall.
#
# Hypothesis: the Phase 2 prompt's "respond with a JSON object — no tool
# call" advance-output instruction is ambivalent enough that Kimi K2.6
# tries to emit JSON without calling tools first.


@requires_key
@pytest.mark.asyncio
async def test_phase2_real_setup_iteration_one() -> None:
    """Reproduce Phase G's iteration-1 conditions verbatim.

    Goal: observe whether the production Phase 2 prompt + 5-tool surface +
    pipeline-shaped user message reliably elicits tool_calls from Kimi K2.6
    on the FIRST call. Phase G saw content_len=0 + no tool_calls; this
    test confirms whether that reproduces deterministically and whether
    the prompt or the tool-surface is responsible.
    """
    # Import here so the test file remains usable when the prompts package
    # isn't on the path (it's not pip-installed; we rely on PYTHONPATH).
    import sys
    from pathlib import Path
    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from shared.prompts.orchestrator import resolution as p_resolution  # noqa: E402
    from shared.prompts.orchestrator.tool_catalog import render_phase_prompt  # noqa: E402
    from shared.tool_openai import to_openai_function_tools  # noqa: E402
    from shared.tool_registry import tools_for_phase  # noqa: E402
    import shared.resolution_tools  # noqa: F401, E402 -- side-effect: register
    import shared.termination_tools  # noqa: F401, E402

    system = render_phase_prompt(p_resolution.SYSTEM_PROMPT, 2)
    specs = tools_for_phase(2)
    tools = to_openai_function_tools(specs)

    # Pipeline-shaped user message — mirrors _compose_user_message in
    # services/orchestrator/pipeline.py:260-272.
    intake_advance = {
        "scope_assessment": "in_scope",
        "disease": "sickle cell disease",
        "variant": "HBB E6V (c.20A>T)",
        "gene": "HBB",
        "notes": None,
    }
    user = (
        "USER QUERY:\n"
        "design a CRISPR therapy for HBB E6V\n"
        "\n"
        "PRIOR PHASE OUTPUTS:\n"
        f"{json.dumps({'intake': intake_advance}, indent=2)}\n"
    )

    print(f"\n[variant_d setup]")
    print(f"  system prompt len: {len(system)} chars")
    print(f"  user message len: {len(user)} chars")
    print(f"  tools count: {len(tools)}")
    print(f"  tool names: {[t['function']['name'] for t in tools]}")

    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    resp = await client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        tools=tools,
        tool_choice="auto",
        max_tokens=kimi_params.MAX_TOKENS,
    )
    msg = resp.choices[0].message
    _print_turn("variant_d turn 1 (real Phase 2 setup, NON-streaming)", msg)

    # No hard assertion on tool_calls — the whole point is to observe.
    # Just make sure SOMETHING came back so the test recorded data.
    content = getattr(msg, "content", None) or ""
    tcs = getattr(msg, "tool_calls", None) or []
    assert content or tcs or getattr(msg, "reasoning_content", None), (
        "model returned a fully empty response — even reasoning_content was empty"
    )


@requires_key
@pytest.mark.asyncio
async def test_phase2_real_setup_streaming_mode() -> None:
    """Variant E: same as variant D, but with stream=True.

    Phase G's iteration 1 reported `completion_tokens=737, content_len=0,
    tool_calls=false, reasoning_tokens=0` — suggesting the model emitted
    output that the gateway's stream-handling did not surface as either
    content or tool_calls. Hypothesis: streaming-mode + Kimi K2.6 +
    function-tools produces deltas that the OpenAI SDK's streaming
    iterator handles differently than non-streaming.

    This test exercises Fireworks directly with stream=True and manually
    accumulates the delta fragments to see what the model actually emits
    when streamed.
    """
    import sys
    from pathlib import Path
    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from shared.prompts.orchestrator import resolution as p_resolution  # noqa: E402
    from shared.prompts.orchestrator.tool_catalog import render_phase_prompt  # noqa: E402
    from shared.tool_openai import to_openai_function_tools  # noqa: E402
    from shared.tool_registry import tools_for_phase  # noqa: E402
    import shared.resolution_tools  # noqa: F401, E402
    import shared.termination_tools  # noqa: F401, E402

    system = render_phase_prompt(p_resolution.SYSTEM_PROMPT, 2)
    specs = tools_for_phase(2)
    tools = to_openai_function_tools(specs)

    intake_advance = {
        "scope_assessment": "in_scope",
        "disease": "sickle cell disease",
        "variant": "HBB E6V (c.20A>T)",
        "gene": "HBB",
        "notes": None,
    }
    user = (
        "USER QUERY:\n"
        "design a CRISPR therapy for HBB E6V\n"
        "\n"
        "PRIOR PHASE OUTPUTS:\n"
        f"{json.dumps({'intake': intake_advance}, indent=2)}\n"
    )

    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    stream = await client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        tools=tools,
        tool_choice="auto",
        max_tokens=kimi_params.MAX_TOKENS,
        stream=True,
        stream_options={"include_usage": True},
    )

    content_acc: list[str] = []
    reasoning_acc: list[str] = []
    tool_call_frags: list[dict[str, Any]] = []
    chunk_count = 0
    usage = None
    async for chunk in stream:
        chunk_count += 1
        if chunk.choices:
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                content_acc.append(delta.content)
            rc = getattr(delta, "reasoning_content", None)
            if rc:
                reasoning_acc.append(rc)
            tcs = getattr(delta, "tool_calls", None)
            if tcs:
                for tc in tcs:
                    tool_call_frags.append(
                        {
                            "index": getattr(tc, "index", None),
                            "id": getattr(tc, "id", None),
                            "name": getattr(getattr(tc, "function", None), "name", None),
                            "arguments": getattr(getattr(tc, "function", None), "arguments", None),
                        }
                    )
        if chunk.usage:
            usage = {
                "prompt_tokens": chunk.usage.prompt_tokens,
                "completion_tokens": chunk.usage.completion_tokens,
                "total_tokens": chunk.usage.total_tokens,
            }

    print(f"\n[variant_e turn 1 (real Phase 2 setup, STREAMING)]")
    print(f"  chunk_count: {chunk_count}")
    print(f"  content (len={len(''.join(content_acc))}): {''.join(content_acc)[:200]!r}")
    print(f"  reasoning_content (len={len(''.join(reasoning_acc))}): {''.join(reasoning_acc)[:300]!r}")
    print(f"  tool_call_fragments: {len(tool_call_frags)}")
    for frag in tool_call_frags[:8]:
        print(f"    {frag}")
    if len(tool_call_frags) > 8:
        print(f"    ... and {len(tool_call_frags) - 8} more")
    print(f"  usage: {usage}")


@requires_key
@pytest.mark.asyncio
async def test_phase2_real_setup_streaming_temp_zero_with_user_field() -> None:
    """Variant F: same as E, plus temperature=0.0 and user=<session id>.

    Mirrors the exact request shape the orchestrator gateway sends through
    to Fireworks in Phase G. Hypothesis: temperature=0.0 (deterministic
    decoding) combined with thinking-mode + function-tools triggers a
    degenerate path on Kimi K2.6 where the model emits reasoning_content
    only and never commits to a content/tool_call action.
    """
    import sys
    from pathlib import Path
    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from shared.prompts.orchestrator import resolution as p_resolution  # noqa: E402
    from shared.prompts.orchestrator.tool_catalog import render_phase_prompt  # noqa: E402
    from shared.tool_openai import to_openai_function_tools  # noqa: E402
    from shared.tool_registry import tools_for_phase  # noqa: E402
    import shared.resolution_tools  # noqa: F401, E402
    import shared.termination_tools  # noqa: F401, E402

    system = render_phase_prompt(p_resolution.SYSTEM_PROMPT, 2)
    tools = to_openai_function_tools(tools_for_phase(2))
    intake_advance = {
        "scope_assessment": "in_scope",
        "disease": "sickle cell disease",
        "variant": "HBB E6V (c.20A>T)",
        "gene": "HBB",
        "notes": None,
    }
    user = (
        "USER QUERY:\n"
        "design a CRISPR therapy for HBB E6V\n"
        "\n"
        "PRIOR PHASE OUTPUTS:\n"
        f"{json.dumps({'intake': intake_advance}, indent=2)}\n"
    )

    client = AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=_FIREWORKS_BASE_URL,
    )
    stream = await client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        tools=tools,
        tool_choice="auto",
        max_tokens=kimi_params.MAX_TOKENS,
        stream=True,
        stream_options={"include_usage": True},
        temperature=0.0,        # ← the variable under test
        user="sess-variant-f",  # ← the variable under test (sticky-cache pinning)
    )

    content_acc: list[str] = []
    reasoning_acc: list[str] = []
    tool_call_frags: list[dict[str, Any]] = []
    chunk_count = 0
    usage = None
    async for chunk in stream:
        chunk_count += 1
        if chunk.choices:
            delta = chunk.choices[0].delta
            if getattr(delta, "content", None):
                content_acc.append(delta.content)
            rc = getattr(delta, "reasoning_content", None)
            if rc:
                reasoning_acc.append(rc)
            tcs = getattr(delta, "tool_calls", None)
            if tcs:
                for tc in tcs:
                    tool_call_frags.append(
                        {
                            "index": getattr(tc, "index", None),
                            "id": getattr(tc, "id", None),
                            "name": getattr(getattr(tc, "function", None), "name", None),
                            "arguments": getattr(getattr(tc, "function", None), "arguments", None),
                        }
                    )
        if chunk.usage:
            usage = {
                "prompt_tokens": chunk.usage.prompt_tokens,
                "completion_tokens": chunk.usage.completion_tokens,
                "total_tokens": chunk.usage.total_tokens,
            }

    print(f"\n[variant_f turn 1 (STREAMING + temp=0.0 + user=sess-variant-f)]")
    print(f"  chunk_count: {chunk_count}")
    print(f"  content (len={len(''.join(content_acc))}): {''.join(content_acc)[:200]!r}")
    print(f"  reasoning_content (len={len(''.join(reasoning_acc))}): {''.join(reasoning_acc)[:300]!r}")
    print(f"  tool_call_fragments: {len(tool_call_frags)}")
    for frag in tool_call_frags[:8]:
        print(f"    {frag}")
    if len(tool_call_frags) > 8:
        print(f"    ... and {len(tool_call_frags) - 8} more")
    print(f"  usage: {usage}")


# ---------------------------------------------------------------------------
# Variant G — full round-trip through OUR gateway
# ---------------------------------------------------------------------------
#
# Variants A-F all bypassed the CRISPRoS gateway and hit Fireworks directly.
# Variant G goes through `shared.llm_client.chat()` → our gateway service
# (running in docker compose) → Fireworks, then constructs turn 2 using the
# EXACT message-encoding pipeline.py uses for its multi-turn ReAct loop
# (_assistant_tool_calls_message + _dispatch_tool_call message shape).
#
# Hypothesis: the full agent-loop infrastructure (role=tool + tool_call_id
# message support through our gateway) round-trips correctly. If turn 2
# produces coherent output, the Phase G stall is unambiguously a prompt
# issue and not a hidden infrastructure bug. If turn 2 fails, we've isolated
# a gateway-level multi-turn issue to fix before touching prompts.


@requires_key
@pytest.mark.asyncio
async def test_phase2_full_multiturn_through_our_gateway() -> None:
    """Full multi-turn through `shared.llm_client.chat()` + our gateway.

    Skips if the docker gateway isn't reachable at localhost:8084.
    """
    import sys
    from pathlib import Path
    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    import httpx as _httpx
    try:
        probe = _httpx.get("http://localhost:8084/healthz", timeout=2.0)
        if probe.status_code != 200:
            pytest.skip("llm-gateway docker container not healthy at localhost:8084")
    except (_httpx.RequestError, _httpx.TimeoutException):
        pytest.skip("llm-gateway docker container unreachable at localhost:8084")

    from shared import kimi_params  # noqa: E402
    from shared.llm_client import GatewayMessage, chat  # noqa: E402
    from shared.prompts.orchestrator import resolution as p_resolution  # noqa: E402
    from shared.prompts.orchestrator.tool_catalog import render_phase_prompt  # noqa: E402
    from shared.tool_openai import to_openai_function_tools  # noqa: E402
    from shared.tool_registry import tools_for_phase  # noqa: E402
    import shared.resolution_tools  # noqa: F401, E402
    import shared.termination_tools  # noqa: F401, E402

    system = render_phase_prompt(p_resolution.SYSTEM_PROMPT, 2)
    tools = to_openai_function_tools(tools_for_phase(2))
    intake_advance = {
        "scope_assessment": "in_scope",
        "disease": "sickle cell disease",
        "variant": "HBB E6V (c.20A>T)",
        "gene": "HBB",
        "notes": None,
    }
    user_msg = (
        "USER QUERY:\n"
        "design a CRISPR therapy for HBB E6V\n"
        "\n"
        "PRIOR PHASE OUTPUTS:\n"
        f"{json.dumps({'intake': intake_advance}, indent=2)}\n"
    )

    # --- Turn 1: send Phase 2 setup, expect tool_calls back via our gateway.
    turn1 = await chat(
        messages=[GatewayMessage(role="user", content=user_msg)],
        system=system,
        tools=tools,
        tool_choice="auto",
        temperature=kimi_params.TEMPERATURE,
        max_tokens=kimi_params.MAX_TOKENS,
        conversation_id="sess-variant-g",
    )

    print(f"\n[variant_g turn 1 (THROUGH GATEWAY)]")
    print(f"  content (len={len(turn1.content)}): {turn1.content[:200]!r}")
    print(f"  reasoning_content (len={len(turn1.reasoning_content)}): {turn1.reasoning_content[:200]!r}")
    print(f"  tool_calls: {len(turn1.tool_calls) if turn1.tool_calls else 0}")
    if turn1.tool_calls:
        for tc in turn1.tool_calls:
            print(f"    - {tc.name}({tc.arguments_json})")
    print(f"  usage: prompt={turn1.usage.prompt_tokens} completion={turn1.usage.completion_tokens} cost=${turn1.usage.cost_usd:.5f}")

    if not turn1.tool_calls:
        # This is the Phase G failure mode — model emits content not tool_calls.
        # The infrastructure question is unanswered (we need a successful turn 1
        # to test turn 2). Skip the second half with an informative message.
        pytest.skip(
            f"Turn 1 produced no tool_calls (Phase G failure mode reproduced). "
            f"Infrastructure round-trip for assistant tool_calls + role=tool messages "
            f"cannot be tested without a successful turn 1. content={turn1.content[:300]!r}"
        )

    # --- Turn 2: append assistant tool_calls + fake tool results, ask Kimi
    # to continue. Use the EXACT message-encoding from pipeline.py
    # (_assistant_tool_calls_message + _dispatch_tool_call).
    assistant_serialized = json.dumps({
        "tool_calls": [
            {"id": tc.id, "name": tc.name, "arguments": tc.arguments_json}
            for tc in turn1.tool_calls
        ]
    })
    tool_result_messages: list[GatewayMessage] = []
    for tc in turn1.tool_calls:
        tool_result_messages.append(
            GatewayMessage(
                role="tool",
                tool_call_id=tc.id,
                content=_fake_tool_result(tc.name, tc.arguments_json),
            )
        )

    turn2_messages: list[GatewayMessage] = [
        GatewayMessage(role="user", content=user_msg),
        GatewayMessage(role="assistant", content=assistant_serialized),
        *tool_result_messages,
    ]
    turn2 = await chat(
        messages=turn2_messages,
        system=system,
        tools=tools,
        tool_choice="auto",
        temperature=kimi_params.TEMPERATURE,
        max_tokens=kimi_params.MAX_TOKENS,
        conversation_id="sess-variant-g",
    )

    print(f"\n[variant_g turn 2 (THROUGH GATEWAY, post-tool-results)]")
    print(f"  content (len={len(turn2.content)}): {turn2.content[:400]!r}")
    print(f"  reasoning_content (len={len(turn2.reasoning_content)}): {turn2.reasoning_content[:200]!r}")
    print(f"  tool_calls: {len(turn2.tool_calls) if turn2.tool_calls else 0}")
    if turn2.tool_calls:
        for tc in turn2.tool_calls:
            print(f"    - {tc.name}({tc.arguments_json})")
    print(f"  usage: prompt={turn2.usage.prompt_tokens} completion={turn2.usage.completion_tokens} cost=${turn2.usage.cost_usd:.5f}")

    # Assert turn 2 produced SOMETHING useful — either coherent content
    # (the advance JSON) or another tool_call (further resolution). If it
    # produced nothing, the gateway round-trip has an issue.
    assert turn2.content or turn2.tool_calls or turn2.reasoning_content, (
        "Turn 2 produced fully empty response through our gateway — "
        "infrastructure issue confirmed."
    )
