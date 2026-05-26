# Stage 1: Tool Registry and Override Architecture — Design

**Date:** 2026-05-12
**Status:** Approved. Implementation plan to follow.
**Scope reference:** `docs/IMPLEMENTATION_PLAN-v1.md` §Stage 1; `docs/architecture-v2.md` §3.3, §3.8, §4.

## Goal

Build the indirection layer the agent will call tools through. Stage 1 is plumbing only: no real tools, no LLM calls, no business logic. Stage 2 fills tools in.

## Code location

All registry primitives live in `shared/`:

```
shared/
├── tool_registry.py       # ToolSpec model, REGISTRY dict, register_tool decorator,
│                          # tools_for_phase()
├── tool_wrapper.py        # async call_tool(name, args, session) — override + dispatch
├── session.py             # Session model carrying overrides
├── termination_tools.py   # six termination handlers (phases 1–6)
├── schemas/
│   ├── __init__.py
│   ├── base.py            # common Pydantic base types
│   └── termination.py     # per-phase termination output schemas
└── errors.py              # UnknownTool, PhaseGateViolation, StrategyGateViolation
```

Reason for `shared/` over orchestrator-local:

1. The Stage 7 eval harness will dispatch tools directly without going through orchestrator HTTP when constructing synthetic sessions with planted overrides.
2. The v2 user-supplied corpus extension (arch §3.10) is structurally the same override pattern and is a natural reuse target.
3. `shared/` already exists from Stage 0 with placeholder modules; this is the established lib home.

Non-orchestrator services do not import these modules in Stage 1.

## Tool registry

`ToolSpec` is a Pydantic model:

```python
class ToolSpec(BaseModel):
    name: str                          # unique, snake_case
    phases: frozenset[int]             # phases that expose this tool
    strategy_classes: frozenset[str] | None
                                       # None = available in all listed phases;
                                       # set   = additionally gated (Phase 5 use)
    input_schema: type[BaseModel]      # args contract
    output_schema: type[BaseModel]
    endpoint_url: str | None           # remote dispatch target (HTTP)
    handler: Callable[..., Awaitable] | None
                                       # local in-process dispatch (async)
```

Exactly one of `endpoint_url` and `handler` is set. Enforced at registration.

A module-level `REGISTRY: dict[str, ToolSpec]` accumulates entries at import time via a `@register_tool(...)` decorator. The decorator wraps a handler (local case) or a stub function annotated with an endpoint URL (remote case).

`tools_for_phase(phase: int, strategy_class: str | None = None) -> list[ToolSpec]` filters REGISTRY for the legal exposed surface per arch §4.8. Used by:

- The orchestrator's Phase-N tool exposure (Stage 6).
- The wrapper's defense-in-depth gate check.
- The Stage 1 test harness directly.

## Override architecture

`Session` is a Pydantic model:

```python
class Session(BaseModel):
    session_id: str
    phase: int
    strategy_class: str | None         # set during Phase 5 fan-out
    overrides: dict[tuple[str, str], Any] = Field(default_factory=dict)
                                       # always empty in v1
```

The override key is `(tool_name, canonical_json(args))`, where `canonical_json` is `json.dumps(args, sort_keys=True, separators=(",", ":"), default=...)` over the validated input model dumped to a dict.

Rationale: matches arch §3.8 pseudocode literally; the v2 wet-lab upload UI inherently knows the exact call signature being substituted; partial-args matching can be layered later as a v2 extension without breaking existing keys.

## Wrapper contract

`async def call_tool(tool_name: str, args: BaseModel | dict, session: Session) -> BaseModel`:

1. Look up `spec = REGISTRY[tool_name]`; raise `UnknownTool` if missing.
2. Gate check: `session.phase in spec.phases` → else `PhaseGateViolation`.
3. Strategy gate (if `spec.strategy_classes` is not None): `session.strategy_class in spec.strategy_classes` → else `StrategyGateViolation`.
4. Validate `args` against `spec.input_schema`; coerce dict → model if needed.
5. Compute `override_key = (tool_name, canonical_json(args))`. If present in `session.overrides`, validate the stored value against `spec.output_schema` and return.
6. Dispatch:
   - `handler` set → `result = await handler(args)`.
   - `endpoint_url` set → `httpx.AsyncClient().post(endpoint_url, json=args.model_dump())`; parse the response JSON.
