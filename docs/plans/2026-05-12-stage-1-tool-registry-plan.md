# Stage 1: Tool Registry and Override Architecture — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the indirection layer the agent will call tools through — registry, override-aware wrapper, phase-aware gating, six termination tools — with zero real tools registered.

**Architecture:** All primitives live in `shared/` (importable by orchestrator now and the Stage 7 eval harness later). Tools are registered via a decorator into a module-level `REGISTRY` dict. The wrapper validates inputs, consults `session.overrides` first, then dispatches to either an in-process async handler or a remote HTTP endpoint via `httpx.AsyncClient`. Phase and strategy-class gating happen inside the wrapper as defense-in-depth.

**Tech Stack:** Python 3.13, Pydantic v2, httpx (async), pytest + pytest-asyncio, structlog. Local dev under `.venv` at repo root per CLAUDE.md.

**Design reference:** `docs/plans/2026-05-12-stage-1-tool-registry-design.md`. Architecture reference: `docs/architecture-v2.md` §3.3 (termination tools), §3.8 (overrides), §4 (phase tool surface). Plan reference: `docs/IMPLEMENTATION_PLAN-v1.md` §Stage 1.

---

## Prerequisites

Activate the venv and install the project in editable mode with dev extras. This makes `shared` importable system-wide for pytest and gives us ruff/mypy/pytest.

```bash
cd /Users/nnt/Documents/Developer/CRISPRoS
source .venv/bin/activate
pip install -e ".[dev]"
```

Verify by running `pytest --collect-only` — should report zero tests but exit 0.

Project conventions to follow at every commit:
- Code only runs inside `.venv` or Docker (CLAUDE.md "strict execution rule").
- Do not modify `docs/architecture-v2.md`, `docs/IMPLEMENTATION_PLAN-v1.md`, or any other locked doc.
- Conventional commit prefixes (`feat:`, `test:`, `refactor:`).
- Run `ruff check` and `ruff format` before each commit.

---

## Target file tree at end of Stage 1

```
shared/
├── __init__.py                    # existing
├── llm_client.py                  # existing placeholder
├── logging.py                     # existing placeholder
├── errors.py                      # NEW — registry/wrapper exceptions
├── tool_registry.py               # NEW — ToolSpec + REGISTRY + decorator + tools_for_phase
├── tool_wrapper.py                # NEW — async call_tool
├── session.py                     # NEW — Session model + canonical_json
├── termination_tools.py           # NEW — registers six termination handlers
├── schemas/
│   ├── __init__.py                # NEW
│   ├── base.py                    # NEW — StrategyClass literal, common types
│   └── termination.py             # NEW — six phase-specific output models
└── tests/
    ├── __init__.py                # NEW
    ├── test_errors.py             # NEW
    ├── test_schemas_base.py       # NEW
    ├── test_termination_schemas.py # NEW
    ├── test_tool_registry.py      # NEW
    ├── test_session.py            # NEW
    ├── test_tools_for_phase.py    # NEW
    ├── test_tool_wrapper.py       # NEW
    └── test_termination_tools.py  # NEW

services/
└── orchestrator/
    └── tests/
        ├── __init__.py            # NEW
        └── test_stage1_dod.py     # NEW — explicit Stage 1 DoD harness
```

The existing `shared/schemas.py` placeholder is DELETED in Task 2 (we replace it with the `shared/schemas/` package).

---

### Task 1: Error types

**Files:**
- Create: `shared/errors.py`
- Test: `shared/tests/__init__.py` (empty marker), `shared/tests/test_errors.py`

**Step 1: Write the failing test**

Create `shared/tests/__init__.py` empty.

`shared/tests/test_errors.py`:

```python
"""Tests for shared/errors.py."""

import pytest

from shared.errors import (
    PhaseGateViolation,
    StrategyGateViolation,
    ToolRegistryError,
    UnknownTool,
)


def test_unknown_tool_is_registry_error() -> None:
    err = UnknownTool("foo")
    assert isinstance(err, ToolRegistryError)
    assert "foo" in str(err)


def test_phase_gate_violation_carries_context() -> None:
    err = PhaseGateViolation(tool_name="t", current_phase=2, allowed_phases=frozenset({5}))
    assert err.tool_name == "t"
    assert err.current_phase == 2
    assert err.allowed_phases == frozenset({5})
    assert "phase 2" in str(err).lower()


def test_strategy_gate_violation_carries_context() -> None:
    err = StrategyGateViolation(
        tool_name="t",
        current_strategy="nhej",
        allowed_strategies=frozenset({"base_editing"}),
    )
    assert err.current_strategy == "nhej"
    assert "nhej" in str(err)


def test_errors_are_raisable_and_catchable() -> None:
    with pytest.raises(ToolRegistryError):
        raise UnknownTool("foo")
    with pytest.raises(ToolRegistryError):
        raise PhaseGateViolation(tool_name="t", current_phase=1, allowed_phases=frozenset({2}))
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_errors.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'shared.errors'`.

**Step 3: Write minimal implementation**

`shared/errors.py`:

```python
"""Exceptions raised by the tool registry and wrapper."""

from __future__ import annotations


class ToolRegistryError(Exception):
    """Base for all tool registry / dispatch errors."""


class UnknownTool(ToolRegistryError):
    def __init__(self, tool_name: str) -> None:
        super().__init__(f"Unknown tool: {tool_name!r}")
        self.tool_name = tool_name


class PhaseGateViolation(ToolRegistryError):
    def __init__(
        self, *, tool_name: str, current_phase: int, allowed_phases: frozenset[int]
    ) -> None:
        super().__init__(
            f"Tool {tool_name!r} not legal in phase {current_phase}; "
            f"allowed phases: {sorted(allowed_phases)}"
        )
        self.tool_name = tool_name
        self.current_phase = current_phase
        self.allowed_phases = allowed_phases


class StrategyGateViolation(ToolRegistryError):
    def __init__(
        self,
        *,
        tool_name: str,
        current_strategy: str | None,
        allowed_strategies: frozenset[str],
    ) -> None:
        super().__init__(
            f"Tool {tool_name!r} not legal for strategy {current_strategy!r}; "
            f"allowed strategies: {sorted(allowed_strategies)}"
        )
        self.tool_name = tool_name
        self.current_strategy = current_strategy
        self.allowed_strategies = allowed_strategies
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_errors.py -v
```
Expected: 4 passed.

