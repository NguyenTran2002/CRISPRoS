# Stage-5 Kimi K2.6 sampling-param backward fix — closeout

Date: 2026-05-23
Scope: backport the Stage-6 Kimi K2.6 benchmark-correct sampling-param
spec (`shared/kimi_params.py`) to Stage 5's subsystem readers +
synthesizers + the Stage-3 brief-authoring CLI.

## What changed

Five-line production fix on `shared/subsystems/llm.py`:

- `LLMClient.call_json(...)` and the `JSONLLMClient` Protocol now default
  `temperature` to `kimi_params.TEMPERATURE` (1.0, was 0.0) and add
  `top_p=kimi_params.TOP_P` (0.95) + `max_tokens=kimi_params.MAX_TOKENS`
  (16384). `_chat_text` forwards both new kwargs to `shared.llm_client.chat`.
- The matching stub in `services/subsystems/tests/test_runtime_unit.py`
  widens its `call_json` signature to keep Protocol parity.

Brief-authoring proxy fix on `scripts/author_brief.py` (so the A/B
re-author experiment exercises the same sampling-param surface):

- `DEFAULT_MAX_TOKENS = kimi_params.MAX_TOKENS` (was 8000).
- `chat(...)` call now passes `temperature=kimi_params.TEMPERATURE` and
  `top_p=kimi_params.TOP_P` (was hardcoded `temperature=0.0` + default top_p).
- New `--output-dir <dir>` flag — diverts brief output to a scratch
  directory (flat layout) instead of `source-briefs/<subsystem>/`. Used by
  the A/B/C evaluation; do NOT use to rewrite the committed corpus.

## Why

Stage 5 had been running Kimi K2.6 at off-benchmark params
(`temperature=0.0`, default top_p, no explicit max_tokens), inherited
from the Stage-3 brief-authoring CLI. The Stage-6 Phase G live-canary
investigation revealed that Moonshot's published benchmark numbers
assume `temperature=1.0`, `top_p=0.95`, `max_tokens=16384`; off-benchmark
sampling produces invisible quality regressions (structurally valid,
substantively degraded). Strict-mode `response_format` + the existing
395-test non-slow suite masked the regression because they only assert
structural correctness, not content.

The fix is sampling-only — Stage 5 is single-turn structured output, so
the Stage-6 wire-shape parity fix (native `tool_calls` +
`reasoning_content` echo-back) does not apply here. No prompt changes,
no schema changes, no runtime changes.

## 3-way A/B/C evaluation

Strategy-taxonomy slice (5 briefs, cheapest representative). Methodology
per `STAGE5_KIMI_FIX_RESUME.txt` (deleted in this commit).

- A = re-author at OLD params (`scratch/stage5-eval/A/`)
- B = re-author at NEW params (`scratch/stage5-eval/B/`)
- C = committed verified ground truth (`source-briefs/strategy-taxonomy/`,
  all 5 briefs `verified_by_human: true`, Opus-4.7-verified)

Cost: A = $0.315, B = $0.099 (B cheaper due to Fireworks prompt-cache
hits on identical inputs in the second pass). Wall ~1 min per pass at
concurrency 4. Total Stage-5-fix experiment cost: ~$0.41.

### Quantitative comparison (atomic-claim count / total citations / words)

| paper                                       | A (claims/cites/w) | B (claims/cites/w) | C (claims/cites/w) |
|---------------------------------------------|--------------------|--------------------|--------------------|
| anzalone-2019-prime-editing                 | 18 / 21 / 1387     | 17 / 28 / 1506     | 18 / 18 / 1649     |
| anzalone-2020-genome-editing-toolbox        | 48 / 63 / 1547     | 29 / 34 / 1538     | 32 / 38 / 1416     |
| komor-2016-programmable-base-editing        | 18 / 22 / 1190     | 17 / 21 / 1144     | 15 / 21 /  999     |
| newby-2021-base-editing-hsc-sickle-cell     | 27 / 29 / 1587     | 27 / 38 / 1782     | 28 / 30 / 1592     |
| pacesa-2024-past-present-future-crispr      | 21 / 21 / 1546     | 20 / 31 / 1487     | 21 / 44 / 1520     |

