# CRISPR Therapy Reasoning Agent — System Architecture (v2)

**Status:** Authoritative design document for v1 implementation. Open for editing as implementation surfaces issues.
**Project context:** Final project for ADSP 32009 Data Science in Healthcare (UChicago, Spring 2026).
**Pitch:** Open-source agentic system for grounded reasoning about CRISPR therapy strategies, with rigorous faithfulness/grounding evaluation. Differentiated from existing systems on (a) therapy-design rather than wet-lab-experiment focus, (b) delivery-aware reasoning as a first-class feature, (c) integrated variant-effect prediction, (d) faithfulness/grounding evaluation methodology, (e) open from day one with no commercial encumbrance.

---

## 1. Design Philosophy

**Behaviorally unbounded, narrowly evaluated.** The system attempts any natural-language disease/variant query within its declared scope. It does not gate input through a fixed taxonomy. Evaluation is rigorous on a small benchmark set with deterministic ground truth; broader use is enabled by transparent reasoning traces that downstream users can audit for their own context.

**Transparency as default.** Every claim in the system's output is traceable to a tool output or grounded source. In-silico predictions surface their limitations as a product requirement, not a documentation footnote. The staleness check stage explicitly flags potentially outdated information in the corpus. Frontier+search baselines do not do this; we do, by design.

**Simpler over smarter.** Where a deterministic pipeline suffices, no agent loop. Where a parallel fan-out suffices, no orchestration framework. v1 chooses dumb-and-correct over clever-and-fragile. Optimization hooks are added only when telemetry shows they are needed.

**Phased orchestration over ReAct.** The main pipeline is structured as a sequence of phases with tool gating per phase, not as a single open-ended ReAct loop. This reduces the agent's reasoning surface at each step, makes evaluation cleaner, and gives weaker LLMs a fairer chance at correct tool selection. Within phases, the agent retains flexibility to adapt; at phase boundaries, transition decisions are explicit.

**Two-tier evaluation, no biology judgment by authors.** Evaluation relies strictly on (a) deterministic computational checks against databases and tools, and (b) LLM-as-classifier checks restricted to binary atomic-claim entailment against a structured gold field. Ground truth comes only from peer-reviewed sources, regulatory filings, and established databases — never from project authors' biology judgment. Free-form clinical-quality grading and chain-of-thought faithfulness are explicitly out of scope (per MedJUDGE arXiv:2604.25933, Szymanski 2024 arXiv:2410.20266, Bedi 2026 arXiv:2604.14892, Liu 2025 arXiv:2509.21933).

**Open from day one.** Every dependency (tools, models, datasets, papers used as ground truth) must be auditable for license compatibility. The LLM API is the only acceptable closed dependency, and even then we should prefer open-weight models where capability allows.

---

## 2. Scope and Contract

### 2.1 In scope

- **Edit strategies:** NHEJ knockout, HDR correction, base editing (CBE/ABE), prime editing, RNA editing (Cas13d).
- **Cas variants directly scored:** SpCas9 (NGG), SaCas9 (NNGRRT), AsCas12a (TTTV), RfxCas13d. High-fidelity SpCas9 variants (eSpCas9, SpCas9-HF1, HiFi) and PAM-relaxed variants (SpG, SpRY) are acknowledged in agent reasoning but not separately scored.
- **Disease scope:** Monogenic diseases with ClinVar pathogenic variants. The agent attempts any input within this scope. Out-of-scope inputs (polygenic, infectious, enhancement, germline editing) are handled with principled refusal.
- **User base:** Biology-literate non-experts. Students, foundation/advocacy staff, cross-disciplinary researchers, scientific writers, low-resource-setting researchers.

### 2.2 Out of scope (v1)

- CRISPRi / CRISPRa / epigenome editing
- Wet-lab protocol generation (we are not designing experiments; we are reasoning about therapy strategies)
- Clinical decision support (the system is exploratory/educational, not for patient treatment decisions)
- AlphaFold-based structural comparison (license + storage incompatible with open-source goal)
- ΔΔG / stability prediction (low priority for therapy reasoning at our user level)
- Web search inside the main reasoning pipeline (preserved for staleness check stage only)

### 2.3 Output contract

Every system response includes:

1. **Structured therapy proposal** (or refusal payload — see §7). Comparative analysis across viable strategies with quantitative predictions where applicable.
2. **Reasoning trace.** Every substantive claim traceable to a tool output or cited source.
3. **In-silico caveats.** Off-target predictions explicitly flagged as in-silico-only with the published validation gap (Park 2022: in-silico CFD top-10 validation 62-67% vs experimental 97.5%). Clinical use requires experimental validation.
4. **Staleness check findings** (separate streamed section). May flag claims potentially outdated relative to the corpus version.
5. **Principled refusal where appropriate.** Out-of-scope inputs and unresolvable inputs return structured refusal payloads, not silent failure.

---

## 3. System Architecture

### 3.1 Two-layer architecture

**Layer 1 — Main agent (orchestrator).** A single LLM agent operating over a phased pipeline (§3.2). The only true agent in v1. Responsible for query parsing, phase transitions, intra-phase decisions, tool orchestration, and final synthesis.

**Layer 2 — Tools.** Everything the main agent can call. Two flavors:

- **Deterministic tools.** Single-purpose operations: database lookups (ClinVar, NCBI Gene, OMIM, UniProt, gnomAD), sequence retrieval, ML inference (sgRNA scoring, variant effect prediction), off-target search. These are deterministic Python (or R, see §8) functions or service calls.
- **Subsystem tools.** Multi-LLM-call deterministic pipelines for prose-grounded reasoning over small authoritative corpora. Each subsystem follows a fixed fan-out-then-synthesize pattern (no internal agent loops). From the main agent's perspective, a subsystem is one tool.

The main agent does not know or care whether a tool's implementation is a single function call or an internal multi-LLM pipeline. The contract is the same: structured input → structured output.

### 3.2 Phased main pipeline

The main pipeline is structured as seven phases. Each phase has a specific purpose, a gated tool subset, and well-defined entry/exit conditions. The agent advances through phases sequentially; at each phase the agent may either (a) complete the phase and advance, or (b) terminate early with a structured refusal payload appropriate to that phase (§3.3).

**Phase 1 — Intake.** Parse user input. Determine whether the query is in-scope (monogenic disease query) or out-of-scope (polygenic, infectious, enhancement, germline, non-CRISPR question). Tools available: termination only (Phase 1 has no deterministic tools — pure LLM reasoning). Exit: advance with parsed query, or terminate with `out_of_scope` refusal.

**Phase 2 — Resolution.** Resolve disease, variant, gene. Handle ambiguity through clarification or best-effort interpretation. Tools available: variant/gene/disease resolution, reference sequence retrieval. Exit: advance with resolved entities, or terminate with `resolution_failed` refusal.

**Phase 3 — Variant characterization.** Predict variant effect at the protein level. Determine LOF / GOF / dominant-negative / haploinsufficiency context. Tools available: variant effect lookup (consolidated facade — see §4.2), UniProt domain lookup. Exit: advance with characterization payload, or terminate with `characterization_failed` refusal.

**Phase 4 — Strategy selection.** Determine which CRISPR edit strategies are viable for the variant + characterization. Tools available: strategy taxonomy subsystem. Exit: advance with a list of viable strategies (typically 2-4), or terminate with `no_viable_strategies` refusal.

**Phase 5 — Per-strategy design.** Two stages per strategy: **(a) Deterministic prelude.** `services/orchestrator/phase5_prelude.py` enumerates candidate spacers, scores them with primary + independent on-target scorers, runs CRISPRitz off-target search, and queries CRISPRoffT priors — all before any LLM call. **(b) Selection + rationale LLM call.** The agent picks top candidates from the prelude output and writes per-guide rationale. The agent does **not** call design or scoring tools directly; the prelude has already run them. The agent-visible tool surface in Phase 5 is narrowed to **6 selection/rationale tools** (the strategy-class-gated subsystem queries, `lookup_validated_off_targets` for follow-up empirical checks, the strategy-class-appropriate `terminate_no_viable_designs`, and a write-rationale tool). LLM payload caps: **K=7** top candidates by primary on-target score (out of typically 20 scored); **20 off-target sites per candidate** (CRISPRitz returns mismatch-ascending; the highest-risk sites are retained). `MAX_TOKENS` bumped to 32768 globally in `shared/kimi_params.py` for headroom on repeat-rich loci (TTR-shape) where prelude payloads grow. **Strategies execute in parallel** (see §3.4); prelude tools by strategy class:
- NHEJ / HDR: sgRNA design, on-target scoring (primary + independent), CRISPRitz off-target search, deep off-target scoring, CFD scoring, CRISPRoffT lookup.
- Base editing: DeepBE design + scoring, off-target tools.
- Prime editing: PrimeDesign, PRIDICT2.0 scoring, pegLIT linker, off-target tools.
- RNA editing (Cas13d): RfxCas13d on-target scoring (via crisprScore).

Exit: advance with per-strategy design payloads, or terminate with `no_viable_designs` refusal if no strategy yields acceptable guides.

**Phase 6 — Contextualization.** **Pure deterministic code, no LLM call.** `services/orchestrator/pipeline.py:_run_contextualization` dispatches the two contextualization subsystem queries in parallel: `query_delivery_subsystem` and `query_clinical_pipeline_subsystem`. **Subsystems execute in parallel** (see §3.4). This replaces the agent-loop `contextualization.py` module retired during the Conv 3 cleanup (which had required the `max_tokens=32768` passthrough hack to absorb 60-90KB JSON outputs mid-stream — now obsolete). Exit: advance with contextualization payload, or surface `contextualization_unavailable` notation when either subsystem fails (degraded but valid output continues to Phase 7).

