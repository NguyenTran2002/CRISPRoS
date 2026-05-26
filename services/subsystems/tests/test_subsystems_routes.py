"""HTTP route tests for the subsystems service.

Stubs each subsystem module's `query()` so the routes can be exercised
without touching the live gateway or the real brief corpus.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from services.subsystems import app as app_module
from services.subsystems import (
    clinical_pipeline as clinical_module,
)
from services.subsystems import (
    delivery as delivery_module,
)
from services.subsystems import (
    strategy_taxonomy as strategy_module,
)
from shared.subsystems.types import (
    ReaderCitation,
    ReaderOutput,
    SubsystemResult,
)


def _make_result(subsystem: str, question: str) -> SubsystemResult:
    return SubsystemResult(
        subsystem=subsystem,  # type: ignore[arg-type]
        question=question,
        answer=f"stubbed answer for {subsystem}",
        citations=[ReaderCitation(document_id="stub-paper", unit_id="AC01", page=1)],
        reader_outputs=[
            ReaderOutput(
                document_id="stub-paper",
                relevant=True,
                answer="stub reader answer",
                confidence="high",
            )
        ],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=1,
        confidence="high",
    )


@pytest.fixture
def client(monkeypatch) -> TestClient:
    async def stub_strategy(question: str) -> SubsystemResult:
        return _make_result("strategy_taxonomy", question)

    async def stub_delivery(question: str) -> SubsystemResult:
        return _make_result("delivery", question)

    async def stub_clinical(question: str) -> SubsystemResult:
        return _make_result("clinical_pipeline", question)

    monkeypatch.setattr(strategy_module, "query", stub_strategy)
    monkeypatch.setattr(delivery_module, "query", stub_delivery)
    monkeypatch.setattr(clinical_module, "query", stub_clinical)
    return TestClient(app_module.app)


def test_healthz(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("path", "subsystem"),
    [
        ("/strategy-taxonomy", "strategy_taxonomy"),
        ("/delivery", "delivery"),
        ("/clinical-pipeline", "clinical_pipeline"),
    ],
)
def test_route_returns_subsystem_result(
    client: TestClient, path: str, subsystem: str
) -> None:
    resp = client.post(path, json={"question": "a question?"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["subsystem"] == subsystem
    assert body["question"] == "a question?"
    assert body["answer"].startswith("stubbed answer for")
    assert body["citations"][0]["document_id"] == "stub-paper"
    assert body["confidence"] in ("high", "medium", "low")


@pytest.mark.parametrize(
    "path",
    ["/strategy-taxonomy", "/delivery", "/clinical-pipeline"],
)
def test_route_rejects_missing_question(client: TestClient, path: str) -> None:
    resp = client.post(path, json={})
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "path",
    ["/strategy-taxonomy", "/delivery", "/clinical-pipeline"],
)
def test_route_rejects_empty_question(client: TestClient, path: str) -> None:
    resp = client.post(path, json={"question": ""})
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "path",
    ["/strategy-taxonomy", "/delivery", "/clinical-pipeline"],
)
def test_route_rejects_malformed_json(client: TestClient, path: str) -> None:
    resp = client.post(
        path,
        content=b"{not json",
        headers={"content-type": "application/json"},
    )
    assert resp.status_code == 422