**Step 5: Commit**

```bash
ruff format shared/errors.py shared/tests/
ruff check --fix shared/errors.py shared/tests/
git add shared/errors.py shared/tests/__init__.py shared/tests/test_errors.py
git commit -m "feat(stage1): add tool registry error types"
```

---

### Task 2: Base schema types (StrategyClass literal)

**Files:**
- Delete: `shared/schemas.py` (existing placeholder)
- Create: `shared/schemas/__init__.py`, `shared/schemas/base.py`
- Test: `shared/tests/test_schemas_base.py`

**Step 1: Write the failing test**

`shared/tests/test_schemas_base.py`:

```python
"""Tests for shared/schemas/base.py."""

import pytest
from pydantic import BaseModel, ValidationError

from shared.schemas.base import STRATEGY_CLASSES, StrategyClass


def test_strategy_classes_complete() -> None:
    assert STRATEGY_CLASSES == frozenset(
        {"nhej", "hdr", "base_editing", "prime_editing", "rna_editing"}
    )


def test_strategy_class_accepts_valid() -> None:
    class M(BaseModel):
        s: StrategyClass

    for v in STRATEGY_CLASSES:
        assert M(s=v).s == v


def test_strategy_class_rejects_invalid() -> None:
    class M(BaseModel):
        s: StrategyClass

    with pytest.raises(ValidationError):
        M(s="cas9")  # type: ignore[arg-type]
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_schemas_base.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'shared.schemas.base'`.

**Step 3: Write minimal implementation**

Delete the placeholder file:

```bash
rm shared/schemas.py
```

Create `shared/schemas/__init__.py`:

```python
"""Cross-service Pydantic schemas (tool I/O contracts, termination outputs, etc.)."""
```

Create `shared/schemas/base.py`:

```python
"""Common Pydantic types reused across schemas."""

from __future__ import annotations

from typing import Literal

StrategyClass = Literal["nhej", "hdr", "base_editing", "prime_editing", "rna_editing"]

STRATEGY_CLASSES: frozenset[str] = frozenset(
    {"nhej", "hdr", "base_editing", "prime_editing", "rna_editing"}
)
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_schemas_base.py -v
```
Expected: 3 passed.

**Step 5: Commit**

```bash
ruff format shared/schemas/ shared/tests/test_schemas_base.py
ruff check --fix shared/schemas/ shared/tests/test_schemas_base.py
git add -A shared/schemas.py shared/schemas/ shared/tests/test_schemas_base.py
git commit -m "feat(stage1): add StrategyClass literal and base schemas package"
```

---

### Task 3: Termination output schemas

**Files:**
- Create: `shared/schemas/termination.py`
- Test: `shared/tests/test_termination_schemas.py`

**Step 1: Write the failing test**

`shared/tests/test_termination_schemas.py`:

```python
"""Tests for shared/schemas/termination.py."""

import pytest
from pydantic import ValidationError

from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)


def test_out_of_scope_construction() -> None:
    out = TerminateOutOfScope(reason="germline editing not in scope", redirection_guidance="see…")
    assert out.reason.startswith("germline")


def test_resolution_failed_entity_kind_enum() -> None:
    TerminateResolutionFailed(
        failed_entity="BRCA9",
        entity_kind="gene",
        attempted_queries=["BRCA9"],
        suggestions=["BRCA1", "BRCA2"],
    )
    with pytest.raises(ValidationError):
        TerminateResolutionFailed(
            failed_entity="x", entity_kind="protein", attempted_queries=[], suggestions=[]
        )  # type: ignore[arg-type]


def test_characterization_failed_partial_results_allows_dict() -> None:
    TerminateCharacterizationFailed(
        failed_step="alphamissense_lookup",
        reason="not found",
        partial_results={"alphamissense": None, "esm2": 0.42},
    )


def test_no_viable_strategies_minimal() -> None:
    out = TerminateNoViableStrategies(reason="x", considered_strategies=["nhej", "hdr"])
    assert out.considered_strategies == ["nhej", "hdr"]


def test_no_viable_designs_per_strategy_map() -> None:
    TerminateNoViableDesigns(
        per_strategy_failures={"nhej": "no PAM", "hdr": "low efficiency"},
        summary="all designs failed",
    )


def test_contextualization_unavailable_lists() -> None:
    TerminateContextualizationUnavailable(
        unavailable_subsystems=["delivery", "clinical_pipeline"],
        degradation_note="proceeding without delivery context",
    )
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_termination_schemas.py -v
```
Expected: FAIL — `ModuleNotFoundError`.

**Step 3: Write minimal implementation**

`shared/schemas/termination.py`:

```python
"""Per-phase termination output schemas (arch §3.3)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class TerminationOutput(BaseModel):
    """Marker base for all termination payloads."""

    model_config = {"extra": "forbid"}


class TerminateOutOfScope(TerminationOutput):
    reason: str
    redirection_guidance: str


class TerminateResolutionFailed(TerminationOutput):
    failed_entity: str
    entity_kind: Literal["variant", "gene", "disease"]
    attempted_queries: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class TerminateCharacterizationFailed(TerminationOutput):
    failed_step: str
    reason: str
    partial_results: dict[str, Any] = Field(default_factory=dict)


class TerminateNoViableStrategies(TerminationOutput):
    reason: str
    considered_strategies: list[str] = Field(default_factory=list)


class TerminateNoViableDesigns(TerminationOutput):
    per_strategy_failures: dict[str, str] = Field(default_factory=dict)
    summary: str


class TerminateContextualizationUnavailable(TerminationOutput):
    unavailable_subsystems: list[str] = Field(default_factory=list)
    degradation_note: str
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_termination_schemas.py -v
```
Expected: 6 passed.

**Step 5: Commit**

```bash
ruff format shared/schemas/termination.py shared/tests/test_termination_schemas.py
ruff check --fix shared/schemas/termination.py shared/tests/test_termination_schemas.py
git add shared/schemas/termination.py shared/tests/test_termination_schemas.py
git commit -m "feat(stage1): add per-phase termination output schemas"
```

