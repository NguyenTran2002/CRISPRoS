"""Wrapper that intercepts tool calls for override consultation and dispatch."""

from __future__ import annotations

import time
from typing import Any

import httpx
import structlog
from pydantic import BaseModel

from shared.errors import (
    PhaseGateViolation,
    RemoteDispatchError,
    StrategyGateViolation,
    UnknownTool,
)
from shared.http_client import get_http_client
from shared.session import Session, canonical_json
from shared.tool_registry import REGISTRY, ToolSpec

_logger = structlog.get_logger(__name__)


async def call_tool(
    tool_name: str, args: BaseModel | dict[str, Any], session: Session
) -> BaseModel:
    """Validate, gate, override-check, and dispatch a tool call."""
    spec = REGISTRY.get(tool_name)
    if spec is None:
        raise UnknownTool(tool_name)

    bound = _logger.bind(
        tool_name=tool_name,
        session_id=session.session_id,
        phase=session.phase,
        strategy_class=session.strategy_class,
    )
    bound.debug("tool_lookup")

    _enforce_phase_gate(spec, session)
    _enforce_strategy_gate(spec, session)

    args_model = _coerce_args(args, spec)
    override = _lookup_override(spec, args_model, session)
    override_hit = override is not None
    dispatch_kind = "local" if spec.handler is not None else "remote"

    bound.debug("tool_dispatch_start", dispatch_kind=dispatch_kind, override_hit=override_hit)
    start = time.perf_counter()
    try:
        result_raw = override if override_hit else await _dispatch(spec, args_model)
        return spec.output_schema.model_validate(_to_validatable(result_raw))
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        bound.debug(
            "tool_dispatch_end",
            dispatch_kind=dispatch_kind,
            override_hit=override_hit,
            duration_ms=duration_ms,
        )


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


async def _dispatch(spec: ToolSpec, args: BaseModel) -> Any:
    if spec.handler is not None:
        return await spec.handler(args)
    assert spec.endpoint_url is not None
    client = get_http_client()
    try:
        resp = await client.post(spec.endpoint_url, json=args.model_dump(mode="json"))
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as exc:
        raise RemoteDispatchError(
            tool_name=spec.name,
            endpoint_url=spec.endpoint_url,
            status_code=exc.response.status_code,
            body_excerpt=exc.response.text,
        ) from exc
    except httpx.RequestError as exc:
        raise RemoteDispatchError(
            tool_name=spec.name,
            endpoint_url=spec.endpoint_url,
            status_code=None,
            body_excerpt=str(exc),
        ) from exc


def _lookup_override(spec: ToolSpec, args: BaseModel, session: Session) -> Any:
    key = (spec.name, canonical_json(args))
    return session.overrides.get(key)


def _enforce_phase_gate(spec: ToolSpec, session: Session) -> None:
    if session.phase not in spec.phases:
        raise PhaseGateViolation(
            tool_name=spec.name,
            current_phase=session.phase,
            allowed_phases=spec.phases,
        )


def _enforce_strategy_gate(spec: ToolSpec, session: Session) -> None:
    if spec.strategy_classes is None:
        return
    if session.strategy_class is None or session.strategy_class not in spec.strategy_classes:
        raise StrategyGateViolation(
            tool_name=spec.name,
            current_strategy=session.strategy_class,
            allowed_strategies=spec.strategy_classes,
        )
