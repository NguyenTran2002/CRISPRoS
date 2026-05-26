"""Unit tests for the cost-calculation helpers (Kimi K2.6 path).

GPT-5.5 cost / lookup tests live in test_gpt55_adapter.py.
"""

from __future__ import annotations

import pytest

from model_registry import (
    DEFAULT_MODEL_ID,
    KIMI_K26,
    calculate_cost,
    get_model_info,
    list_models,
)


def test_default_model_is_kimi_k26() -> None:
    assert DEFAULT_MODEL_ID == KIMI_K26.id
    assert get_model_info(None) is KIMI_K26
    assert get_model_info(KIMI_K26.id) is KIMI_K26


def test_get_model_info_unknown_raises() -> None:
    with pytest.raises(KeyError):
        get_model_info("not-a-real-model")


def test_cost_without_cached_tokens() -> None:
    # 1M input + 1M output at standard rates → 0.95 + 4.00 = 4.95 USD.
    cost = calculate_cost(KIMI_K26.id, 1_000_000, 1_000_000, cached_input_tokens=0)
    assert cost == pytest.approx(4.95, rel=1e-6)


def test_cost_with_all_input_cached() -> None:
    # 1M cached input + 0 output → 0.16 USD only.
    cost = calculate_cost(KIMI_K26.id, 1_000_000, 0, cached_input_tokens=1_000_000)
    assert cost == pytest.approx(0.16, rel=1e-6)


def test_cost_split_between_cached_and_uncached() -> None:
    # 0.6M non-cached at 0.95 + 0.4M cached at 0.16 + 0 output.
    expected = (600_000 / 1_000_000) * 0.95 + (400_000 / 1_000_000) * 0.16
    cost = calculate_cost(KIMI_K26.id, 1_000_000, 0, cached_input_tokens=400_000)
    assert cost == pytest.approx(expected, rel=1e-9)


def test_cost_cached_tokens_capped_at_input_tokens() -> None:
    # If the provider somehow reports cached > input, we don't double-count.
    cost = calculate_cost(KIMI_K26.id, 100, 0, cached_input_tokens=10_000)
    expected = (100 / 1_000_000) * 0.16
    assert cost == pytest.approx(expected, rel=1e-9)


def test_kimi_has_no_premium_tier() -> None:
    # Kimi's ModelInfo has no input_tier_threshold set; cost calc must never
    # apply a premium rate. 2M input tokens at standard rate proves the
    # threshold check is inactive (would otherwise switch rates if any
    # was misconfigured).
    cost = calculate_cost(KIMI_K26.id, 2_000_000, 0, cached_input_tokens=0)
    expected = (2_000_000 / 1_000_000) * 0.95
    assert cost == pytest.approx(expected, rel=1e-9)


def test_list_models_shape() -> None:
    models = list_models()
    assert isinstance(models, list)
    # Two models in the registry: Kimi K2.6 + GPT-5.5.
    assert len(models) == 2
    kimi_record = next(r for r in models if r["short_name"] == "Kimi")
    expected_keys = {
        "id",
        "wire_id",
        "display_name",
        "short_name",
        "provider",
        "provider_display",
        "context_window",
        "input_price_per_m",
        "input_price_per_m_cached",
        "output_price_per_m",
        "input_price_per_m_high",
        "output_price_per_m_high",
        "input_tier_threshold",
        "badges",
        "unsupported_params",
        "supports_reasoning",
        "supports_reasoning_toggle",
        "supports_reasoning_effort",
        "uses_responses_api",
        "supports_vision",
        "supports_file_via_extraction",
    }
    assert set(kimi_record) == expected_keys
    assert kimi_record["provider"] == "fireworks"
