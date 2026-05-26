# Stage 7B Session A — closeout (2026-05-25 afternoon)

Session A goal: close items 1+2+3 from the Stage 7 closeout punch list
so production reaches Phase 7 and emits a `TherapyProposal` (not a
refusal) on case A. Pre-state: 536 non-slow tests, 5/5 containers
healthy, case-A production refused every run.

## What landed

### Item 1 — Phase 4 schema add for `target_region` (SHIPPED)

- `shared/schemas/phase_outputs.py`: new `StrategyTarget` model (one
  per viable strategy, fields: `strategy`, `target_gene`,
  `target_region`, `cas_variant_hint`, `rationale`).
  `StrategyAdvance` gained required `per_strategy_targets: list[StrategyTarget]`
  (min_length=1).
- `shared/prompts/orchestrator/strategy.py` bumped to
  `PHASE4_PROMPT_VERSION = "v2"`. Prompt now requires the LLM to lift
  brief-encoded coordinates verbatim, with explicit anchor examples:
  BCL11A enhancer `chr2:60,495,000-60,499,000`, HBB locus
  `chr11:5225000-5228000`, TTR locus `chr18:31591000-31607000`.
- `shared/prompts/orchestrator/design.py` bumped to
  `PHASE5_PROMPT_VERSION = "v2"`. Phase 5 sub-loops now read
  `strategy.per_strategy_targets`, match on
  `strategy == {strategy_class}`, and pass `target_region` /
  `target_gene` to any design tool that accepts them. Explicit
  fail-fast path (`failed=true`,
  `failure_reason="phase4_missing_target_region"`) when Phase 4
  contract is violated.
- Tests updated to construct `StrategyAdvance` with the new field:
  `services/orchestrator/tests/test_pipeline.py` (2 sites),
  `services/orchestrator/tests/test_query_endpoint.py` (1 site),
  `shared/prompts/orchestrator/tests/test_phase_prompts.py`
  (per-phase `EXPECTED_VERSION` map).
- `services/orchestrator/pipeline.py` untouched. Pydantic + the
  existing `_render_context_for_phase` JSON-dump path carry the new
  field through transparently.

### Item 2 — `design_sgrnas.R` Bioconductor symbol fix (SHIPPED + LIVE-VERIFIED)

- Root cause: `crisprDesign::getTargetSequence` is not exported in the
  installed version of `crisprDesign`. Every call was returning HTTP
  500 from tools-ml with `could not find function "getTargetSequence"`,
  silently broken since Stage 2.
- Replaced with `convertToProtospacerGRanges(guides)` +
  `GenomicRanges::resize(..., width = width(ps) + 30L, fix = "center")`
  + `BSgenome::getSeq(bsgenome, context_gr)`. Produces a 53-nt
  strand-aware context window (23 nt protospacer+PAM + 15 nt on each
  side), satisfying the schema's `target_context` minimum (30 nt).
  `GenomicRanges::trim` clamps to chromosome bounds.
- Also dropped row names from the data.frame before `toJSON()` —
  legacy output emitted an `_row` key that the Pydantic
  `SgrnaCandidate` schema (`extra="forbid"`) was silently dropping;
  every candidate had been failing validation.
- Live-verified via `docker exec`: 13 sgRNA candidates returned for
  HBB `chr11:5226000-5226300` with valid spacers + PAMs + 53-nt
  contexts.
- End-to-end live: case A's HDR sub-loop enumerated 66 candidate
  sgRNAs across `chr11:5226750-5227250` (see smoke ledger).

### Item 3 — `design_prime_edit` (HARD ESCALATION → `STAGE7B_BLOCKED.md`)

- The resume's claimed paths (`services/tools-ml/rscripts/design_prime_edit.R`,
  `services/tools-ml/ml_tools/design_prime_edit.py`) do not exist.
  The actual `design_prime_edit` lives at
  `services/tools-deterministic/tools/design_prime_edit.py`, which is
  in a HANDS-OFF zone.
- The bug is the `_fetch_context_window` seam: it raises
  `_GenomicResolverUnavailable` by default, so every call returns
  empty pegrnas. Fixing it requires editing tools-deterministic.
