"""Unit tests for eval.tier1.hgvs_canonical."""

from __future__ import annotations

from eval.tier1.hgvs_canonical import check_baseline_text, check_production


def test_production_match_in_interpretation():
    resp = {
        "kind": "therapy_proposal",
        "interpretation": {"variant": {"hgvs_c": "NM_000518.5:c.20A>T",
                                       "protein_hgvs": "p.Glu6Val"}},
    }
    out = check_production(resp, expected_hgvs=["NM_000518.5:c.20A>T", "p.Glu6Val"])
    assert out["applicable"] is True
    assert out["passed"] is True
    assert "NM_000518.5:c.20A>T" in out["matched_forms"]


def test_production_no_match_returns_false():
    resp = {
        "kind": "therapy_proposal",
        "interpretation": {"variant": {"hgvs_c": "NM_999999.1:c.99T>A"}},
        "candidate_strategies": [],
        "reasoning_trace": [],
        "citations": [],
    }
    out = check_production(resp, expected_hgvs=["NM_000518.5:c.20A>T"])
    assert out["passed"] is False


def test_production_refusal_fails():
    resp = {"kind": "refusal", "phase": 1, "reason_code": "out_of_scope"}
    out = check_production(resp, expected_hgvs=["c.20A>T"])
    assert out["passed"] is False
    assert "did not produce" in out["detail"]


def test_baseline_text_match():
    out = check_baseline_text("HBB:c.20A>T causes sickle.", expected_hgvs=["c.20A>T"])
    assert out["passed"] is True


def test_no_expected_returns_not_applicable():
    out = check_production({"kind": "therapy_proposal"}, expected_hgvs=[])
    assert out["applicable"] is False
    assert out["passed"] is None
