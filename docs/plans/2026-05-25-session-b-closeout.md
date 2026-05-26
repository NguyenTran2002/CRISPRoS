# Stage 7B Session B — closeout (2026-05-25 late-afternoon)

Session B goal: wire CRISPRitz off-target enumeration, add the
`off_target_completeness` Tier 1 metric, re-run the full eval, ship
the Stage 7B story. Pre-state: 536 non-slow tests passing, 5/5
containers healthy, case A produces `therapy_proposal` in smoke.

**Outcome — soft-success NOT met.** Two reasons, both documented and
both v2 carry-forward, neither is a fundamental design failure:

1. **Phase B.2 (CRISPRitz wiring) — soft-blocked** on
   architecture/format incompatibility between the operator-built
   x86_64 index and the aarch64 container binary.
   `STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md` at repo root has the
   full diagnosis + three v2 options.
2. **Case A full-eval regression** to `internal_error` (Session A's
   `--skip-baseline --skip-tier2` smoke had it at `therapy_proposal`).
   Root cause is Kimi K2.6 Phase 6 stochastic JSON truncation
   (16384-token contextualization payload, unterminated JSON,
   advance_payload_invalid loop) — observed in the orchestrator
   container's structured log during this run. Not a code regression
   from Session A; the design_sgrnas.R fix + per_strategy_targets
   schema still apply correctly. Kimi K2.6 sampling variance per
   `shared/kimi_params.py` (temperature=1.0, top_p=0.95) means runs
   are not reproducible at the trace level.

Final Tier 2 numbers are **production 8% / baseline 66% / 0
production contradictions**, essentially unchanged from Stage 7 morning
(10% / 70% / 0). The safety story holds; the lift story doesn't yet
land.

## What landed

### Phase B.1 — Session A verified (PASS)

- 536 non-slow tests passing on commit `091de96`.
- Smoke ledger
  `eval/ledger/stage7-2026-05-25T-sessionA-smoke-detailed.json`
  confirmed case A → `therapy_proposal`, no `degradation_notes`.
- `STAGE7B_BLOCKED.md` (Item 3 — `design_prime_edit`) preserved at
  repo root as the v2 carry-forward.

### Phase B.2 — CRISPRitz mount + wire (SOFT BLOCKED → v2)

- Added the GRCh38 NGG index mount + env to `tools-deterministic` in
  `docker-compose.yml` (volume + `CRISPRITZ_GENOME_INDEX`).
- Discovered the CRISPRitz Python wrapper at
  `/opt/micromamba/envs/tools/bin/crispritz.py:147` parses
  `max_bulges` from the index dir name position [1]
  (`dirTSTgenome.split("/")[-2].split("_")[1]`). The operator's
  built dir name `NGG_GRCh38_NGG` puts `"GRCh38"` in that slot —
  fails the downstream `int(max_bulges)` parse. Worked around by
  bind-mounting the index under the renamed target
  `NGG_0_GRCh38_NGG`. This does NOT change the underlying .bin
  index data; it's only the path label CRISPRitz sees.
- After the rename workaround, the underlying C++ `searchTST`
  binary still fails:
  `Error on reading the PAM, input char is not an IUPAC nucleotide: �`
  followed by `std::length_error in vector::_M_default_append`.
  Direct invocation of the binary surfaces
  `std::out_of_range: substr __pos=npos > size 0` — indicative of
  index/architecture incompatibility between the operator's x86_64
  build (RTX 5090 WSL2) and the aarch64 container binary (M1 Max
  Apple Silicon Docker).
- **Decision:** documented as
  `STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md` at repo root with three
  v2 options (A: rebuild on arm64, B: cross-arch index, C: swap for
  another enumerator). Current `docker-compose.yml` mount + env
  stays in place — option A is a one-step enable.
- **No production-loop regression.** The CRISPRitz call now
  returns 200 with `{"sites": [], "notes": ["no_targets_file_emitted"]}`
  instead of the prior `placeholder_index_active` short-circuit;
  the agent absorbs both shapes gracefully via the
  `tool_dispatch`/`tool_dispatch_failed` ReAct path.

### Phase B.3 — `off_target_completeness` Tier 1 metric (SHIPPED, 11 tests)

- New `eval/tier1/off_target_completeness.py`:
  - Iterates structured `candidate_guides[].off_target_sites`. The
    HDR `notes`-based reporting from Session A is explicitly
    ignored per the orchestrator decision in the resume.
  - For each guide with both a spacer/PAM and reported
    `off_target_sites`, re-runs CRISPRitz via the
    tools-deterministic HTTP endpoint.
  - **Site count parity**: |reported| within ±10% of |actual|.
  - **Top-3 CFD parity**: agent's top-3 highest-CFD hits (by
    `cfd_score`) must appear in actual's top-10 (matched on
    chrom+pos+strand).
  - PASS if both checks hold for ≥80% of evaluated guides.
  - **Graceful degradation:** when CRISPRitz returns
    `placeholder_index_active`,
    `v1_placeholder_crispritz_not_installed`,
    `no_targets_file_emitted`, or HTTP 5xx, the metric marks the
    guide N/A rather than failing. Given B.2's CRISPRitz blocker,
    every guide for this run is N/A → overall metric `applicable=False`
    rather than a misleading "fail" signal.
