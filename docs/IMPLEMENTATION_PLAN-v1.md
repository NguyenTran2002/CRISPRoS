# Implementation Plan (v1)

**Status:** Phase-level implementation breakdown for the CRISPR therapy reasoning agent. Targets ~2-week timeline with Claude Code (Opus 4.7) as the executor. Companion to `architecture-v2.md`, `resources-v1.2.md`, `source-use-policy-v1.md`, `deferred-eval-extensions-v1.md`, `papers-manifest-v1.md`.

**Shipped-status snapshot as of 2026-05-26:** Stages 0-7 + Stage 8 all SHIPPED on `main`. Stage 6 had a major Conv 2-3 refactor (Phase 5 deterministic prelude + Phase 6 pure-code + Phase 7 split); Stage 6.5 added the `/chat` Flavor 2 conversational backend (Conv 4 commit `7fa7bf4`); Conv 5 pivoted from the planned demo CLI to a **full web frontend** + `/chat/stream` SSE endpoint (Vite + React at `frontend/`, dockerized as 6th compose service — see Stage 8 entry below). Conv-chain commits: `575364b` → `02d1498` → `456098b` → `3774e54` → `7fa7bf4` → `89eb3c3` → `f8c2be1` → this commit. Stage 9 (staleness check) deferred beyond v1 demo per the 2026-05-25 operator decision.

**Scope of this document.** This is a phase-level outline, not a task-level specification. Each phase below identifies what gets built, what "done" looks like, and what depends on what. Per-phase task breakdowns are produced by Claude Code at phase start, not pre-specified here. The rationale: Claude Code planning each phase against the architecture and the in-progress codebase produces better task decomposition than locking decomposition in advance, because the codebase state at phase N informs how phase N+1 should decompose.

**What this document is NOT:**
- Not a sprint plan. No daily milestones, no time estimates per task.
- Not a tool-by-tool spec. Tool interfaces are authored as each tool is built.
- Not a frontend design. Frontend is phase 7; design is decided then.
- Not a testing plan. Testing happens within each phase per phase exit criteria.

**Convention.** "Phase N" in this document refers to implementation phases, NOT the agent's runtime phases (Phase 1 Intake through Phase 7 Synthesis per architecture §3.2). To avoid collision, this document uses "Stage N" for implementation phases and reserves "Phase N" for agent runtime semantics.

---

## Stage 0: Repo Skeleton and Local Infrastructure

**Goal:** Get a multi-container Docker project running locally with `docker compose up --build`, with the repo structure from architecture §3.9 in place.

**What gets built:**
- Repository directory structure per architecture §3.9 (`papers/` gitignored, `source-briefs/`, `gold-layer/`, `benchmarks-external/`, source code dirs)
- `.gitignore` with `papers/` included
- `pyproject.toml` (uv recommended) with the Python dependency baseline
- `Dockerfile` per service (one per subsystem, one per tool category, one for the orchestrator — exact split decided at this stage)
- `docker-compose.yml` wiring services together for local development
- `CLAUDE.md` pointing Claude Code at the authoritative doc set and stating project conventions
- `README.md` user-facing

**Definition of done:** `docker compose up --build` starts all containers cleanly, health endpoints respond, no errors in logs.

**What this stage does NOT include:** Any agent reasoning logic. Any tool implementations. Any LLM calls. Stage 0 is pure infrastructure.

**Dependencies:** None.

---

## Stage 1: Tool Registry and Override Architecture

**Goal:** Wire the override architecture from §3.8 so every tool call goes through the wrapper. In v1, `session.overrides` is always empty; the indirection layer is what matters.

**What gets built:**
- Tool registry data structure
- Tool wrapper that consults override map before calling the underlying tool
- Phase-aware tool gating (the agent at Phase N only sees tools tagged for Phase N per architecture §4)
- Termination tool registry (one per phase per architecture §3.3)
- Tool input/output schemas as Pydantic models (or equivalent)

**Definition of done:** A test harness can register a mock tool, call it through the wrapper, override its return value via `session.overrides`, and observe the override taking effect. Phase-aware gating verified by attempting to call a Phase-5 tool from Phase-2 context (should fail).

**What this stage does NOT include:** Actual tool implementations. This is the plumbing; tools come in stage 2.

**Dependencies:** Stage 0.

---

## Stage 2: Deterministic Tools

**Goal:** Build the deterministic tools that have no LLM dependency. These are the easiest to test, and they double as Tier 1 eval primitives — building them gives you eval-harness building blocks for free.