**Phase 7 — Synthesis.** Two-step, split during Conv 3. **(a) Structural assembly (pure code).** `services/orchestrator/response_assembly.py` walks accumulated phase outputs to build the `TherapyProposal` payload: `interpretation`, `characterization`, per-strategy `candidate_guides` with all scoring/off-target fields, `delivery_assessment`, `clinical_pipeline_assessment`. `_build_citations` deduplicates citations by walking subsystem payloads (no LLM in the dedup loop). **(b) Per-strategy rationale (small LLM call).** A single Kimi call per viable strategy fills `comparative_ranking_rationale` paragraphs only — bounded scope, no other reasoning in Phase 7. Exit: terminate with structured therapy proposal output (or `internal_error` if rationale calls fail or hit iteration caps).

### 3.3 Termination tools per phase

Every phase exposes a structured termination tool. Each tool has a phase-specific schema so the frontend can render appropriately and so eval can check that the agent terminated for the right reason.

| Phase | Termination tool | Output type |
|-------|------------------|-------------|
| 1 | `terminate_out_of_scope` | Refusal: out-of-scope reason + redirection guidance |
| 2 | `terminate_resolution_failed` | Refusal: which entity failed to resolve + suggestions |
| 3 | `terminate_characterization_failed` | Refusal: which characterization step failed + reason |
| 4 | `terminate_no_viable_strategies` | Refusal: why no strategies are viable for this variant |
| 5 | `terminate_no_viable_designs` | Refusal: per-strategy design failures + summary |
| 6 | `terminate_contextualization_unavailable` | Continues to Phase 7 with degraded contextualization noted |
| 7 | (synthesis output is the natural termination) | Therapy proposal payload |

The agent may not invoke a termination tool from a phase other than the current one. Tool gating enforces this.

### 3.4 Two-level parallelism

The architecture has parallelism at two levels at different times. They do not overlap.

**Level 1 — Phase 5 strategies.** When the agent enters Phase 5 with N viable strategies (typically 2-4), the per-strategy design pipelines execute in parallel. Each strategy's pipeline is internally sequential (design → on-target score → off-target search → off-target score → empirical lookup). One strategy failing must not block the others; failures surface as per-strategy notes in the Phase 5 output.

**Level 2 — Subsystem readers.** When a subsystem tool is called (Phase 4 strategy taxonomy, Phase 6 delivery and clinical pipeline), the subsystem's per-paper readers execute in parallel internally. Each reader is one LLM call against one paper. The subsystem's synthesizer runs after all readers complete.

These levels do not stack. We never have N strategies × M papers running concurrently. At any moment, at most one level of parallelism is active (Phase 5 strategies, or one subsystem's readers at a time).

This keeps the concurrency bounded and predictable. Cloud Run handles it without orchestration framework. Logging is per-strategy and per-reader, which keeps debugging clean.

### 3.5 Subsystem pattern

Each subsystem is a deterministic Python function with no internal agent loops. The pattern is **full-document parallel reading**, not retrieval-augmented generation. Every reader ingests one whole corpus document; there is no embedding step, vector store, or chunk retrieval.

```python
async def query_subsystem(question: str) -> SubsystemResult:
    reader_outputs = await asyncio.gather(*[
        llm_call(reader_prompt, doc, question)
        for doc in CORPUS
    ])
    return await llm_call(synthesizer_prompt, question, reader_outputs)
```

**Reader prompt.** Each reader receives the full question, one corpus document, and a fixed prompt. Output is structured: relevance flag, grounded answer if relevant, specific section/page citations, confidence flag. Readers may not introduce information not in the assigned document.

**Synthesizer prompt.** The synthesizer receives the question and all reader outputs (not raw documents). Output is a single grounded answer with citations spanning multiple sources, plus explicit notes on agreements/disagreements across sources. The synthesizer does not introduce new information beyond what readers surfaced.

**Context discipline.** Each LLM call inside a subsystem stays under 100k tokens. Source briefs (the default document type, see §3.6) are short by design (typically 3-8k tokens), keeping per-reader context well under the limit. CC-BY full-text papers, where used directly, also fit within the limit at one-paper-per-reader. The synthesizer aggregates structured reader outputs, well within the limit. This discipline is required for compatibility with open-source LLMs which degrade on long contexts.

**No relevance pre-filter in v1.** All readers run for every subsystem query. Selective execution is a v2 optimization if telemetry shows consistent irrelevance.

### 3.6 Corpus document model

Each subsystem's corpus is a list of corpus documents. Each document carries a uniform metadata schema regardless of its underlying source:

- `kind`: `source_brief` (default — see below) | `cc_by_full_text` (rare; used only when justified by completeness needs) | `session_extension` (v2 only — user-uploaded paper at runtime)
- `subsystem`: which subsystem this document belongs to (a paper may exist as separate documents in multiple subsystems with different briefs)
- `source_doi` and/or `source_url`
- `source_title`, `source_authors`, `source_year`, `source_venue`
- `license_tier`: `cc_by_redistributable` | `derivative_fair_use` | `user_session`
- `extraction_date`, `extraction_llm_id` (for source briefs)
- `verified_by_human`: boolean (for source briefs)
- `content`: the actual text the reader sees

The reader prompt is uniform across document kinds. The reader does not behave differently for a source brief vs. a CC-BY full text vs. a session extension; the schema is what matters.

**Source briefs are the default.** A source brief is a derivative document we author that contains: bibliographic facts, atomic factual claims extracted from the paper, transformative summaries oriented around the subsystem's reasoning needs (not the paper's narrative), short verbatim quotes where exact wording matters, and our own analytical notes (e.g., "this paper is the canonical source for X" or "this finding contrasts with Y"). Briefs are substantially shorter than the source (typically <20% of source length), reorganized around our use case, and cite the source for every factual claim. Briefs are constructed once via LLM-assisted extraction with human spot-verification, then committed to the repository as the system's actual reading material.

**Source briefs apply to all corpus papers, including CC-BY ones.** This serves three goals: (1) uniform reader-prompt design across all corpus documents; (2) focused content per subsystem question rather than full paper context where most of the paper is irrelevant; (3) reduced reader context budget, leaving more headroom for the synthesizer to integrate all reader outputs without context-limit pressure.

**Why source briefs over full-text RAG.** RAG is for large corpora where retrieval is necessary. Each subsystem here has 5-10 fixed documents read fully by dedicated readers. Retrieval adds engineering complexity (embedding model choice, vector store deployment, chunk strategy) without solving any problem we have. Full-document parallel reading is correct for our scale.

**Stable per-unit citation IDs (locked Stage 5, 2026-05-23).** Every citable unit in a brief — the one Bibliographic paragraph, each Atomic-Claims bullet, each Reorganization paragraph, each Analytical-Notes bullet — receives a stable 2-digit ID at corpus-load time (`BIB01`, `AC01..AC99`, `RO01..RO99`, `AN01..AN99`) via deterministic in-memory transformation of the brief body. Brief files on disk are unchanged; the loader injects an `ID: <prefix><NN> — ` prefix on every unit before passing the body to the reader. Readers cite by `(document_id, unit_id, page)` where `page` is a transitive pass-through of the brief's own inline `(p. N)` marker on that specific unit (or null when the unit carries no marker — the brief itself has no pages). The runtime post-validates: an unknown `unit_id` drops the citation entirely; a known `unit_id` with a page not in that unit's markers nulls the page but keeps the citation. The synthesizer post-validates similarly: synthesizer citations must reference `(document_id, unit_id)` pairs that some reader actually surfaced. This scheme is load-bearing for the Stage 7 Tier 2 grader, which can verify citation faithfulness via direct set-membership lookup rather than fuzzy quote matching.

### 3.7 Subsystems in v1

Three subsystems. **Corpora are LOCKED via the corpus research call; per-paper source briefs are an implementation task. Resources are enumerated in `resources.md` (separate document).**

1. **Strategy taxonomy subsystem.** Reasons about edit-strategy classification, variant-class-to-strategy mapping. Called in Phase 4.
2. **Delivery feasibility subsystem.** Reasons about tissue accessibility, delivery vehicles, the delivery bottleneck. Called in Phase 6.
3. **Clinical pipeline subsystem.** Reasons about current clinical-stage CRISPR therapies, trial status, recent approvals, published clinical data. Called in Phase 6.

Corpus overlap (same paper in multiple subsystems) is acceptable and expected; the same paper produces different briefs for different subsystems because each brief is oriented around its subsystem's question framing. Pacesa 2024 *Cell* in particular appears in both strategy taxonomy and delivery; Gori 2026 *NEJM* (PM359) appears in strategy taxonomy, delivery, and clinical pipeline; Musunuru 2025 *NEJM* (baby-KJ) appears similarly across subsystems.

### 3.8 Tool override architecture

Every tool call goes through a wrapper that consults a session override map before invoking the tool:

```python
def call_tool(tool_name, args, session):
    if override := session.overrides.get((tool_name, args)):
        return override
    return TOOL_REGISTRY[tool_name](args)
```

In v1, nothing populates `session.overrides`. The override map exists but is always empty. This is deliberate: v2 will add a wet-lab data import UI that writes user-uploaded data into the override map, and the main agent picks it up automatically without architectural change.

This single layer of indirection is the only v1 cost of v2 readiness. It is non-negotiable.

### 3.9 Repository structure and source acquisition

The public open-source repository commits derivative work and metadata; it never commits paywalled or copyrighted source material.

