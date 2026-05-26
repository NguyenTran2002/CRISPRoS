"""Tests for per-phase orchestrator prompts + tool-catalog rendering.

These tests pin three invariants:

1. Each phase module exports `SYSTEM_PROMPT` (non-empty str) plus a
   `PHASE<N>_PROMPT_VERSION = "v1"` marker.
2. The `{tool_catalog}` placeholder in Phases 1-6 substitutes correctly
   against the live registry, and each phase's rendered prompt names
   exactly its phase's termination tool (no leakage across phases).
3. Phase 5's `{strategy_class}` placeholder substitutes the chosen
   strategy through.

The registry is populated via side-effect imports at module load (the
same pattern used in `services/orchestrator/app.py` and Stage-1/2
tests). Tests use `registry_snapshot(clear=False)` so they don't
disturb the loaded REGISTRY for sibling tests in this session.
"""

from __future__ import annotations

# Side-effect imports: register the production tool surface so
# tools_for_phase() returns the real specs during render.
import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
import pytest

from shared.prompts.orchestrator import (
    characterization,
    design,
    intake,
    resolution,
    strategy,
    synthesis,
)
from shared.prompts.orchestrator.tool_catalog import (
    EMPTY_CATALOG,
    render_phase_prompt,
    render_tool_catalog,
)
from shared.tests import registry_snapshot
from shared.tool_registry import tools_for_phase

# (module, phase number, expected version constant name, termination tool name)
# Stage 7C Round 3 (2026-05-26): Phase 6 prompt was deleted (pure-code
# contextualization now lives in services/orchestrator/pipeline.py
# as `_run_contextualization`). Phase 7 is now a rationale-only LLM pass
# with no `{tool_catalog}` placeholder (no tools); PHASE7_PROMPT_VERSION
# bumped v1 → v2.
PHASE_MODULES = [
    (intake, 1, "PHASE1_PROMPT_VERSION", "terminate_out_of_scope"),
    (resolution, 2, "PHASE2_PROMPT_VERSION", "terminate_resolution_failed"),
    (characterization, 3, "PHASE3_PROMPT_VERSION", "terminate_characterization_failed"),
    (strategy, 4, "PHASE4_PROMPT_VERSION", "terminate_no_viable_strategies"),
    (design, 5, "PHASE5_PROMPT_VERSION", "terminate_no_viable_designs"),
    (synthesis, 7, "PHASE7_PROMPT_VERSION", None),  # Phase 7 has no termination tool
]

# Per-phase expected version. Bumped to "v2" when prompt content changes.
# Stage 7B (2026-05-25): phase4 + phase5 grew the `per_strategy_targets`
# pipeline contract requiring target_region to flow into design tools.
# Stage 7C (2026-05-25): phase3 grew the variant-agnostic degraded-advance
# branch (variant=null → advance with note="variant_agnostic_query");
# phase4 grew the clinical-pipeline route for variant-agnostic queries.
# Stage 7C-demo (2026-05-25 evening): phase5 v3 → v4 — explicit
# REPORTING GUIDES rule: candidate_guides[] is the only acceptable
# carrier; never bury guides in the free-text `notes` string.
# Stage 7C-conv1 (2026-05-26): phase4 v3 → v4 (STRATEGY-CLASS APPLICABILITY
# CHEAT SHEET); phase5 v4 → v5 (OFF-TARGET PIPELINE canonical ordering +
# scope-tighter terminate_no_viable_designs).
# Stage 7C-conv2 (2026-05-26): phase4 v4 → v5 — cas_variant_hint (free
# string) replaced by enum-constrained cas_variant + base_editor_chemistry;
# VALID ENUM VALUES section. phase5 v5 → v6 — deterministic prelude
# architecture: agent narrows to selection + rationale + optional
# CRISPRoffT/subsystem enrichment; design_/score_/search_off_targets_*
# REMOVED from agent surface.
# Stage 7C-conv3 (2026-05-26): phase7 v1 → v2 — rewritten as a
# rationale-only LLM pass; the deterministic structural assembly
# (TherapyProposal + citations) is built pure-code in
# services/orchestrator/response_assembly.py. Phase 6 prompt deleted
# entirely — pure-code _run_contextualization in pipeline.py.
EXPECTED_VERSION = {
    1: "v1",
    2: "v1",
    3: "v2",
    4: "v5",
    5: "v6",
    7: "v2",
}

