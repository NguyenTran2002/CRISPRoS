"""Multi-model registry for the LLM gateway.

The gateway serves two distinct backends:

- **Kimi K2.6 via Fireworks AI** (production reasoning + brief extraction,
  per `docs/architecture-v2.md §8.5`).
- **GPT-5.5 via OpenAI** (Stage 4 gold-layer extraction + Tier-2 eval
  grading, locked 2026-05-23 — see `docs/resources-v1.2.md §8`).

Both ModelInfo entries live here together. `provider` selects which client
(`fireworks` → Fireworks via the `client.get_async_client`,
`openai` → OpenAI via `client.get_openai_client`) and which request-shape
branch runs in `service.py`.

Pricing is per-million-tokens. The OpenAI premium tier kicks in for prompts
above `input_tier_threshold` — `calculate_cost` reads that from the
ModelInfo so adding a new model never requires touching the cost helper.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from config import KIMI_MODEL_ID, KIMI_WIRE_ID


@dataclass(frozen=True)
class ModelInfo:
    """Configuration for a single LLM backend.

    Compatible with both Fireworks (Kimi) and OpenAI (GPT-5.5). Provider-
    specific knobs live behind optional fields so the dataclass stays one
    shape for the registry.
    """

    id: str
    wire_id: str
    display_name: str
    short_name: str
    provider: str  # "fireworks" | "openai"
    provider_display: str
    context_window: int
    input_price_per_m: float
    input_price_per_m_cached: float
    output_price_per_m: float
    # Premium-tier pricing (OpenAI input_tier_threshold). When prompt_tokens
    # exceeds `input_tier_threshold`, the high rates apply. Defaulting to
    # the standard rates keeps single-tier providers (Fireworks) correct.
    input_price_per_m_high: float | None = None
    output_price_per_m_high: float | None = None
    input_tier_threshold: int | None = None
    # Capabilities / wire-shape flags.
    badges: tuple[str, ...] = ()
    supports_extra_body: bool = True
    unsupported_params: tuple[str, ...] = ()
    supports_reasoning: bool = False
    supports_reasoning_toggle: bool = False
    supports_reasoning_effort: bool = False
    uses_responses_api: bool = False
    supports_vision: bool = False
    supports_file_via_extraction: bool = False
    # Stored as a tuple so the dataclass stays frozen+hashable.
    _: tuple[str, ...] = field(default_factory=tuple, repr=False)


KIMI_K26 = ModelInfo(
    id=KIMI_MODEL_ID,
    wire_id=KIMI_WIRE_ID,
    display_name="Kimi K2.6 Thinking",
    short_name="Kimi",
    provider="fireworks",
    provider_display="Fireworks AI",
    context_window=262_000,
    input_price_per_m=0.95,
    input_price_per_m_cached=0.16,
    output_price_per_m=4.00,
    badges=("ZDR",),
    supports_extra_body=True,
    unsupported_params=(
        "top_k",
        "min_p",
        "repetition_penalty",
        "presence_penalty",
        "frequency_penalty",
        "stop",
    ),
    supports_reasoning=True,
    supports_reasoning_toggle=True,
    supports_reasoning_effort=False,
    uses_responses_api=False,
    supports_vision=True,
    supports_file_via_extraction=True,
)


# GPT-5.5 lives at `gpt-5.5` (snapshot `gpt-5.5-2026-04-23`). Locked 2026-
# 05-23 for Stage 4 + Tier-2 grading at reasoning_effort=xhigh. Pricing,
# context, and tier threshold are from the OpenAI developer guide; the
# 272k threshold mirrors the GPT-5.4 ModelInfo in MyLLM and was confirmed
# to still apply by the live canary on 2026-05-23.
GPT_55 = ModelInfo(
    id="gpt-5.5",
    wire_id="gpt-5.5",
    display_name="GPT-5.5",
    short_name="GPT-5.5",
    provider="openai",
    provider_display="OpenAI",
    context_window=1_050_000,
    input_price_per_m=5.00,
    input_price_per_m_cached=0.50,
    output_price_per_m=30.00,
    input_price_per_m_high=10.00,
    output_price_per_m_high=60.00,
    input_tier_threshold=272_000,
    badges=("Frontier",),
    supports_extra_body=False,
    unsupported_params=(),
    supports_reasoning=True,
    supports_reasoning_toggle=False,
    supports_reasoning_effort=True,
    uses_responses_api=False,
    supports_vision=True,
    supports_file_via_extraction=True,
)


MODEL_REGISTRY: dict[str, ModelInfo] = {
    KIMI_K26.id: KIMI_K26,
    GPT_55.id: GPT_55,
}
DEFAULT_MODEL_ID = KIMI_K26.id


def get_model_info(model_id: str | None = None) -> ModelInfo:
    """Lookup a model in the registry. Defaults to Kimi K2.6 when unspecified."""
    key = model_id or DEFAULT_MODEL_ID
    if key not in MODEL_REGISTRY:
        raise KeyError(
            f"Unknown model id {key!r}. Known: {list(MODEL_REGISTRY)}"
        )
    return MODEL_REGISTRY[key]


def calculate_cost(
    model_id: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
) -> float:
    """Cost in USD. Splits input cost into cached and non-cached portions.

    For providers with a premium input-tier threshold (OpenAI: 272k tokens
    on GPT-5.5), prompts above the threshold are billed at the high rates.
    The threshold check uses the total `input_tokens` (cached + non-cached)
    because OpenAI bills the whole prompt at the premium rate when any
    portion exceeds the threshold.

    Output tokens (including reasoning tokens, after normalization in
    `service.py`) are charged at the model's output rate (premium if
    applicable).
    """
    model = get_model_info(model_id)
    cached = max(0, min(cached_input_tokens, input_tokens))
    non_cached = input_tokens - cached

    # Premium tier selection: if a threshold is set AND prompt exceeds it,
    # use the *_high rates. Otherwise fall back to standard rates.
    use_premium = (
        model.input_tier_threshold is not None
        and input_tokens > model.input_tier_threshold
    )

    input_rate = (
        model.input_price_per_m_high
        if use_premium and model.input_price_per_m_high is not None
        else model.input_price_per_m
    )
    output_rate = (
        model.output_price_per_m_high
        if use_premium and model.output_price_per_m_high is not None
        else model.output_price_per_m
    )

    input_cost = (
        (non_cached / 1_000_000) * input_rate
        + (cached / 1_000_000) * model.input_price_per_m_cached
    )
    output_cost = (output_tokens / 1_000_000) * output_rate
    return input_cost + output_cost


def list_models() -> list[dict]:
    """Return the registry as a JSON-serializable list for the /v1/models route."""
    return [
        {
            "id": m.id,
            "wire_id": m.wire_id,
            "display_name": m.display_name,
            "short_name": m.short_name,
            "provider": m.provider,
            "provider_display": m.provider_display,
            "context_window": m.context_window,
            "input_price_per_m": m.input_price_per_m,
            "input_price_per_m_cached": m.input_price_per_m_cached,
            "output_price_per_m": m.output_price_per_m,
            "input_price_per_m_high": m.input_price_per_m_high,
            "output_price_per_m_high": m.output_price_per_m_high,
            "input_tier_threshold": m.input_tier_threshold,
            "badges": list(m.badges),
            "unsupported_params": list(m.unsupported_params),
            "supports_reasoning": m.supports_reasoning,
            "supports_reasoning_toggle": m.supports_reasoning_toggle,
            "supports_reasoning_effort": m.supports_reasoning_effort,
            "uses_responses_api": m.uses_responses_api,
            "supports_vision": m.supports_vision,
            "supports_file_via_extraction": m.supports_file_via_extraction,
        }
        for m in MODEL_REGISTRY.values()
    ]
