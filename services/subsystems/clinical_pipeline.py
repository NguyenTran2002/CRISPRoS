"""Clinical-pipeline subsystem wiring."""

from __future__ import annotations

from shared.subsystems.llm import get_llm_client
from shared.subsystems.runtime import query_subsystem
from shared.subsystems.types import SubsystemResult


async def query(question: str) -> SubsystemResult:
    return await query_subsystem(
        "clinical_pipeline", question, llm_client=get_llm_client()
    )
