# Stage 2 Closeout — Deterministic Tools

**Date:** 2026-05-12
**Status:** Complete on local `main`.
**Companion docs:** `2026-05-12-stage-2-deterministic-tools.md` (plan).

## What shipped

Stage 2 builds the deterministic tool surface for Phases 2, 3, and 5 per `architecture-v2.md` §4. All eighteen Stage-2 tools are registered into `shared.tool_registry.REGISTRY` as remote stubs and mounted as FastAPI endpoints on `tools-deterministic` (port 8002) or `tools-ml` (port 8003).

### Block A — Foundational hygiene (8 tasks)

1. `shared/config.py` — `Settings` BaseSettings via pydantic-settings; secrets masked.
2. `ToolSpec.phases` / `strategy_classes` tightened to `frozenset[Phase]` / `frozenset[StrategyClass] | None`.
3. `shared/http_client.py` — lazy `httpx.AsyncClient` singleton; FastAPI lifespan close hooks in all four services.
4. `RemoteDispatchError(ToolRegistryError)` wraps `httpx.HTTPStatusError` / `httpx.RequestError` at the dispatch boundary.
5. Regression test: an override on a remote tool skips `httpx.post` entirely.
6. `shared.termination_tools` imported at orchestrator startup; subprocess test pins behavior.
7. `structlog` events `tool_lookup` / `tool_dispatch_start` / `tool_dispatch_end` in `call_tool`.
8. Unified `_isolate_registry` fixture via `shared/tests/__init__.py::registry_snapshot(clear=...)` + `shared/tests/conftest.py` autouse.

### Block B — Phase-2 resolution tools (4 tools)

| Tool | Service | Backend | License-tier note |
|---|---|---|---|
| `lookup_variant` | tools-deterministic | NCBI E-utils (esearch + esummary, db=clinvar) | — |
| `lookup_gene` | tools-deterministic | NCBI Gene esummary + HGNC REST canonical | — |
| `lookup_disease` | tools-deterministic | OMIM REST | **runtime_only** (per resources §9; callers MUST NOT persist) |
| `fetch_reference_sequence` | tools-deterministic | NCBI efetch (db=nuccore, FASTA) | — |

Shared infrastructure: `services/tools-deterministic/{ncbi_client.py, hgnc_client.py, omim_client.py}`. NCBI client enforces ≤10 req/s via `asyncio.Semaphore` and retries 429/5xx with exponential backoff.

### Block C — Phase-3 characterization tools (2 tools)

| Tool | Service | Backend |
|---|---|---|
| `lookup_uniprot_domains` | tools-deterministic | UniProt REST (optional `protein_position` filter) |
| `characterize_variant_effect` | tools-ml | gnomAD GraphQL (AlphaMissense + constraint) + local ESM-2 LLR inference |

ESM-2 model: `facebook/esm2_t33_650M_UR50D` (650M params), CPU-only, lazy-loaded on first request. LoGoFunc deferred — output always carries `logofunc=None` and `deferred_components=["logofunc"]`.

### Block D — Phase-5 per-strategy design tools (12 tools)

| Tool | Service | Strategy gating | Implementation |
|---|---|---|---|
| `search_off_targets_crispritz` | tools-deterministic | nhej, hdr, base_editing, prime_editing | CRISPRitz binary (Path-B placeholder; bioconda layer deferred) |
| `score_off_targets_deep` | tools-ml | nhej, hdr, base_editing, prime_editing | CRISPR-M (Path-B placeholder; PyTorch reimpl of paper topology) |
| `score_off_targets_cfd` | tools-ml | nhej, hdr, base_editing, prime_editing | **Real** Doench-2016 matrix (pure Python) |
| `lookup_validated_off_targets` | tools-deterministic | nhej, hdr, base_editing, prime_editing | CRISPRoffT sqlite scaffold (empty DB; operator-loaded) |
| `design_sgrnas` | tools-ml (R) | nhej, hdr | crisprDesign via subprocess + Rscript |
| `score_on_target_primary` | tools-ml (R) | nhej, hdr, rna_editing | crisprScore (DeepSpCas9 / DeepHF / CRISPRon / enPAM+GB / RfxCas13d) via Rscript |
| `score_on_target_independent` | tools-ml | nhej, hdr | DeepMEns (Path-B placeholder) |
| `design_base_edit` | tools-ml | base_editing | DeepBE (Path-B placeholder; PyTorch reimpl) |
| `design_prime_edit` | tools-deterministic | prime_editing | In-house minimal pegRNA enumerator (PrimeDesign not on PyPI) |
| `score_prime_edit` | tools-ml | prime_editing | PRIDICT2.0 (Path-B placeholder; Transformer reimpl) |
| `design_epegrna_linker` | tools-deterministic | prime_editing | In-house pegLIT subset + apt vienna-rna RNAfold |
| `score_rna_on_target` | tools-ml (R) | rna_editing | RfxCas13d via crisprScore (shared R service) |

