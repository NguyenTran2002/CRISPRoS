"""Parallel-readers + synthesizer runtime per architecture §3.5.

```
async def query_subsystem(subsystem, question, *, llm_client) -> SubsystemResult:
    corpus = load_corpus(subsystem)
    reader_outputs = await asyncio.gather(*[
        run_reader(llm_client, subsystem, question, doc) for doc in corpus
    ])
    return await run_synthesizer(llm_client, subsystem, question, reader_outputs)
```

Failure-handling invariants per the dispatcher:

- A single reader that errors must NOT fail the whole subsystem query.
  Reader failures degrade to `ReaderOutput(relevant=false, confidence="low",
  reader_notes=...)`. The synthesizer sees the degraded outputs and may
  flag low confidence when too many readers degraded.
- A synthesizer error MUST surface a valid `SubsystemResult` with a low-
  confidence fallback answer, so the HTTP layer can still serialize.

Citation-fabrication handling (Decision 5):

- Reader citations are validated against the brief's `unit_id_index` and
  `unit_pages`. A citation with an unknown `unit_id` is dropped entirely
  (we cannot pin it to a real unit). A citation with a known `unit_id`
  but a `page` that doesn't appear in that unit's text keeps the
  citation and nulls the page. Both events are logged.
- Synthesizer citations are validated against the union of
  `(document_id, unit_id)` pairs that some reader cited. A synth
  citation referencing an unknown pair is dropped.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import cast

from pydantic import BaseModel, Field, ValidationError

from shared.prompts.subsystem_reader import build_reader_messages
from shared.prompts.subsystem_synthesizer import build_synthesizer_messages
from shared.schemas.source_brief import Subsystem
from shared.subsystems.corpus import BriefDoc, load_corpus, resolve_subsystem
from shared.subsystems.llm import JSONLLMClient
from shared.subsystems.types import (
    Confidence,
    ReaderCitation,
    ReaderOutput,
    SubsystemName,
    SubsystemResult,
    SubsystemSynthesisDisagreement,
)


# Schema fed to the gateway's strict-mode response_format for the reader
# call. Mirrors `ReaderOutput` exactly — the runtime still validates the
# parsed payload defensively (the test stub path doesn't hit Fireworks).
_READER_SCHEMA = ReaderOutput.model_json_schema()


class _SynthesizerOutput(BaseModel):
    """Wire-shape for the synthesizer's response, used to derive a strict-mode
    JSON-schema. Kept private to the runtime — validation/fallback still happens
    field-by-field below so a partial-but-parseable response stays usable."""

    answer: str
    citations: list[ReaderCitation] = Field(default_factory=list)
    disagreements: list[SubsystemSynthesisDisagreement] = Field(default_factory=list)
    confidence: Confidence


_SYNTHESIZER_SCHEMA = _SynthesizerOutput.model_json_schema()

logger = logging.getLogger(__name__)


# Wire vocabulary: directory-name "strategy-taxonomy" ↔ result name
# "strategy_taxonomy". The SubsystemResult.subsystem field uses the
# underscore form.
_ENUM_TO_NAME: dict[Subsystem, SubsystemName] = {
    Subsystem.STRATEGY_TAXONOMY: "strategy_taxonomy",
    Subsystem.DELIVERY: "delivery",
    Subsystem.CLINICAL_PIPELINE: "clinical_pipeline",
}


async def run_reader(
    llm_client: JSONLLMClient,
    subsystem: Subsystem,
    question: str,
    doc: BriefDoc,
) -> ReaderOutput:
    """One reader call. Always returns a ReaderOutput; on failure, degraded."""
    system, user = build_reader_messages(
        subsystem=subsystem,
        question=question,
        document_id=doc.document_id,
        body_markdown_with_ids=doc.body_markdown_with_ids or doc.body_markdown,
    )
    try:
        payload = await llm_client.call_json(
            system=system,
            user=user,
            schema=_READER_SCHEMA,
        )
    except Exception as exc:  # noqa: BLE001 — surface every failure mode as degraded
        logger.warning(
            "reader_failed",
            extra={"subsystem": subsystem.value, "document_id": doc.document_id,
                   "error": str(exc)},
        )
        return _degraded_reader(doc.document_id, f"reader call failed: {exc}")

    # The model may forget to echo document_id correctly; force-correct it.
    payload["document_id"] = doc.document_id
    raw_citations = payload.get("citations") or []
    validated_citations: list[dict] = []
    for cite in raw_citations:
        if not isinstance(cite, dict):
            continue
        cite["document_id"] = doc.document_id
        unit_id = cite.get("unit_id")
        if not unit_id or unit_id not in doc.unit_id_index:
            logger.warning(
                "fabricated_unit_id",
                extra={"subsystem": subsystem.value,
                       "document_id": doc.document_id,
                       "unit_id": unit_id},
            )
            continue
        page = cite.get("page")
        if page is not None and page not in doc.unit_pages.get(unit_id, frozenset()):
            logger.warning(
                "fabricated_page",
                extra={"subsystem": subsystem.value,
                       "document_id": doc.document_id,
                       "unit_id": unit_id, "page": page},
            )
            cite["page"] = None
        validated_citations.append(cite)
    payload["citations"] = validated_citations

    try:
        return ReaderOutput.model_validate(payload)
    except ValidationError as exc:
        logger.warning(
            "reader_validation_failed",
            extra={"subsystem": subsystem.value, "document_id": doc.document_id,
                   "error": str(exc)},
        )
        return _degraded_reader(
            doc.document_id,
            f"reader returned malformed payload: {exc}",
        )


def _degraded_reader(document_id: str, note: str) -> ReaderOutput:
    return ReaderOutput(
        document_id=document_id,
        relevant=False,
        answer=None,
        citations=[],
        confidence="low",
        reader_notes=note,
    )


async def run_synthesizer(
    llm_client: JSONLLMClient,
    subsystem: Subsystem,
    question: str,
    reader_outputs: list[ReaderOutput],
) -> tuple[str, list[ReaderCitation], list[SubsystemSynthesisDisagreement], Confidence]:
    """Run the synthesizer call. Returns (answer, citations, disagreements,
    confidence). On synthesizer failure returns a low-confidence fallback
    so the caller can still build a SubsystemResult."""
    payload_json = json.dumps(
        [o.model_dump(mode="json") for o in reader_outputs],
        ensure_ascii=False,
    )
    system, user = build_synthesizer_messages(
        subsystem=subsystem,
        question=question,
        reader_outputs_json=payload_json,
    )
    try:
        payload = await llm_client.call_json(
            system=system,
            user=user,
            schema=_SYNTHESIZER_SCHEMA,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "synthesizer_failed",
            extra={"subsystem": subsystem.value, "error": str(exc)},
        )
        return _synthesizer_fallback(reader_outputs, str(exc))

    answer = payload.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return _synthesizer_fallback(
            reader_outputs, "synthesizer returned empty or non-string answer"
        )

    # Build the (document_id, unit_id) allow-set from reader citations.
    allowed_pairs: set[tuple[str, str]] = {
        (c.document_id, c.unit_id)
        for o in reader_outputs
        for c in o.citations
    }

    citations_raw = payload.get("citations") or []
    citations: list[ReaderCitation] = []
    for cite in citations_raw:
        if not isinstance(cite, dict):
            continue
        try:
            parsed = ReaderCitation.model_validate(cite)
        except ValidationError:
            continue
        if (parsed.document_id, parsed.unit_id) not in allowed_pairs:
            logger.warning(
                "synthesizer_unknown_citation",
                extra={"subsystem": subsystem.value,
                       "document_id": parsed.document_id,
                       "unit_id": parsed.unit_id},
            )
            continue
        citations.append(parsed)

    disagreements_raw = payload.get("disagreements") or []
    disagreements: list[SubsystemSynthesisDisagreement] = []
    for dis in disagreements_raw:
        if not isinstance(dis, dict):
            continue
        try:
            disagreements.append(SubsystemSynthesisDisagreement.model_validate(dis))
        except ValidationError:
            continue

    confidence = payload.get("confidence")
    if confidence not in ("high", "medium", "low"):
        confidence = "low"
    return answer, citations, disagreements, cast(Confidence, confidence)


def _synthesizer_fallback(
    reader_outputs: list[ReaderOutput], reason: str
) -> tuple[str, list[ReaderCitation], list[SubsystemSynthesisDisagreement], Confidence]:
    """On synthesizer failure, surface the relevant readers' verbatim answers
    and consolidate citations from their citation lists. We do NOT invent
    new unit_ids; the fallback only echoes what readers produced."""
    relevant = [o for o in reader_outputs if o.relevant and o.answer]
    if relevant:
        joined = "\n\n".join(
            f"[{o.document_id}] {o.answer}" for o in relevant
        )
        fallback = (
            "Synthesizer call failed; surfacing relevant reader outputs "
            f"verbatim. ({reason})\n\n{joined}"
        )
    else:
        fallback = (
            "Synthesizer call failed and no readers found relevant content. "
            f"({reason})"
        )
    # Consolidate by (document_id, unit_id) — first occurrence wins for page.
    seen: set[tuple[str, str]] = set()
    citations: list[ReaderCitation] = []
    for o in relevant:
        for c in o.citations:
            key = (c.document_id, c.unit_id)
            if key in seen:
                continue
            seen.add(key)
            citations.append(c)
    return fallback, citations, [], "low"


async def query_subsystem(
    subsystem: str | Subsystem,
    question: str,
    *,
    llm_client: JSONLLMClient,
) -> SubsystemResult:
    """Top-level entrypoint. Loads the corpus, fans out readers, runs the
    synthesizer, and builds the SubsystemResult."""
    sub = resolve_subsystem(subsystem)
    corpus = load_corpus(sub)
    reader_outputs = await asyncio.gather(
        *(run_reader(llm_client, sub, question, doc) for doc in corpus)
    )
    relevant_count = sum(1 for o in reader_outputs if o.relevant)
    answer, citations, disagreements, confidence = await run_synthesizer(
        llm_client, sub, question, reader_outputs
    )
    return SubsystemResult(
        subsystem=_ENUM_TO_NAME[sub],
        question=question,
        answer=answer,
        citations=citations,
        reader_outputs=reader_outputs,
        disagreements=disagreements,
        relevant_document_count=relevant_count,
        total_document_count=len(reader_outputs),
        confidence=confidence,
    )
