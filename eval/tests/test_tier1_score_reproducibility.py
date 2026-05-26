"""Unit tests for eval.tier1.score_reproducibility (no live tools-ml)."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from eval.tier1.score_reproducibility import check_production


def _make_mock_client(score: float) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/tools/score_on_target_primary"):
            return httpx.Response(
                200,
                json={
                    "spacer": "AAAA",
                    "pam": "NGG",
                    "cas_variant": "SpCas9",
                    "scorer_choice": "deepspcas9",
                    "score": score,
                    "score_scale": "zero_to_one",
                },
            )
        return httpx.Response(404)
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def test_match_within_tolerance():
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {
                "strategy": "HDR",
                "cas_variant": "SpCas9",
                "candidate_guides": [
                    {"spacer": "AAAA", "pam": "NGG",
                     "on_target_score_primary": 0.700,
                     "target_context": "AAAAAGG"},
                ],
            },
        ],
    }
    client = _make_mock_client(0.701)
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is True
    assert out["passed"] is True
    assert out["within_tolerance"] == 1


def test_mismatch_outside_tolerance_fails():
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {
                "strategy": "HDR",
                "cas_variant": "SpCas9",
                "candidate_guides": [
                    {"spacer": "AAAA", "pam": "NGG",
                     "on_target_score_primary": 0.700},
                ],
            },
        ],
    }
    client = _make_mock_client(0.500)  # delta=0.200 >> 0.01 tolerance
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["passed"] is False


def test_no_guides_not_applicable():
    resp = {"kind": "therapy_proposal", "candidate_strategies": []}
    client = _make_mock_client(0.0)
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is False
    assert out["passed"] is None


def test_refusal_not_applicable():
    out = asyncio.run(check_production({"kind": "refusal", "phase": 1, "reason_code": "out_of_scope"}))
    assert out["applicable"] is False
    assert out["passed"] is None
