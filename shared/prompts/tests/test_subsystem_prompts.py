"""Tests for runtime subsystem reader + synthesizer prompts.

The guardrail-string assertions are deliberate regression tests against
prompt drift: if a future edit weakens the "no new information" guard or
the "consolidate citations" guard, these tests fail loud.
"""

from __future__ import annotations

import pytest

from shared.prompts import subsystem_reader, subsystem_synthesizer
from shared.prompts.clinical_pipeline import FRAMING as CLINICAL_FRAMING
from shared.prompts.delivery import FRAMING as DELIVERY_FRAMING
from shared.prompts.strategy_taxonomy import FRAMING as STRATEGY_FRAMING
from shared.schemas.source_brief import Subsystem


# ------------------------------- reader -------------------------------- #


@pytest.mark.parametrize(
    ("subsystem", "framing"),
    [
        (Subsystem.STRATEGY_TAXONOMY, STRATEGY_FRAMING),
        (Subsystem.DELIVERY, DELIVERY_FRAMING),
        (Subsystem.CLINICAL_PIPELINE, CLINICAL_FRAMING),
    ],
    ids=["strategy-taxonomy", "delivery", "clinical-pipeline"],
)
def test_reader_injects_correct_framing(
    subsystem: Subsystem, framing: str
) -> None:
    system, _ = subsystem_reader.build_reader_messages(
        subsystem,
        question="q",
        document_id="some-paper",
        body_markdown_with_ids="ID: AC01 — some body",
    )
    assert framing in system


def test_reader_carries_guardrails_verbatim() -> None:
    system, _ = subsystem_reader.build_reader_messages(
        Subsystem.STRATEGY_TAXONOMY,
        question="q",
        document_id="doc",
        body_markdown_with_ids="ID: BIB01 — body",
    )
    assert subsystem_reader.GUARDRAIL_NO_NEW_INFO in system
    assert subsystem_reader.GUARDRAIL_IRRELEVANT_NULL in system
    assert subsystem_reader.GUARDRAIL_CITE_BY_UNIT_ID in system
    assert subsystem_reader.GUARDRAIL_NO_FABRICATION in system


def test_reader_carries_what_you_are_reading_block() -> None:
    """The brief-vs-paper layering block must be present so the model
    doesn't think it has access to the underlying paper."""
    system, _ = subsystem_reader.build_reader_messages(
        Subsystem.DELIVERY,
        question="q",
        document_id="doc",
        body_markdown_with_ids="ID: AC01 — body",
    )
    assert subsystem_reader.WHAT_YOU_ARE_READING_BLOCK in system
    # Spot-check key phrases.
    assert "derivative source brief" in system
    assert "ID: <prefix><NN>" in system or "ID: <prefix><nn>" in system
    assert "Cite by this `unit_id`" in system


def test_reader_user_message_carries_question_id_and_body() -> None:
    _, user = subsystem_reader.build_reader_messages(
        Subsystem.DELIVERY,
        question="What delivery vehicles work for in-vivo hepatic CRISPR?",
        document_id="raguram-2022-therapeutic-in-vivo-delivery-gene-editing",
        body_markdown_with_ids=(
            "## Atomic Claims\nID: AC01 — LNP MC3 elicits a 60% PCSK9 reduction."
        ),
    )
    assert "What delivery vehicles" in user
    assert "raguram-2022-therapeutic-in-vivo-delivery-gene-editing" in user
    assert "LNP MC3 elicits" in user
    assert "ID: AC01" in user


def test_reader_returns_strings_not_message_dicts() -> None:
    system, user = subsystem_reader.build_reader_messages(
        Subsystem.CLINICAL_PIPELINE,
        question="q",
        document_id="d",
        body_markdown_with_ids="b",
    )
    assert isinstance(system, str)
    assert isinstance(user, str)


def test_reader_prompt_requires_echo_of_document_id() -> None:
    system, _ = subsystem_reader.build_reader_messages(
        Subsystem.STRATEGY_TAXONOMY,
        question="q",
        document_id="d",
        body_markdown_with_ids="b",
    )
    assert "echo" in system.lower()
    assert "document_id" in system


def test_reader_prompt_explains_unit_id_semantics() -> None:
    """The model must understand that it cites by unit_id, with section
    encoded in the prefix and page as transitive pass-through."""
    system, _ = subsystem_reader.build_reader_messages(
        Subsystem.STRATEGY_TAXONOMY,
        question="q",
        document_id="d",
        body_markdown_with_ids="b",
    )
    assert "unit_id" in system
    # The four ID prefixes are mentioned somewhere.
    for prefix in ("BIB", "AC", "RO", "AN"):
        assert prefix in system


# ----------------------------- synthesizer ----------------------------- #


@pytest.mark.parametrize(
    ("subsystem", "framing"),
    [
        (Subsystem.STRATEGY_TAXONOMY, STRATEGY_FRAMING),
        (Subsystem.DELIVERY, DELIVERY_FRAMING),
        (Subsystem.CLINICAL_PIPELINE, CLINICAL_FRAMING),
    ],
    ids=["strategy-taxonomy", "delivery", "clinical-pipeline"],
)
def test_synthesizer_injects_correct_framing(
    subsystem: Subsystem, framing: str
) -> None:
    system, _ = subsystem_synthesizer.build_synthesizer_messages(
        subsystem, question="q", reader_outputs_json="[]"
    )
    assert framing in system


def test_synthesizer_carries_guardrails_verbatim() -> None:
    system, _ = subsystem_synthesizer.build_synthesizer_messages(
        Subsystem.CLINICAL_PIPELINE, question="q", reader_outputs_json="[]"
    )
    assert subsystem_synthesizer.GUARDRAIL_NO_NEW_INFO in system
    assert subsystem_synthesizer.GUARDRAIL_SURFACE_DISAGREEMENTS in system
    assert subsystem_synthesizer.GUARDRAIL_CONSOLIDATE_CITATIONS in system
    assert subsystem_synthesizer.GUARDRAIL_NO_NEW_CITATIONS in system


def test_synthesizer_user_message_carries_question_and_outputs() -> None:
    _, user = subsystem_synthesizer.build_synthesizer_messages(
        Subsystem.DELIVERY,
        question="What about LNP delivery to liver?",
        reader_outputs_json='[{"document_id":"x","relevant":true}]',
    )
    assert "What about LNP delivery to liver?" in user
    assert '"document_id":"x"' in user


def test_synthesizer_prompt_explains_unit_id_pairing() -> None:
    """Synthesizer must cite (document_id, unit_id) pairs that some reader
    surfaced — and the prompt must say so."""
    system, _ = subsystem_synthesizer.build_synthesizer_messages(
        Subsystem.DELIVERY, question="q", reader_outputs_json="[]"
    )
    assert "unit_id" in system
    assert "reader" in system.lower()


def test_versions_pinned() -> None:
    assert isinstance(subsystem_reader.READER_PROMPT_VERSION, str)
    assert subsystem_reader.READER_PROMPT_VERSION
    assert isinstance(subsystem_synthesizer.SYNTHESIZER_PROMPT_VERSION, str)
    assert subsystem_synthesizer.SYNTHESIZER_PROMPT_VERSION
