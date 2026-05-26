"""Prompt modules used by the source-brief authoring pipeline.

Public surface:
- `EIGHT_POINT_PREAMBLE` — verbatim policy text the LLM must internalize
- `BASE_SYSTEM_PROMPT` — generic extraction instructions + output template
- `build_prompt(subsystem, paper_meta) -> (system_prompt, user_prompt)`
- `PROMPT_VERSION` — pinned to brief metadata for audit
"""

from __future__ import annotations

from shared.prompts.source_brief_base import (
    BASE_SYSTEM_PROMPT,
    EIGHT_POINT_PREAMBLE,
    PROMPT_VERSION,
    build_prompt,
)

__all__ = [
    "BASE_SYSTEM_PROMPT",
    "EIGHT_POINT_PREAMBLE",
    "PROMPT_VERSION",
    "build_prompt",
]
