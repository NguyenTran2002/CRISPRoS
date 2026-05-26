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


class RemoteDispatchError(ToolRegistryError):
    """Raised when a remote tool dispatch fails at the HTTP boundary."""

    def __init__(
        self,
        *,
        tool_name: str,
        endpoint_url: str,
        status_code: int | None,
        body_excerpt: str,
    ) -> None:
        status_part = f"HTTP {status_code}" if status_code is not None else "connect/transport"
        super().__init__(
            f"Remote dispatch for tool {tool_name!r} failed ({status_part}) "
            f"at {endpoint_url}: {body_excerpt[:200]}"
        )
        self.tool_name = tool_name
        self.endpoint_url = endpoint_url
        self.status_code = status_code
        self.body_excerpt = body_excerpt
