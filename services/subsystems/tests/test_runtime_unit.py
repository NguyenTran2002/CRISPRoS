"""Unit tests for the parallel-readers + synthesizer runtime.

Uses a stub `JSONLLMClient` that returns canned payloads keyed by the
"role" embedded in the system prompt (reader vs synthesizer), so we can
verify both the composition pattern and degraded-reader handling without
touching the live gateway.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from shared.llm_client import GatewayError
from shared.schemas.source_brief import Subsystem
from shared.subsystems.corpus import BriefDoc, clear_cache
from shared.subsystems.runtime import (
    query_subsystem,
    run_reader,
    run_synthesizer,
)
from shared.subsystems.types import ReaderOutput


class _StubClient:
    """Minimal JSONLLMClient stub.

    `reader_payload_factory` is called once per reader call with the
    document_id parsed from the user message; the returned dict is the
    "JSON" the model would have emitted.
    """

    def __init__(
        self,
        *,
        reader_payload_factory=None,
        synthesizer_payload: dict[str, Any] | Exception | None = None,
        reader_raises: dict[str, Exception] | None = None,
    ) -> None:
        self.reader_payload_factory = reader_payload_factory or (
            lambda doc_id: {
                "document_id": doc_id,
                "relevant": True,
                "answer": f"answer-{doc_id}",
                "citations": [{"document_id": doc_id, "unit_id": "AC01"}],
                "confidence": "high",
                "reader_notes": None,
            }
        )
        self.synthesizer_payload = synthesizer_payload or {
            "answer": "synthesized answer",
            "citations": [],
            "disagreements": [],
            "confidence": "high",
        }
        self.reader_raises = reader_raises or {}
        self.call_log: list[str] = []

    async def call_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict | None = None,
        temperature: float = 1.0,
        top_p: float = 0.95,
        max_tokens: int = 16384,
        conversation_id: str | None = None,
    ) -> dict[str, Any]:
        if "SYNTHESIZER" in system:
            self.call_log.append("synthesizer")
            payload = self.synthesizer_payload
            if isinstance(payload, Exception):
                raise payload
            return payload
        # Reader path. Extract document_id from the user message.
        doc_id = None
        for line in user.splitlines():
            s = line.strip()
            if s and s in self._known_doc_ids:
                doc_id = s
                break
        if doc_id is None:
            doc_id = "unknown"
        self.call_log.append(f"reader:{doc_id}")
        if doc_id in self.reader_raises:
            raise self.reader_raises[doc_id]
        return self.reader_payload_factory(doc_id)

    _known_doc_ids: set[str] = set()


@pytest.fixture(autouse=True)
def _reset_cache():
    clear_cache()


def _make_doc(
    paper_id: str,
    *,
    unit_id_index: dict[str, str] | None = None,
    unit_pages: dict[str, frozenset[int]] | None = None,
) -> BriefDoc:
    from shared.schemas.source_brief import LicenseTier, SourceBriefMetadata

    meta = SourceBriefMetadata(
        paper_id=paper_id,
        subsystem=Subsystem.DELIVERY,
        source_title="t",
        source_authors=["A"],
        source_year=2024,
        source_venue="v",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        extraction_date="2026-05-23",
        extraction_llm_id="moonshotai/kimi-k2.6",
        prompt_version="v3.1",
        verified_by_human=True,
        word_count=10,
    )
    return BriefDoc(
        document_id=paper_id,
        metadata=meta,
        body_markdown="## Body\nABC",
        body_markdown_with_ids="## Atomic Claims\nID: AC01 — body",
        unit_id_index=unit_id_index if unit_id_index is not None else {"AC01": "body (p. 12)"},
        unit_pages=unit_pages if unit_pages is not None else {"AC01": frozenset({12})},
    )


@pytest.fixture
def two_docs() -> list[BriefDoc]:
    return [_make_doc("doc-a"), _make_doc("doc-b")]


def test_run_reader_returns_validated_output(two_docs) -> None:
    client = _StubClient()
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "what?", two_docs[0])
    )
    assert out.document_id == "doc-a"
    assert out.relevant is True
    assert out.answer == "answer-doc-a"
    assert out.citations[0].document_id == "doc-a"
    assert out.citations[0].unit_id == "AC01"


def test_run_reader_degrades_on_gateway_error(two_docs) -> None:
    client = _StubClient(
        reader_raises={"doc-a": GatewayError("TIMEOUT", detail="boom")}
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "what?", two_docs[0])
    )
    assert out.relevant is False
    assert out.confidence == "low"
    assert out.reader_notes is not None
    assert "TIMEOUT" in out.reader_notes


def test_run_reader_degrades_on_malformed_payload(two_docs) -> None:
    client = _StubClient(
        reader_payload_factory=lambda doc_id: {
            "document_id": doc_id,
            "relevant": "yes please",  # invalid: should be bool
            "confidence": "high",
        }
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "what?", two_docs[0])
    )
    assert out.relevant is False
    assert "malformed" in (out.reader_notes or "")


def test_run_reader_force_corrects_document_id(two_docs) -> None:
    """If the model returns a wrong document_id, we force-correct it."""
    client = _StubClient(
        reader_payload_factory=lambda doc_id: {
            "document_id": "WRONG",
            "relevant": True,
            "answer": "ans",
            "citations": [{"document_id": "WRONG", "unit_id": "AC01"}],
            "confidence": "medium",
        }
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "q", two_docs[0])
    )
    assert out.document_id == "doc-a"
    assert out.citations[0].document_id == "doc-a"
    assert out.citations[0].unit_id == "AC01"


def test_run_reader_drops_citation_with_fabricated_unit_id(two_docs) -> None:
    """unit_id must exist in doc.unit_id_index; if not, the citation is
    dropped entirely (the reader cannot ground it to a real unit)."""
    client = _StubClient(
        reader_payload_factory=lambda doc_id: {
            "document_id": doc_id,
            "relevant": True,
            "answer": "ans",
            "citations": [
                {"document_id": doc_id, "unit_id": "AC01"},   # valid
                {"document_id": doc_id, "unit_id": "AC99"},   # fabricated
            ],
            "confidence": "high",
        }
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "q", two_docs[0])
    )
    assert len(out.citations) == 1
    assert out.citations[0].unit_id == "AC01"


def test_run_reader_nulls_fabricated_page_but_keeps_citation(two_docs) -> None:
    """Citation with a real unit_id but a page that doesn't appear in
    that unit's markers keeps the citation, nulls the page."""
    client = _StubClient(
        reader_payload_factory=lambda doc_id: {
            "document_id": doc_id,
            "relevant": True,
            "answer": "ans",
            "citations": [
                {"document_id": doc_id, "unit_id": "AC01", "page": 999},
            ],
            "confidence": "high",
        }
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "q", two_docs[0])
    )
    assert len(out.citations) == 1
    assert out.citations[0].unit_id == "AC01"
    assert out.citations[0].page is None