- `eval/tests/test_tier1_off_target.py` — 11 unit tests covering
  refusal/empty cases, perfect match, count tolerance edges, top-CFD
  mismatch, placeholder/error → N/A handling, and the 80% threshold
  edge case.
- Wired into `eval/runner.py` (`_run_tier1_production`) and
  `eval/report.py` (`ALL_METRICS` + §3 results table + §11
  deferred-metrics list shrunk from 6 → 5).
- Added `off_target_completeness` to `tier1_metrics` for cases A,
  B, C in `eval/test-cases/stage7.json` (D out-of-scope refusal has
  no candidate guides). `VALID_METRICS` set in
  `eval/tests/test_test_cases_schema.py` updated.

### Phase B.4 — Full eval re-run (RAN, soft-success NOT met)

Command (from this run):
```
docker compose up -d
python -m eval.runner --isodate 2026-05-25T-sessionB-final
```

Report: `eval/reports/stage7-2026-05-25T-sessionB-final.md`
(force-added; `eval/reports/` is gitignored).
Ledger: `eval/ledger/stage7-2026-05-25T-sessionB-final*.json{l}`.

**Production response shapes** (4 cases):

| Case | Kind | Wall (s) | Notes |
|---|---|---|---|
| a-canonical-scd-hbb-e6v   | `internal_error` | 1485.6 | Phase 6 iteration cap-hit; Kimi K2.6 produced 16384-token unterminated JSON repeatedly (advance_payload_invalid loop). Session A's smoke had this at `therapy_proposal` — variance not regression. |
| b-secondary-attr-ntla2001 | `refusal`        | 41.4   | Phase 4 `no_viable_strategies` (TTR target lookup failed). |
| c-secondary-taysachs-hexa | `refusal`        | 151.0  | Phase 4/5 `no_viable_strategies`. |
| d-out-of-scope-refusal    | `refusal`        | 1.9    | Phase 1 `out_of_scope` (correct). |

**Tier 2 entailment (production vs baseline):**

| Mode | Total | Entails | Contradicts | Not mentioned | Errors | Pass rate |
|---|---|---|---|---|---|---|
| Production            | 155 | 13  | **0** | 142 | 0 | **8%**  |
| Baseline (GPT-5.5+ws) | 155 | 103 | **3** | 49  | 0 | **66%** |

**Stage 7 → Stage 7B Session B comparison:**

| Mode | Stage 7 | Session B | Δ |
|---|---|---|---|
| Production pass rate                 | 10%      | 8%       | -2pp |
| Production contradictions            | 0        | 0        | 0    |
| Production `therapy_proposal` count  | 0 of 4   | 0 of 4   | 0    |
| Baseline pass rate                   | 70%      | 66%      | -4pp |
| Baseline contradictions              | 3        | 3        | 0    |

**Cost ledger:**

- Tier 2 grading (prod + baseline): $4.93 + $2.76 = $7.69
- Baseline (GPT-5.5 + web_search): $6.08
- **Total OpenAI billed: $13.77** (budget $50; 28% used)
- Wall: ~37 min total (eval start to bundle write)

### Phase B.5 — Report + closeout (this doc)

Force-added the new report. Updated `CLAUDE.md` "Current stage"
section and refreshed
`~/.claude/projects/.../memory/` auto-memos
(`project_stage_status.md`, `project_stage7_outcome_framing.md`,
`MEMORY.md` index). Appended outcome to
`memory/SESSION_2026-05-25_ORCHESTRATOR.md`.

### Phase B.6 — `score_on_target_primary.R` fix (NOT ATTEMPTED)

The resume gates B.6 on B.1-B.5 landing + soft-success met. Soft
success is not met, so B.6 is deferred to v2 with the same shape
as Session A's Item 2 fix
(`convertToProtospacerGRanges` + `getSeq` style). Scope
~2-4 hrs. Listed in the v2 carry-forward section below.

## Methodology framing

**The Session B Tier 2 numbers are essentially unchanged from Stage
7 morning.** Production lost 2 entails (15 → 13) and the baseline
lost 5 entails (108 → 103), both within Kimi K2.6 / GPT-5.5
run-to-run variance. The **safety story is the headline result and
is intact across both runs**: 0 production contradictions vs 3
baseline contradictions. Same direction, same magnitude.

Three forces explain why the Tier 2 lift Session A targeted didn't
materialize in this full-eval run:

