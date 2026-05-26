"""Common Pydantic types reused across schemas."""

from __future__ import annotations

from typing import Literal

StrategyClass = Literal["nhej", "hdr", "base_editing", "prime_editing", "rna_editing"]

STRATEGY_CLASSES: frozenset[str] = frozenset(
    {"nhej", "hdr", "base_editing", "prime_editing", "rna_editing"}
)

Phase = Literal[1, 2, 3, 4, 5, 6, 7]
