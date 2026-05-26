"""Phase-5 design tools — remote stubs registered into REGISTRY.

The orchestrator imports this module at startup so its REGISTRY is populated
with the Phase-5 per-strategy design tools. Actual implementations live in
services/tools-deterministic/tools/<tool>.py (or tools-ml for ML-bearing
tools) and are reached via endpoint_url-driven dispatch through
shared.tool_wrapper.call_tool.

Strategy-class gating follows `docs/architecture-v2.md` §4.4 — each tool
declares the strategy classes for which it is exposed.
"""

from __future__ import annotations

from shared.schemas.design import (
    DesignBaseEditInput,
    DesignBaseEditOutput,
    DesignEpegrnaLinkerInput,
    DesignEpegrnaLinkerOutput,
    DesignPrimeEditInput,
    DesignPrimeEditOutput,
    DesignSgrnasInput,
    DesignSgrnasOutput,
    LookupValidatedOffTargetsInput,
    LookupValidatedOffTargetsOutput,
    ScoreOffTargetsCfdInput,
    ScoreOffTargetsCfdOutput,
    ScoreOffTargetsDeepInput,
    ScoreOffTargetsDeepOutput,
    ScoreOnTargetIndependentInput,
    ScoreOnTargetIndependentOutput,
    ScoreOnTargetPrimaryInput,
    ScoreOnTargetPrimaryOutput,
    ScorePrimeEditInput,
    ScorePrimeEditOutput,
    ScoreRnaOnTargetInput,
    ScoreRnaOnTargetOutput,
    SearchOffTargetsCrispritzInput,
    SearchOffTargetsCrispritzOutput,
)
from shared.tool_registry import register_tool

_TOOLS_DETERMINISTIC_BASE_URL = "http://tools-deterministic:8002/tools"
_TOOLS_ML_BASE_URL = "http://tools-ml:8003/tools"


