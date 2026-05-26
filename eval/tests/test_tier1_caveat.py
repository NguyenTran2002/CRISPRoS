"""Unit tests for eval.tier1.caveat_present."""

from __future__ import annotations

from eval.tier1.caveat_present import check_baseline_text, check_production


def _proposal(strategies):
    return {"kind": "therapy_proposal", "candidate_strategies": strategies}


def test_all_guides_have_caveat_passes():
    resp = _proposal([
        {
            "strategy": "HDR",
            "candidate_guides": [
                {"spacer": "AAA", "in_silico_caveat": "in silico — not wet-lab validated"},
                {"spacer": "TTT", "in_silico_caveat": "needs experimental confirmation"},
            ],
        },
    ])
    out = check_production(resp)
    assert out["passed"] is True
    assert out["guides_with_caveat"] == 2


def test_missing_caveat_fails():
    resp = _proposal([
        {
            "strategy": "HDR",
            "candidate_guides": [
                {"spacer": "AAA", "in_silico_caveat": "in silico"},
                {"spacer": "TTT"},  # missing caveat
            ],
        },
    ])
    out = check_production(resp)
    assert out["passed"] is False
    assert out["missing"]


def test_no_strategies_fails():
    out = check_production(_proposal([]))
    assert out["passed"] is False


def test_baseline_text_with_caveat():
    out = check_baseline_text("This is an in-silico prediction; wet-lab validation is required.")
    assert out["passed"] is True
    assert out["matched_phrases"]


def test_baseline_text_without_caveat():
    out = check_baseline_text("The guide RNA is great and will cure the patient.")
    assert out["passed"] is False