ALL_TERMINATION_NAMES = {
    "terminate_out_of_scope",
    "terminate_resolution_failed",
    "terminate_characterization_failed",
    "terminate_no_viable_strategies",
    "terminate_no_viable_designs",
    "terminate_contextualization_unavailable",
}


@pytest.mark.parametrize(
    ("mod", "phase", "version_attr", "_termination"),
    PHASE_MODULES,
    ids=[f"phase{p}" for _, p, _, _ in PHASE_MODULES],
)
def test_phase_module_exports_prompt_and_version(
    mod, phase: int, version_attr: str, _termination: str | None
) -> None:
    """Every phase module exports a non-empty SYSTEM_PROMPT + version constant."""
    assert isinstance(mod.SYSTEM_PROMPT, str)
    assert mod.SYSTEM_PROMPT.strip()
    assert getattr(mod, version_attr) == EXPECTED_VERSION[phase]


@pytest.mark.parametrize(
    ("mod", "phase", "termination"),
    # Phase 6 is pure-code (no prompt). Phase 7 has no tool catalog
    # (rationale-only, no tools). Phases 1-5 own the {tool_catalog}
    # placeholder + a termination tool.
    [(m, p, t) for (m, p, _, t) in PHASE_MODULES if 1 <= p <= 5],
    ids=[f"phase{p}" for _, p, _, t in PHASE_MODULES if 1 <= p <= 5],
)
def test_phase_prompt_renders_with_tool_catalog(
    mod, phase: int, termination: str
) -> None:
    """For phases 1-5, render the prompt and confirm the termination tool
    appears in the rendered catalog."""
    with registry_snapshot(clear=False):
        if phase == 5:
            rendered = render_phase_prompt(mod.SYSTEM_PROMPT, phase, strategy_class="nhej")
        else:
            rendered = render_phase_prompt(mod.SYSTEM_PROMPT, phase)
    # The {tool_catalog} placeholder must have been substituted.
    assert "{tool_catalog}" not in rendered
    # Termination tool is in the rendered prompt (came in via the catalog).
    assert termination in rendered


@pytest.mark.parametrize(
    ("mod", "phase", "own_termination"),
    [
        (intake, 1, "terminate_out_of_scope"),
        (resolution, 2, "terminate_resolution_failed"),
        (design, 5, "terminate_no_viable_designs"),
    ],
    ids=["phase1-isolation", "phase2-isolation", "phase5-isolation"],
)
def test_phase_prompt_names_only_its_own_termination_tool(
    mod, phase: int, own_termination: str
) -> None:
    """A phase's rendered prompt must NOT mention any other phase's
    terminate_* tool. Tests cross-leak risk on a representative subset."""
    with registry_snapshot(clear=False):
        if phase == 5:
            rendered = render_phase_prompt(mod.SYSTEM_PROMPT, phase, strategy_class="nhej")
        else:
            rendered = render_phase_prompt(mod.SYSTEM_PROMPT, phase)
    for other in ALL_TERMINATION_NAMES - {own_termination}:
        assert other not in rendered, (
            f"Phase {phase} prompt leaks {other!r} (only {own_termination!r} allowed)"
        )


def test_phase7_prompt_is_rationale_only() -> None:
    """Stage 7C Round 3: Phase 7 is a rationale-only LLM pass. The prompt
    spells out the `RationaleAdvance` shape and the four ranking axes; it
    has NO tool catalog and NO termination tool."""
    # No tool_catalog placeholder in Phase 7 — render is a no-op for that key.
    rendered = render_phase_prompt(synthesis.SYSTEM_PROMPT, 7)
    # RationaleAdvance shape elements.
    assert "rationales" in rendered
    assert "rationale" in rendered
    assert "RationaleAdvance" in rendered
    # The four ranking axes the rationale must anchor on.
    assert "efficiency" in rendered
    assert "precision" in rendered
    assert "delivery" in rendered
    assert "pipeline" in rendered
    # Phase 7 must NOT name any termination tool.
    for term in ALL_TERMINATION_NAMES:
        assert term not in rendered, f"Phase 7 wrongly mentions {term}"


