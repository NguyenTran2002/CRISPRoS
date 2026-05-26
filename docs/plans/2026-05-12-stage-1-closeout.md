# Stage 1 Closeout — Tool Registry and Override Architecture

**Date:** 2026-05-12
**Status:** Complete on local `main`.
**Companion docs:** `2026-05-12-stage-1-tool-registry-design.md`, `2026-05-12-stage-1-tool-registry-plan.md`.

## What shipped

All in `shared/` unless noted:

- `errors.py` — `ToolRegistryError` base; `UnknownTool`, `PhaseGateViolation`, `StrategyGateViolation` with structured context attributes.
- `schemas/base.py` — `StrategyClass = Literal["nhej", "hdr", "base_editing", "prime_editing", "rna_editing"]`, `Phase = Literal[1..7]`, `STRATEGY_CLASSES` frozenset.
- `schemas/termination.py` — six per-phase termination output models (`TerminateOutOfScope`, `TerminateResolutionFailed`, `TerminateCharacterizationFailed`, `TerminateNoViableStrategies`, `TerminateNoViableDesigns`, `TerminateContextualizationUnavailable`), all `extra="forbid"`, strategy-typed fields where applicable.
- `tool_registry.py` — frozen `ToolSpec` Pydantic model with `arbitrary_types_allowed=True` and an exactly-one-of `endpoint_url`/`handler` validator; module-level `REGISTRY: dict[str, ToolSpec]`; `@register_tool(...)` decorator (raises on duplicate names); `tools_for_phase(Phase, StrategyClass | None) -> list[ToolSpec]`.
- `session.py` — `Session` Pydantic model (`session_id`, `phase: Phase`, `strategy_class: StrategyClass | None`, `overrides: dict[OverrideKey, Any]`); `canonical_json(BaseModel | dict) -> str` using `sort_keys=True`, `separators=(",", ":")`, `model_dump(mode="json")`; `OverrideKey = tuple[str, str]`.
- `tool_wrapper.py` — async `call_tool(tool_name, args, session)` doing: unknown-tool check → phase gate → strategy gate → args coercion/validation → override lookup → dispatch (local handler or remote `httpx.AsyncClient` POST) → output validation. Helpers `_coerce_args`, `_to_validatable`, `_lookup_override`, `_enforce_phase_gate`, `_enforce_strategy_gate`, `_dispatch`.
- `termination_tools.py` — registers six termination handlers, each `return args`.
- `services/orchestrator/tests/test_stage1_dod.py` — three integration tests that satisfy the IMPLEMENTATION_PLAN §Stage 1 DoD literally.

`REGISTRY` is populated with exactly the six termination tools at end of Stage 1. No real tools yet — Stage 2 fills those.

## Verification

- `pytest -v` → 58 passed (4 errors + 3 schemas_base + 9 termination_schemas + 6 tool_registry + 3 tools_for_phase + 6 session + 12 tool_wrapper + 12 termination_tools + 3 stage1_dod).
- `ruff check .` → clean.
- `ruff format --check .` → 37 files already formatted.
- `mypy shared services/orchestrator/tests` → clean.
- `docker compose up --build` → all four services come up healthy; orchestrator `/healthz` on host port 8080 returns `{"status":"ok"}`; the other three services respond on their compose-internal DNS names.

## Deviations from the plan

Minor, all motivated by lint/type-check feedback or trivial deduplication. None changed the contract.