def test_run_reader_preserves_valid_page(two_docs) -> None:
    """When the cited page IS in the unit's markers, page survives."""
    client = _StubClient(
        reader_payload_factory=lambda doc_id: {
            "document_id": doc_id,
            "relevant": True,
            "answer": "ans",
            "citations": [
                {"document_id": doc_id, "unit_id": "AC01", "page": 12},
            ],
            "confidence": "high",
        }
    )
    client._known_doc_ids = {"doc-a"}
    out = asyncio.run(
        run_reader(client, Subsystem.DELIVERY, "q", two_docs[0])
    )
    assert out.citations[0].page == 12


def test_run_synthesizer_returns_parsed_payload(two_docs) -> None:
    reader_outputs = [
        ReaderOutput(
            document_id="doc-a", relevant=True, answer="a",
            citations=[{"document_id": "doc-a", "unit_id": "AC01", "page": 12}],
            confidence="high",
        ),
        ReaderOutput(
            document_id="doc-b", relevant=True, answer="b",
            citations=[{"document_id": "doc-b", "unit_id": "AC01"}],
            confidence="medium",
        ),
    ]
    client = _StubClient(
        synthesizer_payload={
            "answer": "Final synthesized answer.",
            "citations": [
                {"document_id": "doc-a", "unit_id": "AC01", "page": 12},
            ],
            "disagreements": [
                {"document_ids": ["doc-a", "doc-b"], "description": "X vs Y"}
            ],
            "confidence": "medium",
        }
    )
    answer, citations, disagreements, confidence = asyncio.run(
        run_synthesizer(client, Subsystem.DELIVERY, "q", reader_outputs)
    )
    assert answer == "Final synthesized answer."
    assert citations[0].document_id == "doc-a"
    assert citations[0].unit_id == "AC01"
    assert citations[0].page == 12
    assert disagreements[0].description == "X vs Y"
    assert confidence == "medium"


def test_run_synthesizer_drops_unknown_citation_pair() -> None:
    """Synthesizer citations must reference (document_id, unit_id) pairs
    that some reader actually cited. Synth-fabricated pairs are dropped."""
    reader_outputs = [
        ReaderOutput(
            document_id="doc-a", relevant=True, answer="a",
            citations=[{"document_id": "doc-a", "unit_id": "AC01"}],
            confidence="high",
        ),
    ]
    client = _StubClient(
        synthesizer_payload={
            "answer": "synth.",
            "citations": [
                {"document_id": "doc-a", "unit_id": "AC01"},  # ok
                {"document_id": "doc-a", "unit_id": "RO99"},  # not in any reader
                {"document_id": "doc-z", "unit_id": "AC01"},  # unknown document
            ],
            "disagreements": [],
            "confidence": "high",
        }
    )
    _, citations, _, _ = asyncio.run(
        run_synthesizer(client, Subsystem.DELIVERY, "q", reader_outputs)
    )
    assert [(c.document_id, c.unit_id) for c in citations] == [("doc-a", "AC01")]


