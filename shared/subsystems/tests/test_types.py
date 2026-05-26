"""Unit tests for subsystem result + reader-output schemas."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from shared.subsystems.types import (
    ReaderCitation,
    ReaderOutput,
    SubsystemResult,
    SubsystemSynthesisDisagreement,
)


def test_reader_citation_round_trip_minimal() -> None:
    cite = ReaderCitation(
        document_id="frangoul-2024-exa-cel-severe-scd",
        unit_id="AC01",
    )
    restored = ReaderCitation.model_validate_json(cite.model_dump_json())
    assert restored == cite


def test_reader_citation_round_trip_full() -> None:
    cite = ReaderCitation(
        document_id="anzalone-2019-prime-editing-search-and-replace",
        unit_id="AC07",
        page=151,
    )
    restored = ReaderCitation.model_validate_json(cite.model_dump_json())
    assert restored == cite


def test_reader_citation_requires_unit_id() -> None:
    with pytest.raises(ValidationError):
        ReaderCitation.model_validate(
            {"document_id": "frangoul-2024-exa-cel-severe-scd"}
        )


def test_reader_output_relevant_with_citations() -> None:
    out = ReaderOutput(
        document_id="frangoul-2024-exa-cel-severe-scd",
        relevant=True,
        answer="Casgevy (exa-cel) targets BCL11A erythroid-specific enhancer",
        citations=[
            ReaderCitation(
                document_id="frangoul-2024-exa-cel-severe-scd",
                unit_id="AC01",
                page=1650,
            )
        ],
        confidence="high",
    )
    restored = ReaderOutput.model_validate_json(out.model_dump_json())
    assert restored == out


def test_reader_output_not_relevant_allows_null_answer() -> None:
    out = ReaderOutput(
        document_id="lee-2023-verve-101-pcsk9-nhp-mouse",
        relevant=False,
        answer=None,
        confidence="low",
    )
    assert out.citations == []


def test_reader_output_rejects_missing_required_fields() -> None:
    with pytest.raises(ValidationError):
        ReaderOutput.model_validate({"relevant": True})  # missing document_id


def test_reader_output_rejects_invalid_confidence_enum() -> None:
    with pytest.raises(ValidationError):
        ReaderOutput.model_validate(
            {"document_id": "x", "relevant": True, "confidence": "very-high"}
        )


def test_subsystem_synthesis_disagreement_round_trip() -> None:
    dis = SubsystemSynthesisDisagreement(
        document_ids=["a", "b"], description="Disagreement on efficacy"
    )
    assert SubsystemSynthesisDisagreement.model_validate_json(dis.model_dump_json()) == dis


def test_subsystem_result_round_trip() -> None:
    result = SubsystemResult(
        subsystem="clinical_pipeline",
        question="What CRISPR therapies are FDA-approved for sickle cell disease?",
        answer="Casgevy (exa-cel) and Lyfgenia (lovo-cel) are both FDA-approved.",
        citations=[
            ReaderCitation(
                document_id="frangoul-2024-exa-cel-severe-scd",
                unit_id="BIB01",
                page=1649,
            )
        ],
        reader_outputs=[
            ReaderOutput(
                document_id="frangoul-2024-exa-cel-severe-scd",
                relevant=True,
                answer="Casgevy was approved",
                confidence="high",
            ),
        ],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=16,
        confidence="high",
    )
    blob = result.model_dump_json()
    restored = SubsystemResult.model_validate_json(blob)
    assert restored == result
    parsed = json.loads(blob)
    assert parsed["subsystem"] == "clinical_pipeline"
    assert parsed["confidence"] == "high"
    assert parsed["citations"][0]["unit_id"] == "BIB01"


def test_subsystem_result_rejects_unknown_subsystem() -> None:
    with pytest.raises(ValidationError):
        SubsystemResult.model_validate(
            {
                "subsystem": "delivery_v2",
                "question": "q",
                "answer": "a",
                "relevant_document_count": 0,
                "total_document_count": 0,
                "confidence": "low",
            }
        )


def test_subsystem_result_rejects_negative_counts() -> None:
    with pytest.raises(ValidationError):
        SubsystemResult.model_validate(
            {
                "subsystem": "delivery",
                "question": "q",
                "answer": "a",
                "relevant_document_count": -1,
                "total_document_count": 0,
                "confidence": "low",
            }
        )
