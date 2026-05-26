# Stage 2 Implementation Plan — Deterministic Tools

> **For Claude:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` to execute this plan task-by-task. Fresh implementer subagent per task; spec-compliance reviewer then code-quality reviewer between tasks; parent (this) agent runs `git commit` for accurate authorship.

**Goal:** Land the deterministic tool surface for Phases 2, 3, and 5 per `architecture-v2.md` §4. Stage 1's punch list (foundational hygiene) lands first.

**Architecture:** Each tool registers into `shared.tool_registry.REGISTRY` via `@register_tool(...)` and is dispatched through `shared.tool_wrapper.call_tool`. Tools that hit external APIs run as FastAPI endpoints in `tools-deterministic` (port 8002) and `tools-ml` (port 8003); the orchestrator's registry holds a remote stub (`endpoint_url=`) per tool. Local lookups stay in-process.

**Tech stack:** Python 3.13, FastAPI/Uvicorn, Pydantic v2, httpx async, pytest+pytest-asyncio+respx, pydantic-settings, structlog, ruff, mypy strict. R service (Bioconductor crisprScore) inside `tools-ml`. PyTorch CPU-only for ESM-2 / CRISPR-M / DeepBE / PRIDICT2.0.

---

## Decisions made in this plan (flag if you want me to revisit)

- **R service for on-target scoring** (arch §8.1 explicit, resources §6 #1). R + Bioconductor installed into `tools-ml` Dockerfile as a multi-stage layer alongside CPU PyTorch.
- **CRISPRitz packaged inside `tools-deterministic`** via conda env. Separate service deferred to v2 if image size becomes a problem.
- **No license-tier enforcement in the tool wrapper.** OMIM `runtime_only` posture documented per-tool in `tools-spec.md`; callers are responsible.
- **`characterize_variant_effect` v1 scope:** AlphaMissense + gnomAD constraint via gnomAD GraphQL (carries AM since v4), plus local ESM-2 inference. LoGoFunc deferred — facade returns `null` for `logofunc` field with a `deferred` reason. Tracked in `deferred-eval-extensions-v1.md`.

---

## Block A — Foundational hygiene (Stage 1 closeout punch list + config)

Eight tasks. These land before any real tool to keep the wrapper / registry surface clean.

### Task A1 — `shared/config.py` via pydantic-settings

**Files:** create `shared/config.py`, `shared/tests/test_config.py`. Modify `pyproject.toml` (add `pydantic-settings`).

**Acceptance criteria:**
- `Settings` BaseSettings reads from `.env` at repo root (or `os.environ`).
- Fields: `omim_api_key: SecretStr`, `omim_api_base_url: HttpUrl`, `ncbi_api_key: SecretStr`, `ncbi_tool: str`, `ncbi_email: str`, optional `fireworks_api_key`, `google_api_key`, `anthropic_api_key` (all `SecretStr | None = None`).
- Module exposes `get_settings()` returning a cached singleton (`@functools.lru_cache`).
- Test verifies env-var override and `.env` load, and that secrets are not printed by default `repr`.

### Task A2 — Tighten `ToolSpec.phases` and `strategy_classes`

**Files:** `shared/tool_registry.py`, `shared/tests/test_tool_registry.py`, `shared/tests/test_tools_for_phase.py`.

**Acceptance criteria:**
- `phases: frozenset[Phase]` (was `frozenset[int]`); `strategy_classes: frozenset[StrategyClass] | None` (was `frozenset[str] | None`).
- The `# type: ignore[arg-type]` workaround at `test_tools_for_phase.py:82` is removed and the call now fails at type-check time.
- Existing tests pass; new test confirms `@register_tool(phases=frozenset({8}))` raises at registration.
- `mypy shared services` clean.

### Task A3 — Shared `httpx.AsyncClient` + timeout + lifespan close

**Files:** create `shared/http_client.py`; modify `shared/tool_wrapper.py`; modify each FastAPI `app.py` under `services/`.

**Acceptance criteria:**
- Module-level lazy singleton `get_http_client()` returning a shared `httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))`. Timeout configurable via `Settings.http_timeout_seconds: float = 30.0`.
- `_dispatch` in `tool_wrapper.py` uses the singleton, not `async with AsyncClient()`.
- Each service's FastAPI lifespan context closes the client on shutdown.
- Test: pytest fixture monkeypatches the singleton; concurrent dispatches reuse the same client.

### Task A4 — `RemoteDispatchError` wrapper at HTTP boundary