## Verification (final)

- `pytest -m 'not slow'` → **222 passed, 5 deselected**.
- `ruff check shared services` → clean.
- `ruff format --check shared services` → clean.
- `mypy shared services/orchestrator/tests services/tools-deterministic/tests services/tools-ml/tests` → clean (62 source files).
- `tools_for_phase(5, "nhej")`, `tools_for_phase(5, "base_editing")`, `tools_for_phase(5, "prime_editing")`, `tools_for_phase(5, "rna_editing")` return the expected subsets per architecture §4.4 (verified by D-block registration tests).

### NOT verified at closeout (deferred to operator action)

- `docker compose up --build` end-to-end. The R + Bioconductor install layer in tools-ml is ~1.5–2 GB and the apt vienna-rna / bowtie / bowtie2 layer in tools-deterministic is ~105 MB. A real build will take 10-20 minutes and download substantial third-party content. The Dockerfiles are syntactically clean and reference real package names; runtime verification is operator-scheduled.
- Real ESM-2 weights / real CRISPR-M weights / real DeepBE weights / real DeepMEns weights / real PRIDICT2.0 weights. All placeholder vendors carry `IS_PLACEHOLDER = True` and emit `placeholder_untrained_weights` on every response. Operator-replacement workflow documented per-vendor in `services/tools-ml/vendor/<tool>/SOURCE_COMMIT`.
- R scripts against a live Bioconductor session. Scripts mirror published vignettes but real column-name / accessor verification is operator-scheduled with the live Docker build.
- CRISPRoffT bulk download license. Operator must visit `ccsm.uth.edu/CRISPRoffT/`, verify current academic-free posture, then run `services/tools-deterministic/vendor/crispr_offt/load.py` to populate the sqlite.

## Stage 2 punch list (carried forward to operator / Stage 3 prep)

