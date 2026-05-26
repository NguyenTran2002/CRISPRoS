"""Shared input schema for the three subsystem HTTP endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SubsystemRequest(BaseModel):
    """Input for POST /strategy-taxonomy, /delivery, /clinical-pipeline.

    The subsystem reader+synthesizer pipeline takes one natural-language
    question and runs every brief reader against it.
    """

    question: str = Field(min_length=1)