**Files:** `shared/errors.py`, `shared/tool_wrapper.py`, `shared/tests/test_tool_wrapper.py`.

**Acceptance criteria:**
- New `RemoteDispatchError(ToolRegistryError)` with structured attrs: `tool_name`, `endpoint_url`, `status_code`, `body_excerpt`.
- `_dispatch` catches `httpx.HTTPStatusError` and `httpx.RequestError`, wraps with full context, raises `RemoteDispatchError`.
- Test: respx-mocked 503 surfaces as `RemoteDispatchError` with the right attrs (not raw httpx exception).

### Task A5 — Override-short-circuits-remote-dispatch regression test

**Files:** `shared/tests/test_tool_wrapper.py`.

**Acceptance criteria:**
- Register a tool with `endpoint_url=...`. Install respx mock that would raise on any `.post()`. Set an override on `session.overrides`. Call `call_tool`; assert override is returned and `.post()` was never invoked.

### Task A6 — Wire `import shared.termination_tools` into orchestrator startup

**Files:** `services/orchestrator/app.py` (or `__init__.py`); add an integration test under `services/orchestrator/tests/`.

**Acceptance criteria:**
- Importing the orchestrator package side-effects the termination registrations into `REGISTRY`.
- Test: in a fresh Python process (subprocess invocation in test), import the orchestrator and assert the six termination tools are present in `REGISTRY`.

### Task A7 — Structured logging in `call_tool`

**Files:** `shared/tool_wrapper.py`, `pyproject.toml` (add `structlog`).

**Decision:** implement (not defer). Log at `debug` level on lookup, dispatch-start, dispatch-end with fields `tool_name`, `session_id`, `phase`, `strategy_class`, `dispatch_kind`, `duration_ms`, `override_hit` (bool). No PII; no full args.

**Acceptance criteria:**
- structlog configured at orchestrator startup with a JSON renderer.
- `call_tool` emits the three events.
- Test: capture log output via `structlog.testing.capture_logs`, assert the expected events fire in order.

### Task A8 — Unify `_isolate_registry` into shared conftest

**Files:** create `shared/tests/conftest.py` (or repo-root `conftest.py` — pick whichever lets both `shared/tests/` and `services/orchestrator/tests/` pick it up). Remove duplicated fixtures from the three test files.

**Acceptance criteria:**
- Single `_isolate_registry` fixture exported, typed `Iterator[None]`, snapshots and restores `REGISTRY` around each test.
- All previously-passing tests still pass; total test count unchanged.

**Block A exit criterion:** `pytest -v && ruff check . && ruff format --check . && mypy shared services` all green. `docker compose up --build` still healthy.

---

## Block B — Phase 2 resolution tools (4 tools)

All four register as remote tools in the orchestrator and as FastAPI endpoints in `services/tools-deterministic`. Each has its own `shared/schemas/<tool>.py` input + output Pydantic model. Each has an integration test against the SCD eval case (HBB E6V at minimum).

NCBI calls go through a thin shared helper (`services/tools-deterministic/ncbi_client.py`) that auto-injects `api_key`, `tool=crispros`, `email=` from `Settings`, enforces ≤10 req/s via an asyncio semaphore, and retries with exponential backoff on 429/5xx.

### Task B1 — `lookup_variant` (ClinVar via E-utils)

**Endpoint:** `POST /tools/lookup_variant` on `tools-deterministic:8002`.

**Input:** `LookupVariantInput { query: str }` — accepts HGVS (`NM_000518.5:c.20A>T`), rsID, VCV ID, or freeform symbol+variant.

**Output:** `LookupVariantOutput { vcv_id, hgvs_canonical, gene_symbol, classification, review_status, last_evaluated, raw_clinvar_url }` — or list thereof if ambiguous (top 5).

