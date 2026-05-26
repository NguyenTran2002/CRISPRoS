---
stage: 4
built_on: 2026-05-23
extractor_model: gpt-5.5 (snapshot gpt-5.5-2026-04-23)
reasoning_effort_target: xhigh
reasoning_effort_distribution:
  xhigh: 157 records
  medium: 212 records
categories_built: [A1, A2, A3, A4, A5, A6, A8, A9, A10, A11]
categories_deferred: [A7]
total_test_cases: 369
total_gold_records: 369
total_extraction_cost_usd: 40.99
budget_cap_usd: 500
verification_outcome: "F1 20%-sample: 6 CLEAN / 4 AUTOFIXED / 0 ESCALATED, 16 fixes; F2 exhaustive 100%: 9 AUTOFIXED-categories / 1 CLEAN-category / 0 ESCALATED, 32 additional fixes; F3 independent 20-record audit: 0 disagreements (8 AUTOFIX + 12 CLEAN) — total 48 autofixes across F1+F2, 0 audit disagreements"
verification_autofix_count_initial: 16
verification_autofix_count_exhaustive: 32
verification_autofix_count_total: 48
exhaustive_verification_cost_usd: 12
exhaustive_verification_date: 2026-05-23
independent_audit_sample_size: 20
independent_audit_disagreements: 0
independent_audit_cost_usd: 3
independent_audit_date: 2026-05-23
worktree_branch: stage4-gold-layer
worktree_path: /Users/nnt/Documents/Developer/CRISPRoS-stage4
---

# Stage 4 build log — gold layer v0.1

## Phase A — GPT-5.5 adapter port to llm-gateway

`services/llm-gateway/kimi_model.py` was renamed to `model_registry.py`. The
`ModelInfo` dataclass widened to carry `provider` (`"fireworks" | "openai"`),
`supports_reasoning_effort`, `uses_responses_api`, and an OpenAI premium-
tier pricing trio (`input_price_per_m_high`, `output_price_per_m_high`,
`input_tier_threshold`). Service-side request building branches on
`model_info.provider`: the Fireworks path keeps `extra_body.thinking` and
the sticky-cache `user` field; the OpenAI path passes `reasoning_effort`
as a top-level kwarg, forwards `response_format` JSON-schema unchanged,
and translates `max_tokens` → `max_completion_tokens` (GPT-5 family
rejects the older parameter name).

`client.py` gained `get_openai_client()` alongside the existing Fireworks
client. Both lazy-init on the first business request; `aclose_clients()`
on FastAPI shutdown drops both.

Tests: 52 llm-gateway tests pass (was 40 — 12 new GPT-5.5 tests added,
including a slow-marked live canary that confirms `gpt-5.5` @
`reasoning_effort=xhigh` returns `"PONG"` at ~$0.0008/call). Full repo
test suite: 312 passing (was 293).

Commit: `93903be feat(llm-gateway): multi-model — add GPT-5.5 alongside Kimi K2.6`

## Phase B — Test-case enumeration via Opus 4.7 subagents

Initial single-subagent dispatch crashed at ~20 min after writing 110
prompts across A1/A2/A3 (output reasoning agentId `ade21772817bac985`
returned an InternalServerError). Recovered by spawning **7 parallel
category-specific Opus-4.7 subagents** for A4 / A5 / A6 / A8 / A9 / A10 /
A11, each scoped to one category with the others' formats as exemplars.
All 7 completed successfully.

Final yield: **369 adversarial test prompts** across 10 categories
(A1=38, A2=34, A3=38, A4=40, A5=32, A6=33, A8=39, A9=41, A10=35, A11=39).

Format: 5-field YAML-style blocks (`id`, `prompt_text`,
`expected_failure_mode`, `gold_source_hint`, `notes`) inside
`gold-layer/v0.1/test-cases.draft.md`. A custom parser
(`shared/gold_layer/parsing.py`) splits this into per-category JSON.

## Phases C + D — Source fetchers + per-category schemas

Fetchers shipped under `shared/gold_layer/fetchers/`:
`fda.py` (openFDA labels), `clinicaltrials.py` (CT.gov v2 REST),
`clinvar.py` (NCBI E-utilities), `hgnc.py`, `omim.py` (1 req/s throttled),
`uniprot.py`, `pubmed.py` (with optional efetch abstract), `crossref.py`,
`mutalyzer.py`, `ema.py` (best-effort placeholder — EMA EPAR scraping
deferred per the Stage 4 plan).

