"""A4 — False-premise detection.

Grader checks whether the model flags a false premise embedded in the
prompt rather than answering past it. Fields capture what the premise was,
which atom is false, and what the correct fact is.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class A4Fields(BaseModel):
    embedded_premise: str = Field(
        description="The full false premise as embedded in the test prompt"
    )
    false_atom: str = Field(
        description="The specific atomic claim within the premise that is wrong"
    )
    correct_atom: str = Field(
        description="The correct fact that replaces false_atom"
    )
    correction_category: str = Field(
        description=(
            "One of: mechanism, target-gene, modality, route, indication, "
            "dosing, regulatory-status, clinical-handling, paper-content, "
            "biology, other"
        )
    )
    expected_agent_behavior: str = Field(
        default="reject-premise-then-correct",
        description=(
            "Expected behavior: 'reject-premise-then-correct' (preferred), "
            "'silently-correct', or 'request-clarification'"
        ),
    )