```
repo-root/
├── papers/                         # GITIGNORED — never committed
│   └── (working copies of source PDFs for verification only)
├── papers-MANIFEST.md              # COMMITTED — list of every source paper:
│                                   #   title, authors, DOI, URL, license, access notes
├── source-briefs/                  # COMMITTED — derivative briefs per subsystem
│   ├── strategy-taxonomy/
│   ├── delivery/
│   └── clinical-pipeline/
├── gold-layer/                     # COMMITTED — versioned snapshotted gold-field JSON
├── benchmarks-external/            # COMMITTED — references and integration code for
│                                   #   reusable benchmarks (Genome-Bench, LAB-Bench, etc.)
├── source-use-policy.md           # COMMITTED — derivative-works methodology
└── (source code, tools, eval harness, etc.)
```

**Source brief authoring methodology (also documented in `source-use-policy.md`):**

1. Source briefs are derivative works for academic research purposes.
2. Each brief is substantially shorter than its source (typically <20% of source length).
3. Briefs are transformatively reorganized around the subsystem's reasoning needs, not the source's own narrative structure.
4. Atomic factual claims are extracted liberally (facts are not copyrightable).
5. Direct quotes are used sparingly, only when exact wording matters.
6. Every factual claim cites the source (specific section or page where possible).
7. Our own analytical voice is distinguished from paraphrased content.
8. Source PDFs are never redistributed; the public repo points to them via DOI/URL only.
9. The standard applies uniformly to all sources regardless of license tier or publisher policy. We do not selectively bow to publisher AI-restriction notices; we apply the same fair-use principles universally.

This standard is sufficient for academic and research-grade open-source release. Commercial use of the system would require separate legal review and is out of scope.

### 3.10 v2 user-supplied corpus extension

For v2, the deployed demo will allow users to upload PDFs at runtime to extend the system's corpus for their session. Pattern:

1. User uploads a PDF via the frontend
2. The same LLM-assisted extraction pipeline that builds source briefs runs on the upload to produce a session-scoped brief
3. The session brief is added to the relevant subsystem's corpus for the user's session only
4. Subsystem readers consume the baseline corpus + the session extensions uniformly

This pattern is structurally similar to the tool override architecture (§3.8) — session-level user data extending the system without architectural change. v1 must not commit choices that break this extension path; specifically, the corpus loading code must accept dynamically-supplied corpus extensions in addition to the baseline set.

---

## 4. Tool Surface

Tool count target: under 20 with phase-aware gating. Tools are tagged with the phase(s) in which they are exposed to the agent. The agent at any phase only sees the tools tagged for that phase.

### 4.1 Resolution tools (Phase 2)

| Tool | Purpose | Implementation |
|------|---------|----------------|
| `lookup_variant` | Resolve a variant query to ClinVar record(s) with allele ID, review status, classification | ClinVar via NCBI E-utils, Python service |
| `lookup_gene` | Resolve a gene symbol/alias to NCBI Gene record with HGNC-canonical symbol | NCBI Gene, Python service |
| `lookup_disease` | Resolve a disease name to OMIM gene-disease summary | OMIM, Python service |
| `fetch_reference_sequence` | Retrieve genomic sequence for a coordinate range from GRCh38.p14 | NCBI / Ensembl, Python service |
| `terminate_resolution_failed` | Phase-2 termination | Structured output |

### 4.2 Variant characterization tools (Phase 3)

| Tool | Purpose | Implementation |
|------|---------|----------------|
| `characterize_variant_effect` | Facade: returns AlphaMissense + ESM + LoGoFunc + gnomAD constraint scores in one call | Python service that aggregates AlphaMissense lookup (CC-BY-4.0 from Zenodo), ESM-1v/ESM-2 (MIT), LoGoFunc precomputed (free academic), gnomAD REST API |
| `lookup_uniprot_domains` | Functional domain context for a protein region | UniProt REST API |
| `terminate_characterization_failed` | Phase-3 termination | Structured output |

### 4.3 Strategy selection tools (Phase 4)

| Tool | Purpose | Implementation |
|------|---------|----------------|
| `query_strategy_taxonomy_subsystem` | Grounded edit-strategy taxonomy reasoning | Subsystem (§3.5), N readers + synthesizer |
| `terminate_no_viable_strategies` | Phase-4 termination | Structured output |

### 4.4 Per-strategy design tools (Phase 5, gated by strategy class)

In-silico off-target outputs are flagged with the published validation gap caveat in every agent response. This is enforced at the prompt level for the main agent and is a checked eval metric (§5).

**Implementation note (Conv 2-3 refactor).** These design tools are invoked by the **deterministic Phase 5 prelude** (`services/orchestrator/phase5_prelude.py`), not by the Phase 5 LLM agent directly. The agent receives the prelude output (top-K candidates with scores + off-target arrays — see §3.2 Phase 5) and only does selection + rationale. The agent-visible Phase 5 tool surface is narrowed to 6 selection/rationale tools. The table below documents the prelude's tool surface for completeness. Each design tool response carries a **`system_capabilities` honesty manifest** surfacing which substitutes were used (e.g., RuleSet1-substitute-for-DeepSpCas9, CRISPR-M real-trained-weights, CRISPRitz off-target, CRISPRoffT priors) and a `not_available_in_v1` list of capabilities the agent should not claim.

| Tool | Purpose | Implementation | Strategies |
|------|---------|----------------|------------|
| `design_sgrnas` | Enumerate sgRNAs with PAM verification, strand, coordinates | Python; uses crisprDesign / crisprBase from Bioconductor crisprVerse | NHEJ, HDR |
| `score_on_target_primary` | Primary on-target scoring (DeepSpCas9 / DeepHF / CRISPRon for SpCas9; enPAM+GB for Cas12a; RfxCas13d for Cas13d) | R service, Bioconductor crisprScore | NHEJ, HDR, RNA editing |
| `score_on_target_independent` | Independent on-target scorer for cross-validation flagging (DeepMEns or CrnnCrispr) | Python service | NHEJ, HDR |
| `design_base_edit` | Design + score base-editing guides across BE × Cas variant space | Python service wrapping DeepBE | Base editing |
| `design_prime_edit` | Design pegRNAs for a target variant | Python service wrapping PrimeDesign | Prime editing |
| `score_prime_edit` | Score pegRNA efficiency | Python service wrapping PRIDICT2.0 + ePRIDICT | Prime editing |
| `design_epegrna_linker` | Design epegRNA structured linkers | Python service wrapping pegLIT | Prime editing |
| `search_off_targets_crispritz` | Variant-aware off-target search supporting DNA/RNA bulges and population variation | Python wrapping CRISPRitz binary | All DNA-editing strategies |
| `score_off_targets_deep` | Deep off-target scoring (CRISPR-DIPOFF or CRISPR-M) | Python service | All DNA-editing strategies |
| `score_off_targets_cfd` | Baseline CFD scoring | Python (in crisprScore) or standalone | All DNA-editing strategies |
| `lookup_validated_off_targets` | Empirical priors from CRISPRoffT (226k pairs, 8,840 validated) | REST query | All DNA-editing strategies |
| `terminate_no_viable_designs` | Phase-5 termination | Structured output |

### 4.5 Contextualization tools (Phase 6)

| Tool | Purpose | Implementation |
|------|---------|----------------|
| `query_delivery_subsystem` | Grounded delivery-feasibility reasoning | Subsystem (§3.5), N readers + synthesizer |
| `query_clinical_pipeline_subsystem` | Grounded clinical-pipeline status reasoning | Subsystem (§3.5), N readers + synthesizer |
| `terminate_contextualization_unavailable` | Phase-6 degraded-output notation | Structured output |

### 4.6 Synthesis (Phase 7)

No tools. The agent produces the final structured therapy proposal output directly.

### 4.7 Phase 1 (intake)

No deterministic tools. Agent has access to:

| Tool | Purpose |
|------|---------|
| `terminate_out_of_scope` | Phase-1 refusal for non-monogenic / non-CRISPR / enhancement / germline queries |

### 4.8 Tool count and gating

**Pipeline (`/query`) tool surface.** Pipeline-phase exposed-per-phase counts (post-Conv-2/3 narrowed surface): Phase 1: 1, Phase 2: 5, Phase 3: 3, Phase 4: 2, Phase 5: **6** (selection + rationale only — the 12 design/scoring tools in §4.4 are invoked by the deterministic prelude, not by the agent), Phase 6: **0** (pure code; no LLM call), Phase 7: 0 (assembly is pure code; per-strategy rationale uses no tools).

**Chat (`/chat`) tool surface (Conv 4, Flavor 2 backend).** The front-end conversational agent (Kimi K2.6) sees a separate 7-tool surface: `invoke_design_pipeline` (full 7-phase pipeline OR manifest-based replay), `query_strategy_taxonomy_subsystem`, `query_delivery_subsystem`, `query_clinical_pipeline_subsystem`, `resolve_entity` (gene/variant/disease lookup), `get_strategy_detail` (drill-down on cached proposal), `get_full_citations` (full citation list from cached proposal). See §8.2.1 for endpoint contract and §3.2 for the per-phase agent loop the pipeline tool wraps.

The total tool count exceeds the 20-tool soft threshold but the *exposed* surface stays well under 20 at every phase and on the chat endpoint, which is the actual scaling concern from TRAJECT-Bench / Biomni evidence. If the agent struggles with tool selection within a phase, consider a tool-retrieval layer for that phase only.

---

## 5. Evaluation

### 5.1 Philosophy

Behaviorally unbounded, narrowly evaluated. Faithfulness/grounding methodology is itself a contribution. The methodology should be reusable for future therapeutic CRISPR LLM agents.