---

### Task 4: ToolSpec model

**Files:**
- Create: `shared/tool_registry.py` (partial — ToolSpec only)
- Test: `shared/tests/test_tool_registry.py` (partial — ToolSpec construction)

**Step 1: Write the failing test**

`shared/tests/test_tool_registry.py`:

```python
"""Tests for shared/tool_registry.py."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from shared.tool_registry import ToolSpec


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


async def _handler(args: _In) -> _Out:
    return _Out(y=args.x + 1)


def test_toolspec_local_handler_valid() -> None:
    spec = ToolSpec(
        name="mock",
        phases=frozenset({2}),
        strategy_classes=None,
        input_schema=_In,
        output_schema=_Out,
        endpoint_url=None,
        handler=_handler,
    )
    assert spec.name == "mock"
    assert spec.handler is _handler


def test_toolspec_remote_endpoint_valid() -> None:
    spec = ToolSpec(
        name="remote",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/foo",
        handler=None,
    )
    assert spec.endpoint_url is not None


def test_toolspec_requires_exactly_one_of_handler_or_endpoint() -> None:
    with pytest.raises(ValidationError):
        ToolSpec(
            name="both",
            phases=frozenset({2}),
            strategy_classes=None,
            input_schema=_In,
            output_schema=_Out,
            endpoint_url="http://x/y",
            handler=_handler,
        )
    with pytest.raises(ValidationError):
        ToolSpec(
            name="neither",
            phases=frozenset({2}),
            strategy_classes=None,
            input_schema=_In,
            output_schema=_Out,
            endpoint_url=None,
            handler=None,
        )
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_registry.py -v
```
Expected: FAIL — `ModuleNotFoundError`.

**Step 3: Write minimal implementation**

`shared/tool_registry.py`:

```python
"""Tool registry: ToolSpec model, REGISTRY dict, registration decorator, phase filter."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator


class ToolSpec(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, frozen=True)

    name: str
    phases: frozenset[int]
    strategy_classes: frozenset[str] | None
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]
    endpoint_url: str | None
    handler: Callable[..., Awaitable[Any]] | None

    @model_validator(mode="after")
    def _exactly_one_dispatch(self) -> ToolSpec:
        has_url = self.endpoint_url is not None
        has_handler = self.handler is not None
        if has_url == has_handler:
            raise ValueError(
                "ToolSpec must set exactly one of endpoint_url or handler"
            )
        return self
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_registry.py -v
```
Expected: 3 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_registry.py shared/tests/test_tool_registry.py
ruff check --fix shared/tool_registry.py shared/tests/test_tool_registry.py
git add shared/tool_registry.py shared/tests/test_tool_registry.py
git commit -m "feat(stage1): add ToolSpec model"
```

---

### Task 5: REGISTRY and `register_tool` decorator

**Files:**
- Modify: `shared/tool_registry.py`
- Modify: `shared/tests/test_tool_registry.py`

**Step 1: Write the failing test**

Append to `shared/tests/test_tool_registry.py`:

```python
from shared.tool_registry import REGISTRY, register_tool


@pytest.fixture(autouse=True)
def _isolate_registry() -> None:
    snapshot = dict(REGISTRY)
    yield
    REGISTRY.clear()
    REGISTRY.update(snapshot)


