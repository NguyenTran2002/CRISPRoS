# Stage 6 Closeout — Phased Main Pipeline (Orchestrator)

**Date:** 2026-05-23
**Status:** Complete on `main`. Live tests written but unexecuted pending operator authorization.
**Companion docs:** `STAGE6_RESUME.txt` (the dispatcher — deleted in the closeout commit; phase-by-phase build plan + locked decisions captured below before deletion).

## What shipped

Stage 6 builds the seven-phase production agent loop per `architecture-v2.md §3.2` + `IMPLEMENTATION_PLAN-v1.md §Stage 6`. The orchestrator now exposes `POST /query` that drives a CRISPR therapy query through Intake → Resolution → Characterization → Strategy → Per-Strategy Design → Contextualization → Synthesis against the live Stage-2 tool surface and the Stage-5 subsystems, returning a discriminated-union `TherapyProposal | Refusal | InternalError` response per `architecture-v2.md §7`. Production reasoning is Kimi K2.6 via the gateway. Six commits land on `main` (Phases A through G; Phase H is this closeout); the build was single-dev linear with no worktree per the branch-strategy memory.

Test progression: 395 non-slow at Stage-5 close → **484 non-slow passing** at Stage-6 close (+89). Slow suite: 12 → **15 collected** (+3 new live tests for Stage-6, all currently unexecuted).

### Phase A — Gateway tool-call surface

Commit `c64afd3`. The gateway gains opaque pass-through `tools` + `tool_choice` on `ChatRequest`, wire-identical across the Fireworks (Kimi K2.6) and OpenAI (GPT-5.5) branches. `ChatResponse` grows a `tool_calls: list[ToolCall] | None` field carrying the OpenAI-format `{id, type:"function", function:{name, arguments<json-string>}}` triple. `StreamChunk` carries `tool_call_fragments`; `stream_chat` extracts `delta.tool_calls` per chunk and `complete_chat` reassembles by `index` (OpenAI streams `function.arguments` across many fragments — verified in `services/llm-gateway/tests/test_service.py`).

`shared/llm_client.py` mirrors the surface: `chat()` accepts `tools` + `tool_choice` kwargs and translates the wire shape into a flattened client-side `ToolCall(id, name, arguments_json)`, attached to `GatewayResponse.tool_calls`. Decision Q1 (single field vs discriminated-union return type) resolved per default — single field, `None`-by-default; existing subsystem-reader / synthesizer callers never read it and are not broken.

### Phase B — Subsystem wrapper tools in REGISTRY

Same commit `c64afd3`. `SubsystemRequest` lifted from `services/subsystems/app.py` to `shared/schemas/subsystems.py` so both the running service and the new registry stubs import from one home. `shared/subsystem_tools.py` registers three remote-stub tools dispatched via `shared.tool_wrapper.call_tool`:

| Tool | Phase | Endpoint |
|---|---|---|
| `query_strategy_taxonomy_subsystem` | 4 | `http://subsystems:8001/strategy-taxonomy` |
| `query_delivery_subsystem` | 6 | `http://subsystems:8001/delivery` |
| `query_clinical_pipeline_subsystem` | 6 | `http://subsystems:8001/clinical-pipeline` |

The module is side-effect-imported from `services/orchestrator/app.py` next to the other `import shared.*_tools  # noqa: F401` lines, putting the orchestrator at **27 registered tools** (6 termination + 4 resolution + 2 characterization + 12 design + 3 subsystem) once Phase C's required `description` field lands.

### Phase C — `ToolSpec.description` + back-fill

Commit `97f7170`. `description: str` becomes a required field on `ToolSpec` and a required kwarg on `register_tool` (`shared/tool_registry.py`). Every Stage-2 / Stage-6 registration site is back-filled with a single LLM-facing sentence that starts with a verb and names what + when (e.g., `"Look up the ClinVar record for a specified variant; call once the variant token has been extracted from the user's query."`). Differentiation is explicit on the overlap surfaces flagged in the dispatcher: the off-target trio (`score_off_targets_cfd` / `score_off_targets_deep` / `lookup_validated_off_targets`) names the cost/fidelity tier and when to reach for each; the on-target pair (`primary` / `independent`) names ordering and non-redundancy; the prime-editing chain (`design → score → linker`) names pipeline order. Test fixtures across `shared/tests/` and `services/orchestrator/tests/test_stage1_dod.py` are updated with `description="test description"` to satisfy the new required kwarg.