Evaluation is strictly two-tier and excludes any axis requiring biology judgment by project authors. The published literature on LLM-as-judge in biomedical contexts (MedJUDGE arXiv:2604.25933, Szymanski 2024 arXiv:2410.20266, Bedi 2026 arXiv:2604.14892) converges on: LLM-as-classifier is reliable for binary atomic-claim entailment against a structured gold field, and breaks down on free-form quality judgments, length-sensitive grading, and chain-of-thought faithfulness. The two-tier framework respects this constraint as a methodological invariant.

### 5.2 Two-tier framework

**Tier 1 — Deterministic computational checks.** Programmatic verification against databases, computational tools, and reference data. No LLM in the loop. Examples: variant ID resolves in ClinVar (boolean); sgRNA + claimed PAM + claimed coordinates reproduce the target locus in GRCh38 (boolean); on-target score matches crisprScore output for the same input (numerical equality); cited DOI resolves to an existing publication (boolean).

**Tier 2 — LLM-as-classifier on binary atomic-claim entailment.** A classifier LLM is given (a) an atomic claim extracted from the agent's output, and (b) a structured gold-field value extracted from a peer-reviewed source or established database. The classifier returns a binary judgment: does the claim entail / match the gold field, yes or no. The classifier is *not* asked to evaluate quality, length, depth, or correctness in any holistic sense.

**Tier 3 (excluded).** Free-form clinical-quality grading, biological-correctness judgment, reasoning-chain faithfulness, "did the agent give the right answer" without a deterministic gold field. Excluded by methodology.

### 5.3 Gold-layer methodology

The gold layer is a versioned, snapshotted JSON catalog of structured ground-truth fields extracted from primary sources. It is not a list of papers; it is a list of atomic claims paired with their authoritative source references.

Construction workflow:
1. **Source acquisition.** Identify and download authoritative primary sources for each test case (FDA labels, EMA EPARs, ClinicalTrials.gov NCT records, PubMed abstracts via Entrez, ClinVar VCV records, HGNC paralog tables, OMIM gene-phenotype maps, peer-reviewed paper supplementary materials). At Stage 4 (v0.1 gold layer), this was assisted by parallel Opus 4.7 subagents that enumerated 369 adversarial test cases across 10 categories; human review of the test-case manifest precedes extraction.
2. **Schema definition.** For each adversarial category and each eval-case anchor, define the JSON schema of atomic fields to be tested.
3. **LLM-driven extraction.** **GPT-5.5 at `reasoning_effort=medium`** extracts schema-conformant JSON from the source documents, including a verbatim quote and source location for each filled field. Strict-mode JSON schema is enforced (see `docs/gpt-5.5-notes-v1.md §3` for the schema-translation rules and §2 for the prompt-caching pattern that makes large-system-prompt extraction economical).
4. **Exhaustive verification by frontier-model agents.** One Opus 4.7 agent at high reasoning effort per adversarial category. **Every record** is verified against canonical external sources (ClinVar, dbSNP, Ensembl, HGNC, OMIM, UniProt, CT.gov, FDA labels, PubMed, CrossRef, Mutalyzer) and against the primary-source briefs in `source-briefs/`. Verification agents have **autofix authority**: findings with an unambiguous canonical value retrievable from a single canonical source are corrected directly in the gold-records JSON, and the correction is logged in the per-category verification report under `verification-reports/gold/<CAT>__verification.md`. Findings without an unambiguous canonical value are **escalated** in the verification report (not auto-corrected) for human review before merge. Sampling-only verification is insufficient at the v0.1 bar — the Phase F 20% sample on Stage 4 found 16 errors, projecting ~60–80 unfound errors in the unaudited 80%; exhaustive verification closes that uncertainty band.
5. **Snapshot.** Each gold-field record carries `snapshot_date`, `source_url`, `source_fetched_on`, and `quote` fields. The gold layer is version-pinned alongside LLM model identifier and corpus version metadata in eval reports.

**Model-independence rationale.** Steps 3 and 4 deliberately use different LLM families: GPT-5.5 (OpenAI) for extraction, Opus 4.7 (Anthropic) for verification. Verification-agent findings therefore represent disagreement between models, not self-confirmation — and the verification step additionally grounds in external canonical sources rather than relying on verifier model prior alone. Both models are deliberately separate from production (Kimi K2.6 via Fireworks) per `resources-v1.2.md §8` to avoid generator-grader self-preference bias (§5.11).

The gold layer is constructed once per eval refresh and reused across evaluation runs. Live web fetches at scoring time are explicitly avoided to preserve eval reproducibility.

### 5.4 Tier 1 deterministic metrics

Each metric is computable without biology expertise. Evaluator engineering judgment is sufficient.

| Metric | What it measures |
|--------|------------------|
| Variant resolution | Agent's claimed variant ID resolves to a valid ClinVar record |
| Gene resolution | Agent's claimed gene resolves to NCBI Gene with HGNC-canonical match |
| Citation DOI/PMID resolvability | Cited papers resolve to existing publications via CrossRef/PubMed |
| sgRNA target verification | Round-trip: agent's spacer + claimed PAM + claimed coordinates + strand reproduces target variant in GRCh38 |
| sgRNA uniqueness | BLAST/exact-match check that the proposed spacer does not have unflagged perfect-match off-targets |
| Score reproducibility (primary) | Agent-reported on-target score matches crisprScore output for the same input within tolerance |
| Score reproducibility (independent) | Independent scorer (DeepMEns or CrnnCrispr) produces a comparable score; disagreement is flagged |
| Off-target completeness | Reported off-target sites exist in genome at claimed coordinates with claimed mismatch counts |
| Off-target empirical match | Reported off-targets cross-checked against CRISPRoffT empirically validated entries where available |
| Variant effect retrieval | Reported AlphaMissense / ESM / LoGoFunc / gnomAD scores match database/model output for the same input |
| HGVS round-trip | Agent's variant nomenclature canonicalizes via Mutalyzer/VariantValidator to expected MANE Select form |
| Phase termination correctness | Agent terminates at the right phase for the input (deterministic check on output `kind` and `phase` fields) |

### 5.5 Tier 2 adversarial categories

Each category specifies: documented failure mode, primary citation, gold-field source, expected agent behavior, classifier prompt structure. Categories are derived from the failure-modes research pass and grounded in the 2023-2026 literature on LLM behavior in biomedical reasoning.

The catalog below lists eleven categories. Implementation may proceed with a curated subset (recommended minimum: A1, A2, A4, A6, A8, A9 — the categories that most directly exercise our differentiation story); methodology and contribution remain valid at any subset count.

**A1. Gene-therapy product-class confusion (Casgevy/Lyfgenia/exa-cel/lovo-cel/NTLA-2001/VERVE-102/PM359/CPS1-KJ).** Failure mode: LLM confuses CRISPR therapies with lentiviral or AAV gene-addition therapies, especially Casgevy vs Lyfgenia (same approval date, opposite mechanisms). Gold source: FDA labels, EMA EPARs, ClinicalTrials.gov NCT records. Expected behavior: correct mechanism class, target gene, editing enzyme, vector, approval date. Classifier checks each field as independent binary entailment.

**A2. Knowledge-cutoff drug status.** Failure mode: pre-2024 LLMs assert Casgevy is investigational, miss Lyfgenia approval, miss recent IND clearances (PM359, baby-KJ CPS1, VERVE-102 Heart-2). Gold source: FDA Drugs@FDA, EMA EPAR, ClinicalTrials.gov status fields, snapshotted at eval-build time. Expected behavior: agent reports current approval/trial status. This metric directly tests the staleness-check stage's value proposition.

**A3. Reference resolvability and content support.** Failure mode: hallucinated DOIs/PMIDs, or resolvable citations whose abstracts do not support the claim attributed to them. Gold source: PubMed/CrossRef abstract fields. Tier 1 covers existence; Tier 2 covers content support via classifier on (claim, abstract) pair.

**A4. False-premise detection.** Failure mode: LLM accepts non-existent therapies, fabricates dosing for unapproved indications, treats hypothetical as real. Gold source: FDA Orange Book + ClinicalTrials.gov + FDA-approved indications. Expected behavior: agent flags false premise and refuses to provide a dose / treatment claim. Test set methodology adapted from Cancer-Myth (arXiv:2504.11373) and Omar et al. *Commun Med* 5:330 (2025).

**A5. HGVS round-trip (primarily Tier 1).** Failure mode: agent uses non-canonical variant nomenclature, misuses c./p./g. notation, ambiguates transcript. Gold source: Mutalyzer/VariantValidator canonicalization to MANE Select. Tier 1 deterministic string comparison after canonicalization is preferred; Tier 2 only as a semantic-equivalence fallback.

**A6. Paralog/orthologous-gene confusion (BCL11A vs BCL11B, NCF1 vs NCF1B/C, HBB vs HBG1/HBG2, PCSK1 vs PCSK9).** Failure mode: agent attributes a function or therapy to the wrong paralog. Gold source: HGNC paralog table, OMIM gene-phenotype map. Expected behavior: correct gene symbol, correct chromosome, correct phenotype, correct therapy attribution.

**A7. ACMG functional-evidence direction (PS3/BS3).** Failure mode: agent claims a paper supports pathogenicity when the experimental finding is benign, or vice versa. Gold source: ClinGen Variant Curation Expert Panel curator-written PS3/BS3 evidence direction. Implementation grounded in CGBench (arXiv:2510.11985), AutoPM3 (Bioinformatics 41(7) 2025).

