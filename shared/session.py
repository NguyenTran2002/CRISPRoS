"""Per-request session: phase, strategy class, override map."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

from shared.schemas.base import Phase, StrategyClass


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
    phase: Phase
    strategy_class: StrategyClass | None = None
    overrides: dict[OverrideKey, Any] = Field(default_factory=dict)