- `Session.phase` tightened from `int` to `Phase` literal mid-stage (Task 6 post-review).
- `tools_for_phase` parameters tightened to `Phase` / `StrategyClass` mid-stage (Task 7 post-review).
- `per_strategy_failures: dict[StrategyClass, str]` and `considered_strategies: list[StrategyClass]` in `termination.py` tightened from plain `str` (Task 3 post-review).
- `_isolate_registry` fixtures annotated `-> Iterator[None]` instead of `-> None` (generator return type; mypy strict requirement).
- `ToolSpec` validator error message pinned with `match="exactly one of endpoint_url or handler"` in the rejection-case tests.
- `pytest.raises(Exception)` narrowed to `pytest.raises(ValidationError)` in `test_session.py` (ruff B017).
- `register_tool` docstring corrected from "the wrapper will dispatch via HTTP" to accurately describe remote-stub registration deferring dispatch to `call_tool`.
- `from shared.session import canonical_json` and other helper imports hoisted to module-top in `tool_wrapper.py` (no cycles today; the plan's function-local imports were defensive-by-default).
- Stage 1 closeout uses two commits instead of the plan's one (mypy fixes separated from the `CLAUDE.md` status marker).

All other test/code listings landed verbatim from the plan.

## Stage 2 punch list

The final reviewer flagged seven items deliberately deferred from Stage 1 that should land before Stage 2 adds real tools. In rough priority order:

1. **Tighten `ToolSpec.phases` to `frozenset[Phase]` and `strategy_classes` to `frozenset[StrategyClass] | None`** (`shared/tool_registry.py`). Removes the `# type: ignore[arg-type]` workaround on `tools_for_phase(99)` in `test_tools_for_phase.py:82`. Catches typos like `phases=frozenset({8})` at registration time.
2. **Shared `httpx.AsyncClient` with explicit timeout.** Per-call `AsyncClient()` in `_dispatch` loses connection pooling. Stage 6's wake-everything pattern and Stage 5 fan-out will issue many concurrent calls. Add a module-level lazy client + `httpx.Timeout(...)` configured for ML scorer latency, plus a FastAPI lifespan close hook in the orchestrator.
3. **Error translation at the HTTP boundary.** `resp.raise_for_status()` currently lets raw `httpx.HTTPStatusError` propagate. Wrap in a new `RemoteDispatchError(ToolRegistryError)` so orchestrator code only catches `ToolRegistryError | ValidationError`.
4. **Regression test: override short-circuits remote dispatch.** Currently no test pins that an override on a tool with `endpoint_url` skips the HTTP call. Add a monkeypatched httpx test that would explode on `.post()` and verifies it is not invoked when an override is present.
5. **Wire `import shared.termination_tools` into orchestrator startup.** Currently the import happens only in tests. Production `REGISTRY` will be empty unless the orchestrator imports the module at startup (`services/orchestrator/app.py` or `__init__.py`).
6. **Structured logging in `call_tool`.** The design doc commits to structured records at lookup / dispatch-start / dispatch-result. Either implement (5-line `logger.debug(...)` calls) or amend the design doc to defer explicitly.
7. **Unify `_isolate_registry` fixture variants.** Three slightly different patterns across `test_tool_registry.py`, `test_tool_wrapper.py`/`test_tools_for_phase.py`, and `services/orchestrator/tests/test_stage1_dod.py`. Extract into a shared `conftest.py` helper.

These are not Stage 1 defects. They are forward-looking improvements the final review surfaced.

## Open behavioral notes

- `_lookup_override` returns `None` for both "no override" and "override is literally `None`". For Stage 1 (overrides always empty) and Stage 2 (no tool legitimately overrides to None), this is fine. If a future stage needs to disambiguate, introduce a sentinel.
- `canonical_json` over a raw dict path does not register a `default=` encoder; non-JSON-native types (datetime, UUID, Decimal) fed via dict will raise. The BaseModel path uses `model_dump(mode="json")` and handles these cleanly. LLM-supplied args are JSON-native in v1, so this gap is theoretical.
- `extra="forbid"` on `TerminationOutput` is verified by `test_termination_output_forbids_extra_fields`; an LLM hallucinating unknown fields will be rejected.

## Files added during Stage 1

```
shared/
├── errors.py                  (new)
├── schemas/
│   ├── __init__.py            (new — replaces single-file schemas.py placeholder)
│   ├── base.py                (new)
│   └── termination.py         (new)
├── session.py                 (new)
├── termination_tools.py       (new)
├── tool_registry.py           (new)
├── tool_wrapper.py            (new)
└── tests/
    ├── __init__.py            (new)
    ├── test_errors.py         (new)
    ├── test_schemas_base.py   (new)
    ├── test_session.py        (new)
    ├── test_termination_schemas.py (new)
    ├── test_termination_tools.py   (new)
    ├── test_tool_registry.py  (new)
    ├── test_tool_wrapper.py   (new)
    └── test_tools_for_phase.py (new)

services/orchestrator/tests/
├── __init__.py                (new)
└── test_stage1_dod.py         (new)

docs/plans/                    (new directory)
├── 2026-05-12-stage-1-tool-registry-design.md
├── 2026-05-12-stage-1-tool-registry-plan.md
└── 2026-05-12-stage-1-closeout.md   (this file)
```

Existing placeholder `shared/schemas.py` deleted in Task 2.

## Commits

21 commits from `c449668` (pre-Stage-1) through `3c0085d` (Stage 1 status marker). See `git log c449668..HEAD --oneline` for the full sequence; commits are conventionally prefixed (`feat(stage1)`, `refactor(stage1)`, `test(stage1)`, `docs`).