**Implementation:** `esearch` against db=clinvar → `esummary` over result UIDs → parse VCV record. If no hits, return empty list (NOT a termination — termination is the orchestrator's call).

**Test:** SCD HBB E6V → resolves to a real ClinVar VCV. Use `respx` to mock the E-utils response from a captured fixture (commit the fixture JSON under `services/tools-deterministic/tests/fixtures/`).

### Task B2 — `lookup_gene` (NCBI Gene + HGNC canonical)

**Endpoint:** `POST /tools/lookup_gene`.

**Input:** `LookupGeneInput { query: str }` — alias, official symbol, or NCBI Gene ID.

**Output:** `LookupGeneOutput { ncbi_gene_id, hgnc_id, hgnc_symbol, aliases, description, chromosome, type_of_gene, mane_select_transcript }`.

**Implementation:** NCBI Gene esummary; cross-reference HGNC REST (`rest.genenames.org/fetch/symbol/<x>` or `/search/alias_symbol/<x>`). Prefer HGNC canonical symbol in the output.

**Test:** `BCL11A` → returns expected NCBI Gene ID, HGNC ID; `BCL11B` is NOT returned (paralog discipline). Fixtures committed.

### Task B3 — `lookup_disease` (OMIM)

**Endpoint:** `POST /tools/lookup_disease`.

**Input:** `LookupDiseaseInput { query: str }`.

**Output:** `LookupDiseaseOutput { mim_number, preferred_title, alternative_titles, gene_associations: [{gene_symbol, gene_mim, inheritance, phenotype_mim}], summary_excerpt }`. Note: `summary_excerpt` is a short string carved from OMIM's textSections (per OMIM use agreement; we do not redistribute bulk).

**Implementation:** OMIM REST `/entry/search?search=<query>&apiKey=<key>` then `/entry?mimNumber=<>&include=geneMap,textSectionList`. The handler must fail fast with a clear `MissingCredentialError` if `OMIM_API_KEY` is unset, pointing the caller at `https://omim.org/api`.

**Test:** "Sickle cell anemia" → MIM 603903 (HBB pheno) or 603902 (HBB locus). Fixture-mocked.

**Spec note:** Add a `tools-spec.md` entry that flags this tool's responses as `license_tier: runtime_only` — must not be persisted by callers.

### Task B4 — `fetch_reference_sequence` (NCBI E-utils efetch)

**Endpoint:** `POST /tools/fetch_reference_sequence`.

**Input:** `FetchReferenceSequenceInput { accession: str, start: int, end: int, strand: Literal["+", "-"] = "+" }`. Coordinates 1-based, inclusive, GRCh38.

**Output:** `FetchReferenceSequenceOutput { accession, start, end, strand, sequence: str, assembly: "GRCh38.p14" }`.

**Implementation:** efetch against `db=nuccore`, `rettype=fasta`, `seq_start`, `seq_stop`, `strand`. Validate length matches request. Cap at 100 kb per call (reject larger with a structured error).

**Test:** Fetch a 50 nt window around HBB rs334; assert the reference allele matches expected. Fixture-mocked.

**Block B exit criterion:** All four tools pass unit + fixture-mocked integration tests; one live-API smoke test per tool runs on demand (env-gated, not in default `pytest`). `tools-spec.md` updated. Orchestrator's `REGISTRY` includes all four as remote stubs.

---

## Block C — Phase 3 characterization tools (2 tools)

### Task C1 — `lookup_uniprot_domains`

**Endpoint:** `POST /tools/lookup_uniprot_domains` on `tools-deterministic`.

**Input:** `LookupUniprotDomainsInput { gene_symbol: str | None = None, uniprot_id: str | None = None, protein_position: int | None = None }` — exactly one of `gene_symbol`/`uniprot_id` required (validator).

**Output:** `LookupUniprotDomainsOutput { uniprot_id, recommended_name, length, domains: [{name, start, end, evidence}], features_at_position: [...] | None }`.

**Implementation:** UniProt REST `https://rest.uniprot.org/uniprotkb/search?query=gene:<x>+AND+organism_id:9606&format=json&fields=accession,protein_name,length,ft_domain,ft_region` or direct `/uniprotkb/<acc>.json`. Filter domains overlapping `protein_position` if provided.

**Test:** HBB protein → returns globin domain. Fixture-mocked.

### Task C2 — `characterize_variant_effect` (facade)

**Endpoint:** `POST /tools/characterize_variant_effect` on `tools-ml` (because it does ESM-2 inference).

**Input:** `CharacterizeVariantEffectInput { hgvs_p: str, transcript_id: str | None = None, gene_symbol: str }`.

**Output:** `CharacterizeVariantEffectOutput { alphamissense: AlphaMissenseScore | None, esm2: Esm2Score | None, logofunc: None, gnomad_constraint: GnomadConstraint | None, deferred_components: list[str], in_silico_caveat: str }`.

**Implementation:**
- AlphaMissense + gnomAD constraint via single gnomAD GraphQL call (`https://gnomad.broadinstitute.org/api`, dataset `gnomad_r4`).
- ESM-2 local: `facebook/esm2_t33_650M_UR50D`, CPU inference, returns wildtype-vs-variant log-likelihood ratio at the substitution site. Model loaded lazily on first request and pinned in memory.
- LoGoFunc field always `None` with `deferred_components=["logofunc"]`.
- `in_silico_caveat` is a fixed string from `architecture-v2.md` §4.4 framing.

**Sub-tasks:**
- C2a: `services/tools-ml/Dockerfile` adds CPU PyTorch (`pip install torch --index-url https://download.pytorch.org/whl/cpu`) and `transformers`. Document in CLAUDE.md if any further cross-platform notes emerge.
- C2b: gnomAD client (`services/tools-ml/gnomad_client.py`), respecting polite-pool ≤5 req/s.
- C2c: ESM-2 inference module (`services/tools-ml/esm2.py`), with a lazy `get_model()` and the LLR scoring function.
- C2d: facade endpoint composes the two; missing-data paths return `None` per-component, never raise.

**Test:** HBB E6V (`p.Glu7Val` on canonical numbering, or `p.E6V` legacy) → AlphaMissense + gnomAD return present; ESM-2 LLR is numeric. The expensive ESM-2 test is marked `@pytest.mark.slow` and excluded from default CI.

**Block C exit criterion:** `tools-ml` image builds on linux/amd64; smoke test against HBB E6V returns a populated structure with `logofunc=None` and `deferred_components=["logofunc"]`.

---

## Block D — Phase 5 per-strategy design tools (12 tools, 5 groups)

Order: off-target tools first (D1) because they're shared across DNA-editing strategies; then NHEJ/HDR (D2); then base editing (D3); then prime editing (D4); then RNA editing (D5). This order lets a strategy-class smoke test land as soon as one strategy completes end-to-end.

### Group D1 — Off-target search + scoring + empirical lookup

#### Task D1.1 — `search_off_targets_crispritz`

`tools-deterministic` adds CRISPRitz via conda in the Dockerfile. Endpoint accepts `{spacer, pam, max_mismatches, max_dna_bulges, max_rna_bulges}`; returns a list of off-target sites with `chrom, pos, strand, mismatches, dna_bulges, rna_bulges, sequence`. Reference index is staged at container build time from GRCh38.p14.

**Hard sub-decision flagged:** the GRCh38 index is ~3 GB. v1: bake into image (acceptable for `tools-deterministic` since other tools don't need their own large images). v2 alternative: mount from Cloud Storage.

#### Task D1.2 — `score_off_targets_deep` (CRISPR-M)

`tools-ml` adds CRISPR-M (PyTorch CPU). Endpoint accepts `{spacer, off_target_site}`, returns CRISPR-M score.

#### Task D1.3 — `score_off_targets_cfd`

Baseline CFD. Implemented directly in Python (no model load — CFD is a published scoring matrix) inside `tools-ml`. Endpoint accepts `{spacer, off_target_site}`, returns CFD score.

#### Task D1.4 — `lookup_validated_off_targets` (CRISPRoffT)

`tools-deterministic` adds a CRISPRoffT lookup client. The CRISPRoffT site exposes a search UI but no documented REST API; v1 approach: bulk-download the CRISPRoffT dump at container build time (per resources §6 #11) and query a local sqlite/parquet table. Endpoint accepts `{spacer, target_gene, cell_type | None}`, returns matching empirically-validated entries.

**Hard sub-decision flagged:** bulk download license is "academic-free posture" — verify at install. If the download terms forbid redistribution inside our image, switch to runtime HTTP scraping with caching (worse, but legally clean).

### Group D2 — NHEJ / HDR design

#### Task D2.1 — `design_sgrnas`

R service (Bioconductor crisprDesign + crisprBase) inside `tools-ml`. Multi-stage Dockerfile adds R + the Bioconductor packages alongside Python. Endpoint accepts `{gene_symbol, target_region | None, pam_pattern: "NGG" | "NNGRRT" | "TTTV", cas_variant}` and returns enumerated sgRNAs with `{spacer, pam, strand, chrom, start, end, target_context}`.

#### Task D2.2 — `score_on_target_primary`

R service (Bioconductor crisprScore — `getCrispRulerScores2`, `getDeepHFScores`, etc.). Endpoint accepts `{spacer, pam, target_context, cas_variant, scorer_choice}` and returns the named scorer's output.

#### Task D2.3 — `score_on_target_independent`

Python service in `tools-ml`. v1 implementation: DeepMEns (preferred) or CrnnCrispr. Endpoint mirrors D2.2 but uses the independent scorer. Disagreement with D2.2 is flagged at the orchestrator level (Phase 5), not here.

### Group D3 — Base editing

#### Task D3.1 — `design_base_edit` (DeepBE)

`tools-ml` Python service wrapping DeepBE. Endpoint accepts `{target_region, base_editor_chemistry, cas_nickase}` returns predicted edits + scores across the BE × Cas variant space.

### Group D4 — Prime editing

#### Task D4.1 — `design_prime_edit` (PrimeDesign)

`tools-deterministic` Python service (no model — PrimeDesign is rule-based). Endpoint accepts `{target_variant_hgvs, gene_symbol}`, returns candidate pegRNAs.

#### Task D4.2 — `score_prime_edit` (PRIDICT2.0)

`tools-ml` Python service. Endpoint accepts `{pegRNA}`, returns predicted editing efficiency.

#### Task D4.3 — `design_epegrna_linker` (pegLIT)

`tools-deterministic` Python service with ViennaRNA 2.5.x installed via conda. Endpoint accepts `{pegRNA_3prime_extension, scaffold}`, returns structured linker candidates.

### Group D5 — RNA editing

#### Task D5.1 — `score_rna_on_target` (RfxCas13d via crisprScore)

Reuses the R service from D2.2 (crisprScore bundles RfxCas13d). Endpoint accepts `{spacer, target_transcript_context}`, returns the RfxCas13d on-target score.

**Block D exit criterion:** All 12 Phase-5 tools registered as remote stubs in `REGISTRY` with correct `phases={5}` and `strategy_classes` per arch §4.4. Each tool has a fixture-mocked test that verifies schema conformance. End-to-end smoke test: phase-gated tool exposure check (`tools_for_phase(5, "nhej")` returns the NHEJ-applicable subset).

---

## Cross-cutting deliverables

- **`tools-spec.md` entries appended per tool** as each lands (per Stage 1 convention).
- **`shared/schemas/` grows** with input/output Pydantic models per tool. Group related schemas by phase (e.g., `shared/schemas/resolution.py`, `shared/schemas/characterization.py`, `shared/schemas/design.py`).
- **`services/tools-deterministic/main.py` and `services/tools-ml/main.py`** wire FastAPI routes for each new tool. Keep one file per tool under `services/<svc>/tools/`.
- **`shared/strategy_class.py`** — if not already there, define a `StrategyClass`→tool-name mapping used by D-block tests to validate gating.

## Definition of Done for Stage 2

Per `IMPLEMENTATION_PLAN-v1.md` Stage 2:

1. Each tool has a unit test that runs against a known input and produces the documented output.
2. The test set covers at minimum one variant from the SCD deep eval case (HBB E6V is the obvious anchor; BCL11A enhancer guides exercise D1/D2).
3. `docker compose up --build` brings all four services up healthy.
4. `pytest -v && ruff check . && ruff format --check . && mypy shared services` clean.
5. `tools-spec.md` lists all 18 tools (6 termination + 4 Phase 2 + 2 Phase 3 + 12 Phase 5).

## Stage 3 unblock checkpoint

At ~80% of Stage 2 (estimated: when Block C lands), pause and check with the user that the `papers/` corpus is complete. Stage 3 (source-brief authoring) blocks on paper acquisition.

## Out of scope

- Subsystem readers (Stage 5).
- Synthesis logic (Stage 6).
- Eval harness (Stage 7).
- LoGoFunc precomputed lookup (deferred — tracked in `deferred-eval-extensions-v1.md`).
- Selective wake-up / subsystem pre-filter (v2 per architecture §9).

---

## Execution checklist for the parent agent (me)

- [ ] Block A: A1 → A8 in order. A1 unblocks B1-B4; A2-A8 are independent and could in principle parallelize, but per the subagent-driven-development skill we dispatch sequentially.
- [ ] Block B: B1 → B2 → B3 → B4. Each tool one subagent. Parent-runs-commit per Stage 1 pattern.
- [ ] Block C: C1, then C2 (C2 broken into C2a-d, but executed as one task or four small ones depending on subagent feedback).
- [ ] Block D: D1 group → D2 → D3 → D4 → D5. Within each group, dispatch sequentially.
- [ ] After every block: parent reviews aggregate state, updates `tools-spec.md`, runs full test suite, commits.
- [ ] After Block C: parent pings user about paper acquisition for Stage 3.
- [ ] After Block D: dispatch a final code-reviewer subagent over the full Stage 2 diff; address findings; mark Stage 2 complete in `CLAUDE.md` and commit a Stage-2 closeout doc under `docs/plans/`.
