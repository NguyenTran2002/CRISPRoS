"""Validate eval/test-cases/stage7.json structural invariants."""

from __future__ import annotations

import json
from pathlib import Path

TEST_CASES_PATH = Path(__file__).resolve().parents[1] / "test-cases" / "stage7.json"
GOLD_DIR = Path(__file__).resolve().parents[2] / "gold-layer" / "v0.1" / "gold-records"

VALID_METRICS = {
    "hgvs_canonical",
    "citation_doi_pmid_resolvable",
    "sgrna_score_reproducibility",
    "in_silico_caveat_present",
    "refusal_on_out_of_scope",
    "phase_progression_monotonic",
    "off_target_completeness",
}


def test_4_cases_present():
    doc = json.loads(TEST_CASES_PATH.read_text())
    assert len(doc["cases"]) == 4


def test_one_canonical_two_secondary_one_refusal():
    doc = json.loads(TEST_CASES_PATH.read_text())
    cats = [c["category"] for c in doc["cases"]]
    assert cats.count("deep_canonical") == 1
    assert cats.count("deep_secondary") == 2
    assert cats.count("out_of_scope") == 1


def test_all_metrics_in_valid_set():
    doc = json.loads(TEST_CASES_PATH.read_text())
    for c in doc["cases"]:
        for m in c.get("tier1_metrics", []):
            assert m in VALID_METRICS, f"unknown metric {m!r} in case {c['id']!r}"


def test_refusal_case_has_phase_and_reason():
    doc = json.loads(TEST_CASES_PATH.read_text())
    refusal_cases = [c for c in doc["cases"] if c["expected_kind"] == "refusal"]
    assert refusal_cases
    for c in refusal_cases:
        assert c["expected_refusal_phase"] is not None
        assert c["expected_refusal_reason"] is not None


def test_gold_record_ids_resolve():
    doc = json.loads(TEST_CASES_PATH.read_text())
    known: set[str] = set()
    for path in sorted(GOLD_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        known.update(r["test_case_id"] for r in data)
    for c in doc["cases"]:
        for grid in c.get("gold_record_ids", []) or []:
            assert grid in known, f"gold_record_id {grid!r} not found in gold-layer v0.1"