def test_run_synthesizer_falls_back_on_failure() -> None:
    reader_outputs = [
        ReaderOutput(
            document_id="doc-a", relevant=True, answer="ans-a",
            citations=[{"document_id": "doc-a", "unit_id": "AC01"}],
            confidence="high",
        ),
        ReaderOutput(document_id="doc-b", relevant=False, confidence="low"),
    ]
    client = _StubClient(
        synthesizer_payload=GatewayError("UPSTREAM", detail="kimi down")
    )
    answer, citations, _, confidence = asyncio.run(
        run_synthesizer(client, Subsystem.DELIVERY, "q", reader_outputs)
    )
    assert "Synthesizer call failed" in answer
    assert "ans-a" in answer
    assert citations[0].document_id == "doc-a"
    assert citations[0].unit_id == "AC01"
    assert confidence == "low"


def test_run_synthesizer_falls_back_on_empty_answer() -> None:
    reader_outputs = [
        ReaderOutput(document_id="doc-a", relevant=False, confidence="low"),
    ]
    client = _StubClient(
        synthesizer_payload={"answer": "", "confidence": "high"}
    )
    answer, _, _, confidence = asyncio.run(
        run_synthesizer(client, Subsystem.DELIVERY, "q", reader_outputs)
    )
    assert "no readers found relevant" in answer
    assert confidence == "low"


def test_query_subsystem_end_to_end_with_stub(tmp_path, monkeypatch) -> None:
    """End-to-end: tiny synthetic brief corpus + stub LLM client."""
    sub_dir = tmp_path / "delivery"
    sub_dir.mkdir()
    for paper_id in ("alpha-2024-test", "beta-2024-test"):
        (sub_dir / f"{paper_id}.md").write_text(
            f"""---
schema_version: v1
paper_id: {paper_id}
subsystem: delivery
source_title: Title
source_authors:
- A
source_year: 2024
source_venue: V
license_tier: derivative_fair_use
extraction_date: '2026-05-23'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 5
---

## Bibliographic

A et al. 2024.

## Atomic Claims

- A claim about {paper_id} (p. 1).

## Delivery-Vehicle Reorganization

Reorganized paragraph for {paper_id}.

## Analytical Notes

- Editorial: a note.
"""
        )
    monkeypatch.setenv("SOURCE_BRIEFS_DIR", str(tmp_path))
    clear_cache()

    client = _StubClient()
    client._known_doc_ids = {"alpha-2024-test", "beta-2024-test"}

    result = asyncio.run(
        query_subsystem("delivery", "what?", llm_client=client)
    )
    assert result.subsystem == "delivery"
    assert result.total_document_count == 2
    assert result.relevant_document_count == 2
    assert result.answer == "synthesized answer"
    assert result.confidence == "high"
    assert client.call_log.count("synthesizer") == 1
    reader_calls = [c for c in client.call_log if c.startswith("reader:")]
    assert sorted(reader_calls) == sorted(
        ["reader:alpha-2024-test", "reader:beta-2024-test"]
    )


def test_query_subsystem_degraded_when_all_readers_fail(tmp_path, monkeypatch) -> None:
    sub_dir = tmp_path / "delivery"
    sub_dir.mkdir()
    (sub_dir / "alpha-2024-test.md").write_text(
        """---
schema_version: v1
paper_id: alpha-2024-test
subsystem: delivery
source_title: T
source_authors:
- A
source_year: 2024
source_venue: V
license_tier: derivative_fair_use
extraction_date: '2026-05-23'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 5
---

## Bibliographic

A. 2024.

## Atomic Claims

- A claim (p. 1).

## Delivery-Vehicle Reorganization

Paragraph.

## Analytical Notes

- Editorial: note.
"""
    )
    monkeypatch.setenv("SOURCE_BRIEFS_DIR", str(tmp_path))
    clear_cache()
    client = _StubClient(
        reader_raises={"alpha-2024-test": GatewayError("UPSTREAM", detail="x")},
        synthesizer_payload={
            "answer": "no useful evidence",
            "citations": [],
            "disagreements": [],
            "confidence": "low",
        },
    )
    client._known_doc_ids = {"alpha-2024-test"}
    result = asyncio.run(
        query_subsystem("delivery", "q", llm_client=client)
    )
    assert result.relevant_document_count == 0
    assert result.reader_outputs[0].reader_notes is not None
    assert "UPSTREAM" in result.reader_outputs[0].reader_notes