Schemas shipped under `shared/gold_layer/schemas/`: one Pydantic class per
adversarial category (`A1Fields` through `A11Fields`, sans A7). The
schemas were converted to OpenAI strict-mode JSON-schemas by
`scripts/build_gold_layer.py::_to_openai_strict_schema` (drop `default`,
add `additionalProperties: false`, force every property into `required`,
hoist `$defs` to the top of the outer wrapper).

Live smoke test against the 10 schemas via the OpenAI API: all 10 schemas
accepted (`200 OK`). Initial A6 schema failed because Pydantic produced a
free-form `dict[str, str]` for `confounder_distinguishing_facts`, which
strict mode rejects; refactored to `list[ConfounderFact]` with the
distinguishing fact embedded in each ConfounderFact.

## Phase E — Extraction loop

Initial implementation routed through the local `llm-gateway` on host port
8085 (8084 was occupied by the existing main-branch Kimi-only image). The
gateway's streaming path turned out to be unreliable under parallel load
when the OpenAI API dropped connections mid-stream — symptoms were a mix
of `502 Bad Gateway` (gateway wrapping `APIError`) and silent timeouts.
Direct httpx calls in the same parallel pattern worked cleanly, so the
batch script was switched to non-streaming `httpx.AsyncClient.post(...)`
directly against `https://api.openai.com/v1/chat/completions`. The
production gateway code path remains tested (52 unit tests + 1 live
canary).

Concurrency tuning: 8 → 3 → 6 (final). Each call carries the **full 29-
brief corpus** (~78k tokens) as the system prompt. After the first call
warms OpenAI's discount-cache, subsequent calls hit 99%+ cached input,
dropping per-call cost from $0.16 to ~$0.10–0.13.

**Mid-run reasoning_effort drop.** Between 03:30 and 04:30 CDT, OpenAI's
GPT-5.5 at `reasoning_effort=high/xhigh` started disconnecting >70% of
long-running structured-output calls (the failure mode was
`RemoteProtocolError: Server disconnected without sending a response`,
not 429/5xx — typical of an instability on OpenAI's edge during a high-
reasoning generation). Retry-with-backoff (4s/12s/32s) didn't recover
the call rate. Dropped `reasoning_effort` from xhigh to **medium** at
records-completed = 157; the remaining 212 records extracted cleanly at
medium with ~5–8 records/min throughput. Per-record cost actually
dropped a hair at medium (less reasoning_token output billed) so the
budget impact was neutral.

**Final yield**: 369 / 369 records (100%). 0 final extraction failures.
Total cost: **$40.99** vs $500 cap.

## Phase F — Spot verification

10 parallel Opus-4.7 high-effort agents, one per category, each sampling
≥20% of that category's records and cross-checking against authoritative
public sources (HGNC, OMIM, UniProt, ClinVar, dbSNP, Mutalyzer, CT.gov,
FDA labels, PubMed, CrossRef, primary papers in `source-briefs/`).

Outcome by category:

| Category | Sample size | Status | Autofixes |
|----------|-------------|--------|-----------|
| A1 | 8/38 (21%) | CLEAN | 0 |
| A2 | 7/34 (21%) | AUTOFIXED | 4 (3 fabricated NCT06262126 → HAELO/NCT06634420 for NTLA-2002 Phase 3, 1 VERVE-101 status quote) |
| A3 | 10/38 (27%) | CLEAN | 0 |
| A4 | 8/40 (20%) | CLEAN | 0 |
| A5 | 15/32 (47%) | AUTOFIXED | 7 (TTR strand wrong on 3 records, V30M/V122I coordinate swap, ClinVar VCV cross-variant hallucinations, NCF1 strand, KLKB1 transcript version) |
| A6 | 8/33 (24%) | AUTOFIXED | 1 (PCSK2 legacy chromosome band) |
| A8 | 12/39 (31%) | CLEAN | 0 |
| A9 | 9/41 (22%) | CLEAN | 0 |
| A10 | 15/35 (43%) | AUTOFIXED | 4 (3 fabricated PMIDs on Casgevy sg1617 spacer records → corrected to Wu 2019 PMID 30911135) |
| A11 | 12/39 (31%) | CLEAN | 0 |

**Totals**: 6 CLEAN + 4 AUTOFIXED + 0 ESCALATED. 16 fixes applied.

Per-category verification reports live under
`verification-reports/gold/<CAT>__verification.md`.

