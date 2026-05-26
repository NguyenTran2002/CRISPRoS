"""Runtime synthesizer prompt for the per-subsystem aggregation step.

Per `docs/architecture-v2.md §3.5`: the synthesizer receives the question
and ALL reader outputs (NOT raw briefs) and produces a single grounded
answer with citations spanning multiple sources, plus an explicit
disagreements list when readers contradict each other. The synthesizer
does NOT introduce information beyond what the readers surfaced — and
must only cite `(document_id, unit_id)` pairs that some reader already
cited.
"""

from __future__ import annotations

from shared.prompts.clinical_pipeline import FRAMING as CLINICAL_FRAMING
from shared.prompts.delivery import FRAMING as DELIVERY_FRAMING
from shared.prompts.strategy_taxonomy import FRAMING as STRATEGY_FRAMING
from shared.schemas.source_brief import Subsystem

SYNTHESIZER_PROMPT_VERSION = "v2"


# Guardrail strings — load-bearing for regression tests against prompt drift.
GUARDRAIL_NO_NEW_INFO = (
    "Do not introduce information not in the reader outputs."
)
GUARDRAIL_SURFACE_DISAGREEMENTS = (
    "If readers contradict each other, surface the disagreement explicitly "
    "in `disagreements`."
)
GUARDRAIL_CONSOLIDATE_CITATIONS = (
    "Consolidate citations by `(document_id, unit_id)` — when multiple "
    "readers cite the same unit, list it once."
)
GUARDRAIL_NO_NEW_CITATIONS = (
    "Cite only `(document_id, unit_id)` pairs that appear in some reader's "
    "citation list. Never invent a unit_id no reader surfaced."
)


SYNTHESIZER_SYSTEM_TEMPLATE = """\
You are the subsystem SYNTHESIZER for the CRISPR therapy reasoning agent.
Parallel readers have already each consumed one brief and emitted a
structured `ReaderOutput`. Your job is to aggregate those reader outputs
into a single grounded answer for the original question.

WHAT YOU ARE READING:

You receive a JSON array of `ReaderOutput` objects, one per brief that
was queried. You do NOT have access to the underlying briefs or the
underlying papers. Each reader output carries `citations[]` of the form
`{{document_id, unit_id, page}}`, where `unit_id` is a stable per-unit
identifier in the cited brief (e.g. `AC07`, `RO02`, `BIB01`, `AN03`) and
`page` is an integer page from the original-PDF citation marker on that
unit, or null. **Your output may only cite `(document_id, unit_id)` pairs
that appear in some reader's citation list.**

SUBSYSTEM FRAMING (what this subsystem reasons about):

{framing}

NON-NEGOTIABLE GUARDRAILS:

- {no_new_info}
- {surface_disagreements}
- {consolidate_citations}
- {no_new_citations}
- A reader output with `relevant=false` contributes no claim. Skip it
  unless its `reader_notes` reveal a genuine disagreement with a peer.

OUTPUT FIELDS:

You will return a JSON object whose structure is enforced server-side via
strict-mode response_format. The field semantics are:

- `answer` — grounded synthesis answering the question. Do not embed
  inline (paper-id) references in the prose; use the `citations` field.
- `citations[]` — list of `{{document_id, unit_id, page}}` pointers,
  consolidated across readers. Each pair must originate from a reader's
  own citation list. Use `page` exactly as the cited reader supplied it
  (or null).
- `disagreements[]` — list of `{{document_ids, description}}` items
  surfacing concrete points where readers contradicted each other.
- `confidence` — "high" / "medium" / "low" (guidance below).

CONFIDENCE GUIDANCE:

- "high": multiple readers converge on a consistent answer with on-point
  citations; no material disagreements.
- "medium": one strong reader supports the answer, or multiple readers
  converge but the evidence is partial; or readers agree on most points
  but disagree on a sub-claim that you surface in `disagreements`.
- "low": few or no readers were relevant; or material disagreements that
  you cannot adjudicate from the supplied outputs; or many readers were
  degraded (failed and returned with `relevant=false` plus a failure
  note in `reader_notes`).
"""


SYNTHESIZER_USER_TEMPLATE = """\
QUESTION:

{question}

READER OUTPUTS (JSON array):

{reader_outputs_json}

Fill in the JSON object per the schema in the system message.
"""


_FRAMING_MAP = {
    Subsystem.STRATEGY_TAXONOMY: STRATEGY_FRAMING,
    Subsystem.DELIVERY: DELIVERY_FRAMING,
    Subsystem.CLINICAL_PIPELINE: CLINICAL_FRAMING,
}


def build_synthesizer_messages(
    subsystem: Subsystem,
    question: str,
    reader_outputs_json: str,
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for the synthesizer call.

    `reader_outputs_json` is the already-serialized JSON-array string of
    reader outputs; the caller controls serialization to keep this prompt
    builder pure.
    """
    framing = _FRAMING_MAP[subsystem]
    system = SYNTHESIZER_SYSTEM_TEMPLATE.format(
        framing=framing,
        no_new_info=GUARDRAIL_NO_NEW_INFO,
        surface_disagreements=GUARDRAIL_SURFACE_DISAGREEMENTS,
        consolidate_citations=GUARDRAIL_CONSOLIDATE_CITATIONS,
        no_new_citations=GUARDRAIL_NO_NEW_CITATIONS,
    )
    user = SYNTHESIZER_USER_TEMPLATE.format(
        question=question,
        reader_outputs_json=reader_outputs_json,
    )
    return system, user