@register_tool(
    name="score_off_targets_cfd",
    description=(
        "Compute the baseline Doench-2016 CFD mismatch-aware off-target score for a "
        "single spacer/off-target pair; cheapest of the three off-target scorers, "
        "use as a fast first-pass triage before invoking deep or empirical-lookup variants."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr", "base_editing", "prime_editing"}),
    input_schema=ScoreOffTargetsCfdInput,
    output_schema=ScoreOffTargetsCfdOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_off_targets_cfd",
)
async def _score_off_targets_cfd_stub(
    args: ScoreOffTargetsCfdInput,
) -> ScoreOffTargetsCfdOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="score_off_targets_deep",
    description=(
        "Score a candidate off-target site with a CNN-based deep model (CRISPR-M or "
        "CRISPR-DIPOFF) that handles DNA/RNA bulges; slower and more accurate than CFD, "
        "use when bulges matter or a CFD-flagged site needs higher-fidelity confirmation."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr", "base_editing", "prime_editing"}),
    input_schema=ScoreOffTargetsDeepInput,
    output_schema=ScoreOffTargetsDeepOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_off_targets_deep",
)
async def _score_off_targets_deep_stub(
    args: ScoreOffTargetsDeepInput,
) -> ScoreOffTargetsDeepOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="design_sgrnas",
    description=(
        "Enumerate candidate sgRNAs across a gene or region using crisprDesign with "
        "PAM verification, strand, and GRCh38 coordinates for SpCas9/SaCas9/Cas12a; "
        "the first design step for NHEJ or HDR strategies before any on-target scoring."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr"}),
    input_schema=DesignSgrnasInput,
    output_schema=DesignSgrnasOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/design_sgrnas",
)
async def _design_sgrnas_stub(
    args: DesignSgrnasInput,
) -> DesignSgrnasOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="score_on_target_primary",
    description=(
        "Score a single sgRNA's on-target cutting efficiency. v1 implementation: in this release "
        "the three SpCas9 scorer choices (deepspcas9 / deephf / crispron) all dispatch to RuleSet1 "
        "(Doench 2014) — a deterministic sequence-features scorer that is the de-facto on-target "
        "prior in crisprScore when newer NN models are unavailable. enpam_gb (AsCas12a) and "
        "rfxcas13d (Cas13d) dispatch to their native trained scorers. Call this first on every "
        "candidate, then optionally cross-validate with score_on_target_independent."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr", "rna_editing"}),
    input_schema=ScoreOnTargetPrimaryInput,
    output_schema=ScoreOnTargetPrimaryOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_on_target_primary",
)
async def _score_on_target_primary_stub(
    args: ScoreOnTargetPrimaryInput,
) -> ScoreOnTargetPrimaryOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="score_rna_on_target",
    description=(
        "Score a 22-23 nt RfxCas13d spacer's on-target cleavage efficiency against a "
        "transcript context window; the RNA-editing-specific counterpart to "
        "score_on_target_primary, use when the strategy targets RNA rather than DNA."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"rna_editing"}),
    input_schema=ScoreRnaOnTargetInput,
    output_schema=ScoreRnaOnTargetOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_rna_on_target",
)
async def _score_rna_on_target_stub(
    args: ScoreRnaOnTargetInput,
) -> ScoreRnaOnTargetOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="score_on_target_independent",
    description=(
        "Re-score a spacer with an architecturally-independent model (DeepMEns or CrnnCrispr) "
        "to cross-validate score_on_target_primary; call this second to flag candidates where "
        "the two scorers disagree, never as a substitute for the primary scorer."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr"}),
    input_schema=ScoreOnTargetIndependentInput,
    output_schema=ScoreOnTargetIndependentOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_on_target_independent",
)
async def _score_on_target_independent_stub(
    args: ScoreOnTargetIndependentInput,
) -> ScoreOnTargetIndependentOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="design_base_edit",
    description=(
        "Enumerate and jointly score base-editing guide candidates across the BE x Cas-nickase "
        "variant space (ABE/CBE/ABE8e/CBE4max x SpCas9/SpCas9-NG/SaCas9-KKH) via DeepBE, "
        "returning per-candidate efficiency, purity, and bystander positions; the sole entry point for base_editing strategies."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"base_editing"}),
    input_schema=DesignBaseEditInput,
    output_schema=DesignBaseEditOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/design_base_edit",
)
async def _design_base_edit_stub(
    args: DesignBaseEditInput,
) -> DesignBaseEditOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="score_prime_edit",
    description=(
        "Score a fully-specified pegRNA (spacer + PBS + RT template + context) for prime-editing "
        "efficiency using PRIDICT2.0 plus the optional ePRIDICT chromatin modifier; call this "
        "after design_prime_edit on each candidate, before considering epegRNA linker design."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"prime_editing"}),
    input_schema=ScorePrimeEditInput,
    output_schema=ScorePrimeEditOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/score_prime_edit",
)
async def _score_prime_edit_stub(
    args: ScorePrimeEditInput,
) -> ScorePrimeEditOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="design_prime_edit",
    description=(
        "Design candidate pegRNAs (spacer + PBS + RT template) for a target HGVS variant via "
        "PrimeDesign, returning up to 20 candidates with strand, PAM, and nick-to-edit distance; "
        "the first design step for prime_editing strategies, feed its output into score_prime_edit."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"prime_editing"}),
    input_schema=DesignPrimeEditInput,
    output_schema=DesignPrimeEditOutput,
    endpoint_url=f"{_TOOLS_DETERMINISTIC_BASE_URL}/design_prime_edit",
)
async def _design_prime_edit_stub(
    args: DesignPrimeEditInput,
) -> DesignPrimeEditOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="search_off_targets_crispritz",
    description=(
        "Search GRCh38 for genome-wide candidate off-target sites of a spacer using CRISPRitz "
        "with configurable mismatches, DNA bulges, and RNA bulges; this is the enumeration step "
        "that produces sites for downstream CFD, deep, or empirical-lookup scoring."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr", "base_editing", "prime_editing"}),
    input_schema=SearchOffTargetsCrispritzInput,
    output_schema=SearchOffTargetsCrispritzOutput,
    endpoint_url=f"{_TOOLS_DETERMINISTIC_BASE_URL}/search_off_targets_crispritz",
)
async def _search_off_targets_crispritz_stub(
    args: SearchOffTargetsCrispritzInput,
) -> SearchOffTargetsCrispritzOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="lookup_validated_off_targets",
    description=(
        "Wraps the public CRISPRoffT database (ccsm.uth.edu/CRISPRoffT/), a 3rd-party academic "
        "compendium of experimentally observed CRISPR off-target events curated from the literature. "
        "NOT internal QC, NOT a gold-layer, NOT a vetted clinical-grade resource. Returns empirical "
        "priors (identity / mismatches / bulges / source PMID) for the user's spacer IF it has been "
        "reported in any prior study. Coverage is sparse — most spacers will have no entries — and "
        "ABSENCE OF AN ENTRY IS NOT SAFETY EVIDENCE. Always pair with deterministic off-target search "
        "(search_off_targets_crispritz) and ML scorers (score_off_targets_cfd, score_off_targets_deep) "
        "to obtain the full off-target risk picture."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"nhej", "hdr", "base_editing", "prime_editing"}),
    input_schema=LookupValidatedOffTargetsInput,
    output_schema=LookupValidatedOffTargetsOutput,
    endpoint_url=f"{_TOOLS_DETERMINISTIC_BASE_URL}/lookup_validated_off_targets",
)
async def _lookup_validated_off_targets_stub(
    args: LookupValidatedOffTargetsInput,
) -> LookupValidatedOffTargetsOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="design_epegrna_linker",
    description=(
        "Design structured 3' linker sequences between a pegRNA extension and a tevopreQ1/mpknot "
        "scaffold using pegLIT with ViennaRNA MFE folding, flagging structural clashes; call this "
        "only after score_prime_edit confirms an epegRNA upgrade is warranted for stability."
    ),
    phases=frozenset({5}),
    strategy_classes=frozenset({"prime_editing"}),
    input_schema=DesignEpegrnaLinkerInput,
    output_schema=DesignEpegrnaLinkerOutput,
    endpoint_url=f"{_TOOLS_DETERMINISTIC_BASE_URL}/design_epegrna_linker",
)
async def _design_epegrna_linker_stub(
    args: DesignEpegrnaLinkerInput,
) -> DesignEpegrnaLinkerOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")