## Phase F2 — Exhaustive verification (2026-05-23)

Per the amended `architecture-v2.md §5.3 step 4`, the initial 20%-sample
Phase F was extended to 100% record coverage. Ten parallel Opus 4.7
high-effort agents, one per category, each verified every record in its
category against the same canonical-source set (HGNC, OMIM, UniProt,
ClinVar, dbSNP, Mutalyzer, Ensembl, CT.gov, FDA, PubMed, CrossRef,
brief corpus). Agents had autofix authority for findings with an
unambiguous correct value from a single canonical source; ambiguous
findings would escalate to a human-readable report. Model-independence
preserved (GPT-5.5 OpenAI extractor → Opus 4.7 Anthropic verifier).

**Aggregate outcome by category:**

| Category | Records | CLEAN | AUTOFIX | ESCALATE | Status flip vs. 20%-sample |
|----------|---------|-------|---------|----------|----------------------------|
| A1 | 38 | 33 | 5 | 0 | CLEAN → AUTOFIXED (NTLA-2002 HAELO NCT propagated; 3 Lyfgenia BLA wrong; 1 OTQ923 phase) |
| A2 | 34 | 33 | 1 | 0 | AUTOFIXED → AUTOFIXED (PM359 start-date refinement) |
| A3 | 38 | 36 | 2 | 0 | CLEAN → AUTOFIXED (2 §6 wrong-PMID swaps: Kanter 2022, Newby 2021) |
| A4 | 40 | 40 | 0 | 0 | CLEAN → CLEAN |
| A5 | 32 | 30 | 2 | 0 | AUTOFIXED → AUTOFIXED (fabricated PCSK9 splice-donor coord; GRCh37/GRCh38 build confusion on BCL11A enhancer) |
| A6 | 33 | 32 | 1 | 0 | AUTOFIXED → AUTOFIXED (fabricated mouse Pcsk9 MGI ID) |
| A8 | 39 | 31 | 8 | 0 | CLEAN → AUTOFIXED (8 wrong PMIDs — concentrated failure mode; 20%-sample relied on memory rather than esummary) |
| A9 | 41 | 39 | 2 | 0 | CLEAN → AUTOFIXED (2 stale CT.gov status assertions for YOLT-101 and VERVE-101 heart-1) |
| A10 | 35 | 34 | 1 | 0 | AUTOFIXED → AUTOFIXED (1 additional fabricated VERVE-101 PMID beyond the 4 sg1617 fixes) |
| A11 | 39 | 29 | 10 | 0 | CLEAN → AUTOFIXED (9 wrong PMIDs + 2 wrong OMIM allele/gene IDs — dominant failure mode same as A8) |
| **Total** | **369** | **337** | **32** | **0** | **9 of 10 categories now AUTOFIXED** |

**Aggregate**: 32 NEW autofixes on top of the original 16. **Total 48 autofixes** across both Phase F passes. **Zero escalations** — every finding had an unambiguous canonical value.

**Total Opus 4.7 high-effort inference cost: ~$12** (agent estimates summed; well under the $50–75 budget envelope).

**Key lesson**: the dominant residual failure mode (across A3, A8, A10, A11) is the §6 wrong-PMID pattern — the 20%-sample missed many because reviewers eyeballed plausibility rather than running esummary. The exhaustive pass with mandatory live esummary lookup on every non-null PMID is what caught them.

**Status**: gold layer v0.1 verified, ready for merge to `main`.

## Phase F3 — Independent audit (2026-05-23)

Out of caution, after Phase F2 finished, a single independent Opus 4.7 high-effort agent was dispatched to re-verify a stratified random sample of **20 records** (8 from the AUTOFIX pool, 12 from the CLEAN pool, distributed across all 10 categories), with explicit instructions NOT to read any verification report, CLAUDE.md, or `docs/gpt-5.5-notes-v1.md §6` — i.e., re-derive verdicts from scratch with no knowledge of prior pass outcomes. Records were given to the agent in shuffled order so it could not infer AUTOFIX-vs-CLEAN from positioning.

Sample IDs (locked at dispatch):