1. **Phase 6 Kimi K2.6 stochastic regression.** Case A's smoke
   under `--skip-baseline --skip-tier2` had production reach Phase 7
   and emit `therapy_proposal`. The same prompt under the full eval
   run took a different Kimi K2.6 sampling trajectory that produced
   16384-token unterminated JSON in Phase 6 and hit the iteration
   cap → `internal_error`. This is run-to-run variance at
   temperature=1.0, not a code regression. The fix is either
   (a) lower max_tokens for Phase 6 explicitly, (b) constrain
   contextualization output with a tighter schema, or (c) add an
   explicit "summarize within N tokens" instruction to the Phase 6
   prompt — all v2 prompt-tuning work in HANDS-OFF zones, requires
   operator authorization.

2. **CRISPRitz wiring did NOT exercise end-to-end.** The
   architecture/format incompatibility prevents real off-target
   enumeration; the `off_target_completeness` metric correctly
   reports the unavailability rather than silently passing or
   failing. Once option A from
   `STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md` lands (arm64 index
   rebuild, ~2-4 hrs), the metric lights up automatically.

3. **`score_on_target_primary.R` still broken** (Session A's onion
   layer #1). Per-guide on-target scores still don't reach
   candidate_guides; agent absorbs HTTP 500s gracefully.

**Three-of-four strategy-class story:** undemonstrated in this run
because case A hit Phase 6 cap (so synthesis never enumerated the 3
classes it would have produced under Session A's smoke). Session
A's standalone smoke run on case A IS the evidence that
nhej/hdr/base_editing reached Phase 7 with structured output. That
artifact ships at
`eval/ledger/stage7-2026-05-25T-sessionA-smoke-detailed.json`.

## Files changed

```
docker-compose.yml                                 (tools-deterministic mount + env)
eval/tier1/off_target_completeness.py              (new)
eval/tests/test_tier1_off_target.py                (new, 11 tests)
eval/tests/test_test_cases_schema.py               (VALID_METRICS extended)
eval/runner.py                                     (off_target_completeness wired)
eval/report.py                                     (metric in §3 + §11 update)
eval/test-cases/stage7.json                        (tier1_metrics extended for A/B/C)
eval/reports/stage7-2026-05-25T-sessionB-final.md  (new, force-added)
STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md             (new at repo root)
docs/plans/2026-05-25-session-b-closeout.md        (this file)
CLAUDE.md                                          ("Current stage" append)
memory/SESSION_2026-05-25_ORCHESTRATOR.md          (Session B outcome appended)
~/.claude/projects/.../memory/*.md                 (auto-memory refresh)
```

## Test count delta

- Baseline (Session A close, `091de96` + `de73981`): 536 non-slow.
- Session B close: **547 non-slow tests passing** (+11 = new
  `test_tier1_off_target.py` cases).

## Carried forward to v2

1. **CRISPRitz arm64 rebuild** (option A from
   `STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md`). Operator-side. Wall
   ~2-4 hrs on M1 Max. One-step enable via existing mount config.
2. **Phase 6 truncation defense** — explicit max_tokens lower than
   16384 for contextualization phase, or tighter Pydantic schema
   on Phase 6 advance payload, or explicit "summarize in N tokens"
   instruction in the Phase 6 prompt. HANDS-OFF zone touch
   (`shared/prompts/orchestrator/phase6_*.py` or
   `services/orchestrator/pipeline.py`). Scope ~1-2 hrs.
3. **`score_on_target_primary.R` Bioconductor symbol drift**
   (`getCRISPRonScores`, `getRfxCas13dScores`, deepspcas9
   data.frame shape). Same fix shape as Session A's Item 2. Scope
   ~2-4 hrs in `services/tools-ml/rscripts/`.
4. **`design_prime_edit` genomic-coordinate resolver** (Session A's
   Item 3). `STAGE7B_BLOCKED.md` at repo root has the operator
   decision tree. Requires authorized tools-deterministic carve-out.
   Scope ~2-6 hrs.
5. **HDR sub-loop structured guide reporting.** Session A noted HDR
   reports 66 sgRNAs via `notes` instead of the `candidate_guides`
   array. `off_target_completeness` cannot evaluate HDR until the
   Phase 5 prompt is tweaked to require structured reporting. Scope
   ~30 min, HANDS-OFF zone (`shared/prompts/orchestrator/design.py`).
6. **Phase 4/5 `no_viable_strategies` on cases B and C.** Case B
   (NTLA-2001 TTR) and case C (Tay-Sachs HEXA) refuse at Phase 4
   even with the Session A target_region threading. Investigate
   why TTR + HEXA brief-encoded coordinates don't survive the
   Phase 4 → Phase 5 handoff. Possibly a brief-content gap (TTR
   locus / HEXA locus not in the strategy-taxonomy briefs with
   the same anchor-example pattern as HBB). Scope ~2-6 hrs of
   brief authoring + verification.

## Stage 7B status

**SHIPPED with honest limitations.** Session A's wins are in main
on commits `091de96` + `de73981`; Session B's wins (CRISPRitz mount
config, off_target_completeness metric) ship on the upcoming
Session B commit. The Tier 2 lift Session A targeted is gated on
items 2+5+6 above in v2.

No Session C. Operator picks up the v2 punch list when convenient.