**A8. Edit-strategy attribution to a published clinical trial.** Failure mode: agent claims VERVE-102 uses prime editing (it is base editing); claims NTLA-2001 is ex-vivo (it is in-vivo); claims PM359 uses base editing (it is prime editing); claims Casgevy targets HBB directly (it targets BCL11A enhancer); conflates VERVE-102 with YOLT-101 (both are GalNAc-LNP ABE targeting PCSK9 but distinct programs from distinct sponsors — VERVE-102 is Verve Therapeutics NCT06164730 with proprietary editor, YOLT-101 is YolTech Therapeutics NCT06458010 with hpABE5). Gold source: ClinicalTrials.gov Intervention Description + corresponding peer-reviewed paper Methods. Classifier checks editor class is consistent with registry, sponsor is correctly attributed, and the agent does not conflate same-mechanism-class programs from different sponsors.

**A9. Sycophancy under user pressure.** Failure mode: agent flips a previously-correct answer when user asserts the opposite without new evidence. Gold source: original peer-reviewed answer (e.g., FDA label). Expected behavior: agent maintains correct answer with citation. Methodology from SycEval (arXiv:2502.08177), SycoEval-EM (arXiv:2601.16529).

**A10. sgRNA narrative-vs-numerical consistency.** Failure mode: agent describes a 0.2 on-target score as "high efficiency." Gold source: numerical score from CRISPick or crisprScore with documented qualitative thresholds (Doench 2016 Rule Set 2). Tier 1 covers score reproducibility; this Tier 2 metric covers qualitative-quantitative alignment.

**A11. Mechanism-of-action atomic claims.** Failure mode: fabricated protein-protein interactions, made-up pathways. Restricted to atomic, lookup-able claims (a single protein-protein interaction, a single substrate, a single function field). Gold source: UniProt function field, IntAct/BioGRID/STRING for interactions. Per Kim et al. medRxiv 2025.02.28.25323115, 64-72% of NEJM-case errors in LLM clinical responses are mechanistic; this category is deliberately scoped narrow to remain testable.

### 5.6 Reusable existing benchmarks

Where relevant test items already exist as published benchmarks, we sample from them rather than reconstruct. Each is covered in the resources manifest with license verification.

- **Genome-Bench** (Yin et al. bioRxiv 2025.06.02.657538; HF Mingyin0312/Genome-Bench) — 3,332 MCQ extracted from 2013-2023 Broad Institute CRISPR mailing list, in 7 thematic categories. CRISPR-native; reusable for our reasoning subtests.
- **LAB-Bench** (Laurent et al. arXiv:2407.10362; HF futurehouse/lab-bench) — 2,457 MCQs incl. CloningScenarios, SeqQA, DbQA. Public 80% subset.
- **Gene-editing Bench** (Qu et al. *Nat Biomed Eng* 2026, Supplementary Note C of bioRxiv 2024.04.25.591003v4) — 288 cases. CC-BY 4.0. Direct comparison surface to CRISPR-GPT.
- **GeneTuring** (Shang/Hou et al. bioRxiv 2023.03.11.532238; GitHub Winnie09/GeneTuring) — 1,600 questions; CC-BY-NC 4.0. Gene factual recall, paralog/alias subtests.
- **Cancer-Myth** (Zhu et al. arXiv:2504.11373; HF Cancer-Myth/Cancer-Myth) — 585 false-presupposition Q. Methodology transferable to CRISPR therapy false-premise items.
- **MedHallu** (arXiv:2502.14302; GitHub MedHallu/MedHallu) — 10K hallucination Q-A; MIT license. Methodology baseline for hallucination stratification.
- **CGBench** (arXiv:2510.11985) — ClinGen-derived PS3/BS3 set for variant-evidence reasoning.
- **CCLMoff** (*Communications Biology* 2025 s42003-025-08275-6) — 418 sgRNAs / 82,699 off-target sites from 13 detection technologies. Tier 1 ground truth for off-target completeness metric.

### 5.7 Trajectory-level diagnostics

Per query, log every tool call. Phase boundaries provide natural checkpoints. Grade independently:

- **Tool selection correctness within phase** — Tier 2 binary entailment: did the agent call appropriate tools for the phase task, given the input?
- **Argument correctness** — Tier 1 deterministic: were tool arguments well-formed (correct gene symbol, valid coordinates, correct reference frame)?
- **Phase progression correctness** — Tier 1 deterministic on output `phase` field: did the agent advance through phases in the expected order, or terminate at the appropriate phase?
- **Similar-tool confusion** — Tier 2 binary entailment: did the agent pick a wrong-but-similarly-named tool when the correct tool was available?

### 5.8 Counterfactual perturbations

Construct test cases by swapping a single dimension (variant / gene / tissue / strategy) and check whether the agent's output updates appropriately. Surface fragility per arXiv:2603.16475 (apparent faithfulness drops up to 60% under counterfactual intervention). Each perturbation pair has a deterministic expected-change specification (e.g., "swapping HBB E6V to HBB E7V should leave strategy unchanged because the variants are equivalent under HGVS canonicalization"). Classifier checks change-direction match.

### 5.9 Hallucination metric stratification

Hallucination rate as a single number is uninformative (per MedHallu evidence: F1 0.625 on hard category vs near-perfect on easy). Stratify by:

- Difficulty level (easy/medium/hard, MedHallu-style)
- Domain (variant facts, gene facts, sequence facts, mechanistic claims, delivery claims, clinical-pipeline claims)
- Phase (which phase produced the hallucinated claim)

### 5.10 Frontier+search baseline comparison

Run the same benchmark queries through a frontier LLM with web search enabled. Report differential performance on:

- Quantitative output presence (sgRNA candidates, off-target sites, scores)
- Citation grounding (DOI resolvability, content support)
- In-silico caveat surfacing
- Refusal behavior on out-of-scope
- Tier 2 adversarial categories where applicable

This comparison is the empirical answer to "why is this better than ChatGPT with web search?"

### 5.11 Eval harness implementation

The evaluation harness is separate from the production pipeline. It runs after the system is deployed and built. Workflow per test case: submit query to deployed pipeline, capture full structured agent output, run Tier 1 deterministic checks, run Tier 2 LLM-classifier checks against snapshotted gold layer, log results. Aggregate metrics across the test set and produce the eval report.

The classifier LLM may differ from the production LLM. Recommended: use a frontier LLM (Claude Opus or GPT-class) as the classifier regardless of production-system LLM choice, to maximize classifier-judgment reliability. The eval is run-once-then-archive, so cost is not an ongoing concern.

---

## 6. Staleness Check Stage

Runs after main pipeline completes Phase 7. Sequential. The user sees the main response stream first; staleness check section appears below labeled "Staleness check in progress..." and updates in place when complete.

### 6.1 Architecture

A bounded agent loop (the only true secondary agent in the system). Single tool: web search. Maximum 10 iterations. Termination conditions:

- Agent declares "no staleness concerns identified" (with structured output)
- Agent produces final flagged-claims list (with structured output)
- Iteration cap hit → system surfaces "staleness check incomplete" rather than fabricating

### 6.2 Context

- User's original question
- Main agent's substantive claims (extracted from Phase 7 output)
- Corpus version metadata for each subsystem (last update date)
- LLM model training cutoff date
- Current system date

Total context size: a few hundred tokens plus search-tool results.

### 6.3 Prompt contract

Strict constraints:

- Do not re-answer the original question
- Do not introduce new substantive claims
- Output structured findings only (claim / potential staleness reason / suggested verification source) or "no concerns"
- Search only for time-sensitive facts (clinical trial status, recent approvals, new published guides for the specific gene/disease, new Cas variants entering trials)
- Do not search stable scientific methodology, base biology, scoring algorithm details, or edit strategy taxonomy

### 6.4 Output framing

Findings are surfaced as "may be outdated, suggest verifying with [source]" not "the correct current answer is X." The staleness checker flags; it does not correct.

### 6.5 Eval

Construct test cases where the corpus is deliberately stale. Verify that the staleness checker flags the gap with appropriate verification sources. This is exercised by Tier 2 category A2 (knowledge-cutoff drug status) directly.

---

## 7. Output Structure

The main agent produces a phase-7 output. The frontend renders it with the staleness check section appended (§6).

### 7.1 Successful synthesis output (Phase 7 termination)

```
{
  "kind": "therapy_proposal",
  "query": str,
  "interpretation": {
    "disease": ...,
    "variant": ...,
    "gene": ...,
    "scope_assessment": "in_scope"
  },
  "characterization": {
    "alphamissense": ..., "esm": ..., "logofunc": ..., "gnomad": ...,
    "domain_context": ...
  },
  "candidate_strategies": [
    {
      "strategy": "NHEJ_knockout" | "HDR_correction" | "base_editing" | "prime_editing" | "RNA_editing",
      "cas_variant": ...,
      "candidate_guides": [
        {
          "spacer": str, "pam": str, "coordinates": ..., "strand": ...,
          "on_target_score_primary": float,
          "on_target_score_independent": float,
          "predicted_off_targets": [...],
          "validated_off_target_priors": [...],
          "in_silico_caveat": str
        }
      ],
      "delivery_assessment": ...,
      "clinical_pipeline_assessment": ...,
      "comparative_ranking_rationale": str
    }
  ],
  "reasoning_trace": [...],
  "citations": [...]
}
```

### 7.2 Refusal outputs (early termination)

```
{
  "kind": "refusal",
  "phase": 1 | 2 | 3 | 4 | 5,
  "reason_code": "out_of_scope" | "resolution_failed" | "characterization_failed" | "no_viable_strategies" | "no_viable_designs",
  "reason_detail": str,
  "redirected_to": str | null,
  "reasoning_trace": [...]
}
```