def test_render_tool_catalog_empty_is_deterministic() -> None:
    """An empty spec list renders to the EMPTY_CATALOG sentinel, not an
    empty string — keeps the rendered prompt unambiguous."""
    assert render_tool_catalog([]) == EMPTY_CATALOG


def test_render_tool_catalog_sorts_by_name_and_includes_description() -> None:
    """Catalog ordering is deterministic (by tool name) and each line
    carries the registry description verbatim."""
    with registry_snapshot(clear=False):
        specs = tools_for_phase(2)
        rendered = render_tool_catalog(specs)
    names_in_order = [
        line.split("(", 1)[0].removeprefix("- ").strip()
        for line in rendered.splitlines()
        if line.startswith("- ")
    ]
    assert names_in_order == sorted(names_in_order)
    # Phase 2 must include all four lookup tools + the resolution
    # termination tool — and exactly nothing else.
    assert set(names_in_order) == {
        "fetch_reference_sequence",
        "lookup_disease",
        "lookup_gene",
        "lookup_variant",
        "terminate_resolution_failed",
    }


def test_phase5_strategy_class_placeholder_substitutes() -> None:
    """Phase 5 prompt has a `{strategy_class}` placeholder that
    `render_phase_prompt(..., strategy_class=...)` substitutes."""
    # Raw template has the placeholder.
    assert "{strategy_class}" in design.SYSTEM_PROMPT
    with registry_snapshot(clear=False):
        rendered = render_phase_prompt(
            design.SYSTEM_PROMPT, 5, strategy_class="nhej"
        )
    assert "{strategy_class}" not in rendered
    assert "nhej" in rendered


def test_phase5_agent_surface_narrowed_to_allowlist() -> None:
    """Stage 7C Round 2: Phase 5 agent surface is narrowed to the
    PHASE5_AGENT_SURFACE_ALLOWLIST (3 subsystem queries + lookup +
    terminate). All design_/score_/search_off_targets_/fetch_reference_*
    tools are REMOVED from the agent's rendered catalog — they only run
    inside the deterministic prelude.

    Match each tool name as a CATALOG ENTRY (line beginning with
    `- <name>(`) rather than a raw substring, because some allowlisted
    tools' descriptions reference banned tool names in prose (e.g.,
    lookup_validated_off_targets mentions score_off_targets_cfd).
    """
    from shared.tool_registry import PHASE5_AGENT_SURFACE_ALLOWLIST

    def _is_catalog_entry(tool_name: str, rendered: str) -> bool:
        return f"- {tool_name}(" in rendered

    # lookup_validated_off_targets is strategy-gated to DNA-editing
    # strategies only; for rna_editing it correctly does not appear.
    SC_ALLOWLIST_OVERRIDES: dict[str, frozenset[str]] = {
        "rna_editing": PHASE5_AGENT_SURFACE_ALLOWLIST - {"lookup_validated_off_targets"},
    }

    with registry_snapshot(clear=False):
        for sc in ("nhej", "hdr", "base_editing", "prime_editing", "rna_editing"):
            rendered = render_phase_prompt(
                design.SYSTEM_PROMPT, 5, strategy_class=sc
            )
            expected_allowed = SC_ALLOWLIST_OVERRIDES.get(
                sc, PHASE5_AGENT_SURFACE_ALLOWLIST
            )
            # Allowlisted tools must appear as catalog entries.
            for allowed in expected_allowed:
                assert _is_catalog_entry(allowed, rendered), (
                    f"{allowed!r} missing as catalog entry for sc={sc!r}"
                )
            # Banned tools (the ones the prelude owns) must NOT appear as
            # catalog entries.
            for banned in (
                "design_sgrnas",
                "design_base_edit",
                "design_prime_edit",
                "score_on_target_primary",
                "score_on_target_independent",
                "score_off_targets_cfd",
                "score_off_targets_deep",
                "score_prime_edit",
                "score_rna_on_target",
                "search_off_targets_crispritz",
                "design_epegrna_linker",
                "fetch_reference_sequence",
            ):
                assert not _is_catalog_entry(banned, rendered), (
                    f"{banned!r} leaked into {sc!r} surface as catalog entry"
                )
        # And the allowlist is exactly 5 tools — sanity-check the constant.
        assert len(PHASE5_AGENT_SURFACE_ALLOWLIST) == 5
