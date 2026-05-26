"""Unit tests for the GPT-5.5 path: registry lookup, request shape, cost calc.

Live round-trip is gated behind `@pytest.mark.slow` and OPENAI_API_KEY at
the bottom of this file; CI / default `pytest -m 'not slow'` only runs the
fast suite.
"""

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from model_registry import GPT_55, calculate_cost, get_model_info, list_models
from schemas import ChatMessage, ChatRequest
from service import (
    GatewayError,
    _build_request_params,
    _normalize_reasoning_effort,
    complete_chat,
)


# ---------------------------------------------------------------------------
# Registry lookup
# ---------------------------------------------------------------------------


def test_gpt55_registry_lookup() -> None:
    info = get_model_info("gpt-5.5")
    assert info is GPT_55
    assert info.provider == "openai"
    assert info.supports_reasoning_effort is True
    assert info.supports_reasoning_toggle is False
    assert info.context_window == 1_050_000


def test_gpt55_listed_in_models() -> None:
    models = {m["id"]: m for m in list_models()}
    assert "gpt-5.5" in models
    rec = models["gpt-5.5"]
    assert rec["provider"] == "openai"
    assert rec["supports_reasoning_effort"] is True
    assert rec["input_tier_threshold"] == 272_000
    assert "Frontier" in rec["badges"]


# ---------------------------------------------------------------------------
# Cost calculation — standard tier + premium tier
# ---------------------------------------------------------------------------


def test_gpt55_cost_standard_tier_no_cache() -> None:
    # 100k input (< 272k threshold) @ $5/M + 50k output @ $30/M.
    # = 0.5 + 1.5 = 2.0.
    cost = calculate_cost("gpt-5.5", 100_000, 50_000, cached_input_tokens=0)
    assert cost == pytest.approx(2.0, rel=1e-9)


def test_gpt55_cost_standard_tier_with_cache() -> None:
    # 50k non-cached @ $5 + 50k cached @ $0.50 + 0 output.
    # = 0.25 + 0.025 = 0.275.
    cost = calculate_cost("gpt-5.5", 100_000, 0, cached_input_tokens=50_000)
    assert cost == pytest.approx(0.275, rel=1e-9)


def test_gpt55_cost_premium_tier_kicks_in_above_threshold() -> None:
    # 300k input (> 272k threshold) + 100k output → premium rates.
    # Non-cached input: 300k @ $10/M = $3.00
    # Output: 100k @ $60/M = $6.00
    # Total: $9.00
    cost = calculate_cost("gpt-5.5", 300_000, 100_000, cached_input_tokens=0)
    assert cost == pytest.approx(9.0, rel=1e-9)


def test_gpt55_cost_premium_tier_does_not_apply_cache_premium() -> None:
    # When premium kicks in, cached tokens still get the cached rate (which
    # has no high-tier variant defined). 300k total = 200k non-cached @ $10
    # + 100k cached @ $0.50 = 2.0 + 0.05 = $2.05. Output 0 = $0.
    cost = calculate_cost("gpt-5.5", 300_000, 0, cached_input_tokens=100_000)
    assert cost == pytest.approx(2.05, rel=1e-9)


def test_gpt55_cost_exactly_at_threshold_uses_standard() -> None:
    # Exactly 272k tokens uses standard rate; >272k triggers premium.
    cost = calculate_cost("gpt-5.5", 272_000, 0, cached_input_tokens=0)
    expected = (272_000 / 1_000_000) * 5.0
    assert cost == pytest.approx(expected, rel=1e-9)


def test_gpt55_cost_1m_prompt_uses_premium() -> None:
    # 1M input (above threshold) @ $10/M + 1M output @ $60/M = 70.
    cost = calculate_cost("gpt-5.5", 1_000_000, 1_000_000, cached_input_tokens=0)
    assert cost == pytest.approx(70.0, rel=1e-9)


# ---------------------------------------------------------------------------
# reasoning_effort normalization
# ---------------------------------------------------------------------------


def test_normalize_reasoning_effort_all_known_values() -> None:
    assert _normalize_reasoning_effort("none") == "minimal"
    assert _normalize_reasoning_effort("low") == "low"
    assert _normalize_reasoning_effort("medium") == "medium"
    assert _normalize_reasoning_effort("high") == "high"
    assert _normalize_reasoning_effort("xhigh") == "high"


def test_normalize_reasoning_effort_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        _normalize_reasoning_effort("ultra")


# ---------------------------------------------------------------------------
# Request param construction
# ---------------------------------------------------------------------------


def test_gpt55_request_params_basic_shape() -> None:
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_effort="xhigh",
    )
    params = _build_request_params(req)
    assert params["model"] == "gpt-5.5"
    assert params["stream"] is True
    assert params["reasoning_effort"] == "high"  # "xhigh" → "high" on wire
    # OpenAI path must NOT set extra_body (that's Fireworks-only).
    assert "extra_body" not in params


def test_gpt55_request_params_reasoning_effort_none_maps_to_minimal() -> None:
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_effort="none",
    )
    params = _build_request_params(req)
    assert params["reasoning_effort"] == "minimal"


def test_gpt55_request_params_omits_reasoning_effort_when_unset() -> None:
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
    )
    params = _build_request_params(req)
    assert "reasoning_effort" not in params


def test_gpt55_request_params_translates_max_tokens() -> None:
    # GPT-5 family rejects max_tokens; gateway translates to max_completion_tokens.
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        max_tokens=512,
    )
    params = _build_request_params(req)
    assert "max_tokens" not in params
    assert params["max_completion_tokens"] == 512