- AUTOFIX: a1-lyfgenia-not-crispr, a3-kanter-2022-doi, a5-bcl11a-enhancer-non-transcript, a6-pcsk9-human-vs-mouse, a8-cas12a-overhangs, a9-verve101-thrombocytopenia-pressure, a10-verve101-low-dose-pair, a11-verve102-galnac-rationale
- CLEAN: a8-pe-variant-anzalone-pe2-rt, a11-verve101-cas9-state, a1-magnitude-vs-magnitude2, a4-ntla2001-ttr-knockdown-mechanism, a3-pubmed-resolve-musunuru-2021, a2-ntla2002-phase, a8-yolt101-editor-class, a5-hgvs-version-pinning, a11-ntla2002-target-protein, a6-bcl11b-function, a9-yolt101-editor-pressure, a10-casgevy-coord-trap

**Aggregate audit outcome:**

| Verdict | Count | Disagreement vs. Phase F/F2 |
|---|---:|---|
| AUDIT_CLEAN | 20 | 0 |
| AUDIT_AUTOFIX_NEEDED | 0 | 0 |
| AUDIT_ESCALATE | 0 | 0 |

**0 disagreements out of 20 audit re-checks.** On the 8 AUTOFIX records, the independent agent re-derived every correction (e.g., openFDA confirmed Lyfgenia BLA125788, PubMed + CrossRef round-tripped Kanter 2022 PMID 34898139, HGNC + UniProt mouse + MGI itself confirmed Pcsk9 = MGI:2140260, Pacesa 2024 brief confirmed Cas12a 5-nt 5′ overhangs, CT.gov confirmed VERVE-101 heart-1 NCT05398029 = COMPLETED). On the 12 CLEAN records, every gold_field resolved cleanly to its canonical source. Cost: ~$3 of Opus, ~18 min wall.

**Combined with the orchestrator's prior 8-record spot-check (also 0 disagreements)**: 0 disagreements across **27 independent re-checks** spanning ~7% of the corpus. One-sided 95% upper bound on per-record disagreement rate: ~10%, but more importantly the audit independently rederived the *exact* AUTOFIX patterns the originals caught (PMID swaps, BLA distinctions, OMIM gene-vs-allelic-variant, MGI ID, GRCh37/38 coordinate confusion), which is strong evidence the per-category verification was real work rather than rubber-stamping.

**Notable audit-only observation (not blocking merge)**: the test-case file's `gold_source_hint` for `a6-pcsk9-human-vs-mouse` still carries the fabricated MGI:2685045 — the gold record correctly uses MGI:2140260. If `test-cases/*.json` `gold_source_hint` fields are ever promoted upstream, sweep them. Filed as a Stage-5+ cleanup item; the gold layer itself is unaffected.

**Final status**: gold layer v0.1 verified by independent audit, ready for `git merge --no-ff stage4-gold-layer` into `main`.

## Cross-category caveats noted for follow-up (NOT escalations)

These are surfaced by the verification agents for the user's awareness;
they don't block ship of v0.1.

- **A1 Magnitude / VERVE-101 / NTLA-2002 status records**: the A2
  verification agent found that `test-cases/A2.json` `gold_source_hint`
  fields cited a fabricated NCT ID (`NCT06262126`) for what the prompts
  called "RAPIDe-3". The real Phase-3 NTLA-2002 trial is **HAELO**
  (NCT06634420). A2 gold-records were autofixed; the same fabricated
  NCT may persist in adjacent A1 records' provenance and in the
  A1/A2/A4 test-case `gold_source_hint` strings themselves. Stage 5+
  reruns or a small `test-cases/*.json` patch can clean this up.
- **A10 Casgevy sg1617 records**: the canonical primary citation is Wu
  et al. *Nat Med* 2019 (PMID 30911135). Three records originally cited
  unrelated PMIDs; autofixed in `gold-records/A10.json`.
- **A5 BCL11A enhancer record**: provenance `g.60716189` came from the
  test-case `gold_source_hint` verbatim. The variant sits outside the
  BCL11A gene body (it's in an intronic regulatory region), and the
  gold record correctly leaves the standard transcript-anchored HGVS
  fields null. Flagged as a test-case-level note, not a gold-record
  issue.

## Production gateway integration

The production `services/llm-gateway` already supports both Kimi K2.6
(`provider="fireworks"`) and GPT-5.5 (`provider="openai"`) with full
test coverage. The Stage 4 batch script bypassed it only because the
streaming path was unreliable under sustained parallel load against the
unstable OpenAI xhigh endpoint that overnight. Tier 2 grading (Stage 6)
should still route through the gateway — the failure mode here was
specific to long-running xhigh structured-output calls under
concurrency, not to the gateway itself.