**What gets built (per architecture §4):**
- Resolution tools (Phase 2): variant resolution via ClinVar, gene resolution via NCBI Gene/HGNC, disease resolution
- Variant characterization tools (Phase 3): variant effect lookup facade (AlphaMissense, LoGoFunc, popEVE, ESM-2), UniProt domain lookup
- Per-strategy design tools (Phase 5):
  - sgRNA design (CRISPick or crisprDesign)
  - On-target scoring (crisprScore primary, CrnnCrispr or DeepMEns independent)
  - Off-target search (Cas-OFFinder, CRISPRitz)
  - Off-target scoring (CFD, CRISPR-M deep)
  - CRISPRoffT lookup
  - Base-editing tools (DeepBE)
  - Prime-editing tools (PrimeDesign, PRIDICT2.0, pegLIT)
  - RNA-editing tools (RfxCas13d via crisprScore)

**Definition of done:** Each tool has a unit test that runs against a known input and produces the documented output. The test set covers at minimum one variant from the SCD deep eval case.

**What this stage does NOT include:** Subsystem readers (those need source briefs first). Synthesis logic.

**Dependencies:** Stage 1.

**Stage 2 can run in parallel with Stage 3 once Stage 1 is done.**

---

## Stage 3: Source Brief Authoring Pipeline

**Goal:** Build the LLM-assisted extraction pipeline that produces source briefs from acquired PDFs per `source-use-policy-v1.md` §4.

**What gets built:**
- PDF ingestion (vision-capable Kimi K2.6 via Fireworks AI)
- Subsystem-specific brief schemas (one per subsystem: strategy taxonomy, delivery, clinical pipeline)
- Extraction prompts per the eight-point methodology
- Brief metadata format (extraction date, LLM ID, prompt version, verified-by-human flag)
- Spot-verification workflow (human-in-the-loop checkpoint)
- Output to `source-briefs/<subsystem>/<paper-id>.md` per architecture §3.9

**Definition of done:** Pipeline runs end-to-end on at least 3 papers (one per subsystem), producing schema-conformant briefs with citations. Spot-verification confirms claims trace back to source PDFs.

**Dependencies:** Stage 0. Independent of Stage 1 and Stage 2 (different code paths).

**Note:** This stage produces the corpus that subsystems read. It needs to complete before stage 5 (subsystem readers) but does not block stage 4 (gold layer).

---

## Stage 4: Gold Layer Construction

**Goal:** Build the versioned, snapshotted JSON catalog of structured ground-truth fields used by Tier 2 evaluation per architecture §5.3.

**What gets built:**
- Per-Tier-2-category JSON schemas (A1 through A11 per architecture §5.5)
- Eval-case anchor extraction (FDA labels, EMA EPARs, ClinicalTrials.gov NCT records, ClinVar VCV records, HGNC paralog tables, OMIM gene-phenotype maps)
- LLM-driven extraction with verbatim quotes per gold field
- Human spot-verification
- Snapshot with metadata (snapshot_date, source_url, source_fetched_on, extraction_llm_id, quote)
- Output to `gold-layer/<category>/<entity>.json`

**Definition of done:** Gold layer covers all Tier 2 categories for the SCD deep eval case at minimum. Spot-verification confirms gold fields match source documents.

**Dependencies:** Stage 0, Stage 3 (source brief pipeline shares the LLM extraction infrastructure).

**Stage 4 can run in parallel with Stages 2, 5, and 6.**

---

## Stage 5: Subsystem Readers and Synthesizers

**Goal:** Build the parallel-readers + synthesizer pattern from architecture §3.5 for each subsystem.

**What gets built:**
- Reader prompt template (uniform across subsystems and document kinds)
- Synthesizer prompt template
- Async parallel-reader execution
- Per-subsystem wiring: strategy taxonomy, delivery feasibility, clinical pipeline
- Subsystem tool interfaces from the orchestrator's perspective (one tool per subsystem)

**Definition of done:** Each subsystem can be invoked with a question, runs all its readers in parallel against its source briefs, and produces a grounded synthesizer output with citations.

**Dependencies:** Stage 1 (tool registry), Stage 3 (source briefs exist for at least one subsystem).

---

## Stage 6: Phased Main Pipeline (Orchestrator)

**Goal:** Build the main agent that progresses through the seven runtime phases per architecture §3.2, with phase gating, termination tools, and Phase-5 strategy parallelism.

**What gets built:**
- Phase state machine
- Phase-aware tool exposure to the LLM
- Termination tool handling per phase
- Phase-5 strategy-level parallelism (per architecture §3.4)
- Final synthesis (Phase 7)
- Structured output schema for therapy proposals

**Definition of done:** The agent can answer an in-scope query (e.g., "design a CRISPR therapy for HBB E6V") end-to-end, advancing through all seven phases and producing a structured therapy proposal. The agent can also terminate appropriately at out-of-scope queries (Phase 1) and resolution failures (Phase 2).