This field is load-bearing for two downstream systems: (a) the Phase-D converter renders it directly into the OpenAI function-tool catalog the LLM picks from, and (b) the Stage-7 grader can score tool-selection correctness against the same human-readable rationale.

### Phase D — Tool-spec converter + ScriptedChatBackend

Commit `6120326`. Two independent units shipped in parallel:

1. **`shared/tool_openai.py`** — `to_openai_function_tools(specs) -> list[dict]` converts each `ToolSpec` to `{type, function:{name, description, parameters}}`. `parameters` runs through `patch_schema_for_strict_mode`, which is now hoisted from `shared/subsystems/llm.py` into `shared/json_schema.py` (both the subsystem reader/synthesizer and the new orchestrator converter need it). The old import path `shared.subsystems.llm.patch_schema_for_strict_mode` is preserved via `__all__` re-export — zero-friction for existing callers.
2. **`shared/agent_backend.py`** — `JSONChatBackend` Protocol (`@runtime_checkable`) plus `GatewayChatBackend` (production passthrough; deferred-import so instantiation is side-effect-free) plus `ScriptedChatBackend` (deterministic test double; yields canned `GatewayResponse`s from a queue, records `.calls` for assertions, raises `RuntimeError` loudly on exhaustion). The Protocol surface is deliberately narrower than `shared.llm_client.chat`: no `max_tokens`, no `response_format`, no `reasoning_enabled` — the agent loop pins those values.

### Phase E — Per-phase prompts + agent loop

Commit `316a643`. The largest commit in the stage; +2474/-5 across 18 files.

**Per-phase prompts** (`shared/prompts/orchestrator/{intake, resolution, characterization, strategy, design, contextualization, synthesis}.py`). Each module exports `SYSTEM_PROMPT` and `PHASE<N>_PROMPT_VERSION = "v1"`. Voice and structure are consistent across phases (PURPOSE / TOOLS AVAILABLE / EXPECTED OUTPUT / RULES). Phase 5's prompt carries a `{strategy_class}` placeholder for sub-loop fan-out; Phase 7 has no tool catalog because it is no-tools synthesis. The tool catalog is rendered dynamically by `shared/prompts/orchestrator/tool_catalog.py:render_tool_catalog` keyed off `ToolSpec.name`, `description`, and `input_schema`, then substituted into the prompt via `render_phase_prompt`.

**Advance schemas** (`shared/schemas/phase_outputs.py`). Seven Pydantic models — `IntakeAdvance`, `ResolutionAdvance`, `CharacterizationAdvance`, `StrategyAdvance`, `StrategyDesignSubResult` (per-strategy sub-loop output for Phase 5), `DesignAdvance` (Phase 5 merged), `ContextualizationAdvance`, `SynthesisAdvance`. Per-tool payload fields are loose `dict`s because `call_tool` has already validated the tool-response shape at dispatch.

**The agent loop** (`services/orchestrator/pipeline.py`). ReAct shape per Decision 1: one assistant turn per step; `tool_calls` trigger `call_tool` dispatch; results return as `role=tool` messages; loop terminates on either a non-tool message or the phase's termination tool. The behavior matrix lives in three top-level maps at `services/orchestrator/pipeline.py:84-130`:

- `PHASE_TERMINATION_TOOL: dict[int, str]` — the single allowed termination-tool name per phase (Phase 7 has none; synthesis IS the exit).
- `PHASE_ADVANCE_SCHEMA: dict[int, type[BaseModel]]` — Pydantic model validating the LLM's structured advance payload (Phase 5 uses `StrategyDesignSubResult` per sub-loop; parent merges).
- `PHASE_PROMPT: dict[int, str]` — system prompt to inject.

`run_phase` runs one phase's loop with iteration cap 8 per Decision 2. Tool-call dispatch on a single LLM turn is concurrent via `asyncio.gather` (Decision 4 — Phase 6 in particular fires multiple subsystem queries in one turn). Termination tools are detected by name **before** dispatch; the loop short-circuits and returns the validated `TerminationOutput`. Content responses are parsed via fence-strip salvage + outermost-`{...}` slice (the Stage-5 fence quirk, ported verbatim from `shared/subsystems/llm.py:_parse_json_payload`) and validated against `PHASE_ADVANCE_SCHEMA[phase]`.

