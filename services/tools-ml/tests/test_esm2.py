"""Tests for esm2.compute_variant_llr and the lazy model loader.

These tests need a real PyTorch install (the function returns torch
tensors and calls torch.log_softmax). The model itself is faked so we
never load the ~2.5 GB ESM-2 weights — but torch must be importable.
Both tests are `@pytest.mark.slow` so default `pytest` (which has
`-m 'not slow'` in pyproject.toml) skips them; opt in via
`pytest -m slow` after `pip install torch --index-url https://download.pytorch.org/whl/cpu`.

To exercise the real model loader and a real forward pass against the
genuine 650M weights, manually unstub `get_esm2_model()` and run with
the slow marker enabled.
"""

from __future__ import annotations

import math
from typing import Any

import esm2 as esm2_module
import pytest

pytestmark = pytest.mark.slow


class _FakeTokenizer:
    """Minimal stand-in for HF AutoTokenizer.

    Vocabulary: <pad>=0, <cls>=1, <eos>=2, <mask>=3, A=10, V=11, E=12, others mapped
    by index. We only need `__call__` returning `input_ids`, plus
    `convert_tokens_to_ids` and `mask_token_id`.
    """

    def __init__(self) -> None:
        self.mask_token_id = 3
        self._vocab = {"A": 10, "V": 11, "E": 12, "G": 13, "D": 14}

    def __call__(self, sequence: str, *, return_tensors: str, add_special_tokens: bool) -> Any:
        import torch

        ids = [1]  # CLS
        for ch in sequence:
            ids.append(self._vocab.get(ch, 20))
        ids.append(2)  # EOS
        return {"input_ids": torch.tensor([ids], dtype=torch.long)}

    def convert_tokens_to_ids(self, token: str) -> int:
        return self._vocab.get(token, 20)


class _FakeModel:
    """Returns canned logits with a tunable preference for `variant_aa`."""

    def __init__(self, *, prefer_variant_id: int, prefer_wt_id: int) -> None:
        self._prefer_variant_id = prefer_variant_id
        self._prefer_wt_id = prefer_wt_id

    def eval(self) -> _FakeModel:
        return self

    def to(self, device: Any) -> _FakeModel:
        return self

    def __call__(self, *, input_ids: Any) -> Any:
        import torch

        batch, length = input_ids.shape
        vocab_size = 25
        logits = torch.zeros((batch, length, vocab_size), dtype=torch.float32)
        logits[..., self._prefer_variant_id] = 2.0
        logits[..., self._prefer_wt_id] = 0.5

        class _Output:
            def __init__(self, logits: Any) -> None:
                self.logits = logits

        return _Output(logits)


@pytest.fixture(autouse=True)
def _reset_cache() -> Any:
    esm2_module.reset_esm2_cache()
    yield
    esm2_module.reset_esm2_cache()


def test_compute_variant_llr_direction_is_positive_when_variant_logit_is_higher(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tokenizer = _FakeTokenizer()
    # Variant V = 11, WT E = 12. Make V preferred.
    model = _FakeModel(prefer_variant_id=11, prefer_wt_id=12)
    monkeypatch.setattr(esm2_module, "_model", model)
    monkeypatch.setattr(esm2_module, "_tokenizer", tokenizer)

    llr = esm2_module.compute_variant_llr(
        protein_sequence="MEVEK",
        position=2,
        wildtype_aa="E",
        variant_aa="V",
    )
    assert isinstance(llr, float)
    assert math.isfinite(llr)
    assert llr > 0  # variant_aa is preferred → positive LLR


def test_get_esm2_model_idempotent_once_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    """Once `_model` and `_tokenizer` are populated, get_esm2_model is a no-op."""
    tokenizer = _FakeTokenizer()
    model = _FakeModel(prefer_variant_id=11, prefer_wt_id=12)
    monkeypatch.setattr(esm2_module, "_model", model)
    monkeypatch.setattr(esm2_module, "_tokenizer", tokenizer)

    m1, t1 = esm2_module.get_esm2_model()
    m2, t2 = esm2_module.get_esm2_model()
    assert m1 is model
    assert t1 is tokenizer
    assert m2 is model
    assert t2 is tokenizer
