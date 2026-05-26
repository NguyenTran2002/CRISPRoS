"""Unit tests for `services/orchestrator/chat_tools.py`."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

import chat_tools
from chat_tools import (
    _slim_from_proposal,
    _top_guide_from,
    get_full_citations,
    get_strategy_detail,
    query_clinical_pipeline,
    query_delivery,
    query_strategy_taxonomy,
    resolve_entity,
)
from session_store import SessionStore


# ---------------------------------------------------------------------------
# Slim summary build
# ---------------------------------------------------------------------------


def test_top_guide_picks_highest_primary_score() -> None:
    guides = [
        {"spacer": "AAA", "pam": "NGG", "on_target_score_primary": 0.5, "predicted_off_targets": []},
        {"spacer": "BBB", "pam": "NGG", "on_target_score_primary": 0.9, "predicted_off_targets": [{"x": 1}, {"x": 2}]},
        {"spacer": "CCC", "pam": "NGG", "on_target_score_primary": 0.7, "predicted_off_targets": []},
    ]
    top = _top_guide_from(guides)
    assert top is not None
    assert top.spacer == "BBB"
    assert top.on_target_score_primary == 0.9
    assert top.n_off_targets == 2


def test_top_guide_none_for_empty_list() -> None:
    assert _top_guide_from([]) is None


def test_slim_from_therapy_proposal_preserves_kind_and_strategies() -> None:
    proposal = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {
                "strategy": "hdr",
                "cas_variant": "SpCas9",
                "candidate_guides": [
                    {"spacer": "X", "pam": "NGG", "on_target_score_primary": 0.6, "predicted_off_targets": []},
                ],
                "failed": False,
                "failure_reason": None,
                "comparative_ranking_rationale": "best for HSC",
            },
            {
                "strategy": "prime_editing",
                "cas_variant": "SpCas9",
                "candidate_guides": [],
                "failed": True,
                "failure_reason": "v2_resolver_missing",
                "comparative_ranking_rationale": None,
            },
        ],
        "citations": [
            {"document_id": "doc-1", "unit_id": "AC01", "page": 5},
            {"document_id": "doc-2", "unit_id": "AC02", "page": 7},
        ],
        "degradation_notes": [],
    }
    slim = _slim_from_proposal(proposal)
    assert slim.kind == "therapy_proposal"
    assert len(slim.candidate_strategies) == 2
    hdr = slim.candidate_strategies[0]
    assert hdr.strategy == "hdr"
    assert hdr.n_guides == 1
    assert hdr.top_guide is not None
    assert hdr.top_guide.spacer == "X"
    assert hdr.comparative_ranking_rationale == "best for HSC"
    pe = slim.candidate_strategies[1]
    assert pe.failed is True
    assert pe.failure_reason == "v2_resolver_missing"
    assert pe.top_guide is None
    assert slim.total_citation_count == 2
    assert len(slim.top_citations) == 2


def test_slim_from_refusal_carries_phase_and_reason() -> None:
    proposal = {
        "kind": "refusal",
        "phase": 1,
        "reason_code": "out_of_scope",
        "reason_detail": "athletic enhancement out of scope",
    }
    slim = _slim_from_proposal(proposal)
    assert slim.kind == "refusal"
    assert slim.refusal_phase == 1
    assert slim.refusal_reason_code == "out_of_scope"
    assert "athletic" in (slim.refusal_reason_detail or "")
    assert slim.candidate_strategies == []


def test_slim_from_internal_error_carries_phase_and_detail() -> None:
    proposal = {"kind": "internal_error", "phase": 3, "detail": "phase_iteration_cap_hit"}
    slim = _slim_from_proposal(proposal)
    assert slim.kind == "internal_error"
    assert slim.error_phase == 3
    assert slim.error_detail == "phase_iteration_cap_hit"


def test_slim_top_citations_caps_at_eight() -> None:
    proposal = {
        "kind": "therapy_proposal",
        "candidate_strategies": [],
        "citations": [
            {"document_id": f"d{i}", "unit_id": f"AC0{i}"} for i in range(15)
        ],
    }
    slim = _slim_from_proposal(proposal)
    assert slim.total_citation_count == 15
    assert len(slim.top_citations) == 8


# ---------------------------------------------------------------------------
# Direct subsystem wrappers (HTTP mocked)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_query_strategy_taxonomy_posts_to_subsystems() -> None:
    with respx.mock(assert_all_called=True) as m:
        m.post("http://subsystems:8001/strategy-taxonomy").respond(
            200, json={"answer": "base editing is a deaminase-driven point edit"}
        )
        out = await query_strategy_taxonomy("what is base editing?")
    assert out["ok"] is True
    assert "deaminase" in out["result"]["answer"]


@pytest.mark.asyncio
async def test_query_delivery_handles_subsystems_500() -> None:
    with respx.mock(assert_all_called=True) as m:
        m.post("http://subsystems:8001/delivery").respond(500, text="boom")
        out = await query_delivery("what delivers to liver?")
    assert out["ok"] is False
    assert "500" in out["error"]


@pytest.mark.asyncio
async def test_query_clinical_pipeline_posts_to_subsystems() -> None:
    with respx.mock(assert_all_called=True) as m:
        m.post("http://subsystems:8001/clinical-pipeline").respond(
            200, json={"answer": "Casgevy approved 2023"}
        )
        out = await query_clinical_pipeline("status of Casgevy?")
    assert out["ok"] is True


# ---------------------------------------------------------------------------
# resolve_entity
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_resolve_entity_gene_routes_to_lookup_gene() -> None:
    with respx.mock(assert_all_called=True) as m:
        m.post("http://tools-deterministic:8002/tools/lookup_gene").respond(
            200, json={"symbol": "HBB", "entrez_id": "3043"}
        )
        out = await resolve_entity(query="HBB", kind="gene")
    assert out["ok"] is True
    assert out["result"]["symbol"] == "HBB"


@pytest.mark.asyncio
async def test_resolve_entity_invalid_kind_returns_error() -> None:
    out = await resolve_entity(query="HBB", kind="not_a_kind")  # type: ignore[arg-type]
    assert out["ok"] is False
    assert out["error"] == "invalid_entity_kind"


# ---------------------------------------------------------------------------
# Drill-down tools
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_strategy_detail_returns_unavailable_when_no_proposal() -> None:
    store = SessionStore()
    out = await get_strategy_detail(
        strategy="hdr", session_id="sess-none", store=store
    )
    assert out.available is False
    assert "no_pipeline_run" in (out.note or "")


@pytest.mark.asyncio
async def test_get_strategy_detail_returns_match_when_present() -> None:
    store = SessionStore()
    proposal = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {
                "strategy": "hdr",
                "cas_variant": "SpCas9",
                "candidate_guides": [{"spacer": "AAA"}],
                "delivery_assessment": {"answer": "LNP"},
                "clinical_pipeline_assessment": None,
                "comparative_ranking_rationale": "go with HDR",
                "notes": None,
                "failed": False,
                "failure_reason": None,
            }
        ],
    }
    await store.cache_proposal("sess-y", proposal)
    out = await get_strategy_detail(strategy="hdr", session_id="sess-y", store=store)
    assert out.available is True
    assert out.strategy == "hdr"
    assert out.cas_variant == "SpCas9"
    assert out.candidate_guides == [{"spacer": "AAA"}]
    assert out.delivery_assessment == {"answer": "LNP"}
    assert out.comparative_ranking_rationale == "go with HDR"


@pytest.mark.asyncio
async def test_get_strategy_detail_returns_unavailable_for_missing_strategy() -> None:
    store = SessionStore()
    await store.cache_proposal(
        "sess-z",
        {
            "kind": "therapy_proposal",
            "candidate_strategies": [{"strategy": "nhej"}],
        },
    )
    out = await get_strategy_detail(
        strategy="prime_editing", session_id="sess-z", store=store
    )
    assert out.available is False
    assert "nhej" in (out.note or "")


@pytest.mark.asyncio
async def test_get_strategy_detail_for_refusal_proposal_unavailable() -> None:
    store = SessionStore()
    await store.cache_proposal(
        "sess-ref", {"kind": "refusal", "phase": 1, "reason_code": "out_of_scope"}
    )
    out = await get_strategy_detail(
        strategy="hdr", session_id="sess-ref", store=store
    )
    assert out.available is False
    assert "refusal" in (out.note or "")


@pytest.mark.asyncio
async def test_get_full_citations_returns_all_when_cached() -> None:
    store = SessionStore()
    cites = [
        {"document_id": f"d{i}", "unit_id": f"AC0{i}"} for i in range(12)
    ]
    await store.cache_proposal(
        "sess-c",
        {"kind": "therapy_proposal", "citations": cites},
    )
    out = await get_full_citations(session_id="sess-c", store=store)
    assert out.available is True
    assert len(out.citations) == 12


@pytest.mark.asyncio
async def test_get_full_citations_unavailable_when_no_proposal() -> None:
    store = SessionStore()
    out = await get_full_citations(session_id="sess-none", store=store)
    assert out.available is False


# ---------------------------------------------------------------------------
# CHAT_TOOL_SCHEMAS catalog
# ---------------------------------------------------------------------------


def test_chat_tool_schemas_cover_all_seven_tools() -> None:
    names = [spec["function"]["name"] for spec in chat_tools.CHAT_TOOL_SCHEMAS]
    assert sorted(names) == sorted(
        [
            "invoke_design_pipeline",
            "query_strategy_taxonomy",
            "query_delivery",
            "query_clinical_pipeline",
            "resolve_entity",
            "get_strategy_detail",
            "get_full_citations",
        ]
    )


def test_only_invoke_design_pipeline_is_pipeline_invocation() -> None:
    from chat_tools import is_pipeline_invocation

    assert is_pipeline_invocation("invoke_design_pipeline") is True
    assert is_pipeline_invocation("query_delivery") is False
    assert is_pipeline_invocation("resolve_entity") is False
