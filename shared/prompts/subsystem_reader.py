"""Runtime reader prompt for the parallel-readers stage of each subsystem.

Per `docs/architecture-v2.md §3.5`: each reader receives the full question,
ONE corpus document, and a uniform prompt. The reader returns a structured
`ReaderOutput` JSON object (per `shared.subsystems.types`).

The system message carries:
1. A "WHAT YOU ARE READING" block that names the brief-vs-paper layering
   explicitly — the reader sees a derivative brief, not the underlying
   paper, and must cite by the brief's per-unit IDs.
2. The subsystem framing (reused verbatim from the authoring-time
   framings in `shared/prompts/<subsystem>.py`).
3. Output-field documentation. The wire structure is enforced server-side
   via strict-mode `response_format`; this block exists for field
   semantics, not for shape enforcement.

The user message carries the question + document_id + the body markdown
with stable `ID: <prefix><nn> — ` prefixes injected on every citable unit
(produced by `shared.subsystems.corpus.assign_unit_ids`).
"""

from __future__ import annotations

from shared.prompts.clinical_pipeline import FRAMING as CLINICAL_FRAMING
from shared.prompts.delivery import FRAMING as DELIVERY_FRAMING
from shared.prompts.strategy_taxonomy import FRAMING as STRATEGY_FRAMING
from shared.schemas.source_brief import Subsystem

READER_PROMPT_VERSION = "v2"


# Guardrail strings — load-bearing for regression tests against prompt drift.
GUARDRAIL_NO_NEW_INFO = (
    "You may only state what the brief states. You may compose, focus, "
    "and select across the brief's units to answer the question — but "
    "you may not introduce facts, numbers, or claims that are not present "
    "in the brief. If the brief doesn't say it, you don't say it."
)
GUARDRAIL_IRRELEVANT_NULL = (
    "If the brief does not address the question, set relevant=false and "
    "answer=null."
)
GUARDRAIL_CITE_BY_UNIT_ID = (
    "Cite by `unit_id` — the value after `ID: ` on the cited unit's first "
    "line. Pass through the `(p. N)` integer from that specific unit's "
    "text as `page` (or null if the unit has no page marker)."
)
GUARDRAIL_NO_FABRICATION = (
    "Never invent a `unit_id` that does not appear in the brief, and never "
    "invent a `page` that does not appear in the cited unit's text."
)


WHAT_YOU_ARE_READING_BLOCK = """\
WHAT YOU ARE READING — READ THIS CAREFULLY.

The document you are about to read is a **derivative source brief**, not
the original peer-reviewed paper. The brief was authored by a separate
extraction pipeline; it summarizes one paper and reorganizes the paper's
content around this subsystem's reasoning needs.

The brief is what *you* read. The brief is what *you* cite. You do **not**
have access to the underlying paper.

The brief has four sections in fixed order:
  1. ## Bibliographic           (one paragraph → ID prefix BIB)
  2. ## Atomic Claims           (bulleted → ID prefix AC)
  3. ## <…> Reorganization      (paragraphs → ID prefix RO)
  4. ## Analytical Notes        (bulleted → ID prefix AN)

Every citable unit in the brief body has been prefixed with a stable ID
of the form `ID: <prefix><NN> — ` (e.g. `ID: AC07 — Prime editing uses…`).
**Cite by this `unit_id`.** The brief itself has no pages — it is a few
paragraphs of markdown. But the brief's units contain inline markers of
the form `(p. N)`, `(pp. N-M)`, `(Fig. X, p. N)`, `(§Methods, p. N)`
that point to pages in the *underlying paper's PDF*. When you emit a
citation, the `page` field is an integer from a `(p. N)` marker that
appears inside the specific unit you are citing. Pass it through
verbatim. Do not infer pages. Do not guess. If the unit has no `(p. N)`
marker, set `page: null`.
"""


READER_SYSTEM_TEMPLATE = """\
You are a subsystem READER for the CRISPR therapy reasoning agent. One
reader runs per brief; the synthesizer downstream aggregates your structured
output with the outputs from sibling readers.

{what_you_are_reading}

SUBSYSTEM FRAMING (what this subsystem reasons about):

{framing}

YOUR JOB:

Read the brief fully, then return a JSON object describing whether the
brief is relevant and, if so, what grounded answer the brief supports.

NON-NEGOTIABLE GUARDRAILS:

- {no_new_info}
- {irrelevant_null}
- {cite_by_unit_id}
- {no_fabrication}
- The `document_id` is supplied in the user message — echo it verbatim
  in your top-level `document_id` and in each citation's `document_id`.

OUTPUT FIELDS:

You will return a JSON object whose structure is enforced server-side via
strict-mode response_format. The field semantics are:

- `document_id` — the brief's id (echo from the user message).
- `relevant` — true if the brief addresses the question, else false.
- `answer` — your grounded answer composed from the brief's units (or
  null when relevant=false).
- `citations[]` — list of `{{document_id, unit_id, page}}` pointers into
  the cited brief units. `unit_id` is the `ID: <prefix><NN>` value on
  the cited unit (omit the `ID: ` prefix and the trailing em-dash — just
  the alphanumeric code, e.g. "AC07"). `page` is the integer from the
  cited unit's own `(p. N)` marker, or null if the unit has no page
  marker.
- `confidence` — "high" / "medium" / "low" (guidance below).
- `reader_notes` — optional brief explanation when confidence < high or
  relevance is a near-miss.

CONFIDENCE GUIDANCE:

- "high": the brief contains a direct, on-point claim that answers the
  question with explicit citations.
- "medium": the brief addresses the topic but the answer requires light
  inference or the citation is only loosely on-point.
- "low": the brief touches the topic tangentially or the evidence is
  weak/contradictory within the brief itself.

When relevant=false, set confidence="low" and use reader_notes to explain
why the brief does not address the question (e.g. "Brief covers AAV
delivery of base editors; question asks about prime editing").
"""


READER_USER_TEMPLATE = """\
QUESTION:

{question}

DOCUMENT ID (echo this verbatim in your output's `document_id` and in each
citation's `document_id`):

{document_id}

BRIEF BODY (every citable unit is prefixed with `ID: <prefix><NN> — `;
cite by the code, e.g. "AC07"):

{body_markdown_with_ids}

Fill in the JSON object per the schema in the system message.
"""


_FRAMING_MAP = {
    Subsystem.STRATEGY_TAXONOMY: STRATEGY_FRAMING,
    Subsystem.DELIVERY: DELIVERY_FRAMING,
    Subsystem.CLINICAL_PIPELINE: CLINICAL_FRAMING,
}


def build_reader_messages(
    subsystem: Subsystem,
    question: str,
    document_id: str,
    body_markdown_with_ids: str,
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for one reader call.

    `body_markdown_with_ids` is the brief body after `assign_unit_ids`
    has injected `ID: <prefix><NN> — ` prefixes on every citable unit.
    """
    framing = _FRAMING_MAP[subsystem]
    system = READER_SYSTEM_TEMPLATE.format(
        what_you_are_reading=WHAT_YOU_ARE_READING_BLOCK,
        framing=framing,
        no_new_info=GUARDRAIL_NO_NEW_INFO,
        irrelevant_null=GUARDRAIL_IRRELEVANT_NULL,
        cite_by_unit_id=GUARDRAIL_CITE_BY_UNIT_ID,
        no_fabrication=GUARDRAIL_NO_FABRICATION,
    )
    user = READER_USER_TEMPLATE.format(
        question=question,
        document_id=document_id,
        body_markdown_with_ids=body_markdown_with_ids,
    )
    return system, user
