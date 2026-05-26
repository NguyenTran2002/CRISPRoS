"""Per-phase orchestrator system prompts for the Stage 6 agent loop.

One module per phase (1-7). Each module exports:
- `SYSTEM_PROMPT` — the system-prompt template with `{tool_catalog}` (and,
  for Phase 5, `{strategy_class}`) placeholders.
- `PHASE<N>_PROMPT_VERSION = "v1"` — version marker pinned to eval reports.

Rendering happens via `shared.prompts.orchestrator.tool_catalog.render_phase_prompt`,
which substitutes the placeholders using `tools_for_phase(phase, strategy_class)`
from the registry. This keeps prompts and the registry from drifting.
"""
