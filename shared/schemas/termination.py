"""Per-phase termination output schemas (arch §3.3)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from shared.schemas.base import StrategyClass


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
    considered_strategies: list[StrategyClass] = Field(default_factory=list)


class TerminateNoViableDesigns(TerminationOutput):
    per_strategy_failures: dict[StrategyClass, str] = Field(default_factory=dict)
    summary: str


class TerminateContextualizationUnavailable(TerminationOutput):
    unavailable_subsystems: list[str] = Field(default_factory=list)
    degradation_note: str