7. Validate result against `spec.output_schema` and return.

Logging emits structured records at steps 1, 5, 6 (dispatch start), and 7 (dispatch result + duration). Errors at any step log and raise.

## Termination tools

Six tools, one per phase 1–6, registered as local handlers. Phase 7 has no termination tool (synthesis output is the natural termination per arch §3.3). Each tool's `handler` is `return TerminationOutput(**args)` — pure structured-output construction.

| Tool | Phase | Output schema fields |
|------|-------|----------------------|
| `terminate_out_of_scope` | 1 | `reason: str`, `redirection_guidance: str` |
| `terminate_resolution_failed` | 2 | `failed_entity: str`, `entity_kind: Literal["variant","gene","disease"]`, `attempted_queries: list[str]`, `suggestions: list[str]` |
| `terminate_characterization_failed` | 3 | `failed_step: str`, `reason: str`, `partial_results: dict[str, Any]` |
| `terminate_no_viable_strategies` | 4 | `reason: str`, `considered_strategies: list[str]` |
| `terminate_no_viable_designs` | 5 | `per_strategy_failures: dict[str, str]`, `summary: str` |
| `terminate_contextualization_unavailable` | 6 | `unavailable_subsystems: list[str]`, `degradation_note: str` |

The phase state machine (Stage 6) recognizes a termination call as phase-ending. In Stage 1 the wrapper just executes and returns; semantic interpretation is Stage 6's job.

## Strategy-class identifiers

Lower-snake from arch §4.4:

`nhej`, `hdr`, `base_editing`, `prime_editing`, `rna_editing`.

Defined as a `Literal[...]` type in `shared/schemas/base.py` for typecheck-friendly use across modules.

## Test harness

`services/orchestrator/tests/test_tool_wrapper.py`, pytest + pytest-asyncio:

1. **Register-and-call.** A mock tool registered with a local handler; wrapper call invokes handler; result matches.
2. **Override interception.** Pre-populate `session.overrides[(tool_name, canonical_json(args))]`; wrapper returns the stored value; handler is NOT invoked (asserted via spy).
3. **Phase gate violation.** Register a Phase-5 tool; call from `session.phase=2`; raises `PhaseGateViolation`.
4. **Strategy gate violation.** Phase-5 tool gated to `{"base_editing"}`; call with `session.strategy_class="nhej"`; raises `StrategyGateViolation`.
5. **Strategy gate pass.** Same tool with `strategy_class="base_editing"`; succeeds.
6. **Unknown tool.** Call `"does_not_exist"` → `UnknownTool`.
7. **Input validation failure.** Args fail `input_schema` → `pydantic.ValidationError` propagates.
8. **Termination tool.** Call `terminate_out_of_scope` with valid args; returns Pydantic instance of the right schema.

No HTTP path tested in Stage 1 (no remote tools registered). Stage 2 introduces the first remote-handler tests.

## Out of scope for Stage 1

- Real tool implementations (Stage 2).
- Orchestrator-side LLM tool-use formatting and exposure to Kimi K2.6 (Stage 6).
- Phase state machine; recognition of termination as phase-ending (Stage 6).
- Auth for inter-service HTTP (Cloud Run / deployment concern).
- Override UI; v2 wet-lab upload pipeline.
- Cold-start wake-up logic in the orchestrator (Stage 6).

## Conventions chosen by default

- `httpx.AsyncClient` for HTTP dispatch.
- Pydantic v2.
- pytest + pytest-asyncio for tests.
- `frozenset` for `phases` and `strategy_classes` so `ToolSpec` is hashable.
- Decorator-based registration (not a manifest file).

## Definition of done

Per `IMPLEMENTATION_PLAN-v1.md` §Stage 1:

- Mock tool registered, called through wrapper, override observed taking effect.
- Phase-N tool refused from Phase-M context.

Plus, internally:

- All eight test cases above pass.
- `docker compose up --build` still brings every service up green (Stage 1 adds shared-library code; the four service containers continue to start and respond on `/healthz`).
- No real tools registered yet — `REGISTRY` contains only termination tools at Stage 1 end.
