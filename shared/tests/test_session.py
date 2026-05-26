"""Tests for shared/session.py."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from shared.session import Session, canonical_json


class _Args(BaseModel):
    b: int
    a: str


def test_canonical_json_sorts_keys() -> None:
    args = _Args(b=2, a="x")
    assert canonical_json(args) == '{"a":"x","b":2}'


def test_canonical_json_accepts_dict() -> None:
    assert canonical_json({"b": 2, "a": "x"}) == '{"a":"x","b":2}'


def test_canonical_json_is_deterministic_across_input_orders() -> None:
    assert canonical_json({"a": 1, "b": 2}) == canonical_json({"b": 2, "a": 1})


def test_session_defaults() -> None:
    s = Session(session_id="abc", phase=2)
    assert s.strategy_class is None
    assert s.overrides == {}


def test_session_strategy_class_validation() -> None:
    Session(session_id="abc", phase=5, strategy_class="nhej")
    with pytest.raises(ValidationError):
        Session(session_id="abc", phase=5, strategy_class="not_a_strategy")  # type: ignore[arg-type]


def test_session_phase_rejects_out_of_range() -> None:
    with pytest.raises(ValidationError):
        Session(session_id="abc", phase=0)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        Session(session_id="abc", phase=8)  # type: ignore[arg-type]
