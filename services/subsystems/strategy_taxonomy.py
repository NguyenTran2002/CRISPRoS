"""Strategy-taxonomy subsystem wiring.

Thin wrapper that calls into the shared parallel-readers runtime with the
process-cached LLM client.
"""

from __future__ import annotations

from shared.subsystems.llm import get_llm_client
from shared.subsystems.runtime import query_subsystem
from shared.subsystems.types import SubsystemResult


async def query(question: str) -> SubsystemResult:
    return await query_subsystem(
        "strategy_taxonomy", question, llm_client=get_llm_client()
    )
