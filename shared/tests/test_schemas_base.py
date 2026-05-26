"""Tests for shared/schemas/base.py."""

import pytest
from pydantic import BaseModel, ValidationError

from shared.schemas.base import STRATEGY_CLASSES, StrategyClass


def test_strategy_classes_complete() -> None:
    assert STRATEGY_CLASSES == frozenset(
        {"nhej", "hdr", "base_editing", "prime_editing", "rna_editing"}
    )


def test_strategy_class_accepts_valid() -> None:
    class M(BaseModel):
        s: StrategyClass

    for v in STRATEGY_CLASSES:
        assert M(s=v).s == v  # type: ignore[arg-type]


def test_strategy_class_rejects_invalid() -> None:
    class M(BaseModel):
        s: StrategyClass

    with pytest.raises(ValidationError):
        M(s="cas9")  # type: ignore[arg-type]
