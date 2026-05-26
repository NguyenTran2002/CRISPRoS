"""Unit tests for the Stage 7C Round 2 Phase 5 deterministic prelude.

Drives `run_phase5_prelude` against a mocked REGISTRY (the design / score
/ off-target tools are swapped for in-process handlers). Verifies:

- nhej / hdr prelude enumerates via design_sgrnas + scores in parallel
  + populates SystemCapabilities + caries scorer_used attribution
  honestly (RuleSet1 substitute name + citation, etc.).
- base_editing prelude bails gracefully when no reference_sequence_excerpt
  exists; succeeds when one does.
- prime_editing prelude requires either intake.variant or
  resolution.variant.records[0].hgvs_canonical.
- rna_editing prelude returns 0 candidates + deferred note.
- _build_system_capabilities populates / suppresses base_editor_scorer
  and prime_editor_scorer slots based on strategy.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

# Side-effect imports to populate REGISTRY with the real tool specs.
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.schemas.design import (
    DesignBaseEditOutput,
    DesignPrimeEditOutput,
    DesignSgrnasOutput,
    ScoreOnTargetIndependentOutput,
    ScoreOnTargetPrimaryOutput,
    ScorePrimeEditOutput,
    SearchOffTargetsCrispritzOutput,
)
from shared.schemas.phase_outputs import ResolutionAdvance, StrategyTarget
from shared.session import Session
from shared.tests import registry_snapshot
from shared.tool_registry import REGISTRY, ToolSpec

from phase5_prelude import _build_system_capabilities, run_phase5_prelude


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    with registry_snapshot(clear=False):
        yield


def _patch_handler(name: str, handler) -> None:
    spec = REGISTRY[name]
    REGISTRY[name] = ToolSpec(
        name=spec.name,
        description=spec.description,
        phases=spec.phases,
        strategy_classes=spec.strategy_classes,
        input_schema=spec.input_schema,
        output_schema=spec.output_schema,
        endpoint_url=None,
        handler=handler,
    )


def _phase5_session(strategy_class: str) -> Session:
    return Session(session_id="t", phase=5, strategy_class=strategy_class)


# ---------------------------------------------------------------------------
# SystemCapabilities builder
# ---------------------------------------------------------------------------


def test_build_system_capabilities_base_editing_populates_be_scorer() -> None:
    caps = _build_system_capabilities(strategy="base_editing", cas_variant="SpCas9")
    assert caps.base_editor_scorer is not None
    assert caps.base_editor_scorer.name == "DeepBE-heuristic"
    assert caps.prime_editor_scorer is None


def test_build_system_capabilities_prime_editing_populates_pe_scorer() -> None:
    caps = _build_system_capabilities(strategy="prime_editing", cas_variant="SpCas9")
    assert caps.prime_editor_scorer is not None
    assert caps.prime_editor_scorer.name == "PRIDICT2.0-placeholder"
    assert caps.base_editor_scorer is None


def test_build_system_capabilities_primary_scorer_disclosure() -> None:
    caps = _build_system_capabilities(strategy="hdr", cas_variant="SpCas9")
    assert caps.primary_scorer.v1_substitute_for == "DeepSpCas9"
    assert "Doench" in caps.primary_scorer.citation


def test_build_system_capabilities_not_available_in_v1_includes_pridict_for_non_pe() -> None:
    caps = _build_system_capabilities(strategy="nhej", cas_variant="SpCas9")
    pridict_listed = any("PRIDICT" in s for s in caps.not_available_in_v1)
    assert pridict_listed


# ---------------------------------------------------------------------------
# nhej / hdr prelude
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_prelude_nhej_enumerates_scores_and_searches_off_targets() -> None:
    """Happy path: design_sgrnas returns 2 candidates; both score; both
    get off-target hits; SystemCapabilities populated."""

    async def design_sgrnas_handler(args):  # noqa: ANN001
        return DesignSgrnasOutput(
            gene_symbol=args.gene_symbol,
            pam_pattern=args.pam_pattern,
            cas_variant=args.cas_variant,
            sgrnas=[
                {
                    "spacer": "A" * 20,
                    "pam": "AGG",
                    "strand": "+",
                    "chrom": "chr11",
                    "start": 5226000,
                    "end": 5226020,
                    "target_context": "C" * 30,
                },
                {
                    "spacer": "T" * 20,
                    "pam": "TGG",
                    "strand": "-",
                    "chrom": "chr11",
                    "start": 5226100,
                    "end": 5226120,
                    "target_context": "G" * 30,
                },
            ],
            note=None,
        )

    async def primary_handler(args):  # noqa: ANN001
        return ScoreOnTargetPrimaryOutput(
            spacer=args.spacer,
            pam=args.pam,
            cas_variant=args.cas_variant,
            scorer_choice=args.scorer_choice,
            score=0.71,
            score_scale="zero_to_one",
        )

    async def independent_handler(args):  # noqa: ANN001
        return ScoreOnTargetIndependentOutput(
            spacer=args.spacer,
            score=0.55,
            score_scale="zero_to_one",
            scorer_id="crnncrispr_v1",
        )

    async def crispritz_handler(args):  # noqa: ANN001
        return SearchOffTargetsCrispritzOutput(
            spacer=args.spacer,
            pam=args.pam,
            sites=[
                {
                    "chrom": "chr6",
                    "pos": 11370393,
                    "strand": "+",
                    "sequence": args.spacer,
                    "pam": args.pam,
                    "mismatches": 3,
                    "dna_bulges": 0,
                    "rna_bulges": 0,
                },
            ],
            notes=[],
        )

    _patch_handler("design_sgrnas", design_sgrnas_handler)
    _patch_handler("score_on_target_primary", primary_handler)
    _patch_handler("score_on_target_independent", independent_handler)
    _patch_handler("search_off_targets_crispritz", crispritz_handler)

    target = StrategyTarget(
        strategy="nhej",
        target_gene="HBB",
        target_region="chr11:5226000-5226200",
        cas_variant="SpCas9",
        base_editor_chemistry=None,
        rationale="x",
    )

    preloaded = await run_phase5_prelude(
        strategy="nhej",
        target=target,
        resolution=None,
        intake_variant=None,
        session=_phase5_session("nhej"),
    )

    assert preloaded.strategy == "nhej"
    assert preloaded.cas_variant == "SpCas9"
    assert len(preloaded.candidates) == 2
    c = preloaded.candidates[0]
    assert c.spacer == "A" * 20
    assert c.primary_score is not None
    assert c.primary_score.value == pytest.approx(0.71)
    # Scorer attribution: RuleSet1 substitute disclosed.
    assert c.primary_score.scorer_used == "RuleSet1"
    assert c.primary_score.requested_scorer == "deepspcas9"
    assert c.independent_score is not None
    assert c.independent_score.value == pytest.approx(0.55)
    assert c.off_target_sites
    assert preloaded.system_capabilities.primary_scorer.name == "RuleSet1"


@pytest.mark.asyncio
async def test_prelude_nhej_failed_enumeration_surfaces_note_and_zero_candidates() -> None:
    """When design_sgrnas returns 0 sgrnas, prelude returns 0 candidates +
    a prelude_note."""

    async def design_handler(args):  # noqa: ANN001
        return DesignSgrnasOutput(
            gene_symbol=args.gene_symbol,
            pam_pattern=args.pam_pattern,
            cas_variant=args.cas_variant,
            sgrnas=[],
            note="no PAM-matching protospacer in region",
        )

    _patch_handler("design_sgrnas", design_handler)

    target = StrategyTarget(
        strategy="hdr",
        target_gene="HBB",
        target_region="chr11:5226000-5226200",
        cas_variant="SpCas9",
        base_editor_chemistry=None,
        rationale="x",
    )

    preloaded = await run_phase5_prelude(
        strategy="hdr",
        target=target,
        resolution=None,
        intake_variant=None,
        session=_phase5_session("hdr"),
    )

    assert preloaded.candidates == []
    assert any("0 candidates" in n for n in preloaded.prelude_notes)


# ---------------------------------------------------------------------------
# base_editing prelude
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_prelude_base_editing_without_excerpt_returns_zero_and_notes() -> None:
    target = StrategyTarget(
        strategy="base_editing",
        target_gene="HBB",
        target_region="chr11:5226000-5226040",
        cas_variant="SpCas9",
        base_editor_chemistry="ABE8e",
        rationale="x",
    )
    preloaded = await run_phase5_prelude(
        strategy="base_editing",
        target=target,
        resolution=ResolutionAdvance(),  # no excerpt
        intake_variant=None,
        session=_phase5_session("base_editing"),
    )
    assert preloaded.candidates == []
    assert any("reference_sequence_excerpt" in n for n in preloaded.prelude_notes)
    assert preloaded.system_capabilities.base_editor_scorer is not None


@pytest.mark.asyncio
async def test_prelude_base_editing_with_excerpt_enumerates() -> None:
    async def be_handler(args):  # noqa: ANN001
        return DesignBaseEditOutput(
            target_region_sequence=args.target_region_sequence,
            edit_position=args.edit_position,
            base_editor_chemistry=args.base_editor_chemistry,
            cas_nickase=args.cas_nickase,
            candidates=[
                {
                    "spacer": "A" * 20,
                    "pam": "AGG",
                    "strand": "+",
                    "window_start": 4,
                    "window_end": 8,
                    "predicted_efficiency": 0.4,
                    "predicted_purity": 0.7,
                    "bystander_positions": [6],
                }
            ],
            notes=[],
        )

    async def crispritz_handler(args):  # noqa: ANN001
        return SearchOffTargetsCrispritzOutput(
            spacer=args.spacer, pam=args.pam, sites=[], notes=[],
        )

    _patch_handler("design_base_edit", be_handler)
    _patch_handler("search_off_targets_crispritz", crispritz_handler)

    target = StrategyTarget(
        strategy="base_editing",
        target_gene="HBB",
        target_region="chr11:5226000-5226040",
        cas_variant="SpCas9",
        base_editor_chemistry="ABE8e",
        rationale="x",
    )
    resolution = ResolutionAdvance(
        reference_sequence_excerpt={
            "accession": "NC_000011.10",
            "start": 5226000, "end": 5226040, "strand": "+",
            "sequence": "ACGT" * 15,  # 60 nt, in [20,200]
            "assembly": "GRCh38.p14",
        },
    )

    preloaded = await run_phase5_prelude(
        strategy="base_editing",
        target=target,
        resolution=resolution,
        intake_variant=None,
        session=_phase5_session("base_editing"),
    )

    assert len(preloaded.candidates) == 1
    c = preloaded.candidates[0]
    assert c.base_edit_efficiency is not None
    assert c.base_edit_efficiency.value == pytest.approx(0.4)
    assert c.base_edit_efficiency.scorer_used == "DeepBE-heuristic"
    assert c.extra["base_editor_chemistry"] == "ABE8e"


# ---------------------------------------------------------------------------
# prime_editing prelude
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_prelude_prime_editing_without_hgvs_returns_zero() -> None:
    target = StrategyTarget(
        strategy="prime_editing",
        target_gene="HBB",
        target_region="chr11:5226000-5226040",
        cas_variant="SpCas9",
        base_editor_chemistry=None,
        rationale="x",
    )
    preloaded = await run_phase5_prelude(
        strategy="prime_editing",
        target=target,
        resolution=ResolutionAdvance(),
        intake_variant=None,
        session=_phase5_session("prime_editing"),
    )
    assert preloaded.candidates == []
    assert any("target_variant_hgvs" in n for n in preloaded.prelude_notes)


@pytest.mark.asyncio
async def test_prelude_prime_editing_uses_intake_variant_as_hgvs() -> None:
    async def pe_handler(args):  # noqa: ANN001
        return DesignPrimeEditOutput(
            target_variant_hgvs=args.target_variant_hgvs,
            gene_symbol=args.gene_symbol,
            pegrnas=[
                {
                    "spacer": "A" * 20,
                    "pbs": "ACGTACGT",
                    "rt_template": "A" * 12,
                    "full_extension": "A" * 20,
                    "pam": "AGG",
                    "strand": "+",
                    "edit_position_in_rt": 5,
                    "nick_to_edit_distance": 3,
                }
            ],
            note=None,
        )

    async def score_pe_handler(args):  # noqa: ANN001
        return ScorePrimeEditOutput(
            spacer=args.spacer,
            pbs=args.pbs,
            rt_template=args.rt_template,
            pridict_score=0.33,
            e_pridict_chromatin_modifier=None,
            notes=[],
        )

    async def crispritz_handler(args):  # noqa: ANN001
        return SearchOffTargetsCrispritzOutput(
            spacer=args.spacer, pam=args.pam, sites=[], notes=[],
        )

    _patch_handler("design_prime_edit", pe_handler)
    _patch_handler("score_prime_edit", score_pe_handler)
    _patch_handler("search_off_targets_crispritz", crispritz_handler)

    target = StrategyTarget(
        strategy="prime_editing",
        target_gene="HBB",
        target_region="chr11:5226000-5226040",
        cas_variant="SpCas9",
        base_editor_chemistry=None,
        rationale="x",
    )
    preloaded = await run_phase5_prelude(
        strategy="prime_editing",
        target=target,
        resolution=None,
        intake_variant="NM_000518.5:c.20A>T",
        session=_phase5_session("prime_editing"),
    )

    assert len(preloaded.candidates) == 1
    c = preloaded.candidates[0]
    assert c.prime_edit_efficiency is not None
    assert c.prime_edit_efficiency.value == pytest.approx(0.33)
    assert c.prime_edit_efficiency.scorer_used == "PRIDICT2.0-placeholder"


# ---------------------------------------------------------------------------
# rna_editing prelude
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_prelude_rna_editing_returns_deferred_stub() -> None:
    target = StrategyTarget(
        strategy="rna_editing",
        target_gene="HTT",
        target_region="chr4:3074000-3074200",
        cas_variant="RfxCas13d",
        base_editor_chemistry=None,
        rationale="x",
    )
    preloaded = await run_phase5_prelude(
        strategy="rna_editing",
        target=target,
        resolution=None,
        intake_variant=None,
        session=_phase5_session("rna_editing"),
    )
    assert preloaded.candidates == []
    assert any("rna_editing" in n.lower() and "deferred" in n.lower() for n in preloaded.prelude_notes)