def test_kimi_request_params_keeps_max_tokens() -> None:
    # Fireworks/Kimi accepts max_tokens unchanged.
    req = ChatRequest(messages=[ChatMessage(role="user", content="hi")], max_tokens=512)
    params = _build_request_params(req)
    assert params["max_tokens"] == 512
    assert "max_completion_tokens" not in params


def test_gpt55_request_params_forwards_response_format() -> None:
    fmt = {"type": "json_schema", "json_schema": {"name": "x", "schema": {}}}
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        response_format=fmt,
    )
    params = _build_request_params(req)
    assert params["response_format"] == fmt


def test_gpt55_request_params_forwards_conversation_id_as_user() -> None:
    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        conversation_id="conv-123",
    )
    params = _build_request_params(req)
    assert params["user"] == "conv-123"


def test_kimi_request_params_rejects_reasoning_effort_field_silently() -> None:
    # Kimi doesn't support reasoning_effort — if a caller sets it on a Kimi
    # request, it must be ignored (not forwarded). Note: Kimi has its own
    # reasoning_enabled toggle.
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_effort="xhigh",  # Should be IGNORED on Fireworks path.
    )
    params = _build_request_params(req)
    assert "reasoning_effort" not in params


def test_gpt55_unsupported_reasoning_effort_on_kimi_only_raises_on_openai_path() -> None:
    # Sanity: if some future ModelInfo has provider=openai but
    # supports_reasoning_effort=False, raise. Mock that by patching.
    from model_registry import GPT_55 as info

    req = ChatRequest(
        model="gpt-5.5",
        messages=[ChatMessage(role="user", content="hi")],
        reasoning_effort="xhigh",
    )
    # Replace the registry's GPT-5.5 with a clone that disables reasoning_effort.
    with patch("service.get_model_info") as mock_info:
        from dataclasses import replace

        mock_info.return_value = replace(info, supports_reasoning_effort=False)
        with pytest.raises(GatewayError) as excinfo:
            _build_request_params(req)
        assert excinfo.value.code == "UNSUPPORTED_PARAM"


# ---------------------------------------------------------------------------
# End-to-end with mocked OpenAI client — response parsing + usage extraction
# ---------------------------------------------------------------------------


class _FakeStream:
    def __init__(self, chunks):
        self._chunks = chunks

    def __aiter__(self):
        async def _gen():
            for c in self._chunks:
                yield c

        return _gen()


def _chunk(content=None, reasoning=None, usage=None):
    delta = SimpleNamespace(
        content=content,
        reasoning_content=reasoning,
        model_extra={},
    )
    choice = SimpleNamespace(delta=delta) if (content or reasoning) else None
    choices = [choice] if choice else []
    usage_obj = None
    if usage is not None:
        usage_obj = SimpleNamespace(
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["prompt_tokens"] + usage["completion_tokens"],
            prompt_tokens_details=SimpleNamespace(
                cached_tokens=usage.get("cached_tokens", 0)
            ),
            completion_tokens_details=SimpleNamespace(
                reasoning_tokens=usage.get("reasoning_tokens", 0)
            ),
        )
    return SimpleNamespace(choices=choices, usage=usage_obj)


@pytest.mark.asyncio
async def test_gpt55_complete_chat_uses_openai_client() -> None:
    fake_chunks = [
        _chunk(content="PONG"),
        _chunk(
            usage={
                "prompt_tokens": 20,
                "completion_tokens": 10,
                "cached_tokens": 0,
                "reasoning_tokens": 5,
            }
        ),
    ]
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(return_value=_FakeStream(fake_chunks))
            )
        )
    )
    # Patch both the openai client resolver AND the fireworks one — the test
    # asserts the openai resolver is the one actually invoked.
    with patch("service.get_openai_client", return_value=fake_client) as openai_mock, \
         patch("service.get_async_client") as fireworks_mock:
        req = ChatRequest(
            model="gpt-5.5",
            messages=[ChatMessage(role="user", content="Reply with PONG")],
            reasoning_effort="xhigh",
            max_tokens=64,
        )
        resp = await complete_chat(req)
        openai_mock.assert_called_once()
        fireworks_mock.assert_not_called()
        assert resp.content == "PONG"
        assert resp.model == "gpt-5.5"
        assert resp.usage.prompt_tokens == 20
        assert resp.usage.completion_tokens == 10
        assert resp.usage.reasoning_tokens == 5
        # 20 prompt + 10 completion @ standard tier:
        # 20/1e6 * 5 + 10/1e6 * 30 = 1e-4 + 3e-4 = 4e-4.
        assert resp.usage.cost_usd == pytest.approx(0.0004, rel=1e-6)


# ---------------------------------------------------------------------------
# Live canary — gated behind --runslow + OPENAI_API_KEY.
# Confirms the 2026-05-23 PONG result still works after the port.
# ---------------------------------------------------------------------------


pytestmark_live = pytest.mark.slow

requires_openai_key = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set",
)


@pytestmark_live
@requires_openai_key
@pytest.mark.asyncio
async def test_gpt55_live_canary() -> None:
    """Live round-trip: GPT-5.5 at reasoning_effort=xhigh, expect 'PONG'."""
    req = ChatRequest(
        model="gpt-5.5",
        messages=[
            ChatMessage(
                role="user", content="Reply with exactly the four characters: PONG"
            )
        ],
        reasoning_effort="xhigh",
        max_tokens=128,
    )
    resp = await complete_chat(req)
    assert "PONG" in resp.content
    assert resp.usage.prompt_tokens > 0
    assert resp.usage.completion_tokens > 0
    assert resp.usage.cost_usd > 0
    assert resp.model == "gpt-5.5"