**This stage is where Kimi K2.6's tool-use behavior gets stress-tested.** If Kimi K2.6 cannot reliably handle the phase-gated tool surface, this is where you find out. Have the fallback frontier models (Gemini 3.1 Pro, Opus 4.7) ready to swap in as a contingency.

**Dependencies:** Stages 1, 2, 5.

---

## Stage 7: Eval Harness

**Goal:** Build the eval harness that runs Tier 1 + Tier 2 checks against the deployed system per architecture §5.11.

**What gets built:**
- Test-case input format
- Eval runner (submit query → capture full structured agent output)
- Tier 1 deterministic check implementations (most primitives already exist from stage 2)
- Tier 2 LLM-classifier with GPT-5.5 at `reasoning_effort=medium` (locked 2026-05-23; see `resources-v1.2.md §8` entry 2 and `gpt-5.5-notes-v1.md`)
- Aggregation and reporting
- Frontier+search baseline comparison (architecture §5.10)

**Definition of done:** Eval harness runs against the SCD deep case + 3 secondary cases, produces a structured report with Tier 1 pass rates per metric and Tier 2 pass rates per category. Baseline comparison runs and produces differential metrics.

**Dependencies:** Stages 4, 6.

---

## Stage 8: Frontend

**Goal:** Build a minimal frontend that demonstrates the system end-to-end.

**What gets built:** Decided at stage start based on what's actually needed for the demo. Likely a thin web UI that submits queries to the orchestrator and renders structured output. Architecture currently assumes a minimal CLI/notebook driver as fallback if the frontend timeline is tight.

**Definition of done:** A user can submit a query through the frontend and see the full pipeline output. Staleness check section appears as a placeholder ("Staleness check in progress...") that will be wired up in stage 9.

**Dependencies:** Stages 6, 7.

**Post-Stage-7 update (2026-05-26):** Stage 9 (staleness check agent) is **deferred beyond v1 demo** per the 2026-05-25 operator decision (the deep eval already provides the 0-contradictions-vs-3 safety story; staleness check is mitigation-on-top, not load-bearing for the methodology contribution). The frontend placeholder for staleness check is similarly deferred — Stage 8 ships without it; the v2 staleness checker will add the placeholder + wiring together.

**Stage 6.5 — `/chat` Flavor 2 conversational backend (Conv 4, shipped 2026-05-26 commit `7fa7bf4`).** Out-of-band stage between Stage 6 (`/query` pipeline) and Stage 8 (frontend). Adds a `POST /chat` endpoint alongside the existing `POST /query`, driven by a 7-tool front-end conversational agent (`invoke_design_pipeline`, 3× `query_*_subsystem`, `resolve_entity`, `get_strategy_detail`, `get_full_citations`). Per-session in-memory `SessionStore` caches conversation history + full pipeline payload; the chat agent sees a slim `ChatPipelineSummary` and drills down via the two follow-up tools. Manifest-based replay supports fast demo flows. See `architecture-v2.md §8.2.1`.

