"""Slow live integration tests for the three subsystems.

Each test exercises one subsystem end-to-end against the real llm-gateway
(Kimi K2.6 via Fireworks). Marked @pytest.mark.slow so the default
non-slow suite stays fast.

If the gateway isn't reachable at module import / test start, every test
in this module pytest.skip()s with an actionable message. We don't fail
the slow suite on a missing-gateway environment — the operator is
expected to bring the gateway up via `docker compose up -d llm-gateway`
(or point `LLM_GATEWAY_URL` at a running instance) before running.
"""

from __future__ import annotations

import asyncio
import os

import httpx
import pytest

from shared import llm_client as _llm_client_mod
from shared.llm_client import get_gateway_url
from shared.subsystems.llm import reset_llm_client
from shared.subsystems.types import SubsystemResult


def _gateway_reachable() -> bool:
    url = get_gateway_url() + "/healthz"
    try:
        resp = httpx.get(url, timeout=2.0)
    except (httpx.RequestError, httpx.TimeoutException):
        return False
    return resp.status_code == 200


pytestmark = [pytest.mark.slow]


@pytest.fixture(autouse=True)
def _require_gateway_and_reset_clients() -> None:
    """Skip when the gateway is unreachable, and reset both the
    process-cached `LLMClient` and the module-level `httpx.AsyncClient`
    in `shared.llm_client` between tests.

    Why the reset matters: each live test calls `asyncio.run(query_subsystem(...))`,
    which opens a fresh event loop and closes it on return. The cached
    `httpx.AsyncClient` from a prior test was bound to that prior loop —
    its pooled connections raise "Event loop is closed" when reused from
    a new loop. Production (FastAPI lifespan = one loop per worker) never
    hits this; per-test asyncio.run boundaries do.
    """
    if not _gateway_reachable():
        pytest.skip(
            f"llm-gateway not reachable at {get_gateway_url()}; "
            "start it with `docker compose up -d llm-gateway` or set "
            "LLM_GATEWAY_URL."
        )
    # The cached httpx client is internal to shared.llm_client; force-drop
    # it so the next asyncio.run() creates a fresh one in its own loop.
    _llm_client_mod._client = None
    reset_llm_client()
    yield
    _llm_client_mod._client = None
    reset_llm_client()


def _assert_valid_subsystem_result(result: SubsystemResult, subsystem: str) -> None:
    assert result.subsystem == subsystem
    assert result.total_document_count > 0
    assert result.relevant_document_count >= 1, (
        f"No reader flagged any brief as relevant — investigate. "
        f"Result: {result.model_dump_json(indent=2)}"
    )
    assert result.answer.strip(), "Synthesizer returned empty answer"
    assert any(
        c.document_id for c in result.citations
    ) or any(
        c.document_id
        for o in result.reader_outputs
        for c in o.citations
    ), "No citation carries a non-empty document_id"


def test_strategy_taxonomy_live() -> None:
    from services.subsystems import strategy_taxonomy

    question = (
        "What edit modalities are appropriate for a single nucleotide "
        "substitution causing loss of function?"
    )
    result = asyncio.run(strategy_taxonomy.query(question))
    _assert_valid_subsystem_result(result, "strategy_taxonomy")


def test_delivery_live() -> None:
    from services.subsystems import delivery

    question = (
        "What are the main delivery vehicles used for in-vivo hepatic "
        "CRISPR therapies, and what are their key trade-offs?"
    )
    result = asyncio.run(delivery.query(question))
    _assert_valid_subsystem_result(result, "delivery")


def test_clinical_pipeline_live() -> None:
    from services.subsystems import clinical_pipeline

    question = (
        "Which CRISPR therapies for sickle cell disease are currently "
        "FDA-approved or in late-stage trials?"
    )
    result = asyncio.run(clinical_pipeline.query(question))
    _assert_valid_subsystem_result(result, "clinical_pipeline")