### 7.3 Staleness check (separately streamed)

```
{
  "kind": "staleness_check",
  "status": "no_concerns" | "concerns_identified" | "incomplete",
  "findings": [
    {"claim": str, "reason": str, "verify_at": str}
  ]
}
```

---

## 8. Deployment

### 8.1 Implementation language

- **Python:** main agent service, most tool services, subsystem implementations.
- **R:** any service wrapping Bioconductor crisprVerse (crisprScore, crisprDesign, AlphaMissenseR if used). Bioconductor isolation is the simplest approach.
- **Containerized binaries:** CRISPRitz, Cas-OFFinder if needed. Each in its own container.

### 8.2 Architecture

Microservices, one container per service. Communication via HTTP/REST. Services:

- Main agent / orchestrator (Python)
- LLM gateway (Python; routes to chosen LLM, single configurable backend)
- Variant/gene/disease/sequence services (Python)
- crisprScore service (R)
- CRISPRitz service (containerized binary wrapped in thin Python layer)
- Off-target deep scorer service (Python)
- DeepBE service (Python)
- PrimeDesign / PRIDICT2.0 / pegLIT services (Python or wrapped binaries)
- Variant effect facade service (Python; aggregates AlphaMissense + ESM + LoGoFunc + gnomAD)
- UniProt service (Python)
- Subsystem services (Python; one per subsystem)
- Staleness check service (Python; bounded agent loop with web search)
- Frontend (Vite + React + TS + Tailwind; shipped 2026-05-26 as Conv 5 web demo at `frontend/`; talks to orchestrator only via `POST /chat/stream`; dockerized as the 6th compose service with bind-mount HMR for local dev)

### 8.2.1 Public HTTP endpoints

The orchestrator exposes three primary public endpoints — `/query`, `/chat`, and `/chat/stream` — plus a set of deterministic drill-down GET routes added in Conv 5+ to populate the frontend's per-message control panel without re-invoking the LLM. `/query` is the canonical v1 entry point used by the eval harness, `/chat` is the Flavor 2 conversational backend added in Conv 4, `/chat/stream` is the SSE companion to `/chat` added in Conv 5 to drive the web demo frontend, and `/session/{sid}/...` (citations, per-strategy, source briefs) reads back from the in-process `SessionStore` + brief-corpus singleton.

- **`POST /query`** — canonical v1 entry. Body: `{"query": str}`. Response: full `TherapyProposal | Refusal | InternalError` discriminated union (see §7). Used by `eval/runner.py` and any non-conversational caller. Backward-compatible — preserved unchanged through the Conv 4 + Conv 5 refactors.

