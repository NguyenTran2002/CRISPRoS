"""Unit tests for eval.tier1.citation_resolvable (no network)."""

from __future__ import annotations

import asyncio

import pytest

from eval.tier1.citation_resolvable import (
    _extract_from_production,
    _extract_identifiers_from_text,
    check_resolvable,
)


def test_extract_dois_from_text():
    ids = _extract_identifiers_from_text(
        "See https://doi.org/10.1056/NEJMoa2107454 and PMID: 30911135."
    )
    assert "10.1056/NEJMoa2107454" in ids["doi"]
    assert "30911135" in ids["pmid"]


def test_extract_no_bare_digits_match_as_pmid():
    # 1278+TATC, position 7, mismatch count 4 — none should match as PMID
    ids = _extract_identifiers_from_text(
        "Insertion 1278+TATC at position 7 with 4 mismatches."
    )
    assert ids["pmid"] == set()


def test_extract_from_production_citations_block():
    resp = {
        "citations": [
            {"doi": "10.1056/NEJMoa2107454", "title": "NTLA-2001"},
            {"pmid": "30911135", "title": "Wu 2019"},
        ],
        "reasoning_trace": [],
    }
    ids = _extract_from_production(resp)
    assert "10.1056/NEJMoa2107454" in ids["doi"]
    assert "30911135" in ids["pmid"]


def test_check_resolvable_no_ids_returns_not_applicable():
    out = asyncio.run(check_resolvable(ids={"doi": set(), "pmid": set()}))
    assert out["applicable"] is True
    assert out["passed"] is None
    assert out["total_ids"] == 0