`run_pipeline` orchestrates phases 1 → 7 sequentially with one exception: Phase 5 fans out via `asyncio.gather(..., return_exceptions=True)` over the viable strategies returned by Phase 4, each sub-loop carrying its own `session.strategy_class` so `shared.tool_wrapper._enforce_strategy_gate` narrows the per-strategy tool surface correctly. One strategy failing does NOT block siblings; only all-fail synthesizes a `terminate_no_viable_designs`. Phase 1 cap-hit synthesizes an `out_of_scope` refusal locally per Decision 2. Structured logging per Decision 7: every LLM call + every tool dispatch emits `phase` / `strategy_class` / `iteration` / `tool_name` / `usage`.

**Wire-shape changes load-bearing for ReAct** also land in this commit: `GatewayMessage` / `ChatMessage` widen `MessageRole` to include `"tool"` and gain a `tool_call_id` field. `services/llm-gateway/service.py:_render_message` emits `role=tool` with `tool_call_id` on the OpenAI wire. Without these, tool results cannot be matched back to their originating `tool_call` and Kimi loses the conversation thread.

### Phase F — `POST /query` + canonical output schemas + cold-start wake

Commit `c953089`. Three deliverables:

1. **`shared/schemas/output.py`** — `TherapyProposal` (§7.1), `Refusal` (§7.2), `InternalError`. All `extra="forbid"`, discriminated by a `kind` field. `Refusal` carries `phase` (1-5) + `reason_code` + `detail`; `InternalError` carries `phase` + `detail` and covers Phase 2-6 cap-hits + unexpected failure modes.
2. **`services/orchestrator/response_assembly.py`** — `assemble_response(context)` maps a `PhaseContext` to one of the three response models in priority order: synthesis set → `TherapyProposal` (structured slots from earlier phases take precedence; only `citations` and per-strategy `comparative_ranking_rationale` are adopted from the LLM's free-form synthesis dict); most-recent `phase_terminated` trace event (excluding the Phase-6 degraded-output case) → `Refusal`; most-recent `phase_internal_error` → `InternalError`; fall-through → generic `InternalError`.
3. **`services/orchestrator/app.py`** — `POST /query` accepting `{query, session_id?}` and returning the discriminated-union model dumped to `dict` (FastAPI cannot cleanly represent discriminated unions in OpenAPI; callers match on `kind`). `GatewayChatBackend` is instantiated once in lifespan and is overridable via `app.dependency_overrides` for tests. The cold-start wake helper per CLAUDE.md fires `asyncio.create_task` parallel `GET /healthz` against subsystems / tools-deterministic / tools-ml / llm-gateway on every query; failures are swallowed; `/healthz` itself stays dependency-free.

### Phase G — Slow live integration tests (written, unexecuted)

Commit `f201b4a`. Three `@pytest.mark.slow` tests, none yet run:

- `services/llm-gateway/tests/test_kimi_tool_use.py` — Phase A.6 canary. Trivial `echo` function-tool against `accounts/fireworks/models/kimi-k2p6`. Cost <$0.01 per run.
- `services/llm-gateway/tests/test_gpt55_tool_use.py` — Phase A.7 canary. Mirror against GPT-5.5 at `reasoning_effort=medium` per the locked CLAUDE.md default. Cost <$0.05 per run.
- `services/orchestrator/tests/test_orchestrator_live.py` — Phase G end-to-end. Full HBB E6V query against the running compose stack. Hits `http://localhost:8080/query` (host-mapped) rather than `ASGITransport` because the in-process app cannot reach compose-internal DNS for the subsystems / tools services. Asserts `kind ∈ {therapy_proposal, refusal, internal_error}`; on `therapy_proposal`, validates against the canonical model. Estimated cost ~$0.30–$1.00 per run, wall ~60–300 s.

All three skip gracefully when the relevant key (`FIREWORKS_API_KEY` / `OPENAI_API_KEY`) is unset or the service is unreachable.

## Locked decisions / contracts

These are load-bearing for Stage 7 (eval harness) and any future work that touches the orchestrator surface. Pin them in eval reports per `architecture-v2.md §5.11`.

- **`GatewayResponse.tool_calls: list[ToolCall] | None`** (Phase A). Wire shape `ToolCall(id, name, arguments_json)`. Translated client-side from the OpenAI `{id, type:"function", function:{name, arguments<json-string>}}` triple. Single-field surface, not a discriminated union (Decision Q1 default).
- **`ToolSpec.description: str` required** (Phase C). The Stage-7 grader can read each tool's description directly to score tool-selection correctness; descriptions are written from the LLM's perspective and are not free to drift without a registry-test failure.
- **Per-phase prompt versions.** Each phase module under `shared/prompts/orchestrator/` exports `SYSTEM_PROMPT` and `PHASE<N>_PROMPT_VERSION = "v1"`. Bump the version constant on any non-cosmetic edit; eval reports record the per-phase version.
- **Per-phase advance schemas** in `shared/schemas/phase_outputs.py`. Phase 5 uses `StrategyDesignSubResult` per sub-loop; the parent merges into `DesignAdvance`.
- **Canonical response models** in `shared/schemas/output.py`: `TherapyProposal | Refusal | InternalError`, all `extra="forbid"`, discriminated by `kind`.
- **The behavior matrix** at `services/orchestrator/pipeline.py:84-130` — `PHASE_TERMINATION_TOOL` + `PHASE_ADVANCE_SCHEMA` + `PHASE_PROMPT` + `PHASE_NAME` together fully describe the agent's per-phase contract. Changes here must be paired with prompt edits.
- **Iteration cap = 12 per phase** (Decision 2; raised from 8 → 12 post-closeout to give Kimi K2.6 room for tool-heavy phases like Phase 5 design and Phase 6 multi-subsystem contextualization). Phase 1 cap-hit synthesizes a local `out_of_scope` refusal. Phases 2-6 cap-hit emits `phase_internal_error` → `InternalError` response. Phase 7 cap-hit emits a degraded `TherapyProposal` flagging the truncation.
- **Per-model output-token caps.** Kimi K2.6 calls pin `max_tokens = 8192` via `shared.kimi_params.MAX_TOKENS`; GPT-5.5 calls pin `max_tokens = 16384` via `shared.gpt55_params.MAX_TOKENS` (reasoning-effort `medium` also pinned there). Both modules follow the same "constants-only, no behavior" pattern established by `shared.kimi_params`. The orchestrator agent loop threads `kimi_params.MAX_TOKENS` through `JSONChatBackend.chat()` (Protocol widened post-closeout to accept `max_tokens: int | None = None`).
- **`GatewayMessage` / `ChatMessage` widened to `role="tool"` + `tool_call_id`** (Phase E). Load-bearing for ReAct round-trips.

## Surprises / design notes worth documenting

- **Assistant tool_calls echo.** `GatewayMessage` has no `tool_calls` field on assistant messages, so `pipeline.py` serializes them into `content` as JSON text on the assistant turn that produced them. This keeps the gateway wire shape stable but is a known seam — if live testing shows Kimi K2.6 loses track of in-flight tool_calls when re-reading its own assistant turns, the fix is to add `tool_calls: list[ToolCall] | None` to `GatewayMessage` (mirror the response shape) and have `service.py:_render_message` emit them on the wire.
- **Phase-5 parallelism via `asyncio.gather(..., return_exceptions=True)`.** One strategy's failure does not block siblings; only an all-fail outcome synthesizes a `terminate_no_viable_designs`. The strategy-gate (`shared.tool_wrapper._enforce_strategy_gate`) narrows the per-strategy tool surface correctly because each sub-loop carries its own `session.strategy_class`.
- **Cold-start wake is fire-and-forget.** `asyncio.create_task` parallel `/healthz` on all four backends per CLAUDE.md. Failures are caught and swallowed — a missing backend at wake time does NOT block the main response. The first business endpoint that needs a missing service will surface the failure cleanly via `RemoteDispatchError`.
- **Live orchestrator test hits `localhost:8080`** (host-mapped) rather than `ASGITransport`. The in-process app cannot reach compose-internal DNS for subsystems / tools-deterministic / tools-ml, so the only meaningful integration path is the same host port a real client uses. Container ports stay 8000-8004 for inter-service compose-network calls.
- **Strict-mode salvage on the orchestrator side too.** `pipeline.py:_parse_json_payload` is a verbatim port of `shared/subsystems/llm.py:_parse_json_payload` — fence-strip + outermost-`{...}` slice. The Stage-5 Kimi K2.6 fence quirk applies wherever the model emits JSON, not just to subsystem readers. The duplicated implementation is intentional (the orchestrator does not depend on a private symbol in the subsystems package); if either copy gets a meaningful improvement, port the other.

## Carried-forward to Stage 2 infrastructure rebuild

The 2026-05-23 live retest of `services/orchestrator/tests/test_orchestrator_live.py` against the running compose stack failed at the tool-service layer, not at the orchestrator layer. The orchestrator + Kimi K2.6 path runs; the Stage 2 tool services do not stand up today. This is **Stage 2 infrastructure debt**, not Stage 6 work, but Stage 6 surfaces it.

**Immediate blocker (discovered 2026-05-23 Phase G validation):** `services/tools-deterministic/Dockerfile` does not build. The `vienna-rna` apt package has been removed from current Debian repos. Documented as a new entry under the Stage 2 punch list (see `docs/plans/2026-05-12-stage-2-closeout.md`).

**Even when the build is fixed, the image still needs:**

1. CRISPRitz binary + bioconda layer — Stage 2 punch item **#3**.
2. ~3 GB GRCh38 CRISPRitz indices baked or volume-mounted — Stage 2 punch item **#5**.
3. AlphaMissense precomputed scores volume mount (not in current Dockerfile).
4. Real ML weights for CRISPR-M, DeepBE, DeepMEns, PRIDICT2.0 — Stage 2 punch item **#1**. The Path-B placeholders ship with `IS_PLACEHOLDER = True` and emit `placeholder_untrained_weights`; production needs the real weights.
5. CRISPRoffT bulk DB load — Stage 2 punch item **#4**.
6. R-script live verification against an actually-built Bioconductor session — Stage 2 punch item **#2**.

**What works today vs. what's blocked on the rebuild:**

| Phase | Tools | Today |
|---|---|---|
| 1 | (none — Phase 1 is no-tool intake) | works |
| 2 | `lookup_variant`, `lookup_gene`, `lookup_disease`, `fetch_reference_sequence` | needs `tools-deterministic` image to build; ESM-2 / NCBI / OMIM / HGNC clients themselves are real code paths and would work once the image stands up |
| 3 | `lookup_uniprot_domains`, `characterize_variant_effect` | needs `tools-deterministic` + `tools-ml` images; AlphaMissense volume mount also needed |
| 4 | `query_strategy_taxonomy_subsystem` | works (subsystems image is the Stage-5 image, which already builds) |
| 5 | `design_sgrnas`, `score_on_target_*`, `design_base_edit`, `design_prime_edit`, `score_prime_edit`, `score_off_targets_*`, `search_off_targets_crispritz`, `lookup_validated_off_targets`, `design_epegrna_linker`, `score_rna_on_target` | needs `tools-deterministic` + `tools-ml` images; real ML weights AND CRISPRitz indices AND CRISPRoffT DB also needed for the result to mean anything |
| 6 | `query_delivery_subsystem`, `query_clinical_pipeline_subsystem` | works (subsystems image) |
| 7 | (none — synthesis is no-tool) | works |

**Stage 6 validation surface, as adjusted:** `services/orchestrator/tests/test_orchestrator_e2e_mocked.py` exercises all seven phases end-to-end against the real Fireworks Kimi K2.6 gateway with the three tool services intercepted by `respx` at the httpx layer. Mock responses are schema-conformant SCD/HBB-E6V-shaped payloads (validated against the corresponding `shared.schemas.*` and `shared.subsystems.types` Pydantic models at construction time). This proves the orchestrator pipeline + Kimi tool-call behavior + the canonical `TherapyProposal` response shape; it does NOT prove the tool services themselves. Real end-to-end (real tool services + real ML weights + real CRISPRitz indices) requires the Stage 2 rebuild items above.

## Stage 6 punch list (carried forward to Stage 7 / operator action)

1. **Execute the three live tests** (Phase A.6 Kimi canary, Phase A.7 GPT-5.5 canary, Phase G HBB E6V end-to-end). Operator runs via `pytest -m slow ...` after `docker compose up -d` + `FIREWORKS_API_KEY` / `OPENAI_API_KEY` set. Total estimated cost ~$0.30–$1.00 per Phase-G run; canaries are negligible. The contingency moment for Gemini 3.1 Pro / Opus 4.7 fallback per `resources-v1.2.md §8` lives in Phase A.6: if Kimi K2.6 fails to reliably return parseable `tool_calls`, escalate before Stage 7.
2. **Append any Kimi K2.6 tool-use quirks** observed in live execution to CLAUDE.md alongside the existing Stage-5 fence-quirk note. Specific things to watch: does Kimi emit `tool_calls` consistently under the 27-tool surface at large prompt size? Does it ever stuff `tool_calls` into `content` as raw JSON instead of using the structured field? Does it call the phase's termination tool when it should, or does it free-form a refusal in content? Does Phase 5 parallelism actually fire (verify via the trace log — two `strategy_class` values appearing with overlapping timestamps)?
3. **Stage 9 staleness check** (Decision Q2) remains deferred per `IMPLEMENTATION_PLAN-v1.md §Stage 9`. Per the dispatcher's note, staleness is mitigation, not core — it can be folded in at Stage 9 or cut entirely if scope tightens.
4. **`GatewayMessage.tool_calls` wire-shape upgrade** (see "Surprises" above) — only if live testing surfaces a tool-call echo problem on the assistant-turn rewind path. Pre-emptively adding it before evidence is wasted plumbing.

## What's unlocked for Stage 7

- The eval harness drives the orchestrator end-to-end via `POST /query`. Output is the discriminated-union `TherapyProposal | Refusal | InternalError` and can be matched on `kind` for category assignment per the gold-layer adversarial taxonomy.
- The full reasoning trace is in the response payload (`TherapyProposal.reasoning_trace`, `Refusal.reasoning_trace`). Per-call structured logs include `phase` + `strategy_class` + `iteration` + `tool_name` + `usage`. The Stage-7 Tier-2 grader reads both.
- `PHASE<N>_PROMPT_VERSION` constants are pin-able in eval reports per `architecture-v2.md §5.11`; combined with the canonical `output.py` schemas and the `PHASE_*` behavior matrix, every eval report records exactly which agent contract produced each row.
- `ScriptedChatBackend` and the `JSONChatBackend` Protocol let the Stage-7 harness reproduce specific failures deterministically without spending gateway credits — useful for ratcheting fixes on identified-failure adversarial categories.

## Files added during Stage 6

```
shared/
├── agent_backend.py                              (new — Phase D.1.b)
├── json_schema.py                                (new — Phase D.1.a; lift)
├── subsystem_tools.py                            (new — Phase B)
├── tool_openai.py                                (new — Phase D.1.a)
├── prompts/orchestrator/                         (new directory — Phase E.1)
│   ├── __init__.py
│   ├── characterization.py
│   ├── contextualization.py
│   ├── design.py
│   ├── intake.py
│   ├── resolution.py
│   ├── strategy.py
│   ├── synthesis.py
│   ├── tool_catalog.py
│   └── tests/test_phase_prompts.py
└── schemas/
    ├── output.py                                 (new — Phase F)
    ├── phase_outputs.py                          (new — Phase E.1)
    └── subsystems.py                             (new — Phase B; lifted)

services/orchestrator/
├── app.py                                        (modified — Phase B side-effect import, Phase F POST /query + lifespan)
├── pipeline.py                                   (new — Phase E.2)
├── response_assembly.py                          (new — Phase F)
└── tests/
    ├── test_pipeline.py                          (new — Phase E)
    ├── test_query_endpoint.py                    (new — Phase F)
    └── test_orchestrator_live.py                 (new — Phase G, @slow)

services/llm-gateway/
├── schemas.py                                    (modified — Phase A tool_calls + Phase E role=tool)
├── service.py                                    (modified — Phase A tools/tool_choice + tool_call accumulation + Phase E _render_message)
└── tests/
    ├── test_service.py                           (modified — +37 tool-call + role=tool tests)
    ├── test_kimi_tool_use.py                     (new — Phase G, @slow)
    └── test_gpt55_tool_use.py                    (new — Phase G, @slow)

shared/llm_client.py                              (modified — ToolCall + tool_calls field + role=tool + tool_call_id)
shared/subsystems/llm.py                          (modified — re-export patch_schema_for_strict_mode)
shared/tool_registry.py                           (modified — Phase C required description)
shared/{characterization,design,resolution,subsystem,termination}_tools.py
                                                  (modified — Phase C description back-fill)
```

## Commits

Six commits from `c64afd3` (Phase A + B) through `f201b4a` (Phase G); see `git log f6ebf22..HEAD --oneline`. Conventionally prefixed (`feat(stage6)`, `test(stage6)`). The Phase H closeout commit (this document + STAGE6_RESUME.txt deletion + CLAUDE.md update) follows.

## Test count progression

| Checkpoint | Non-slow | Slow (collected) |
|---|---|---|
| Stage 5 close | 395 | 12 |
| Post Phase A + B (gateway tool-calls + subsystem tools) | 410 | 12 |
| Post Phase C (description back-fill) | 410 | 12 |
| Post Phase D (converter + ScriptedChatBackend) | 430 | 12 |
| Post Phase E (prompts + agent loop) | 460 | 12 |
| Post Phase F (POST /query + output schemas) | 484 | 12 |
| Post Phase G (live tests written) | **484** | **15** |

All 484 in the default run; 15 `@pytest.mark.slow` tests are opt-in (`pytest -m slow`) and require live gateway keys + the running compose stack. Three of those 15 are new in Stage 6 and remain unexecuted at closeout time.

---

## Session addendum — Phase G end-to-end validation (2026-05-23, later same day)

After the initial Stage-6 closeout document above was written, Phase G live testing surfaced multiple bugs hiding behind each other. Each was diagnosed and fixed in the same session; Phase G now PASSES end-to-end with `kind=therapy_proposal`. Seven follow-up commits landed (commit hashes are best-effort; `git log` is authoritative):

### What changed after the initial closeout

| Commit | Topic | Headline change |
|---|---|---|
| `d7d741e` | Kimi sampling params | New `shared/kimi_params.py` locks temperature=1.0, top_p=0.95 + the 5 stripped params; defaults in `_ChatRequestBody` + `chat()` source from it; orchestrator pipeline passes `kimi_params.TEMPERATURE`. Mirrors MyLLM's preset-table pattern. |
| `ecfb7e6` | Per-model output budgets | New `shared/gpt55_params.py` (REASONING_EFFORT="medium", MAX_TOKENS=16384); Kimi MAX_TOKENS=8192 added; `PHASE_ITERATION_CAP` raised 8→12; `agent_backend.JSONChatBackend` widened with `max_tokens` kwarg. |
| `52ba22f` | Settings decoupling (Option B) | `shared/config.py` split: base `Settings` (cross-cutting only) + `ToolsDeterministicSettings` subclass (OMIM/NCBI/etc. required). Orchestrator container can now `get_http_client()` without OMIM/NCBI env vars. |
| `90b4a1f` | Wire-shape parity + mock pivot | `GatewayMessage` + `ChatMessage` gain native `tool_calls` + `reasoning_content` on assistant role. `_render_message` emits OpenAI-native shape (null content + nested tool_calls + optional reasoning_content). `pipeline.py:_assistant_tool_calls_message` rewritten to use native fields. **Phase G live test pivoted** from real-backend to httpx-mocked-tools (real LLM gateway) via `test_orchestrator_e2e_mocked.py` — `test_orchestrator_live.py` removed; Stage 2 docker debt documented as the blocker. |
| `1de24b2` | Test infrastructure | ASGITransport doesn't fire FastAPI lifespan → `app.dependency_overrides[get_backend]` injection. respx `assert_all_mocked=False` returns empty 200s for unmatched URLs → explicit `pass_through()` for the LLM gateway URL. |
| `418c11d` | Per-phase iter cap + doubled Kimi max_tokens | `PHASE_ITERATION_CAP` from global int → per-phase dict `{1:3, 2:8, 3:6, 4:6, 5:20, 6:8, 7:3}`. `kimi_params.MAX_TOKENS` doubled 8192 → 16384. |
| `580a2d3` | Pipeline lifecycle events → trace | New `_trace(context, logger, level, event, **fields)` helper that appends to `PhaseContext.reasoning_trace` AND emits via structlog in one call. ~10 event sites converted; `pipeline_start`, `phase_start`, `phase_llm_call`, `phase_advance`, `tool_dispatch`, `phase5_fanout`, `pipeline_complete` (and more) now flow into the response payload's `reasoning_trace` for Stage-7 grading. |
| `113d536` | Diagnostic removed | `GATEWAY_OUTBOUND_DIAG` print from `service.py` removed (was added 2026-05-23 to investigate the apparent 550-token prompt gap; gap was a red herring resolved by cumulative fixes). |

### Phase G live outcome (2026-05-23, post-fixes)

Final live Phase G run against `docker compose up -d` (Fireworks Kimi K2.6 live + respx-mocked tool services):

```
Phase G E2E (mocked): kind=therapy_proposal, wall=446.4s, phases=[1, 2, 3, 4, 5, 6, 7], strategies=['hdr', 'base_editing']
Phase G E2E (mocked): event_counts={'pipeline_start': 1, 'phase_start': 8, 'phase_llm_call': 21, 'phase_advance': 8, 'tool_dispatch': 20, 'phase5_fanout': 1, 'advance_payload_invalid': 1, 'pipeline_complete': 1}
PASSED
```

Full 7-phase pipeline ran. Phase 5 parallel fan-out fired (both HDR + base_editing sub-loops). 20 tool dispatches across the run. 21 LLM round-trips. Synthesis emitted an 8450-char `TherapyProposal`. Cost ~$0.40, wall ~7:30.

### Lessons learned worth carrying forward

1. **MyLLM is the canonical reference for Kimi K2.6 behavior.** Lives at `/Users/nnt/Documents/Developer/MyLLM/`. Any future Kimi-related work (Stage 5 backward fix, Stage 7 grader path, fallback frontier model addition) should diff against MyLLM's `backend/app/{models/llm_models.py, services/llm_service.py}` BEFORE proposing changes.

2. **Wire-shape parity is non-negotiable for multi-turn agentic flow.** The "smuggle tool_calls into content as JSON" workaround the Phase-E author chose was the dominant blocker for Phase G — not parameter tuning, not prompt design. The agent's "memory" of what it said on turn N must look identical to what it actually said on turn N (native `tool_calls` + native `reasoning_content`). litellm #26156 + open-webui #23175 corroborate this is a class of issue specific to Kimi K2.6 + similar reasoning models on Fireworks. Verified live as the binding fix.

3. **Per-model sampling-param specs in their own module.** `shared/kimi_params.py` pattern: lock benchmark-correct values in a constants module, comment that any future model needs its own block, never share defaults across models. Stage-3-era convenience defaults (`temperature=0.0`) caused invisible quality regression for a year before Phase G surfaced it.

4. **Settings should not be a god-class.** When `shared/config.py` requires every env var from every service at instantiation time, the cross-service compose layout has to either replicate every var into every container or refactor. We refactored. Good template for future per-service config additions.

5. **respx pass-through is opt-in.** `assert_all_mocked=False` doesn't enable pass-through, it just suppresses "unused mock" assertion. Mocked URLs return empty 200s; everything else needs an explicit `.pass_through()` route or it gets silently dropped.

### Test count progression — final

| Checkpoint | Non-slow | Slow (collected) |
|---|---|---|
| Stage 5 close | 395 | 12 |
| Stage 6 close (initial doc above) | 484 | 15 |
| Post Kimi params + gpt55 params + per-phase iter cap + parity fix + Settings split + trace fix + tests | **491** | **15 + 1 mocked Phase G** |

Phase G live integration test (the mocked variant) is gated on Fireworks API availability + `docker compose up -d`; otherwise skips. Two gateway tool-call canaries (Phase A.6 + A.7) plus the Phase-G mocked end-to-end form the Stage-6 live-validation surface.

### Next stage

Stage 5 backward fix (apply the locked Kimi params to `shared/subsystems/llm.py`, then 3-way A/B/C eval on the strategy-taxonomy slice). Detailed dispatcher in `STAGE5_KIMI_FIX_RESUME.txt` (gitignored). Stage 7 follows.