A's `anzalone-2020-genome-editing-toolbox` is the structural outlier
(48 atomic claims, 63 citations, both ~1.5x C). Low-temperature
enumeration artifact — A tends to over-decompose review-style sources
into fragmentary bullets. B is closer to C on this paper.

### Qualitative spot-check (the dispatcher's specific worries)

- **Cross-system attribution (PE M3 vs PE2 in anzalone-2019).** Both A
  and B correctly attribute the 5-mutation pentamutant (D200N, L603W,
  T330P, T306K, W313F) to PE2. Neither hallucinates the M3 trimutant
  intermediate. B explicitly names "pentamutant" terminology; A does
  not. No regression vs C.
- **Page-citation drift.** Both A and B retain the known Kimi K2.6
  ±1-page boundary error on Extended Data figures. Anecdotally B drifts
  slightly more on anzalone-2019 ED Fig. 6 (off by 1 page); A drifts
  slightly more on komor-2016 ED Fig. 7 (off by 4 pages — anchored to
  main figure page instead). No meaningful net difference within the
  documented ±1-page floor.
- **Atomic-claim accuracy.** Spot-verified BE3 efficiency numbers,
  HBB E6V correction numbers, ClinVar 300–900-disease figure across all
  three slices — agreement across A/B/C.
- **Paraphrase quality.** B uses slightly more varied phrasing and
  bundles related facts more naturally (consistent with higher
  temperature producing more diverse output). A occasionally produces
  near-template repetition across bullets.

### Stage 5 slow live test suite

All three live tests green at new params:

```
services/subsystems/tests/test_subsystems_live.py::test_strategy_taxonomy_live PASSED
services/subsystems/tests/test_subsystems_live.py::test_delivery_live PASSED
services/subsystems/tests/test_subsystems_live.py::test_clinical_pipeline_live PASSED
======================== 3 passed in 153.88s (0:02:33) =========================
```

29 reader calls + 3 synthesizer calls against the live Fireworks gateway.
Wall 2:33, cost <$0.20.

## Decision

**Merge.** B ≈ A in structural quality and both ≈ C; B is marginally
closer to C in coverage breadth and uses more natural paraphrase. The
Stage 5 slow live test suite stays green at the new params. No evidence
the locked benchmark params produce worse output than the off-benchmark
defaults; some evidence they produce slightly better output (less
template-y enumeration). Per CLAUDE.md the corpus stays locked — this
fix does not motivate re-authoring.

## Carried forward

- **No corpus rebuild.** Per the dispatcher's stretch criterion: B was
  not materially better than C in a way that would justify re-spending
  $20–30 to re-verify a re-authored corpus. The 29 committed briefs
  remain the ground truth.
- **`scratch/` is gitignored** — added to `.gitignore` for future ad-hoc
  experiments. The A/B re-authored briefs + diffs are preserved locally
  but not committed.
- **`extraction_date` and `extraction_llm_id`** in the re-authored
  briefs are noisy artifacts (always today's date; LLM id hardcoded to
  `moonshotai/kimi-k2.6`). Not a Stage-5-fix concern; flagged only so
  future-you knows these fields don't differ meaningfully across param
  sets.

## Acceptance — done

1. ✅ Param patch applied to `shared/subsystems/llm.py`. 491 non-slow
   tests green (matches Stage-6 baseline; no regression).
2. ✅ Stage 5 slow live tests green at new params (3/3).
3. ✅ 5 strategy-taxonomy briefs re-authored at both old and new params;
   structural diffs captured in `scratch/stage5-eval/`; human
   verification complete.
4. ✅ Decision recorded here + in CLAUDE.md "Current stage" addendum.
5. ✅ `STAGE5_KIMI_FIX_RESUME.txt` deleted.