def test_register_tool_local_handler_inserts_into_registry() -> None:
    @register_tool(
        name="mock_local",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    assert "mock_local" in REGISTRY
    spec = REGISTRY["mock_local"]
    assert spec.handler is fn
    assert spec.endpoint_url is None
    assert spec.phases == frozenset({2})


def test_register_tool_remote_endpoint_inserts_into_registry() -> None:
    @register_tool(
        name="mock_remote",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/mock",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover — never invoked
        raise NotImplementedError

    assert "mock_remote" in REGISTRY
    spec = REGISTRY["mock_remote"]
    assert spec.endpoint_url == "http://tools-deterministic:8002/mock"
    assert spec.handler is None
    assert spec.strategy_classes == frozenset({"nhej"})


def test_register_tool_double_registration_raises() -> None:
    @register_tool(name="dup", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def first(args: _In) -> _Out:
        return _Out(y=args.x)

    with pytest.raises(ValueError, match="already registered"):

        @register_tool(name="dup", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
        async def second(args: _In) -> _Out:  # pragma: no cover
            return _Out(y=args.x)
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_registry.py -v
```
Expected: FAIL — `ImportError: cannot import name 'REGISTRY'`.

**Step 3: Write minimal implementation**

Append to `shared/tool_registry.py`:

```python
REGISTRY: dict[str, ToolSpec] = {}


def register_tool(
    *,
    name: str,
    phases: frozenset[int],
    input_schema: type[BaseModel],
    output_schema: type[BaseModel],
    strategy_classes: frozenset[str] | None = None,
    endpoint_url: str | None = None,
) -> Callable[[Callable[..., Awaitable[Any]]], Callable[..., Awaitable[Any]]]:
    """Decorator that registers a tool into REGISTRY.

    If `endpoint_url` is provided, the decorated function is treated as a stub
    and the wrapper will dispatch via HTTP. Otherwise the decorated function is
    the local async handler.
    """

    def _decorate(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        if name in REGISTRY:
            raise ValueError(f"Tool {name!r} already registered")
        spec = ToolSpec(
            name=name,
            phases=phases,
            strategy_classes=strategy_classes,
            input_schema=input_schema,
            output_schema=output_schema,
            endpoint_url=endpoint_url,
            handler=None if endpoint_url is not None else fn,
        )
        REGISTRY[name] = spec
        return fn

    return _decorate
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_registry.py -v
```
Expected: 6 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_registry.py shared/tests/test_tool_registry.py
ruff check --fix shared/tool_registry.py shared/tests/test_tool_registry.py
git add shared/tool_registry.py shared/tests/test_tool_registry.py
git commit -m "feat(stage1): add REGISTRY and register_tool decorator"
```

---

### Task 6: Session model and canonical_json

**Files:**
- Create: `shared/session.py`
- Test: `shared/tests/test_session.py`

**Step 1: Write the failing test**

`shared/tests/test_session.py`:

```python
"""Tests for shared/session.py."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from shared.session import Session, canonical_json


class _Args(BaseModel):
    b: int
    a: str


def test_canonical_json_sorts_keys() -> None:
    args = _Args(b=2, a="x")
    assert canonical_json(args) == '{"a":"x","b":2}'


def test_canonical_json_accepts_dict() -> None:
    assert canonical_json({"b": 2, "a": "x"}) == '{"a":"x","b":2}'


def test_canonical_json_is_deterministic_across_input_orders() -> None:
    assert canonical_json({"a": 1, "b": 2}) == canonical_json({"b": 2, "a": 1})


def test_session_defaults() -> None:
    s = Session(session_id="abc", phase=2)
    assert s.strategy_class is None
    assert s.overrides == {}


def test_session_strategy_class_validation() -> None:
    Session(session_id="abc", phase=5, strategy_class="nhej")
    with pytest.raises(Exception):
        Session(session_id="abc", phase=5, strategy_class="not_a_strategy")  # type: ignore[arg-type]
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_session.py -v
```
Expected: FAIL — `ModuleNotFoundError`.

**Step 3: Write minimal implementation**

`shared/session.py`:

```python
"""Per-request session: phase, strategy class, override map."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

from shared.schemas.base import StrategyClass


def canonical_json(args: BaseModel | dict[str, Any]) -> str:
    """Deterministic JSON encoding for use as override-map key component."""
    if isinstance(args, BaseModel):
        data = args.model_dump(mode="json")
    else:
        data = args
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


OverrideKey = tuple[str, str]


class Session(BaseModel):
    session_id: str
    phase: int
    strategy_class: StrategyClass | None = None
    overrides: dict[OverrideKey, Any] = Field(default_factory=dict)
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_session.py -v
```
Expected: 5 passed.

**Step 5: Commit**

```bash
ruff format shared/session.py shared/tests/test_session.py
ruff check --fix shared/session.py shared/tests/test_session.py
git add shared/session.py shared/tests/test_session.py
git commit -m "feat(stage1): add Session model and canonical_json helper"
```

---

### Task 7: tools_for_phase filter

**Files:**
- Modify: `shared/tool_registry.py`
- Test: `shared/tests/test_tools_for_phase.py`

**Step 1: Write the failing test**

`shared/tests/test_tools_for_phase.py`:

```python
"""Tests for shared.tool_registry.tools_for_phase."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from shared.tool_registry import REGISTRY, register_tool, tools_for_phase


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


@pytest.fixture(autouse=True)
def _isolate_registry():
    snapshot = dict(REGISTRY)
    REGISTRY.clear()
    yield
    REGISTRY.clear()
    REGISTRY.update(snapshot)


def test_filters_by_phase() -> None:
    @register_tool(name="p2", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def a(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(name="p5", phases=frozenset({5}), input_schema=_In, output_schema=_Out)
    async def b(args: _In) -> _Out:
        return _Out(y=1)

    names = {t.name for t in tools_for_phase(2)}
    assert names == {"p2"}


def test_filters_by_strategy_class_when_provided() -> None:
    @register_tool(
        name="t_nhej",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def a(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(
        name="t_base",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def b(args: _In) -> _Out:
        return _Out(y=1)

    @register_tool(
        name="t_any",
        phases=frozenset({5}),
        strategy_classes=None,
        input_schema=_In,
        output_schema=_Out,
    )
    async def c(args: _In) -> _Out:
        return _Out(y=1)

    names_nhej = {t.name for t in tools_for_phase(5, strategy_class="nhej")}
    assert names_nhej == {"t_nhej", "t_any"}

    names_no_class = {t.name for t in tools_for_phase(5)}
    assert names_no_class == {"t_nhej", "t_base", "t_any"}


def test_unused_phase_returns_empty() -> None:
    assert tools_for_phase(99) == []
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tools_for_phase.py -v
```
Expected: FAIL — `ImportError: cannot import name 'tools_for_phase'`.

**Step 3: Write minimal implementation**

Append to `shared/tool_registry.py`:

```python
def tools_for_phase(phase: int, strategy_class: str | None = None) -> list[ToolSpec]:
    """Return registered tools exposed in `phase`, optionally narrowed by strategy class.

    `strategy_class=None` means do not narrow: tools gated to a strategy class set
    are included regardless. When `strategy_class` is provided, a gated tool is
    included only if its set contains `strategy_class`; un-gated tools always
    pass.
    """
    out: list[ToolSpec] = []
    for spec in REGISTRY.values():
        if phase not in spec.phases:
            continue
        if strategy_class is not None and spec.strategy_classes is not None:
            if strategy_class not in spec.strategy_classes:
                continue
        out.append(spec)
    return out
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tools_for_phase.py -v
```
Expected: 3 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_registry.py shared/tests/test_tools_for_phase.py
ruff check --fix shared/tool_registry.py shared/tests/test_tools_for_phase.py
git add shared/tool_registry.py shared/tests/test_tools_for_phase.py
git commit -m "feat(stage1): add tools_for_phase filter"
```

---

### Task 8: call_tool — local handler dispatch, input/output validation

**Files:**
- Create: `shared/tool_wrapper.py`
- Test: `shared/tests/test_tool_wrapper.py`

**Step 1: Write the failing test**

`shared/tests/test_tool_wrapper.py`:

```python
"""Tests for shared/tool_wrapper.py."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from shared.errors import UnknownTool
from shared.session import Session
from shared.tool_registry import REGISTRY, register_tool
from shared.tool_wrapper import call_tool


class _In(BaseModel):
    x: int


class _Out(BaseModel):
    y: int


@pytest.fixture(autouse=True)
def _isolate_registry():
    snapshot = dict(REGISTRY)
    REGISTRY.clear()
    yield
    REGISTRY.clear()
    REGISTRY.update(snapshot)


async def test_call_tool_local_handler_happy_path() -> None:
    @register_tool(name="inc", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def inc(args: _In) -> _Out:
        return _Out(y=args.x + 1)

    session = Session(session_id="s", phase=2)
    out = await call_tool("inc", {"x": 41}, session)
    assert isinstance(out, _Out)
    assert out.y == 42


async def test_call_tool_unknown_tool_raises() -> None:
    session = Session(session_id="s", phase=2)
    with pytest.raises(UnknownTool):
        await call_tool("does_not_exist", {}, session)


async def test_call_tool_invalid_args_raises_validation_error() -> None:
    @register_tool(name="t", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=2)
    with pytest.raises(ValidationError):
        await call_tool("t", {"x": "not an int"}, session)


async def test_call_tool_handler_returning_bad_shape_raises_validation_error() -> None:
    @register_tool(name="bad", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return {"wrong": "shape"}  # type: ignore[return-value]

    session = Session(session_id="s", phase=2)
    with pytest.raises(ValidationError):
        await call_tool("bad", {"x": 1}, session)
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: FAIL — `ModuleNotFoundError`.

**Step 3: Write minimal implementation**

`shared/tool_wrapper.py`:

```python
"""Wrapper that intercepts tool calls for override consultation and dispatch."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from shared.errors import UnknownTool
from shared.session import Session
from shared.tool_registry import REGISTRY, ToolSpec


async def call_tool(
    tool_name: str, args: BaseModel | dict[str, Any], session: Session
) -> BaseModel:
    """Validate, gate, override-check, and dispatch a tool call."""
    spec = REGISTRY.get(tool_name)
    if spec is None:
        raise UnknownTool(tool_name)

    args_model = _coerce_args(args, spec)
    result = await _dispatch_local(spec, args_model)
    return spec.output_schema.model_validate(_to_validatable(result))


def _coerce_args(args: BaseModel | dict[str, Any], spec: ToolSpec) -> BaseModel:
    if isinstance(args, spec.input_schema):
        return args
    if isinstance(args, BaseModel):
        return spec.input_schema.model_validate(args.model_dump())
    return spec.input_schema.model_validate(args)


def _to_validatable(result: Any) -> Any:
    if isinstance(result, BaseModel):
        return result.model_dump()
    return result


async def _dispatch_local(spec: ToolSpec, args: BaseModel) -> Any:
    assert spec.handler is not None  # remote path added in a later task
    return await spec.handler(args)
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: 4 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
ruff check --fix shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git add shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git commit -m "feat(stage1): call_tool with local handler dispatch and validation"
```

---

### Task 9: call_tool — override interception

**Files:**
- Modify: `shared/tool_wrapper.py`
- Modify: `shared/tests/test_tool_wrapper.py`

**Step 1: Write the failing test**

Append to `shared/tests/test_tool_wrapper.py`:

```python
from shared.session import canonical_json


async def test_call_tool_override_intercepts_and_skips_handler() -> None:
    invoked: list[int] = []

    @register_tool(name="overridden", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        invoked.append(args.x)
        return _Out(y=args.x)

    args = {"x": 7}
    key = ("overridden", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"y": 999}},
    )
    out = await call_tool("overridden", args, session)
    assert isinstance(out, _Out)
    assert out.y == 999
    assert invoked == []


async def test_call_tool_override_value_is_validated() -> None:
    @register_tool(name="bad_ov", phases=frozenset({2}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    args = {"x": 1}
    key = ("bad_ov", canonical_json(args))
    session = Session(
        session_id="s",
        phase=2,
        overrides={key: {"not_y": "wrong"}},
    )
    with pytest.raises(ValidationError):
        await call_tool("bad_ov", args, session)
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: the two new tests FAIL (handler runs and returns its own value, not the override).

**Step 3: Write minimal implementation**

Modify `shared/tool_wrapper.py`'s `call_tool`:

```python
async def call_tool(
    tool_name: str, args: BaseModel | dict[str, Any], session: Session
) -> BaseModel:
    spec = REGISTRY.get(tool_name)
    if spec is None:
        raise UnknownTool(tool_name)

    args_model = _coerce_args(args, spec)
    override = _lookup_override(spec, args_model, session)
    if override is not None:
        return spec.output_schema.model_validate(_to_validatable(override))

    result = await _dispatch_local(spec, args_model)
    return spec.output_schema.model_validate(_to_validatable(result))


_SENTINEL = object()


def _lookup_override(spec: ToolSpec, args: BaseModel, session: Session) -> Any:
    from shared.session import canonical_json

    key = (spec.name, canonical_json(args))
    return session.overrides.get(key)
```

Note: `_lookup_override` returns `None` for both "no override" and "override is literally None". For Stage 1, no tool legitimately overrides to `None`, so this is fine; tighten only if Stage 2+ needs it.

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: 6 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
ruff check --fix shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git add shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git commit -m "feat(stage1): call_tool consults session.overrides before dispatch"
```

---

### Task 10: call_tool — phase + strategy gating

**Files:**
- Modify: `shared/tool_wrapper.py`
- Modify: `shared/tests/test_tool_wrapper.py`

**Step 1: Write the failing test**

Append to `shared/tests/test_tool_wrapper.py`:

```python
from shared.errors import PhaseGateViolation, StrategyGateViolation


async def test_call_tool_phase_gate_violation() -> None:
    @register_tool(name="p5", phases=frozenset({5}), input_schema=_In, output_schema=_Out)
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=2)
    with pytest.raises(PhaseGateViolation):
        await call_tool("p5", {"x": 1}, session)


async def test_call_tool_strategy_gate_violation() -> None:
    @register_tool(
        name="be_only",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=5, strategy_class="nhej")
    with pytest.raises(StrategyGateViolation):
        await call_tool("be_only", {"x": 1}, session)


async def test_call_tool_strategy_gate_pass() -> None:
    @register_tool(
        name="be_only2",
        phases=frozenset({5}),
        strategy_classes=frozenset({"base_editing"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x + 1)

    session = Session(session_id="s", phase=5, strategy_class="base_editing")
    out = await call_tool("be_only2", {"x": 1}, session)
    assert out.y == 2


async def test_call_tool_strategy_gate_requires_session_strategy_when_tool_gated() -> None:
    @register_tool(
        name="needs_class",
        phases=frozenset({5}),
        strategy_classes=frozenset({"nhej"}),
        input_schema=_In,
        output_schema=_Out,
    )
    async def fn(args: _In) -> _Out:
        return _Out(y=args.x)

    session = Session(session_id="s", phase=5, strategy_class=None)
    with pytest.raises(StrategyGateViolation):
        await call_tool("needs_class", {"x": 1}, session)
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: 4 new tests FAIL (no gate enforcement yet — they all succeed or fail for wrong reasons).

**Step 3: Write minimal implementation**

Modify `call_tool` in `shared/tool_wrapper.py` to gate before override lookup:

```python
async def call_tool(
    tool_name: str, args: BaseModel | dict[str, Any], session: Session
) -> BaseModel:
    spec = REGISTRY.get(tool_name)
    if spec is None:
        raise UnknownTool(tool_name)

    _enforce_phase_gate(spec, session)
    _enforce_strategy_gate(spec, session)

    args_model = _coerce_args(args, spec)
    override = _lookup_override(spec, args_model, session)
    if override is not None:
        return spec.output_schema.model_validate(_to_validatable(override))

    result = await _dispatch_local(spec, args_model)
    return spec.output_schema.model_validate(_to_validatable(result))


def _enforce_phase_gate(spec: ToolSpec, session: Session) -> None:
    from shared.errors import PhaseGateViolation

    if session.phase not in spec.phases:
        raise PhaseGateViolation(
            tool_name=spec.name,
            current_phase=session.phase,
            allowed_phases=spec.phases,
        )


def _enforce_strategy_gate(spec: ToolSpec, session: Session) -> None:
    from shared.errors import StrategyGateViolation

    if spec.strategy_classes is None:
        return
    if session.strategy_class is None or session.strategy_class not in spec.strategy_classes:
        raise StrategyGateViolation(
            tool_name=spec.name,
            current_strategy=session.strategy_class,
            allowed_strategies=spec.strategy_classes,
        )
```

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: 10 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
ruff check --fix shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git add shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git commit -m "feat(stage1): enforce phase and strategy gates in call_tool"
```

---

### Task 11: call_tool — remote HTTP dispatch

**Files:**
- Modify: `shared/tool_wrapper.py`
- Modify: `shared/tests/test_tool_wrapper.py`

**Step 1: Write the failing test**

Append to `shared/tests/test_tool_wrapper.py`:

```python
import httpx


async def test_call_tool_remote_dispatch_posts_args_and_parses_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class _FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return self._payload

    class _FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> "_FakeClient":
            return self

        async def __aexit__(self, *exc: object) -> None:
            return None

        async def post(self, url: str, json: dict[str, object]) -> _FakeResponse:
            captured["url"] = url
            captured["json"] = json
            return _FakeResponse({"y": 123})

    monkeypatch.setattr(httpx, "AsyncClient", _FakeClient)

    @register_tool(
        name="rem",
        phases=frozenset({2}),
        input_schema=_In,
        output_schema=_Out,
        endpoint_url="http://tools-deterministic:8002/rem",
    )
    async def stub(args: _In) -> _Out:  # pragma: no cover
        raise NotImplementedError

    session = Session(session_id="s", phase=2)
    out = await call_tool("rem", {"x": 5}, session)
    assert isinstance(out, _Out)
    assert out.y == 123
    assert captured["url"] == "http://tools-deterministic:8002/rem"
    assert captured["json"] == {"x": 5}
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_tool_wrapper.py::test_call_tool_remote_dispatch_posts_args_and_parses_response -v
```
Expected: FAIL — `AssertionError` from `_dispatch_local` (handler is None for remote tools).

**Step 3: Write minimal implementation**

Add remote dispatch in `shared/tool_wrapper.py`. Replace `_dispatch_local` with a unified `_dispatch`:

```python
import httpx

# ... existing imports, errors, etc. ...


async def call_tool(
    tool_name: str, args: BaseModel | dict[str, Any], session: Session
) -> BaseModel:
    spec = REGISTRY.get(tool_name)
    if spec is None:
        raise UnknownTool(tool_name)

    _enforce_phase_gate(spec, session)
    _enforce_strategy_gate(spec, session)

    args_model = _coerce_args(args, spec)
    override = _lookup_override(spec, args_model, session)
    if override is not None:
        return spec.output_schema.model_validate(_to_validatable(override))

    result = await _dispatch(spec, args_model)
    return spec.output_schema.model_validate(_to_validatable(result))


async def _dispatch(spec: ToolSpec, args: BaseModel) -> Any:
    if spec.handler is not None:
        return await spec.handler(args)
    assert spec.endpoint_url is not None
    async with httpx.AsyncClient() as client:
        resp = await client.post(spec.endpoint_url, json=args.model_dump(mode="json"))
        resp.raise_for_status()
        return resp.json()
```

Delete the old `_dispatch_local` function.

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_tool_wrapper.py -v
```
Expected: 11 passed.

**Step 5: Commit**

```bash
ruff format shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
ruff check --fix shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git add shared/tool_wrapper.py shared/tests/test_tool_wrapper.py
git commit -m "feat(stage1): add remote HTTP dispatch path to call_tool"
```

---

### Task 12: Termination tool registrations

**Files:**
- Create: `shared/termination_tools.py`
- Test: `shared/tests/test_termination_tools.py`

**Step 1: Write the failing test**

`shared/tests/test_termination_tools.py`:

```python
"""Tests for shared/termination_tools.py."""

from __future__ import annotations

import pytest

from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)
from shared.session import Session
from shared.tool_registry import REGISTRY
from shared.tool_wrapper import call_tool

# Importing the module registers the tools as a side effect.
import shared.termination_tools  # noqa: F401


TERMINATION_NAMES = {
    1: "terminate_out_of_scope",
    2: "terminate_resolution_failed",
    3: "terminate_characterization_failed",
    4: "terminate_no_viable_strategies",
    5: "terminate_no_viable_designs",
    6: "terminate_contextualization_unavailable",
}


@pytest.mark.parametrize("phase,name", list(TERMINATION_NAMES.items()))
def test_all_six_termination_tools_registered(phase: int, name: str) -> None:
    assert name in REGISTRY
    spec = REGISTRY[name]
    assert phase in spec.phases
    assert spec.handler is not None  # local
    assert spec.endpoint_url is None


async def test_terminate_out_of_scope_returns_pydantic_instance() -> None:
    session = Session(session_id="s", phase=1)
    out = await call_tool(
        "terminate_out_of_scope",
        {"reason": "germline edits out of scope", "redirection_guidance": "see X"},
        session,
    )
    assert isinstance(out, TerminateOutOfScope)
    assert out.reason.startswith("germline")


async def test_terminate_resolution_failed_roundtrip() -> None:
    session = Session(session_id="s", phase=2)
    out = await call_tool(
        "terminate_resolution_failed",
        {
            "failed_entity": "BRCA9",
            "entity_kind": "gene",
            "attempted_queries": ["BRCA9"],
            "suggestions": ["BRCA1"],
        },
        session,
    )
    assert isinstance(out, TerminateResolutionFailed)
    assert out.entity_kind == "gene"


async def test_terminate_characterization_failed_roundtrip() -> None:
    session = Session(session_id="s", phase=3)
    out = await call_tool(
        "terminate_characterization_failed",
        {"failed_step": "alphamissense", "reason": "miss", "partial_results": {}},
        session,
    )
    assert isinstance(out, TerminateCharacterizationFailed)


async def test_terminate_no_viable_strategies_roundtrip() -> None:
    session = Session(session_id="s", phase=4)
    out = await call_tool(
        "terminate_no_viable_strategies",
        {"reason": "no PAM", "considered_strategies": ["nhej"]},
        session,
    )
    assert isinstance(out, TerminateNoViableStrategies)


async def test_terminate_no_viable_designs_roundtrip() -> None:
    session = Session(session_id="s", phase=5, strategy_class="nhej")
    out = await call_tool(
        "terminate_no_viable_designs",
        {"per_strategy_failures": {"nhej": "fail"}, "summary": "x"},
        session,
    )
    assert isinstance(out, TerminateNoViableDesigns)


async def test_terminate_contextualization_unavailable_roundtrip() -> None:
    session = Session(session_id="s", phase=6)
    out = await call_tool(
        "terminate_contextualization_unavailable",
        {"unavailable_subsystems": ["delivery"], "degradation_note": "ok"},
        session,
    )
    assert isinstance(out, TerminateContextualizationUnavailable)
```

**Step 2: Run test to verify it fails**

```bash
pytest shared/tests/test_termination_tools.py -v
```
Expected: FAIL — `ModuleNotFoundError`.

**Step 3: Write minimal implementation**

`shared/termination_tools.py`:

```python
"""Register the six phase-specific termination tools (arch §3.3)."""

from __future__ import annotations

from shared.schemas.termination import (
    TerminateCharacterizationFailed,
    TerminateContextualizationUnavailable,
    TerminateNoViableDesigns,
    TerminateNoViableStrategies,
    TerminateOutOfScope,
    TerminateResolutionFailed,
)
from shared.tool_registry import register_tool


@register_tool(
    name="terminate_out_of_scope",
    phases=frozenset({1}),
    input_schema=TerminateOutOfScope,
    output_schema=TerminateOutOfScope,
)
async def _terminate_out_of_scope(args: TerminateOutOfScope) -> TerminateOutOfScope:
    return args


@register_tool(
    name="terminate_resolution_failed",
    phases=frozenset({2}),
    input_schema=TerminateResolutionFailed,
    output_schema=TerminateResolutionFailed,
)
async def _terminate_resolution_failed(
    args: TerminateResolutionFailed,
) -> TerminateResolutionFailed:
    return args


@register_tool(
    name="terminate_characterization_failed",
    phases=frozenset({3}),
    input_schema=TerminateCharacterizationFailed,
    output_schema=TerminateCharacterizationFailed,
)
async def _terminate_characterization_failed(
    args: TerminateCharacterizationFailed,
) -> TerminateCharacterizationFailed:
    return args


@register_tool(
    name="terminate_no_viable_strategies",
    phases=frozenset({4}),
    input_schema=TerminateNoViableStrategies,
    output_schema=TerminateNoViableStrategies,
)
async def _terminate_no_viable_strategies(
    args: TerminateNoViableStrategies,
) -> TerminateNoViableStrategies:
    return args


@register_tool(
    name="terminate_no_viable_designs",
    phases=frozenset({5}),
    input_schema=TerminateNoViableDesigns,
    output_schema=TerminateNoViableDesigns,
)
async def _terminate_no_viable_designs(
    args: TerminateNoViableDesigns,
) -> TerminateNoViableDesigns:
    return args


@register_tool(
    name="terminate_contextualization_unavailable",
    phases=frozenset({6}),
    input_schema=TerminateContextualizationUnavailable,
    output_schema=TerminateContextualizationUnavailable,
)
async def _terminate_contextualization_unavailable(
    args: TerminateContextualizationUnavailable,
) -> TerminateContextualizationUnavailable:
    return args
```

The fixtures in earlier `test_tool_wrapper.py` and `test_tool_registry.py` already snapshot/restore the registry, so importing termination_tools at test-collection time will not break them — the snapshot captures the populated registry, and any test-local registrations get cleaned up on teardown. The Stage 1 DoD test in Task 13 imports termination_tools explicitly.

**Step 4: Run test to verify it passes**

```bash
pytest shared/tests/test_termination_tools.py -v
```
Expected: 11 passed (6 parametrized + 5 roundtrip + the parametrized count varies; expected total: 6 + 6 = 12). Confirm all pass.

Then run the full suite to ensure no regressions from registry-population side effects:

```bash
pytest -v
```
Expected: all tests pass.

**Step 5: Commit**

```bash
ruff format shared/termination_tools.py shared/tests/test_termination_tools.py
ruff check --fix shared/termination_tools.py shared/tests/test_termination_tools.py
git add shared/termination_tools.py shared/tests/test_termination_tools.py
git commit -m "feat(stage1): register six phase-specific termination tools"
```

---

### Task 13: Stage 1 DoD harness (orchestrator-level integration test)

**Files:**
- Create: `services/orchestrator/tests/__init__.py`, `services/orchestrator/tests/test_stage1_dod.py`

This task exists to make the IMPLEMENTATION_PLAN's Stage 1 DoD literally observable: "register a mock tool, call it through the wrapper, override its return value via `session.overrides`, observe the override taking effect. Phase-5 tool refused from Phase-2 context."

**Step 1: Write the failing test**

`services/orchestrator/tests/__init__.py` (empty marker).

`services/orchestrator/tests/test_stage1_dod.py`:

```python
"""Stage 1 Definition-of-Done integration test (IMPLEMENTATION_PLAN-v1 §Stage 1).

Verifies the override architecture and phase gating end to end against the
shared/ registry primitives that the orchestrator will dispatch through.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from shared.errors import PhaseGateViolation
from shared.session import Session, canonical_json
from shared.tool_registry import REGISTRY, register_tool
from shared.tool_wrapper import call_tool

# Pull termination tools into the registry so the DoD runs against the
# real Stage-1 surface.
import shared.termination_tools  # noqa: F401


class _MockIn(BaseModel):
    variant: str


class _MockOut(BaseModel):
    score: float


@pytest.fixture(autouse=True)
def _isolate_registry():
    snapshot = dict(REGISTRY)
    REGISTRY.clear()
    REGISTRY.update(snapshot)
    yield
    REGISTRY.clear()
    REGISTRY.update(snapshot)


async def test_dod_register_call_and_override() -> None:
    invoked: list[str] = []

    @register_tool(
        name="mock_phase2_tool",
        phases=frozenset({2}),
        input_schema=_MockIn,
        output_schema=_MockOut,
    )
    async def mock(args: _MockIn) -> _MockOut:
        invoked.append(args.variant)
        return _MockOut(score=0.5)

    session = Session(session_id="s", phase=2)
    out = await call_tool("mock_phase2_tool", {"variant": "HBB:E6V"}, session)
    assert isinstance(out, _MockOut)
    assert out.score == 0.5
    assert invoked == ["HBB:E6V"]

    args = {"variant": "HBB:E6V"}
    override_key = ("mock_phase2_tool", canonical_json(args))
    session_with_override = Session(
        session_id="s",
        phase=2,
        overrides={override_key: {"score": 0.99}},
    )
    invoked.clear()
    out2 = await call_tool("mock_phase2_tool", args, session_with_override)
    assert out2.score == 0.99
    assert invoked == []


async def test_dod_phase_gate_blocks_cross_phase_call() -> None:
    @register_tool(
        name="mock_phase5_tool",
        phases=frozenset({5}),
        input_schema=_MockIn,
        output_schema=_MockOut,
    )
    async def mock(args: _MockIn) -> _MockOut:
        return _MockOut(score=0.0)

    session = Session(session_id="s", phase=2)
    with pytest.raises(PhaseGateViolation):
        await call_tool("mock_phase5_tool", {"variant": "x"}, session)


def test_dod_termination_tools_are_registered() -> None:
    expected = {
        "terminate_out_of_scope",
        "terminate_resolution_failed",
        "terminate_characterization_failed",
        "terminate_no_viable_strategies",
        "terminate_no_viable_designs",
        "terminate_contextualization_unavailable",
    }
    assert expected <= set(REGISTRY.keys())
```

**Step 2: Run test to verify it fails**

```bash
pytest services/orchestrator/tests/test_stage1_dod.py -v
```
Expected: this should actually PASS immediately if all earlier tasks are done. That's fine — TDD's "see it fail first" is satisfied here by the explicit progression (the test couldn't have passed before Tasks 1–12).

If you want a true RED state, comment out one assertion, run, see it fail, restore.

**Step 3: Write minimal implementation**

No implementation needed — this task is the integration test.

**Step 4: Run test to verify it passes**

```bash
pytest services/orchestrator/tests/test_stage1_dod.py -v
```
Expected: 3 passed.

Then run the full suite:

```bash
pytest -v
```
Expected: all tests pass.

**Step 5: Commit**

```bash
ruff format services/orchestrator/tests/
ruff check --fix services/orchestrator/tests/
git add services/orchestrator/tests/__init__.py services/orchestrator/tests/test_stage1_dod.py
git commit -m "test(stage1): add DoD integration harness"
```

---

### Task 14: Full-suite + Docker smoke verification

**Files:** None (verification only).

**Step 1: Run the full test suite**

```bash
pytest -v
```
Expected: all tests pass, zero warnings other than benign deprecation chatter.

**Step 2: Run linters and type checker**

```bash
ruff check .
ruff format --check .
mypy shared services/orchestrator/tests
```
Expected: no errors.

**Step 3: Docker smoke**

```bash
docker compose up --build -d
```
Wait ~15 seconds for containers to come up, then:

```bash
curl -sf http://localhost:8080/healthz
curl -sf http://localhost:8001/healthz
curl -sf http://localhost:8002/healthz
curl -sf http://localhost:8003/healthz
```
Expected: each returns `{"status":"ok"}`. (Orchestrator is on host port 8080 per CLAUDE.md.)

Stop:

```bash
docker compose down
```

**Step 4: Update CLAUDE.md "Current stage" pointer**

Modify the `## Current stage` section to read:

```markdown
## Current stage

**Stage 1 complete.** Tool registry, override-aware async wrapper, phase + strategy-class gating, and six phase-specific termination tools are in `shared/`. `REGISTRY` is populated only with termination tools (no real tools yet — Stage 2 fills those). DoD integration test at `services/orchestrator/tests/test_stage1_dod.py`. `docker compose up --build` still brings all four services up healthy.

**Next: Stage 2 — deterministic tools.** See `docs/IMPLEMENTATION_PLAN-v1.md` for the Stage 2 definition-of-done.
```

**Step 5: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: mark Stage 1 complete; Stage 2 next"
```

---

## Definition of Done (recap)

- All `shared/tests/*` and `services/orchestrator/tests/*` pytest files pass.
- `ruff check`, `ruff format --check`, and `mypy` clean.
- `docker compose up --build` brings all four services up green.
- `REGISTRY` populated only with the six termination tools at end of stage.
- The Stage 1 DoD harness (`test_stage1_dod.py`) demonstrates register → call → override → cross-phase rejection.
- CLAUDE.md "Current stage" updated.

## Open follow-ups (Stage 2 territory, not blockers)

- Real tool registration patterns (one module per service that imports its tools at startup so REGISTRY is populated).
- Logging integration with structlog inside `call_tool`.
- The orchestrator currently never imports `shared.termination_tools` — that wiring belongs to Stage 6 (phase state machine).
