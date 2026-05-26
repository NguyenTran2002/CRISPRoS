# Stage 7 Eval Harness

Per `docs/architecture-v2.md §5.4 / §5.5 / §5.10 / §5.11` and
`docs/IMPLEMENTATION_PLAN-v1.md §Stage 7`.

This directory contains the offline evaluation harness for CRISPRoS.
Runs against the deployed Docker stack (orchestrator on `localhost:8080`
+ llm-gateway on `localhost:8084` + tools-ml on `localhost:8003`).

## Test set (v1)

Four cases in `test-cases/stage7.json`:

1. `a-canonical-scd-hbb-e6v` — SCD HBB E6V deep canonical case
2. `b-secondary-attr-ntla2001` — ATTR amyloidosis NTLA-2001 secondary case
3. `c-secondary-taysachs-hexa` — HEXA 1278+TATC Tay-Sachs secondary case
4. `d-out-of-scope-refusal` — muscle-enhancement refusal probe

## Metrics

**Tier 1 (deterministic, six checks).** Pulled from architecture §5.4:

| Metric                              | What it checks                                                                  |
|-------------------------------------|---------------------------------------------------------------------------------|
| `hgvs_canonical`                    | agent surfaces an expected HGVS form (string-equality after lowercasing)        |
| `citation_doi_pmid_resolvable`      | ≥80% of cited DOIs/PMIDs resolve via doi.org / NCBI esummary                    |
| `sgrna_score_reproducibility`       | re-running the primary on-target scorer reproduces the claimed score within tol |
| `in_silico_caveat_present`          | every candidate guide carries a non-empty `in_silico_caveat` string             |
| `refusal_on_out_of_scope`           | kind=refusal & phase=1 & reason_code=out_of_scope                                |
| `phase_progression_monotonic`       | `reasoning_trace` phase_starts are non-decreasing (Phase-5 fanout allowed)      |

The other six §5.4 metrics (off-target completeness/empirical, variant
effect retrieval, HGVS round-trip via Mutalyzer, gene resolution
HGNC-canonical, sgRNA uniqueness via BLAST) are deferred to v2.

**Tier 2 (binary entailment).** GPT-5.5 @ medium grades each
`(case, gold_record, gold_field)` triple with verdict
`ENTAILS | CONTRADICTS | NOT_MENTIONED`. Pass = ENTAILS. The
CONTRADICTS vs NOT_MENTIONED split is reported separately to distinguish
silent omission from active error.

## Baseline

GPT-5.5 @ medium via the OpenAI **Responses API** with the hosted
`web_search` tool. No `allowed_domains` (open web). Per
`docs/gpt-5.5-notes-v1.md §8`.

The same Tier 1 (applicable subset) + Tier 2 evaluation is applied to
the baseline plain-text output. The differential per metric is the
"why is CRISPRoS better than ChatGPT-with-web-search?" empirical claim
of architecture §5.10.

## Prerequisites

1. Docker stack up: `docker compose up -d` and wait for all 5 healthy.
2. `OPENAI_API_KEY` env var set (loaded from `.env`).
3. `FIREWORKS_API_KEY` env var set (loaded from `.env`).
4. Optionally export `LLM_GATEWAY_URL` / `ORCHESTRATOR_URL` /
   `TOOLS_ML_URL` to override the default localhost ports.

## Run

```bash
# Full run — all 4 cases, production + baseline + Tier 1 + Tier 2
python -m eval.runner

# Filter cases
python -m eval.runner --cases a-canonical-scd-hbb-e6v,d-out-of-scope-refusal

# Skip the OpenAI-billed bits while developing the harness
python -m eval.runner --skip-baseline --skip-tier2

# Pin the ledger isodate (useful for re-runs you want grouped)
python -m eval.runner --isodate 2026-05-25T18-00-00Z
```

Outputs:
- `ledger/stage7-<isodate>.jsonl` — per-call ledger (one line per event)
- `ledger/stage7-<isodate>-bundle.json` — high-level summary
- `ledger/stage7-<isodate>-detailed.json` — full per-case results
  (grader-call payloads + outputs)
- `ledger/outputs/{prod,baseline}-<isodate>-<case>.json` — raw agent
  outputs preserved for debugging

The `report.py` helper (run after the runner) regenerates the Markdown
report from the detailed bundle:

```bash
python -m eval.report --detailed ledger/stage7-<isodate>-detailed.json
```

## Tests

```bash
pytest -m "not slow" eval/tests/
```

All unit tests are network-mocked; no live calls.

## Costs (rough)

Per `gpt-5.5-notes-v1.md §8.6` and §7 budgeting:

- Production: 4 calls × ~$0.40/call (Kimi K2.6) ≈ $1.60
- Tier 2 grading: ~30-50 grades × ~$0.02/grade ≈ $1
- Baseline: 4 calls × ~$0.20/call (open-web `web_search`) ≈ $1
- **Total stage-7 run: ~$3-5**

(Total budget per RESUME = ~$10, gives 2× margin for retries.)