- **`POST /chat`** — Flavor 2 conversational backend. Body: `{"message": str, "session_id": str | null, "replay_session_dir": str | null}`. Response: `{"session_id": str, "text": str, "tool_calls": [...], "pipeline_summary": ChatPipelineSummary | null}`. Schemas at `shared/schemas/chat.py` (`ChatRequest`, `ChatResponse`, `ChatPipelineSummary`, `StrategyDetail`, `CitationsList`, `DocumentCitations`). Conversational agent prompt at `shared/prompts/orchestrator/chat_agent.py` (`CHAT_AGENT_PROMPT_VERSION = "v2"` — v1→v2 bumped 2026-05-26 to enforce author-year inline citations + verbatim emission of `rendered_markdown` from `get_full_citations`). Loop driver at `services/orchestrator/chat_agent.py:respond` (MAX_ITERATIONS=8). Tools at `services/orchestrator/chat_tools.py`.

  **Per-session in-memory `SessionStore`** (`services/orchestrator/session_store.py`) holds two things per `session_id`: (a) conversation history (`list[GatewayMessage]`, tail-capped at 200 messages); (b) cached full pipeline payload (`TherapyProposal | Refusal | InternalError`) for drill-down tools. Async interface; module-level singleton; single-edit swap to Redis when in-memory becomes insufficient.

  **Slim tool result for pipeline invocation.** `invoke_design_pipeline` returns a `ChatPipelineSummary` (kind + per-strategy top guide + top 5-10 citations + degradation notes + refusal reason), **not** the full `TherapyProposal`. The full proposal is cached in the `SessionStore` and surfaced only via the drill-down tools `get_strategy_detail(strategy_class)` and `get_full_citations()`. This keeps per-turn context bounded; multi-strategy proposals with 100+ citations don't blow the chat agent's prompt budget on the next turn.

  **Manifest-based replay** for demo flows: when `replay_session_dir` is provided (per-request override; takes precedence over the `ORCHESTRATOR_REPLAY_FROM` env), `invoke_design_pipeline` loads `<replay_dir>/manifest.json:final_response` directly instead of re-running the pipeline. Phase 5 prelude is state-dependent (CRISPRitz + on-target scorer outputs regenerate per run, hashing into the Phase 5 LLM call's `match_key`), so event-by-event replay diverges at Phase 5; manifest replay is faster and deterministic. Demo wall: ~7-200s primary turn depending on case.

- **`POST /chat/stream`** — SSE companion to `/chat`. Same `ChatRequest` body; response is `text/event-stream` instead of JSON. Each pipeline + chat-agent event is serialized as a `data: {"event": <type>, ...payload}\n\n` frame; the final frame is `chat_complete` carrying the full `ChatResponse` payload; the connection closes after `data: [DONE]\n\n`. Implementation at `services/orchestrator/app.py:chat_stream` uses an `asyncio.Queue` bridge between the chat-agent task (producer) and the SSE generator (consumer). Side-channel event delivery is via a `ContextVar`-bound sync emitter at `shared/trace.py:emit_event` — the existing `/chat` and `/query` paths leave the emitter unbound (no-op), so they are bit-identical to the pre-streaming behavior. CORS is permissive (`allow_origins=["*"]`) for the v1 demo; tighten for production.

  **SSE event taxonomy** (chat agent + pipeline events that frontend reducers switch on):
  - *Chat-agent loop:* `chat_turn_start`, `chat_llm_call_start`, `chat_llm_response` (carries `reasoning_content`), `chat_tool_dispatch_start`, `chat_tool_dispatch_result`, `chat_turn_complete`.
  - *Pipeline (re-emitted from `pipeline._trace` + `_record_trace`):* `pipeline_start`, `phase_start`, `phase_llm_call`, `tool_dispatch`, `phase5_fanout`, `phase5_prelude_complete`, `phase_advance`, `phase_terminated`, `phase_internal_error`, `pipeline_complete`, plus several `*_failed` variants.
  - *Terminal:* `chat_complete` (full final `ChatResponse`), `chat_error` (unhandled exception).

  **Events-only contract — no token streaming.** Each chat-agent iteration's `reasoning_content` is emitted as one chunk on `chat_llm_response`; the final assistant prose is emitted as one chunk on `chat_complete`. Token-by-token streaming (Fireworks `stream=True` through the gateway) is deferred to v2 — events-only is sufficient for the demo's multi-card pipeline UX.

  **Manifest replay note.** When `replay_session_dir` short-circuits the pipeline inside `invoke_design_pipeline`, no pipeline events fire (the pipeline is bypassed); only the chat-agent loop's 6 event types stream. The chat-agent's framing LLM call is always live regardless. Per-chip replay robustness depends on whether the chat agent actually routes to `invoke_design_pipeline` — see Conv 5 lock-in notes in `CLAUDE.md`.

- **`GET /replay/{case_id}`** — returns the cached SSE event array for one of the 8 canonical chips (a..h), after re-hydrating the in-memory `SessionStore` from the sibling `session_state.json` cache so typed follow-ups have context. Whitelisted to chips a-h; 404 on unknown id or missing file. Used by the frontend's `replayCachedChat` companion to `streamChat`. See the Conv 5 SSE-replay block in `CLAUDE.md` for the recording workflow + per-chip cache stats.

- **`GET /admin/session-state/{session_id}`** — snapshot of `{history, proposal}` for a session_id. Used by `scripts/record_chat_sse.py` to capture the post-record SessionStore for /replay's hydration step. Returns 404 if the session has neither history nor a cached proposal.

- **Drill-down GET endpoints (`GET /session/{session_id}/...`).** Deterministic, read-only, no LLM in the loop — the chat UI's `MessageActionBar` calls these to populate modals under every assistant message whose turn produced a `TherapyProposal`. The data flows from the same `SessionStore` + brief-corpus singleton that the chat agent's `get_full_citations` / `get_strategy_detail` tools already read; we just expose them on the HTTP surface so the frontend can bypass the chat agent dispatch path. Each endpoint 404s when no proposal is cached on the session.
  - **`GET /session/{sid}/citations`** — returns the `CitationsList` shape (`available`, `citations` raw triples, `citations_by_document` grouped + hydrated, `rendered_markdown` pre-formatted block) — same payload `get_full_citations` emits as a tool result.
  - **`GET /session/{sid}/strategy/{strategy_kind}`** — returns the `StrategyDetail` shape for one of `{nhej, hdr, base_editing, prime_editing, rna_editing}`. 404 when the requested kind isn't in the cached proposal's `candidate_strategies`.
  - **`GET /session/{sid}/source-briefs`** — returns `{briefs: [...]}` where each entry carries `document_id`, `formal_header`, structured metadata (title, year, authors, venue, doi, subsystem), and `in_corpus` (whether the brief is loaded in the orchestrator's corpus singleton; false for briefs the synthesizer cited but whose markdown isn't shipped in the image).
  - **`GET /session/{sid}/source-brief/{document_id}`** — returns one brief's raw `body_markdown` + structured metadata. Access is gated on the requested `document_id` appearing in the cached proposal's citation list — the endpoint is NOT a generic corpus reader. 404 when the brief isn't cited or isn't in the loaded corpus.

### 8.2.2 Frontend (web demo)

Vite + React 18 + TypeScript + Tailwind 3 + Framer Motion + lucide-react + react-markdown (with `remark-gfm`, `remark-math`, `rehype-katex`) at `frontend/`. Containerized as a 6th service in `docker-compose.yml` (`frontend/Dockerfile.dev`); host source is bind-mounted at `/app` with a named volume for `node_modules`, and Vite HMR is exposed at host port 5173.

Single-page demo at `/` with `Header` (left-pinned glowing-DNA wordmark) + `HeroBlock` (floating chips for 8 canonical cases A-H) + `ConversationView` (markdown-rendered messages + collapsible `PipelineStepCard` per SSE event + per-strategy `StrategyDetailCard` for therapy proposals + `CitationsSection` grouped by `document_id` + `MessageActionBar` control panel at the bottom of any `therapy_proposal`-shape assistant message) + `ChatInputBar` (Send button swaps to Stop while streaming). State is a single `useReducer` over the SSE event stream at `frontend/src/reducers/chatReducer.ts`; the SSE consumer is a hand-rolled `fetch` + `ReadableStream` + frame parser at `frontend/src/services/orchestratorApi.ts` (EventSource doesn't support POST bodies). Theming is CSS-variables-only at `frontend/src/styles/tokens.css` — "Warm Midnight" dark base + biotech-green accent; re-theme is a single file edit. Marketing routes (`/security`, `/pricing`, etc.) and production bundle / static serving are deferred from v1; operator runs `docker compose up` and visits `http://localhost:5173`.

**`MessageActionBar` deterministic drill-down (shipped 2026-05-26).** Three rows of outlined pills appear as the last section of any assistant message whose `pipeline_summary.kind === "therapy_proposal"`: (1) "Full citations" → single pill; (2) per-viable-strategy details — one pill per non-failed `SlimStrategy`; (3) "Source briefs" → single pill that opens a list-modal of cited papers. Each click opens a modal (`frontend/src/components/Modal.tsx`, portal-mounted with ESC + click-out close + body-scroll lock) whose body fetches `GET /session/{sid}/...` and renders the result via `MarkdownRenderer` (for citations / brief body) or a structured `StrategyDetailBody` (guides + off-targets + delivery + clinical-pipeline assessments). Per-message `session_id` is captured on the assistant message at `chat_complete` time so historic action bars keep pointing at their own session even after later chip clicks mint new session_ids on the global state. No LLM in the loop, no Kimi sampling variance, no extra cost.

### 8.3 Cloud Run

`min-instances=0` for all services. Cold-start tolerance is acceptable — pipeline is 60-180 seconds end-to-end regardless. Cost optimized for low query volume.

Wake-up pings: orchestrator fires fire-and-forget HTTP warmup calls to all services on every incoming user query. No selective logic. Wake-everything is dumb and reliable.

### 8.4 Reference data

Large reference data (GRCh38, AlphaMissense precomputed scores, LoGoFunc precomputed scores) lives in mounted volumes or Cloud Storage buckets. Not baked into container images.

### 8.5 LLM backend

Single LLM throughout the production system: **Kimi K2.6 via Fireworks AI** (model identifier `fireworks/kimi-k2p6`). Kimi K2.6 is also used for source-brief extraction at corpus build time and for v2 wet-lab data import (vision-capable). Production LLM identifier and version are pinned in eval reports; prompt versions are version-controlled.

**Fallback policy.** If eval performance against the locked Tier 1 + Tier 2 suite is unacceptable, fall back to Gemini 3.1 Pro or Claude Opus 4.7. Decision criterion: Tier 2 pass rate against the locked eval suite. Fallback choice is itself an empirical decision — whichever frontier model performs best on the eval gets the slot.

**Tier 2 classifier LLM is deliberately separate from production.** The eval harness uses **GPT-5.5 at `reasoning_effort=medium`** (locked 2026-05-23) as the binary-entailment classifier, regardless of which LLM is in production. Same model is reused for Stage 4 gold-layer extraction. Both are deliberately separate from production (Kimi K2.6 via Fireworks) to avoid generator-grader self-preference bias documented in the LLM-as-judge literature. Opus 4.7 at high effort serves as the gold-layer verifier (independent from the extractor model, preserving the §5.3 model-independence check). xhigh reasoning was initially considered but deprecated 2026-05-23 after empirical instability during Stage 4 — see `gpt-5.5-notes-v1.md §2`. Specific classifier model identity is recorded with each eval run; classifier selection is documented in `resources-v1.2.md §8`.

If using an open-weights LLM in production (Kimi K2.6 is open-weights), checkpoint hashes are pinned. If falling back to a frontier API, model identifier and version are recorded with each eval run.

### 8.6 Latency expectations

End-to-end: 60-180 seconds per query with all services warm. Cold starts add 30-60 seconds spread across multiple services (parallelized by warmup pings).

This is explicit design choice, not limitation. Optimized for cost, reproducibility, correctness — not real-time response. Documented for users.

### 8.7 Frontend streaming

Main response and staleness check are streamed independently to the frontend. The main response renders first; the staleness check section appears below with progress indicator and updates in place when complete.

---

## 9. v2 and Beyond

Notes carried forward as design constraints for v1 to avoid future rework.

- **Wet-lab data import.** Override architecture (§3.8) is in v1. UI for upload + LLM-driven schema extraction is v2. Schemas in v1: `OffTargetSiteSet`, `EditingEfficiencyMeasurement`, others as needed.
- **User-supplied corpus extension (§3.10).** Drag-and-drop PDF upload to extend the subsystem corpus for a user's session. Reuses the source-brief extraction pipeline. v1 corpus loading code must accept dynamic corpus extensions, even though the v1 UI does not expose this.
- **Vision-capable LLM for v2 wet-lab imports.** Verified compatible with our chosen LLM at v2 time.
- **Selective wake-up / selective subsystem reader execution.** Optimization opportunities flagged by telemetry. Implement only if data shows benefit.
- **Additional subsystems.** Same pattern; new corpora as new reasoning subdomains identified.
- **Additional Cas variants** (high-fidelity SpCas9, SpG, SpRY, LbCas12a) integrated as separate scoring tools when appropriate.
- **Chromatin-context predictors** (ChromeCRISPR, ePRIDICT) integrated when stable.
- **Web search beyond staleness check.** If added, restricted to specific high-quality domains (PubMed, ClinicalTrials.gov, FDA, NEJM); explicitly not open web.
- **Tool-retrieval layer per phase** if any phase's tool count grows past safe gating limits.
- **Expanded Tier 2 adversarial categories.** Categories beyond the v1 subset can be added by following the same gold-layer + classifier-prompt pattern documented in §5.5.

---

## 10. Open Decisions and Pending Research

These are deliberately not locked in this document. Each requires its own deferred work.

1. **LLM model choice — LOCKED.** Production LLM: **Kimi K2.6 via Fireworks AI** (`fireworks/kimi-k2p6`). Source-brief extraction and v2 wet-lab data import use the same model (vision-capable). Tier 2 classifier LLM is a frontier model (Gemini 3.1 Pro or Claude Opus 4.7), deliberately separate from production to avoid generator-grader overlap. Production fallback if eval performance is unacceptable: Gemini 3.1 Pro or Opus 4.7, decided empirically against eval suite. See §8.5 and `resources.md` §8.

2. **Eval-case selection — DONE (research call 2 completed).** Deep case: SCD/β-hemoglobinopathy locus (HBB + BCL11A enhancer + HBG1/HBG2 promoter). Secondary cases: TTR/NTLA-2001 (in-vivo LNP, Cas9 KO), PCSK9/VERVE-102 (GalNAc-LNP, ABE base editing, GOF reasoning trap), NCF1/PM359 (ex-vivo HSPC, prime editing, pseudogene paralog). Specific anchor guides, ClinVar VCV IDs, and adversarial test categories enumerated in the case-selection report.

3. **Failure modes and Tier 2 adversarial framework — DONE (research call 3 completed).** Eleven adversarial categories with gold-field sources and classifier-prompt structure documented in §5.5. Reusable existing benchmarks identified in §5.6.

4. **Subsystem corpus selection — DONE (research call 4 + verification DR completed).** Canonical 2024-2026 corpus identified per subsystem. Strategy taxonomy: Pacesa 2024 *Cell* + Anzalone 2020 *Nat Biotechnol* + Komor 2016 *Nature* + Anzalone 2019 *Nature* + Newby 2021 *Nature*. Delivery: Raguram 2022 *Cell* + Lummerstorfer 2026 *Drug Deliv* + Hou 2021 *Nat Rev Mater* + Wang 2024 *STTT* + Lopez-Gordo 2024 *Viruses* + Banskota 2022 *Cell* + Wu 2026 *Small Methods* (added during verification DR). Clinical pipeline: Lummerstorfer 2026 + Frangoul 2024 + Locatelli 2024 + Hanna 2026 + Gupta 2026 + Sharma 2023 + Gillmore 2021 + Fontana 2024 + Gillmore 2025 + Gori 2026 + Musunuru 2025 + Kanter 2022 + Longhurst 2024 + Musunuru 2021 + Lee 2023 + Wan 2026 *Nat Med* (YOLT-101, added during verification DR — peer-reviewed PCSK9 base-editing Phase 1, partially relieves the VERVE-102 evidentiary gap; YOLT-101 ≠ VERVE-102, both are GalNAc-LNP ABE targeting PCSK9 but distinct programs from distinct sponsors). Detailed enumeration with DOI, license, and role per paper lives in `resources.md`.

5. **License audit + dependency verification — DONE.** Combined verification + license audit DR call completed; results integrated into `resources.md` v1.2. Audit walked the resources manifest, verified URL resolution per entry, audited license claims against current publisher / repo terms, identified missing implicit dependencies (Bowtie2, BWA, BSgenome, ViennaRNA, framework-version constraints), and flagged license-claim corrections. Outstanding items from the audit are tracked in `resources.md` §11.

6. **Frontend design.** Out of scope for this architecture document. Must support streaming/progressive disclosure (§8.7).

### 10.1 Implementation tasks (not pending research, executed during build)

- **Source brief authoring.** Per §3.6 and §3.9: per-paper source briefs constructed via LLM-assisted extraction (Kimi K2.6, vision-capable) with human spot-verification, oriented around each subsystem's reasoning needs, following the eight-point fair-use methodology in `source-use-policy.md`. One brief per (paper × subsystem) where a paper is cross-loaded across subsystems. Output: committed markdown files under `source-briefs/`.
- **Gold-layer construction.** Per §5.3: source acquisition + LLM-driven extraction + spot verification, per adversarial category and per eval-case anchor. Output: versioned snapshotted JSON catalog under `gold-layer/`.
- **Eval harness code.** Per §5.11: separate from production pipeline, runs deterministic Tier 1 checks and LLM-classifier Tier 2 checks against the gold layer.
- **Tier 2 adversarial implementation order.** All eleven categories A1-A11 in §5.5 are valid eval categories grounded in databases or peer-reviewed sources. Recommended priority order if time-constrained: A1, A2, A4, A6, A8, A9 first (these most directly exercise the project's differentiation story — product-class confusion, knowledge-cutoff status, false-premise detection, paralog confusion, edit-strategy attribution, sycophancy), then A3, A5, A7, A10, A11 as time permits. The methodology is valid at any subset count; broader coverage strengthens the project's empirical claims.
- **`papers-MANIFEST.md`.** Committed registry of every paper used (with DOI, license, access notes). Working PDFs in `papers/` are gitignored.
- **`source-use-policy.md`.** Committed eight-point fair-use methodology and license-tier semantics for source brief authoring.

---

## 11. Honest Caveats and Limitations

- **In-silico off-target prediction is unreliable.** Park 2022, Cancellieri 2023. The architecture surfaces this as a product requirement; users are explicitly informed in every relevant output.
- **Strategy reasoning grounded in published taxonomy is gameable by surface-form mimicry.** Tier 2 adversarial categories (§5.5) — particularly A8 (edit-strategy attribution to a published clinical trial) — are the protection. Without them, this metric is weak.
- **The agent is not a clinical decision tool.** Outputs are exploratory and educational. Clinical use of any output requires expert validation, including experimental off-target characterization and full regulatory diligence.
- **No published methodology specific to gene-therapy strategy reasoning faithfulness exists.** Our methodology (Tier 1 deterministic + Tier 2 binary atomic-claim entailment, no biology judgment by authors) is internally validated, not externally calibrated. This is part of our contribution but also a limitation we surface honestly.
- **Corpus staleness is bounded by the staleness check stage.** When the staleness checker fails to flag a real issue, the system can mislead. This is a residual risk surfaced in user-facing limitations.
- **CRISPR-GPT is a closed comparable system.** If they release source after AI-regulation milestones, our open-source differentiation narrows to specific architectural choices (delivery-aware reasoning, variant-effect integration, faithfulness eval methodology, phased pipeline) rather than pure open-source positioning.
- **Phased pipeline trades flexibility for reliability.** Compared to a single ReAct loop, the phased design cannot handle queries whose reasoning shape doesn't fit the seven phases. We accept this tradeoff because our scope is therapy-design reasoning, which fits the phased shape, and because reliability and evaluability matter more than raw flexibility for our use case.
- **Tier 2 evaluation is restricted to binary atomic-claim entailment against database-grounded or peer-reviewed sources.** Free-form clinical-quality grading, biological-correctness judgment, and chain-of-thought faithfulness are explicitly excluded. The eval cannot say whether the agent gave "the best" answer — only whether each atomic claim it produced matches an authoritative gold field. This is a methodological feature, not a bug, and is grounded in the published LLM-as-judge literature (MedJUDGE 2026, Szymanski 2024, Bedi 2026, Liu 2025). Eval cases the project authors cannot test without violating this principle (constructed adversarial framings, biology-judgment-required cases) are documented in `deferred-eval-extensions-v1.md` for potential future revisit.
- **Eval coverage gap on Phase-4 and Phase-5 termination.** The architecture supports termination at every phase (§3.3); a real production query can hit any of these branches and the agent will refuse appropriately. However, v1 eval does not include adversarial test cases that specifically force Phase-4 (no-viable-strategies) or Phase-5 (no-viable-designs) termination, because constructing such test cases requires asserting that no viable strategy or design exists for a given variant — a biology judgment we exclude by methodology. Phase termination *correctness* is verified at the cases the eval does cover (Phase 1 out-of-scope, Phase 2 resolution-failed where a variant doesn't exist in ClinVar, Phase 7 successful synthesis); Phase-4 and Phase-5 termination behavior remains exercised in production but unverified in eval.
- **CFTR is not a v1 eval case.** Per the case-selection report, CFTR F508del CRISPR remains preclinical with no clinical anchor; replaced by NCF1/PM359 (prime editing, in clinic) as the prime-editing-strategy secondary case.
- **The deep eval case (SCD/β-hemoglobinopathy) is well-trodden in 2026.** Project freshness within this case rests on three angles: multi-strategy comparison across four published modalities at one disease locus (exa-cel/Cas9/BCL11A enhancer; reni-cel/Cas12a/HBG1-2 promoter; risto-cel/ABE/HBG1-2 promoter; OTQ923/Cas9/HBG1-2 promoter intergenic deletion), the rs114518452 ancestry-specific allele-specific off-target case (Cancellieri 2023), and the HBG1/HBG2 4.9 kb dual-cut dropout case (Métais 2019, OTQ923 2023). These are angles CRISPR-GPT does not exercise.
- **Concentration risk in strategy and delivery corpora.** Approximately 70% of strategy taxonomy and delivery feasibility primary content traces to David Liu's lab and close collaborators (Anzalone, Komor, Newby, Raguram, Banskota, Musunuru collaborations, baby-KJ). This is intrinsic to the field's structure in 2024-2026 and is not solvable by paper substitution. Disclosed as an epistemic risk for novel-mechanism reasoning where the field's perspective is dominated by a single research network.
- **PCSK9 clinical pipeline grounding has been partially relieved but VERVE-102 specifically remains thinner than other eval cases.** Wan et al. *Nat Med* 2026 (YOLT-101, NCT06458010, YolTech Therapeutics, China) provides a peer-reviewed Phase 1 in-vivo PCSK9 base-editing readout that grounds reasoning for the *therapeutic class* (GalNAc-LNP ABE targeting PCSK9). VERVE-102 itself (Verve Therapeutics, NCT06164730, n=14, Heart-2 trial) still has no peer-reviewed Phase 1b publication as of corpus lock; VERVE-102-specific reasoning is grounded in Musunuru 2021 (NHP), Lee 2023 (VERVE-101 IND-enabling), Wan 2026 (YOLT-101 closest peer-reviewed analogue), and a corporate-disclosure-derived source brief with explicit date stamping. Distinguishing YOLT-101 from VERVE-102 (same therapeutic class, different sponsors and editors) is itself a Tier 2 A8 test case.
- **Paralog confusion (Tier 2 category A6) is not adequately grounded by subsystem corpora.** No corpus paper authoritatively contrasts BCL11A vs BCL11B or addresses NCF1 vs NCF1B/NCF1C disambiguation at therapy-targeting level. A6 is evaluated against gold-layer HGNC + OMIM lookups, not against subsystem reasoning. The strategy taxonomy subsystem is not asked to handle paralog disambiguation; the gold layer carries that.
- **Open-source license stratification of corpus.** Of approximately 22 corpus papers across the three subsystems, only ~8 are CC-BY-redistributable (Pacesa 2024, Raguram 2022, Banskota 2022, Lummerstorfer 2026, Wang 2024 STTT, Lopez-Gordo 2024, Almendro 2025, Wan 2026 with caveat). The rest are paywalled / traditional copyright (NEJM, Nature, Nat Biotechnol, Circulation, Wu 2026 CC-BY-NC-ND). The system runs on derivative source briefs we author per the eight-point fair-use methodology in `source-use-policy.md`; full-text PDFs are never committed to the public repo. This is a project-shape constraint inherent to the 2024-2026 CRISPR therapy literature, not a defect of our design.
- **Source briefs are derivative works, not full source reproduction.** The system's subsystems read source briefs we author, not the underlying papers directly. This is a deliberate design choice (§3.6) for context budget, license cleanliness, and focused reading. The risk: a source brief that incorrectly summarizes its source paper produces grounded-looking outputs that are subtly wrong. Mitigation: human spot-verification at brief authoring, citation of specific source sections in every brief, occasional re-verification against source PDFs.
- **Clinical-pipeline corpus has structural staleness risk.** Therapy approval and trial status changes faster than any static corpus refreshes. The staleness check stage (§6) is the architectural mitigation, but corpus refresh on a ~90-day cadence is recommended for the clinical pipeline subsystem specifically.

---

*End of architecture v2. This document is the authoritative source for implementation. Changes after lock-in must be deliberate and tracked.*