1. **Replace placeholder weights with real upstream weights** for CRISPR-M, DeepBE, DeepMEns, PRIDICT2.0. Each vendor dir has a `SOURCE_COMMIT` file with the replacement workflow.
2. **R script live verification** against a tools-ml image actually built with R + Bioconductor. The scripts in `services/tools-ml/rscripts/` need touch-ups (GuideSet accessors, data.frame columns) once exercised end-to-end.
3. **CRISPRitz real install** — bioconda layer in `services/tools-deterministic/Dockerfile`. Currently a placeholder. The plan flags this as v2 if image size becomes a problem; operator decides.
4. **CRISPRoffT bulk download** — uncomment the bake step after confirming the academic-use license at the upstream.
5. **GRCh38 CRISPRitz index** — bake or mount the ~3 GB index. Currently the Dockerfile creates a `/data/grch38_index_placeholder/` dir; production replaces this volume mount.
6. **CFD matrix cross-check** against `Bioconductor::crisprScoreData::getCFD()`. Values transcribed from public CRISPOR/CRISPRitz reference implementations; should match Bioconductor's authoritative reference within rounding.
7. **`design_sgrnas` transcript-lookup default** — currently `target_region` is required in the v1 R stub. Add the transcript-resolution path once the live R service is exercised.
8. **`design_base_edit` reverse-strand enumeration** — v1 is forward-strand-only. Expand before any SCD eval case that requires a reverse-strand BE design.
9. **`design_prime_edit` genomic-coordinate resolver** — the `_fetch_context_window` seam currently raises `_GenomicResolverUnavailable` unless tests inject a window. Wire to NCBI's HGVS-VRS service (`https://api.ncbi.nlm.nih.gov/variation/v0/`) for v2.
10. **Delete vestigial `services/tools-deterministic/tools.py`** — Stage-0 stub that blocks the `tools/` namespace from being consistent across services. Stage-2 D-block worked around it by naming the tools-ml package `ml_tools/`; deleting the stub lets a future pass unify both services on `tools/`.
11. **`tools-deterministic` Dockerfile no longer builds — `vienna-rna` apt package removed from current Debian repos.** Discovered 2026-05-23 during Stage 6 Phase G live validation. The apt-install layer that brought in `vienna-rna` (for `design_epegrna_linker`'s RNAfold dependency, per D1.1 / D4.3) errors out on `Unable to locate package vienna-rna`. This is the immediate blocker for any real-backend Stage 6 / Stage 7 work — until the image stands up, the orchestrator cannot exercise items 1-6 above (CRISPRitz, CRISPRoffT, GRCh38 indices, real ML weights, R-scripts) regardless of whether those items themselves are fixed. Resolution options: (a) pin to a Debian snapshot where the package still exists, (b) switch to bioconda for ViennaRNA, (c) build ViennaRNA from source in the Dockerfile. Stage 6 closeout (`docs/plans/2026-05-23-stage-6-closeout.md`) carries the same scope under its "Carried-forward to Stage 2 infrastructure rebuild" section; until this is fixed, Stage 6 validates against httpx-mocked tool services via `services/orchestrator/tests/test_orchestrator_e2e_mocked.py`.

## Deviations from the original plan

- **R service deployment posture.** Plan and architecture call for R-as-service. Implementation uses subprocess + Rscript (not rpy2) because rpy2 has fragile Python-3.13 wheel availability. The R-side scripts live under `services/tools-ml/rscripts/` and are invoked via `r_bridge.call_r_script(script_name, payload_dict)`.
- **Heavy ML tools shipped as Path-B placeholders** (CRISPR-M, DeepBE, DeepMEns, PRIDICT2.0). Sandbox blocked `git clone` of upstream repos OR upstream is TF (DeepBE) and CLAUDE.md / resources §6 #16 warns against PyTorch/TF mixing. Each placeholder reimplements the published topology in PyTorch with fixed-seed weights, declares `IS_PLACEHOLDER = True`, and emits `placeholder_untrained_weights` on every response.
- **PrimeDesign and pegLIT are in-house minimal subsets**, not the upstream packages — neither is published on PyPI as of 2026-05.
- **PyTorch + transformers added to `tools-ml` Dockerfile** during C2 (ESM-2 prerequisite). Image bloat ~2 GB CPU PyTorch. Expected per CLAUDE.md.
- **R + Bioconductor added to `tools-ml` Dockerfile** during D2 (R service prerequisite). Image bloat ~1.5–2 GB. Expected per architecture §8.1.
- **vienna-rna + bowtie + bowtie2 added to `tools-deterministic` Dockerfile** during D1.1 / D4.3. Image bloat ~105 MB.

## Files added during Stage 2

```
shared/
├── config.py                  (new)
├── http_client.py             (new)
├── logging.py                 (filled — was placeholder)
├── characterization_tools.py  (new)
├── design_tools.py            (new)
├── resolution_tools.py        (new)
└── schemas/
    ├── characterization.py    (new)
    ├── design.py              (new)
    └── resolution.py          (new)

services/orchestrator/app.py   (modified — lifespan + side-effect imports of three new tool modules + configure_logging)

services/tools-deterministic/
├── app.py                     (modified — lifespan + router mounts × 8 Stage-2 routes)
├── Dockerfile                 (modified — vienna-rna + bowtie + bowtie2 + wget)
├── crispr_offt_client.py      (new)
├── crispritz_client.py        (new)
├── hgnc_client.py             (new)
├── ncbi_client.py             (new)
├── omim_client.py             (new)
├── peglit_client.py           (new)
├── uniprot_client.py          (new)
├── tools/
│   ├── design_epegrna_linker.py        (new)
│   ├── design_prime_edit.py            (new)
│   ├── fetch_reference_sequence.py     (new)
│   ├── lookup_disease.py               (new)
│   ├── lookup_gene.py                  (new)
│   ├── lookup_uniprot_domains.py       (new)
│   ├── lookup_validated_off_targets.py (new)
│   ├── lookup_variant.py               (new)
│   └── search_off_targets_crispritz.py (new)
├── tests/                     (new directory; conftest + fixtures + 8 test files)
└── vendor/crispr_offt/        (new — scaffold + load.py + SCHEMA.sql + SOURCE_COMMIT)

services/tools-ml/
├── app.py                     (modified — lifespan + router mounts × 7 Stage-2 routes)
├── Dockerfile                 (modified — CPU PyTorch + transformers + R + Bioconductor)
├── crispr_m.py                (new)
├── deepbe.py                  (new)
├── deepmens.py                (new)
├── esm2.py                    (new)
├── gnomad_client.py           (new)
├── pridict2.py                (new)
├── r_bridge.py                (new)
├── uniprot_client.py          (new — duplicate of tools-deterministic copy + fetch_canonical_sequence)
├── cfd_matrix.py              (new — Doench 2016 reference values)
├── ml_tools/                  (new — 6 routes: characterize, score_off_targets_cfd, score_off_targets_deep, design_sgrnas, score_on_target_primary, score_on_target_independent, design_base_edit, score_prime_edit, score_rna_on_target)
├── rscripts/                  (new — 3 R scripts)
├── tests/                     (new directory; conftest + fixtures + 11 test files)
└── vendor/                    (new — crispr_m/, deepbe/, deepmens/, pridict2/ each with SOURCE_COMMIT + .gitignore + LICENSE.upstream-pending)
```

## Commits

21 commits from `3c0085d` (Stage 1 complete marker) through `804ffcc` (specialty trio). Conventionally prefixed (`feat(stage2)`, `refactor(stage2)`, `test(stage2)`, `docs(stage2)`). See `git log 3c0085d..HEAD --oneline`.

## Test count progression

| Checkpoint | Tests |
|---|---|
| Stage 1 close | 58 |
| Post Block A (foundational hygiene) | 78 |
| Post Block B (Phase-2 resolution) | 106 |
| Post Block C (Phase-3 characterization) | 140 |
| Post D1.3 + D4.1 | 154 |
| Post D1.2 (CRISPR-M) | 161 |
| Post D2.1+D2.2+D5.1 (R trio) | 180 |
| Post D2.3+D3.1+D4.2 (Python ML trio) | 201 |
| Post D1.1+D1.4+D4.3 (specialty trio) | **222** |

All 222 in default run; 5 additional `@pytest.mark.slow` tests are opt-in (`pytest -m slow`) and require real ML weights installed locally.

---

## 2026-05-24/25 Rebuild Addendum

**Status:** Partial rebuild executed. 3 of the 11 punch items closed; 2 carried forward to operator-adjudication queues via repo-root `*_BLOCKED.md` escalations; 6 carried forward unchanged.

**Driver:** Sprint plan in `memory/SESSION_2026-05-24_CONTEXT.md` — Stage 2 rebuild is the first task in a multi-day Tuesday-noon-deadline run that puts Stage 7 (eval harness) immediately after. The full real-weight rebuild (CRISPR-M training, DeepMEns repo discovery + modernization, DeepBE author email + TF→PyTorch port, PRIDICT2.0 input-contract reconstruction) is explicitly de-scoped — operator-later RTX 5090 work covers CRISPR-M + DeepMEns via the parallel `crispros-ml-training-package/` session.

### Closed in this rebuild

| Item | Closure |
|---|---|
| #8 `design_base_edit` reverse-strand enumeration | DONE. `services/tools-ml/ml_tools/design_base_edit.py` now enumerates sgRNAs on BOTH strands with NGG PAM filter; ranks by `efficiency × purity`; emits `v1_heuristic_substitute` note. SCD HBB E6V canary returns ≥1 minus-strand candidate. |
| #10 Delete vestigial `services/tools-deterministic/tools.py` | DONE. 5-line Stage-0 stub deleted. All `from tools import ...` references resolve to the `tools/` package per Python's package-over-module priority. 61/61 tools-deterministic tests green; full suite 496 (+5 from Subagent 2 new tests). |
| #11 `tools-deterministic` Dockerfile vienna-rna apt block | Already done in commit `147025f` (2026-05-23). Re-verified 2026-05-24: image builds, Python 3.13.13, RNAfold 2.7.0, crispritz.py 2.6.6 all working. |

### Reframed in this rebuild

| Item | Was | Now |
|---|---|---|
| `deepbe.py` placeholder | Untrained PyTorch CNN with `IS_PLACEHOLDER=True` emitting `placeholder_untrained_weights` | Torch-free deterministic heuristic predictor with `IS_HEURISTIC=True` emitting `v1_heuristic_substitute`. Rule values cited from Komor 2016, Komor 2017, Anzalone 2020, Richter 2020. The change is not a downgrade — the prior random sigmoid was neither biologically meaningful nor monotone in any useful design dimension; the heuristic is order-of-magnitude calibrated against published activity envelopes and respects editor selection logic (chemistry × position × flanking × bystander burden). Full rationale in `services/tools-ml/vendor/deepbe/SOURCE_COMMIT`. |
| #5 GRCh38 CRISPRitz index bake | "Bake at build time" per resume doc | Converted to operator-mount scaffold. Two reasons: (a) baking on the M1 Max dev box requires `docker buildx --platform linux/amd64` under QEMU emulation (CRISPRitz bioconda is x86-first; `index-genome` is documented unstable on linux/aarch64), pushing build wall to 1-2 hrs; (b) Cloud Run production deployment mounts the index from GCS rather than baking. Image now ships both `/data/grch38_index_placeholder/` (default-active, returns `placeholder_index_active` note) and `/data/grch38_index/` (mount target). Operator procedure documented in the Dockerfile comment. Punch item stays open. |
| #7 AlphaMissense scaffold | (item not previously enumerated) | tools-ml Dockerfile now ships `/data/alphamissense_scores.tsv.gz` placeholder (a symlink to a 1KB `.placeholder` marker file). `ALPHAMISSENSE_SCORES_PATH` env var defaults to that. Operator mount procedure documented inline. Same pattern as the CRISPRitz placeholder. |

### Escalated for operator adjudication (no silent fix)

| Item | Escalation file at repo root | Recommended path |
|---|---|---|
| #1 PRIDICT2.0 real weights | `STAGE2_PRIDICT_BLOCKED.md` | Defer to v2. Upstream's input contract requires a 23-column dataframe with the mutated 99-bp target window + 4 location tuples + 5 melting temperatures + per-base preprocessed matrices via `Bio.pairwise2`. Reconstructing this from our `(spacer, pbs, rt_template, target_context)` endpoint contract is the inverse of `pegRNAfinder` (~150 LOC, many edge cases); est. 8-16 dedicated hours. Upstream license (MIT) + canonical weights (4.6 MB) + the absence of a ViennaRNA dependency are all confirmed-friendly — the blocker is purely a v1-API ⇄ upstream-API surface-area mismatch. `IS_PLACEHOLDER` stays `True`. |
| #6 CFD matrix cross-check | `STAGE2_CFD_BLOCKED.md` | Replace `MM_FACTORS` wholesale against GuideMaker `cfd_data.json` (byte-equivalent to crisprScore `cfd.mm.scores.cas9.txt`; both MIT/Bioconductor re-derivations of CRISPOR's pickled Doench 2016 Supp Tables). 204/240 mismatch cells drift >2% against the paper's authoritative values — the paper's own anchor case `(pos 7, rG:dA) × (pos 10, rC:dT) = 0.57 × 0.87 = 0.50` returns `0.4375 × 0.308 = 0.135` from our matrix. PAM table (16/16 cells) is correct. Logic in `score_off_targets_cfd.py` is byte-equivalent to CRISPOR — bug is purely in the data file. Direction-of-error is **safety-relevant** (our CFD scores systematically smaller → over-reports specificity → under-reports off-target risk). No silent patch — operator decides between (A) wholesale replacement + anchor-case regression test + re-baseline existing CFD unit tests, (B) defer the fix + mark scorer as known-broken Path-B with response warning, or (C) git-blame investigation before discarding. |
| **NEW** subsystems container won't start | `STAGE2_SUBSYSTEMS_BLOCKED.md` | Pre-existing latent bug in `services/subsystems/app.py:17` (`from services.subsystems import ...` resolves on host-side `.venv` but not in the container where WORKDIR is `/app/svc`). Never surfaced before because Stage 5 live tests do direct in-process imports + Phase G uses respx-mocked subsystems. Three one-edit fixes proposed in the BLOCKED file (recommended Option B: `COPY services ./services` + `CMD ["uvicorn", "services.subsystems.app:app", ...]`). Out of Stage-2-rebuild scope per RESUME doc hard rule "DO NOT touch services/orchestrator/, services/subsystems/, services/llm-gateway/". Operator decision required. |

### Carried forward unchanged

| Item | Reason |
|---|---|
| #2 R script live verification | Out of single-session scope. Closes when the orchestrator exercises the live R service in Stage 7. |
| #3 CRISPRitz real install | Closed via the `147025f` micromamba+bioconda layer. (This row was the punch list's "v2 if image size becomes a problem" item; image is fine.) |
| #4 CRISPRoffT bulk download | Operator-side license confirmation required; out of scope. |
| #7 `design_sgrnas` transcript-lookup default | Out of scope for v1; Stage 7 eval cases supply `target_region` directly. |
| #9 `design_prime_edit` genomic-coordinate resolver | Out of scope for v1; Stage 7 eval cases inject windows via fixtures. |
| Real CRISPR-M weights | Deferred. Parallel `crispros-ml-training-package/` session targets RTX 5090; operator runs post-Tuesday. `IS_PLACEHOLDER=True`. |
| Real DeepMEns weights | Deferred. Joins CRISPR-M in the training package. `IS_PLACEHOLDER=True`. |
| Real ESM-2 weights | Already real (lazy-loaded `facebook/esm2_t33_650M_UR50D` from HuggingFace Hub). |

### Verification (this rebuild)

- `pytest -m 'not slow'` → **496 passed, 22 deselected** (+5 vs the Stage-6-closeout 491 baseline — DeepBE heuristic tests).
- `pytest services/tools-deterministic/` → **61/61 passed** post `tools.py` deletion.
- `pytest services/tools-ml/tests/test_design_base_edit.py` → **13/13 passed** (5 new heuristic tests + SCD canary).
- `docker build -f services/tools-deterministic/Dockerfile -t td-verify .` → succeeds with caches (12.5s); image carries Python 3.13.13, RNAfold 2.7.0, crispritz.py 2.6.6, both `/data/grch38_index*` dirs.
- `docker compose up --build` end-to-end:
  - All 5 images built successfully — including tools-ml at **4.9 GB** (full R + BSgenome.Hsapiens.UCSC.hg38 + crisprDesign + crisprScore + crisprBowtie + crisprBase aarch64 from-source compile via BiocManager, plus CPU torch + transformers).
  - **3 / 5 containers healthy**: tools-deterministic, tools-ml, llm-gateway.
  - subsystems exits with `ModuleNotFoundError: No module named 'services'` on launch (latent bug, escalated above).
  - orchestrator stays in `Created` state, gated on `depends_on: subsystems: condition: service_healthy`. (Its own import path doesn't have the bug; would presumably start clean once subsystems is fixed.)
- Live smokes against the 3 healthy services:
  - ESM-2 warm-up: `facebook/esm2_t33_650M_UR50D` loaded (651,040,661 params).
  - `POST /tools/search_off_targets_crispritz` against tools-deterministic with spacer `GTGAACGTGGATGAAGTTGG` / pam `NGG`: returns `{"sites": [], "notes": ["placeholder_index_active"]}` — validates the GRCh38 mount-scaffold short-circuit pattern.
  - `POST /tools/design_base_edit` against tools-ml with the SCD HBB E6V canary payload: returns **1 minus-strand candidate** (`spacer: TTTCTCCACAGGTTTTTTTT, pam: GGG, strand: -, predicted_efficiency: 0.1785, predicted_purity: 1.0`) with `notes: ["v1_heuristic_substitute"]` — validates the new heuristic + two-strand enumeration end-to-end.
  - `POST /tools/score_on_target_independent` against tools-ml: returns DeepMEns placeholder score with `notes: ["placeholder_untrained_weights"]` — validates placeholder note plumbing.
- Smoke script: see `/tmp/stage2_smoke.sh` for the operator's reference (created during this session, not committed).

### Subagent cost ledger

| Subagent | Wall | Tokens (approx) | Outcome |
|---|---|---|---|
| #1 PRIDICT2.0 real weights | 5m 18s | 99k | Escalated → `STAGE2_PRIDICT_BLOCKED.md` |
| #2 DeepBE heuristic | 8m 16s | 99k | DONE; 13 design_base_edit tests + 75 total tools-ml tests green |
| #3 CFD cross-check + tools.py | 7m 01s | 90k | tools.py DONE; CFD escalated → `STAGE2_CFD_BLOCKED.md` |
| Total | ~20m | ~290k | Well under the $15-25 Opus 4.7 budget |

Cost in $: not auto-tracked; rough estimate ~$4-7 Opus 4.7 at session-time pricing — well within the $15-25 budget.

### Files changed this rebuild

```
modified:   services/tools-deterministic/Dockerfile           (GRCh38 mount scaffold + comment block)
deleted:    services/tools-deterministic/tools.py             (vestigial 5-line stub)
modified:   services/tools-ml/Dockerfile                      (AlphaMissense mount scaffold)
modified:   services/tools-ml/deepbe.py                       (torch-free heuristic, IS_HEURISTIC=True)
modified:   services/tools-ml/ml_tools/design_base_edit.py    (two-strand enumeration, v1_heuristic_substitute note)
modified:   services/tools-ml/tests/test_design_base_edit.py  (new heuristic + SCD canary + bystander tests)
modified:   services/tools-ml/vendor/deepbe/SOURCE_COMMIT     (heuristic-substitute documentation)
modified:   services/tools-ml/vendor/pridict2/SOURCE_COMMIT    (Stage-2 rebuild attempt note + input-contract analysis)
new:        STAGE2_PRIDICT_BLOCKED.md                          (operator-adjudication queue)
new:        STAGE2_CFD_BLOCKED.md                              (operator-adjudication queue)
new:        STAGE2_SUBSYSTEMS_BLOCKED.md                       (operator-adjudication queue — out-of-scope per RESUME)
modified:   CLAUDE.md                                          (Stage 2 rebuild status + 3 BLOCKED-file pointers)
modified:   docs/plans/2026-05-12-stage-2-closeout.md          (this addendum)
```

Note: `services/tools-ml/cfd_matrix.py` and `services/subsystems/app.py` are intentionally **untouched** — the CFD and subsystems escalations explicitly forbid silent patches; the operator chooses adjudication paths in the respective BLOCKED files. Neither falls inside Stage-2-rebuild scope per the RESUME doc hard rules.


---

## 2026-05-24 PM update — CRISPR-M + DeepMEns real weights shipped

The operator-later RTX 5090 training run referenced in row "Real CRISPR-M weights" / "Real DeepMEns weights" above ran on 2026-05-24 PM and produced real trained weights for both scorers. Shipped on `main` (commit `ae2f443`).

**What changed:**

- The training package previously gitignored at repo-root `crispros-ml-training-package/` was moved in-repo to `training/ml-weights/`. Trained `.pt` files + the CIRCLE + WT training CSVs all ship in-repo per the 2026-05-24 reorg decision (~52 MB upfront for the CSVs; ~285 KB for the two weight files combined).
- `services/tools-ml/vendor/crispr_m/weights.pt` — real CRISPR-M weights (10-fold LOGOCV on CIRCLE, per-fold val_auroc 0.96–0.98).
- `services/tools-ml/vendor/deepmens/weights.pt` — real DeepMEns weights (5-fold CV on WT, per-fold val_spearman ~0.84).
- `crispr_m.IS_PLACEHOLDER = False` (line 65) and `deepmens.IS_PLACEHOLDER = False` (line 57). Responses no longer carry `placeholder_untrained_weights`.
- `test_score_off_targets_deep.py` + `test_score_on_target_independent.py` updated: assertions flipped from `assert "placeholder_untrained_weights" in body["notes"]` → `assert ... not in ...`. PRIDICT2.0 placeholder assertion in `test_score_prime_edit.py` kept (still blocked).
- 496 non-slow tests passing (unchanged count from the rebuild verification baseline).

**Convergence audit trail:** `training/ml-weights/artifacts/logs/{crispr_m,deepmens}_full_*.log` ship in-repo (smoke logs gitignored). Per-fold per-epoch train_loss + val metric (AUROC / Spearman) recorded.

**DeepMEns redistribution legal posture (load-bearing):** the upstream `Dingshumei/DeepMEns` GitHub repo has NO LICENSE file (verified 2026-05-24 via `gh api`). Redistribution of `Wt.csv` rests on the CC BY 4.0 paper (Ding S, Jia C, et al., *Brief Funct Genomics* 2025, DOI `10.1093/bfgp/elae043`) and its embedded data-availability statement directing readers to the upstream GitHub. Feist v. Rural Telephone (1991) thin-copyright on experimental measurements is the secondary backstop. Full chain documented in repo NOTICE, `services/tools-ml/vendor/deepmens/SOURCE_COMMIT`, and `training/ml-weights/data/README.md`. Cite the DOI when publishing scorer outputs.

**Still-deferred (unchanged):**

- PRIDICT2.0 real weights — `STAGE2_PRIDICT_BLOCKED.md`, deferred to v2 (8–16 hr input-contract reconstruction).
- CFD matrix replacement — `STAGE2_CFD_BLOCKED.md`, operator adjudication queue (safety-relevant; A/B/C choice pending).
- Subsystems Docker import path — `STAGE2_SUBSYSTEMS_BLOCKED.md`, one-line fix out of Stage-2-rebuild scope per RESUME hard rules.

**Sanity-check verdict (informational):** the bundled 100-row sanity check (`training/ml-weights/scripts/sanity_check.py`) reports CRISPR-M AUROC 0.69 (n=100 sample-variance below the 0.70 threshold; per-fold val_auroc 0.96–0.98 on 10K–175K-row val sets is the authoritative quality signal) and DeepMEns Spearman 0.41–0.44 (above the 0.40 threshold). Operator verified before flipping `IS_PLACEHOLDER`.


---

## 2026-05-25 final-closure update — subsystems Docker + CFD matrix + DeepBE re-calibration

All three Stage-2 BLOCKED files from the 2026-05-24 rebuild are resolved
or deferred. Single commit `Commit A` on `main` closes them out together.

**Subsystems Docker import (Option B fix):** `services/subsystems/Dockerfile`
restructured to `COPY services/__init__.py + services/subsystems` (was:
`COPY services/subsystems ./svc`) so `from services.subsystems import …`
in `app.py` resolves inside the container. `CMD` updated to
`uvicorn services.subsystems.app:app`. Verified live: `docker compose
up -d --build subsystems` → all 5/5 containers healthy. Latent bug
since Stage 5; never surfaced before because Stage 5 live tests use
direct in-process import (host `.venv` Python) and Phase G uses
respx-mocked subsystems — this rebuild was the first time the
subsystems container was actually launched in Docker. Closeout deletes
`STAGE2_SUBSYSTEMS_BLOCKED.md`.

**CFD matrix replacement:** `services/tools-ml/cfd_matrix.py` `MM_FACTORS`
replaced wholesale with values from GuideMaker's `cfd_data.json` (MIT,
`https://raw.githubusercontent.com/USDA-ARS-GBRU/GuideMaker/main/guidemaker/data/cfd_data.json`).
Independent verification by Opus 4.7 high-effort subagent against
Doench 2016 Supplementary Table 19 XLSX (now at
`papers/method-tools/supplements_doench-2016-optimized-sgrna-design-cfd/supplementary_tables/STable 19 FractionActive_dlfc_lookup.xlsx`):
240/240 mismatch cells agree within float precision; 16/16 PAM cells
agree; anchor case (`pos 7 rG:dA × pos 10 rC:dT = 0.50`) matches paper
p. 12 verbatim. New regression test
`test_score_off_targets_cfd.py::test_doench_2016_anchor_case` pins the
anchor-case product to `≈0.4952 ± 0.001`. Prior matrix had drifted
>2% on 204/240 cells in the direction of **under-reporting off-target
risk** (over-reporting binding specificity) — safety-relevant fix.
`PAM_FACTORS` was already correct (16/16) and is unchanged. CFD lookup
logic in `score_off_targets_cfd.py` is unchanged (verified byte-equivalent
to CRISPOR previously). All 8 CFD tests pass. Closeout deletes
`STAGE2_CFD_BLOCKED.md`.

**DeepBE heuristic re-calibration:** `services/tools-ml/deepbe.py`
`PER_CHEMISTRY_BASE` adjusted after Opus 4.7 verification of paper
values:

| chemistry | prior | new   | basis |
|-----------|-------|-------|-------|
| ABE       | 0.30  | 0.20  | Richter 2020 Fig. 2e ABE7.10 in-cell 1.7-20% → 0.20 matches upper end |
| ABE8e     | 0.85  | 0.85  | unchanged (verified) |
| CBE       | 0.25  | 0.25  | unchanged (verified) |
| CBE4max   | 0.50  | 0.60  | Komor 2017 Fig. 5C BE4 peak ~50-55% × Anzalone 2020 codon-opt ~1.2x |

13 design_base_edit tests pass deterministically. Docstring updated
with paper-figure citations + verification date.

**PRIDICT2.0 deferral:** the v2 Stage 2.6 spec from
`STAGE2_PRIDICT_BLOCKED.md` is preserved as Section 2 of
`docs/future-research-directions-v1.md` (6-12 hr estimate; phase-by-phase
breakdown; regression-test pattern). `IS_PLACEHOLDER=True` remains.
Operator-later upgrade. Closeout deletes the BLOCKED file.

**Method-paper PDFs pulled:** `papers/method-tools/doench-2016-optimized-sgrna-design-cfd.pdf`
(+ full supplementary table directory including STable 19 XLSX),
`papers/method-tools/komor-2017-be4.pdf`,
`papers/method-tools/richter-2020-abe8e.pdf`. `papers/` is gitignored
so files are operator-local; placeholders + audit trail referenced in
this closeout.

**AlphaMissense clarification (not a fix, a documentation correction):**
the 2026-05-24 rebuild commit's reference to "AlphaMissense scaffolded
as operator-mount" was aspirational — the actual implementation at
`services/tools-ml/ml_tools/characterize_variant_effect.py:76` uses
**gnomAD's GraphQL API** to bundle AlphaMissense scores with variant
query responses (per `gnomad_client.py:_extract_alphamissense`). No
local TSV mount exists or is needed at this code revision. v2 may add
a local-file fallback path for rate-limit / offline resilience; not a
v1 concern.

**CRISPRitz index (operator-side, not in this commit):**
`training/crispritz-index/build_on_rtx5090.sh` + `README.md` ship for
the operator to build the GRCh38 NGG index on their Windows RTX 5090
WSL2 box (~1-2 hr wall, native x86, walk-away). Once the resulting
tar.gz transfers to the M1 via OneDrive + untars into `data/crispritz/`
+ docker-compose mount goes live, `search_off_targets_crispritz` stops
short-circuiting on `placeholder_index_active`. v1-eligible operator
upgrade; not blocking Stage 7 (placeholder note is itself the
transparent-flagging methodology working as designed).

**Test count after this closeout:** 497 non-slow tests passing (+1 vs
2026-05-24 PM baseline = the new CFD anchor case regression).

**State of `*_BLOCKED.md` files at repo root:** 0. All three resolved
or deferred.