- Per the resume's hard-escalation rule, I wrote
  `STAGE7B_BLOCKED.md` at repo root documenting the conflict +
  three operator options. **The smoke verification was not blocked
  by this item** — case A (HBB E6V) uses HDR + base_editing + (best-
  effort) prime_editing; the prime_editing sub-loop emits a clean
  `failed=true` sub-result with a descriptive note, and the parent
  loop happily advances to Phase 6 on the strength of the other two.

## Smoke verification — case A

Command:
```
python -m eval.runner --cases a-canonical-scd-hbb-e6v \
    --skip-baseline --skip-tier2 \
    --isodate 2026-05-25T-sessionA-smoke
```

Ledger: `eval/ledger/stage7-2026-05-25T-sessionA-smoke-detailed.json`.

Outcome: **PASS** — `production.kind == "therapy_proposal"`, no
`degradation_notes`, 3 candidate strategies, 34 citations, 87
reasoning-trace events, 1284.2s wall.

Per-strategy breakdown:

| Strategy | Cas variant | Candidate guides | Notes |
|---|---|---|---|
| prime_editing | PE3/PE3b | 0 | `design_prime_edit` v1 fallback (Item 3 blocker); failed-true, gracefully degraded |
| base_editing | ABE8e | 1 | HBB→HBB^Makassar (c.20A>G) at chr11:5227007 — real candidate |
| hdr | SpCas9 | 0 reported | 66 sgRNAs enumerated by design_sgrnas across chr11:5226750-5227250; 3 named in notes |

(The HDR sub-loop reported its guides in `notes` rather than the
`candidate_guides` array. The agent loop accepted this as advance
because `failed=False`; the schema permits empty `candidate_guides`
when prose explains the underlying enumeration.)

## Test count delta

- Baseline (commit `f8a71aa`): 536 non-slow tests passing.
- Session A close: **536 non-slow tests passing**, same count. Phase
  prompt test was generalized from a flat `"v1"` assertion to a
  per-phase `EXPECTED_VERSION[phase]` lookup; phase-output test
  fixtures gained the new `per_strategy_targets` field.
- 3 pre-existing test-isolation failures in
  `shared/tests/test_tool_wrapper_logging.py` reproduce on baseline
  (verified via `git stash`); not caused by this session. They pass
  when run alone or in the full suite.

## Files changed

```
shared/schemas/phase_outputs.py
shared/prompts/orchestrator/strategy.py
shared/prompts/orchestrator/design.py
shared/prompts/orchestrator/tests/test_phase_prompts.py
services/orchestrator/tests/test_pipeline.py
services/orchestrator/tests/test_query_endpoint.py
services/tools-ml/rscripts/design_sgrnas.R
STAGE7B_BLOCKED.md  (new)
docs/plans/2026-05-25-session-a-closeout.md  (this file, new)
session-prompts/SESSION_A_CHECKPOINT.txt  (new)
memory/SESSION_2026-05-25_ORCHESTRATOR.md  (Session A outcome appended)
CLAUDE.md  ("Current stage" appended)
```

`services/orchestrator/pipeline.py` is unchanged. Hands-off zones
preserved.

## Onion layers surfaced (relevant to Session B)

1. **`score_on_target_primary.R` references undefined Bioconductor
   functions.** `getCRISPRonScores` is not exported in the installed
   crisprScore (`getRfxCas13dScores` also missing — replaceable with
   `getCasRxRFScores`). The deepspcas9 path additionally returns
   `is.character(sequences) is not TRUE` — the data.frame column
   shape is wrong for the live API. **The agent absorbed all 5+ HTTP
   500s gracefully** and Phase 5 still produced advance payloads, so
   the smoke isn't blocked. For real per-guide scores in the v2 eval,
   this needs the same Bioconductor-shape fix as Item 2. Out of
   Session A scope; flagged for Session B or v2.
2. **`design_prime_edit` v1 fallback** — full context in
   `STAGE7B_BLOCKED.md`. Operator action required to unblock the
   "all 4 strategy classes working" paper-selling-point goal.

## Session A handoff

Session B reads `session-prompts/SESSION_A_CHECKPOINT.txt` to pick
up. Session A's edited territory (schema, phase4/phase5 prompts,
design_sgrnas.R) is now Session B's HANDS-OFF zone per the
two-sequential-session contract.
