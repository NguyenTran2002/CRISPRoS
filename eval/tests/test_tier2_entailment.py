"""Unit tests for eval.tier2.entailment (mocked grader)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from eval.adapters.grader_gpt55 import GraderCall
from eval.tier2.entailment import _flatten_gold_fields, grade_case


def test_flatten_skips_nulls_and_empty():
    rec = {
        "gold_fields": {
            "a": "value",
            "b": None,
            "c": "",
            "d": [],
            "e": ["non-empty"],
            "f": 0,  # zero is non-empty
        }
    }
    flat = dict(_flatten_gold_fields(rec))
    assert flat == {"a": "value", "e": ["non-empty"], "f": 0}


def test_grade_case_empty_gold_returns_zero_total():
    out = asyncio.run(grade_case(
        test_case_id="t",
        agent_response={"kind": "therapy_proposal"},
        gold_record_ids=[],
    ))
    assert out.total == 0
    assert out.pass_rate == 0.0


def test_grade_case_aggregates_verdicts():
    gold_index = {
        "rec1": {
            "test_case_id": "rec1",
            "category": "A1",
            "gold_fields": {"key1": "val1", "key2": "val2"},
            "provenance": {"source_name": "doi", "source_url": "x", "quote": "q"},
        },
    }

    async def mock_grade_one(**kwargs):
        # Two fields → ENTAILS, CONTRADICTS
        verdict = "ENTAILS" if kwargs["gold_field_key"] == "key1" else "CONTRADICTS"
        return GraderCall(
            test_case_id=kwargs["test_case_id"],
            gold_record_id=kwargs["gold_record_id"],
            gold_field_key=kwargs["gold_field_key"],
            verdict=verdict,
            cost_usd=0.01,
        )

    with patch("eval.tier2.entailment.grade_one", side_effect=mock_grade_one):
        out = asyncio.run(grade_case(
            test_case_id="t",
            agent_response={"kind": "therapy_proposal"},
            gold_record_ids=["rec1"],
            gold_index=gold_index,
        ))

    assert out.total == 2
    assert out.entails == 1
    assert out.contradicts == 1
    assert out.not_mentioned == 0
    assert out.errors == 0
    assert out.pass_rate == 0.5
    assert out.cost_usd == 0.02
    assert "A1" in out.category_breakdown


def test_grade_case_missing_record_yields_error_call():
    async def never_called(**kwargs):
        raise AssertionError("should not be called")

    with patch("eval.tier2.entailment.grade_one", side_effect=never_called):
        out = asyncio.run(grade_case(
            test_case_id="t",
            agent_response={"kind": "therapy_proposal"},
            gold_record_ids=["nonexistent"],
            gold_index={},
        ))
    assert out.total == 1
    assert out.errors == 1
    assert out.pass_rate == 0.0