**Stage 8 shipped 2026-05-26 (Conv 5).** Originally scoped as a minimal CLI fallback; pivoted to a full web frontend mid-arc once the SSE-streaming path was clear. What landed:
- **`POST /chat/stream`** on the orchestrator — SSE companion to `/chat`, same request body, returns `text/event-stream`. Live pipeline + chat-agent events stream as `data: {"event": ..., ...}\n\n` frames; final `chat_complete` frame carries the full `ChatResponse`. Delivery via `ContextVar`-bound sync emitter at `shared/trace.py:emit_event` so `_trace()` callsites are unchanged (no emitter bound = no-op; existing `/chat` and `/query` are bit-identical). `CORSMiddleware` added to the FastAPI app. See `architecture-v2.md §8.2.1`.
- **`frontend/`** — Vite + React 18 + TypeScript + Tailwind + Framer Motion + react-markdown (GFM + KaTeX) demo. Single page at `/`; floating-chip hero for the 8 canonical cases (4 pipeline-replay + 4 educational/live); markdown messages with per-event collapsible pipeline cards, per-strategy detail cards, citation lists grouped by document. State is a single `useReducer` over the SSE event stream; SSE consumer is a hand-rolled `fetch` + `ReadableStream` parser (EventSource doesn't support POST bodies). Dark Warm Midnight + biotech-green accent; CSS-variables-only theming. AskQL was a read-only reference; no AskQL code copied. See `architecture-v2.md §8.2.2`.
- **`frontend` service in `docker-compose.yml`** — node:20-alpine, Vite dev server bind-mount HMR, port `5173:5173`, depends_on orchestrator. Operator runs `docker compose up --build` and visits `http://localhost:5173`.
- **Latent backend bug fix** in `services/orchestrator/chat_tools.resolve_entity` (was sending `{gene: ...}` instead of `{query: ...}`; surfaced by Conv-5 SSE smoke).

**Stage 8 deferred to v2:** whole-turn SSE replay for chip determinism; token streaming (typing animation) via Fireworks `stream=True`; production static bundle / nginx-or-Caddy serving; marketing pages; modal component; mobile-responsive audit beyond "doesn't break"; frontend unit tests (manual smoke only for v1).

---

## Stage 9: Staleness Check Stage

**Goal:** Build the staleness check stage from architecture §6. Wire it into the frontend's already-rendered placeholder section.

**What gets built:**
- Sequential post-Phase-7 stage
- Knowledge-cutoff verification against ClinicalTrials.gov + FDA Drugs@FDA + EMA EPAR
- Diff-detection logic (current authoritative source vs agent's claims)
- Frontend integration (replaces the placeholder rendered in stage 8 with live results)

**Definition of done:** Staleness check runs against a sample agent output and correctly flags claims that contradict current authoritative sources. The frontend renders the in-place update from "Staleness check in progress..." to live results.

**Dependencies:** Stages 6, 8.

**Why staleness check is the last stage rather than wedged in earlier:** The architecture's main pipeline (stages 0-7) is the load-bearing methodology contribution. The staleness check is a quality-of-life improvement on top of the main pipeline. Building stages 0-8 first means the project has a complete demonstrable system before staleness check work begins; if the timeline tightens at stage 9, staleness check can be simplified or deferred without compromising the methodology contribution. This is consistent with the architecture's framing of staleness check as "the architectural mitigation" for corpus staleness — it's a mitigation layer, not the core system.

---

## Cross-Cutting Concerns

These are not stages but threads that run across stages:

- **CLAUDE.md maintenance.** Update as project conventions emerge. This is the file Claude Code consults for project context.
- **Tool spec running document.** `tools-spec.md` accumulates as each tool is built. Eventually becomes the user-facing tool reference.
- **Eval-version metadata.** Each eval run pins LLM identifier, corpus version, gold-layer version, classifier identifier per architecture §5.11.
- **License posture.** Per `source-use-policy-v1.md` §4.6, derivative briefs are committed; PDFs never are. Verify `.gitignore` is correct at every commit.

---

## Execution Notes for Claude Code

When Claude Code picks up a stage, the recommended pattern is:

1. **Read the authoritative docs first** — architecture-v2.md for what's being built, resources-v1.2.md for what dependencies are locked, source-use-policy-v1.md for derivative-works methodology if relevant to the stage.
2. **Read the prior stage's output** — what's already in the codebase, what schemas exist, what conventions have been established.
3. **Plan the stage's task decomposition** — break down into tasks that can be executed and validated independently. Surface the plan before executing for human review.
4. **Execute task by task** — each task has a clear acceptance criterion. Run the relevant tests after each task.
5. **Document interface specs as built** — tool I/O schemas, prompt versions, brief schemas. These accumulate in stage-specific spec files.

The architecture doc is responsive to ongoing implementation. If a stage surfaces a conflict between architecture and reality, update architecture first (per the architecture-as-snapshot-of-current-thinking principle), then implement against the updated architecture.

---

## What Could Go Wrong

Honest risks to flag:

- **Kimi K2.6 tool-use behavior is unknown until stage 6.** If it falls short of the architecture's tool-use assumptions (phase-gated 8-12 tool surface, structured output reliability, long-output coherence), stage 6 stalls and the fallback pivot to Gemini 3.1 Pro or Opus 4.7 happens. Budget time for this contingency.
- **Source-brief authoring is bottlenecked on paper acquisition.** Paywalled papers from NEJM/Nature need institutional access. If access is intermittent or slow, stage 3 stalls.
- **Gold-layer construction is bottlenecked on manual spot-verification.** Each gold field needs a human checkpoint. With ~22 papers + 11 Tier 2 categories, spot-verification is hours of work.
- **Frontend scope creep.** The frontend is the most demo-visible piece and the most tempting place to over-invest. Hold the line on minimal.
- **Two-week timeline assumes full focus.** If interruptions happen, scope is the first thing to cut, not quality. The natural cut points are: simplify the frontend (stage 8) before compromising on stages 0-7; if absolutely necessary, ship without staleness check (stage 9) and disclose it in the demo as "implementation deferred, methodology specified." Stages 0-7 are load-bearing for the methodology contribution; staleness check is mitigation; frontend is presentation.

---

*End of implementation plan v1. This document is a phase-level outline; per-phase task decomposition is produced by Claude Code at phase start. Updates as implementation progresses are tracked in this doc.*
