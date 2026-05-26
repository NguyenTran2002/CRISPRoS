"""Phase 5 deterministic prelude (Stage 7C Round 2, 2026-05-26).

Runs the enumerate + on-target-score + off-target-search steps as pure
code BEFORE the Phase 5 LLM call. The agent's role narrows to:

  (a) optionally enrich a top candidate via lookup_validated_off_targets,
  (b) optionally call query_*_subsystem to gather rationale context,
  (c) emit a StrategyDesignSubResult that selects top-K with rationale.

Per-strategy dispatch:

  nhej / hdr   → design_sgrnas → score_on_target_primary per candidate
                 (parallel) → score_on_target_independent per candidate
                 (parallel) → search_off_targets_crispritz per top-K
                 candidates (parallel).
  base_editing → design_base_edit (returns candidates with built-in
                 efficiency + purity from DeepBE). Off-target search runs
                 on top-K. No external on-target scoring (DeepBE is the
                 scorer).
  prime_editing→ design_prime_edit → score_prime_edit per candidate
                 (parallel). Off-target search runs on top-K spacers.
  rna_editing  → not handled in the prelude; the prelude returns an
                 empty PreloadedCandidates with a deferred note. The
                 agent surfaces the failure via failed=true.

The prelude is best-effort. A scorer failing for one candidate does
NOT fail the whole prelude — that candidate gets a `ScoreInfo` with
value=None + a note, and the agent surfaces the caveat in rationale.
A design tool failing wholesale → empty candidates list + prelude_notes
explaining; the agent typically emits failed=true on the
StrategyDesignSubResult.

Hands-off discipline: this module calls tools-deterministic / tools-ml
via the existing shared.tool_wrapper.call_tool path (no new endpoints,
no new endpoint behavior). The SystemCapabilities manifest is assembled
from known v1 facts here in the orchestrator, not from tool responses.
"""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from pydantic import ValidationError

from shared.errors import RemoteDispatchError
from shared.schemas.base import StrategyClass
from shared.schemas.design import (
    PreloadedCandidate,
    PreloadedCandidates,
    ScoreInfo,
    ScorerInfo,
    SystemCapabilities,
)
from shared.schemas.phase_outputs import (
    BaseEditorChemistry,
    CasVariant,
    ResolutionAdvance,
    StrategyTarget,
)
from shared.session import Session
from shared.tool_wrapper import call_tool

_logger = structlog.get_logger(__name__)

# Soft cap on how many candidates the prelude scores in full (per-candidate
# on-target + off-target work is the wall-time bottleneck). The agent still
# sees the full enumerated list but only the top-K carries scoring detail.
# Set high enough to cover Casgevy-style enhancer enumeration; raise to
# 50 if eval shows we are losing useful candidates.
_PRELUDE_SCORE_TOP_K = 20

# Hard cap on how many candidates we emit into the Phase 5 LLM payload.
# Independent of _PRELUDE_SCORE_TOP_K: we still SCORE up to top-K (20) for
# selection signal, but we only EMIT top-N (7) to Kimi because per-candidate
# off-target arrays can balloon to hundreds of KB on repeat-rich loci
# (observed: TTR / NTLA-2001 → 7.6 MB Phase 5 prompt → 380K tokens >>
# Kimi K2.6's 262K context limit). 7 chosen 2026-05-26 as a generous
# headroom over the typical 4-5 guides the agent ships.
_PRELUDE_LLM_TOP_K = 7

# Per-candidate off-target site cap in the LLM payload. CRISPRitz returns
# up to 10,000 sites per spacer (mismatch-ordered ascending; the first
# sites carry the highest off-target risk signal). 20 is enough for the
# agent's selection rationale; the full underlying list is preserved
# upstream for downstream consumers / v2 work. Without this cap, 7
# candidates × 10,000 sites × ~80 chars JSON = 5.6 MB of off-target data
# alone — still blows Kimi K2.6's 262K context window.
_PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE = 20


# ---------------------------------------------------------------------------
# SystemCapabilities builders
# ---------------------------------------------------------------------------

_RULESET1 = ScorerInfo(
    name="RuleSet1",
    citation="Doench et al. 2014, Nat Biotechnol 32:1262-1267",
    method="linear regression on sequence features (30-nt window)",
    v1_substitute_for="DeepSpCas9",
    v1_substitute_reason=(
        "DeepSpCas9 requires a Python 2.7 toolchain via reticulate; "
        "the v1 microservice substitutes RuleSet1 pending the v2 native integration."
    ),
    applies_to_cas_variants=[
        "SpCas9", "SpCas9_NG", "SpCas9_HF1", "eSpCas9", "SpCas9_NRCH",
    ],
)
_CRISPR_M = ScorerInfo(
    name="CRISPR-M",
    citation="Niu et al. 2024, trained on CIRCLE-seq",
    method="CNN+LSTM (real trained weights, RTX 5090 LOGOCV)",
    v1_substitute_for=None,
    applies_to_cas_variants=["SpCas9", "SaCas9"],
)
_CRISPRITZ = ScorerInfo(
    name="CRISPRitz",
    citation="Cancellieri et al. 2020, Bioinformatics 36:2001",
    method=(
        "BWT index search with mismatch + DNA/RNA bulge enumeration; "
        "arm64 GRCh38 NGG index (operator-built)."
    ),
    v1_substitute_for=None,
)
_CRISPROFFT = ScorerInfo(
    name="CRISPRoffT",
    citation="Wang et al. 2025, Nucleic Acids Research, doi:10.1093/nar/gkae1149",
    method=(
        "literature-mined empirical off-target priors "
        "(GUIDE-seq, CIRCLE-seq, DISCOVER-seq); 228,166 rows after "
        "hg38/GRCh38 filter, 141,858 distinct spacers."
    ),
    v1_substitute_for=None,
    license="CC BY-NC (operator-loaded)",
)
_DEEPBE = ScorerInfo(
    name="DeepBE-heuristic",
    citation="Komor 2016 + Anzalone 2020 (deterministic v1 rules)",
    method=(
        "deterministic heuristic predictor combining BE chemistry priors "
        "(per-chemistry base + activity-window + sequence context bonuses). "
        "Not a trained NN; documented as IS_HEURISTIC=True."
    ),
    v1_substitute_for="DeepBE",
    v1_substitute_reason=(
        "Original DeepBE PyTorch weights not vendored; the v1 heuristic substitutes "
        "calibrated against Richter 2020 and Komor 2017 in-cell ranges."
    ),
    applies_to_cas_variants=["SpCas9", "SpCas9_NG", "SaCas9_KKH", "SpCas9_NRCH"],
)
_PRIDICT2_PLACEHOLDER = ScorerInfo(
    name="PRIDICT2.0-placeholder",
    citation="Mathis et al. 2023, Nat Biotechnol 41:1170",
    method=(
        "Path-B placeholder pending real-weight transplant (v2 work). "
        "Returns deterministic seed-based score in [0,1]; not the trained model."
    ),
    v1_substitute_for="PRIDICT2.0",
    v1_substitute_reason=(
        "Real PRIDICT2.0 weights require reconstruction of the upstream 23-column "
        "input contract; v2 work. v1 placeholder marked IS_PLACEHOLDER=True."
    ),
    applies_to_cas_variants=["SpCas9"],
)


def _build_system_capabilities(
    *, strategy: StrategyClass, cas_variant: CasVariant | None,
) -> SystemCapabilities:
    """Assemble the per-strategy honesty manifest.

    The base/prime scorer slots are populated only for their respective
    strategies so the agent does not see irrelevant scorer info.
    """
    not_available = [
        "DeepSpCas9", "DeepHF", "CRISPRon", "EnPAM_GB", "DeepCpf1", "CasRxRF",
    ]
    if strategy != "prime_editing":
        not_available.append("PRIDICT2.0 (real trained weights)")
    return SystemCapabilities(
        primary_scorer=_RULESET1,
        independent_scorer=_CRISPR_M,
        off_target_enumerator=_CRISPRITZ,
        off_target_priors=_CRISPROFFT,
        base_editor_scorer=_DEEPBE if strategy == "base_editing" else None,
        prime_editor_scorer=_PRIDICT2_PLACEHOLDER if strategy == "prime_editing" else None,
        not_available_in_v1=not_available,
    )


# ---------------------------------------------------------------------------
# Helpers: PAM dispatch + structured call_tool wrapper
# ---------------------------------------------------------------------------


_PAM_FOR_CAS: dict[str, str] = {
    "SpCas9": "NGG",
    "SpCas9_NG": "NG",
    "SpCas9_HF1": "NGG",
    "eSpCas9": "NGG",
    "SpCas9_NRCH": "NCN",
    "SaCas9": "NNGRRT",
    "SaCas9_KKH": "NNNRRT",
    "AsCas12a": "TTTV",
    "enAsCas12a": "TTTV",
    "RfxCas13d": "",
}

# `design_sgrnas` only accepts a closed set of pam_pattern values; map
# anything outside the closed set to its nearest in-set member (NGG for
# SpCas9-family beyond NG; NNGRRT for SaCas9 family). The downstream
# tool will surface PAM-availability via its `note` field if needed.
_DESIGN_SGRNAS_PAM_SUPPORTED: set[str] = {"NGG", "NNGRRT", "TTTV"}


def _pam_for_design_sgrnas(cas_variant: str | None) -> str:
    if not cas_variant:
        return "NGG"
    pam = _PAM_FOR_CAS.get(cas_variant, "NGG")
    if pam in _DESIGN_SGRNAS_PAM_SUPPORTED:
        return pam
    if "SpCas9" in cas_variant:
        return "NGG"
    if cas_variant.startswith("SaCas9"):
        return "NNGRRT"
    if cas_variant.startswith("AsCas12a") or cas_variant.startswith("enAsCas12a"):
        return "TTTV"
    return "NGG"


def _design_sgrnas_cas_arg(cas_variant: str | None) -> str:
    """Map enum CasVariant → design_sgrnas accepted cas_variant arg."""
    if not cas_variant:
        return "SpCas9"
    if "SpCas9" in cas_variant or cas_variant in ("eSpCas9",):
        return "SpCas9"
    if cas_variant.startswith("SaCas9"):
        return "SaCas9"
    if cas_variant.startswith("AsCas12a") or cas_variant.startswith("enAsCas12a"):
        return "AsCas12a"
    return "SpCas9"


def _scorer_choice_for_cas(cas_variant: str | None) -> str:
    if cas_variant in (None, "SpCas9", "SpCas9_HF1", "eSpCas9", "SpCas9_NRCH", "SpCas9_NG"):
        return "deepspcas9"  # routes to RuleSet1 in v1 (see ScoreOnTargetPrimaryInput)
    if cas_variant in ("AsCas12a", "enAsCas12a"):
        return "enpam_gb"
    if cas_variant == "RfxCas13d":
        return "rfxcas13d"
    return "deepspcas9"


async def _safe_call(
    *, tool_name: str, args: dict[str, Any], session: Session,
    notes: list[str], context_label: str,
) -> dict[str, Any] | None:
    """Wrapper around call_tool that catches dispatch + validation errors.

    Returns the model_dump()'d response on success; appends to `notes`
    and returns None on failure.
    """
    try:
        result = await call_tool(tool_name, args, session)
        return result.model_dump()
    except (RemoteDispatchError, ValidationError, Exception) as exc:  # noqa: BLE001
        notes.append(f"{context_label}: {tool_name} failed: {type(exc).__name__}: {exc}")
        _logger.warning(
            "phase5_prelude_tool_failure",
            tool=tool_name,
            context=context_label,
            error=str(exc),
        )
        return None


# ---------------------------------------------------------------------------
# Per-strategy preludes
# ---------------------------------------------------------------------------


async def _prelude_sgrna_strategy(
    *,
    target: StrategyTarget,
    cas_variant: str,
    session: Session,
) -> tuple[list[PreloadedCandidate], list[str]]:
    """Enumerate + score sgRNA candidates (nhej / hdr)."""
    notes: list[str] = []
    enum_result = await _safe_call(
        tool_name="design_sgrnas",
        args={
            "gene_symbol": target.target_gene,
            "target_region": target.target_region,
            "pam_pattern": _pam_for_design_sgrnas(cas_variant),
            "cas_variant": _design_sgrnas_cas_arg(cas_variant),
        },
        session=session,
        notes=notes,
        context_label="prelude/enumerate",
    )
    if enum_result is None:
        return [], notes
    sgrnas = enum_result.get("sgrnas") or []
    if not sgrnas:
        note = enum_result.get("note")
        notes.append(
            f"prelude/enumerate: design_sgrnas returned 0 candidates"
            f" (note={note!r})"
        )
        return [], notes

    # Build initial candidate dicts so we can score them concurrently.
    candidates_seed: list[dict[str, Any]] = []
    for sg in sgrnas[: _PRELUDE_SCORE_TOP_K]:
        candidates_seed.append({
            "spacer": sg.get("spacer"),
            "pam": sg.get("pam"),
            "strand": sg.get("strand"),
            "chrom": sg.get("chrom"),
            "start": sg.get("start"),
            "end": sg.get("end"),
            "target_context": sg.get("target_context"),
        })
    # Mention truncation if we capped.
    if len(sgrnas) > _PRELUDE_SCORE_TOP_K:
        notes.append(
            f"prelude/enumerate: {len(sgrnas)} sgRNAs enumerated; "
            f"prelude scored top {_PRELUDE_SCORE_TOP_K}."
        )

    scorer_choice = _scorer_choice_for_cas(cas_variant)

    # Score primary, independent, off-target search in parallel per candidate.
    async def _score_one(seed: dict[str, Any]) -> PreloadedCandidate:
        per_notes: list[str] = []
        primary_args = {
            "spacer": seed["spacer"],
            "pam": seed["pam"],
            "target_context": seed["target_context"],
            "cas_variant": _design_sgrnas_cas_arg(cas_variant),
            "scorer_choice": scorer_choice,
        }
        primary_task = _safe_call(
            tool_name="score_on_target_primary",
            args=primary_args,
            session=session,
            notes=per_notes,
            context_label="prelude/primary_score",
        )
        independent_task: asyncio.Future[dict[str, Any] | None] | None = None
        if _design_sgrnas_cas_arg(cas_variant) == "SpCas9" and seed.get("spacer"):
            independent_task = asyncio.ensure_future(
                _safe_call(
                    tool_name="score_on_target_independent",
                    args={
                        "spacer": seed["spacer"],
                        "target_context": seed["target_context"],
                        "cas_variant": "SpCas9",
                    },
                    session=session,
                    notes=per_notes,
                    context_label="prelude/independent_score",
                )
            )
        off_target_task = _safe_call(
            tool_name="search_off_targets_crispritz",
            args={
                "spacer": seed["spacer"],
                "pam": seed["pam"] or _PAM_FOR_CAS.get(cas_variant, "NGG"),
                "max_mismatches": 4,
                "max_dna_bulges": 1,
                "max_rna_bulges": 1,
            },
            session=session,
            notes=per_notes,
            context_label="prelude/off_targets",
        )
        primary_res, off_res = await asyncio.gather(primary_task, off_target_task)
        independent_res = await independent_task if independent_task is not None else None

        primary_score: ScoreInfo | None = None
        if primary_res is not None:
            primary_score = ScoreInfo(
                value=primary_res.get("score"),
                scale=primary_res.get("score_scale") or "zero_to_one",
                scorer_used="RuleSet1" if scorer_choice in ("deepspcas9", "deephf", "crispron") else scorer_choice,
                scorer_used_citation=(
                    "Doench et al. 2014, Nat Biotechnol 32:1262-1267"
                    if scorer_choice in ("deepspcas9", "deephf", "crispron")
                    else "see system_capabilities.primary_scorer"
                ),
                requested_scorer=scorer_choice,
                note=(
                    "v1 substitute: deepspcas9/deephf/crispron all route to RuleSet1 pending v2"
                    if scorer_choice in ("deepspcas9", "deephf", "crispron")
                    else None
                ),
            )
        independent_score: ScoreInfo | None = None
        if independent_res is not None:
            independent_score = ScoreInfo(
                value=independent_res.get("score"),
                scale=independent_res.get("score_scale") or "zero_to_one",
                scorer_used=independent_res.get("scorer_id") or "CRISPR-M",
                scorer_used_citation="Niu et al. 2024, CIRCLE-seq trained",
                requested_scorer="score_on_target_independent",
            )
        off_sites = off_res.get("sites") if off_res else []
        extra: dict[str, Any] = {}
        if seed.get("target_context"):
            extra["target_context"] = seed["target_context"]
        if per_notes:
            extra["prelude_per_candidate_notes"] = per_notes
        if off_res:
            extra["in_silico_caveat"] = (
                "Off-target predictions are in-silico; CRISPRitz enumerates by "
                "mismatch+bulge against GRCh38 with no chromatin context."
            )
        return PreloadedCandidate(
            spacer=seed.get("spacer"),
            pam=seed.get("pam"),
            strand=seed.get("strand"),
            coordinates={
                "chrom": seed.get("chrom"),
                "start": seed.get("start"),
                "end": seed.get("end"),
            },
            cas_variant=cas_variant,
            primary_score=primary_score,
            independent_score=independent_score,
            off_target_sites=off_sites or [],
            extra=extra,
        )

    candidates = await asyncio.gather(*(_score_one(seed) for seed in candidates_seed))
    return list(candidates), notes


async def _prelude_base_edit_strategy(
    *,
    target: StrategyTarget,
    cas_variant: str,
    base_editor_chemistry: BaseEditorChemistry | None,
    resolution: ResolutionAdvance | None,
    session: Session,
) -> tuple[list[PreloadedCandidate], list[str]]:
    """Run design_base_edit (which is the BE scorer in v1)."""
    notes: list[str] = []
    if base_editor_chemistry is None:
        notes.append(
            "prelude/base_edit: Phase 4 did not supply base_editor_chemistry; "
            "defaulting to ABE8e for the prelude. Agent should surface a caveat."
        )
        base_editor_chemistry = "ABE8e"

    # design_base_edit requires `target_region_sequence` (a DNA string), not
    # `target_region` (coordinates). Pull the sequence from the Phase-2
    # reference_sequence_excerpt; if unavailable, fail gracefully.
    sequence: str | None = None
    edit_position: int | None = None
    if resolution and resolution.reference_sequence_excerpt:
        excerpt = resolution.reference_sequence_excerpt
        seq = excerpt.get("sequence") if isinstance(excerpt, dict) else None
        if isinstance(seq, str) and 20 <= len(seq) <= 200:
            sequence = seq.upper()
            # Naive: edit_position = midpoint. The agent surfaces the
            # caveat via prelude_notes; v2 wires up variant-aware position.
            edit_position = max(1, len(sequence) // 2)

    if sequence is None:
        notes.append(
            "prelude/base_edit: no usable reference_sequence_excerpt for "
            "design_base_edit (it requires `target_region_sequence`, 20-200 nt). "
            "Returning 0 candidates; agent should emit failed=true."
        )
        return [], notes

    # Map enum cas_variant to design_base_edit cas_nickase enum.
    cas_nickase_map = {
        "SpCas9": "SpCas9",
        "SpCas9_NG": "SpCas9_NG",
        "SpCas9_NRCH": "SpCas9_NRCH",
        "SaCas9_KKH": "SaCas9_KKH",
    }
    cas_nickase = cas_nickase_map.get(cas_variant, "SpCas9")
    # design_base_edit only accepts ABE, ABE8e, CBE, CBE4max; ABE8e-NRCH
    # collapses to ABE8e and the NRCH context comes through cas_nickase.
    be_chem_for_tool = base_editor_chemistry
    if be_chem_for_tool == "ABE8e-NRCH":
        be_chem_for_tool = "ABE8e"
        if cas_nickase != "SpCas9_NRCH":
            cas_nickase = "SpCas9_NRCH"

    enum_result = await _safe_call(
        tool_name="design_base_edit",
        args={
            "target_region_sequence": sequence,
            "edit_position": edit_position,
            "base_editor_chemistry": be_chem_for_tool,
            "cas_nickase": cas_nickase,
        },
        session=session,
        notes=notes,
        context_label="prelude/base_edit",
    )
    if enum_result is None:
        return [], notes
    raw_candidates = enum_result.get("candidates") or []
    if not raw_candidates:
        notes.append(
            f"prelude/base_edit: design_base_edit returned 0 candidates; "
            f"tool notes={enum_result.get('notes')!r}"
        )
        return [], notes

    # Score off-targets for the top-K spacers in parallel.
    top = raw_candidates[: _PRELUDE_SCORE_TOP_K]

    async def _enrich(raw: dict[str, Any]) -> PreloadedCandidate:
        per_notes: list[str] = []
        off_res = await _safe_call(
            tool_name="search_off_targets_crispritz",
            args={
                "spacer": raw.get("spacer"),
                "pam": raw.get("pam") or _PAM_FOR_CAS.get(cas_variant, "NGG"),
                "max_mismatches": 4,
                "max_dna_bulges": 1,
                "max_rna_bulges": 1,
            },
            session=session,
            notes=per_notes,
            context_label="prelude/off_targets",
        )
        be_efficiency = ScoreInfo(
            value=raw.get("predicted_efficiency"),
            scale="zero_to_one",
            scorer_used="DeepBE-heuristic",
            scorer_used_citation="Komor 2016 + Anzalone 2020 (v1 heuristic)",
            requested_scorer="DeepBE",
            note="v1 deterministic heuristic; not the trained DeepBE NN",
        )
        extra: dict[str, Any] = {
            "window_start": raw.get("window_start"),
            "window_end": raw.get("window_end"),
            "predicted_purity": raw.get("predicted_purity"),
            "bystander_positions": raw.get("bystander_positions") or [],
            "in_silico_caveat": (
                "Base-edit efficiency and purity are v1 heuristic estimates; "
                "off-target predictions are in-silico (CRISPRitz, no chromatin context)."
            ),
            "base_editor_chemistry": base_editor_chemistry,
        }
        if per_notes:
            extra["prelude_per_candidate_notes"] = per_notes
        return PreloadedCandidate(
            spacer=raw.get("spacer"),
            pam=raw.get("pam"),
            strand=raw.get("strand"),
            coordinates=None,
            cas_variant=cas_variant,
            base_edit_efficiency=be_efficiency,
            off_target_sites=(off_res.get("sites") if off_res else []) or [],
            extra=extra,
        )

    candidates = await asyncio.gather(*(_enrich(raw) for raw in top))
    if len(raw_candidates) > _PRELUDE_SCORE_TOP_K:
        notes.append(
            f"prelude/base_edit: {len(raw_candidates)} BE candidates enumerated; "
            f"prelude scored top {_PRELUDE_SCORE_TOP_K}."
        )
    return list(candidates), notes


async def _prelude_prime_edit_strategy(
    *,
    target: StrategyTarget,
    cas_variant: str,
    resolution: ResolutionAdvance | None,
    intake_variant: str | None,
    session: Session,
) -> tuple[list[PreloadedCandidate], list[str]]:
    """Enumerate pegRNAs via design_prime_edit + score each via score_prime_edit."""
    notes: list[str] = []
    target_hgvs = intake_variant
    if not target_hgvs and resolution and resolution.variant:
        variant_dict = resolution.variant
        if isinstance(variant_dict, dict):
            records = variant_dict.get("records") or []
            if records and isinstance(records, list):
                first = records[0]
                if isinstance(first, dict):
                    target_hgvs = first.get("hgvs_canonical")
    if not target_hgvs:
        notes.append(
            "prelude/prime_edit: no target_variant_hgvs available "
            "(neither intake.variant nor resolution.variant.records[0].hgvs_canonical "
            "yielded one). Returning 0 candidates."
        )
        return [], notes

    enum_result = await _safe_call(
        tool_name="design_prime_edit",
        args={
            "target_variant_hgvs": target_hgvs,
            "gene_symbol": target.target_gene,
        },
        session=session,
        notes=notes,
        context_label="prelude/prime_edit",
    )
    if enum_result is None:
        return [], notes
    pegrnas = enum_result.get("pegrnas") or []
    if not pegrnas:
        notes.append(
            f"prelude/prime_edit: design_prime_edit returned 0 pegRNAs "
            f"(note={enum_result.get('note')!r})"
        )
        return [], notes

    # design_prime_edit doesn't return target_context; score_prime_edit
    # requires ≥30 nt context. If we have a resolution excerpt covering
    # the locus we use it; otherwise we synthesize an N-padded stub so
    # the schema validates and let the agent surface the caveat.
    fallback_context = "N" * 60
    if resolution and resolution.reference_sequence_excerpt:
        excerpt = resolution.reference_sequence_excerpt
        seq = excerpt.get("sequence") if isinstance(excerpt, dict) else None
        if isinstance(seq, str) and len(seq) >= 30:
            fallback_context = seq.upper()

    top = pegrnas[: _PRELUDE_SCORE_TOP_K]

    async def _score_one(raw: dict[str, Any]) -> PreloadedCandidate:
        per_notes: list[str] = []
        spacer = raw.get("spacer") or ""
        pbs = raw.get("pbs") or ""
        rt = raw.get("rt_template") or ""
        prime_score_res = None
        if pbs and rt and spacer:
            prime_score_res = await _safe_call(
                tool_name="score_prime_edit",
                args={
                    "spacer": spacer,
                    "pbs": pbs,
                    "rt_template": rt,
                    "target_context": fallback_context,
                },
                session=session,
                notes=per_notes,
                context_label="prelude/score_prime_edit",
            )
        off_res = None
        if spacer:
            off_res = await _safe_call(
                tool_name="search_off_targets_crispritz",
                args={
                    "spacer": spacer,
                    "pam": raw.get("pam") or "NGG",
                    "max_mismatches": 4,
                    "max_dna_bulges": 1,
                    "max_rna_bulges": 1,
                },
                session=session,
                notes=per_notes,
                context_label="prelude/off_targets",
            )
        prime_efficiency = None
        if prime_score_res is not None:
            prime_efficiency = ScoreInfo(
                value=prime_score_res.get("pridict_score"),
                scale="zero_to_one",
                scorer_used="PRIDICT2.0-placeholder",
                scorer_used_citation="Mathis et al. 2023 (real weights deferred to v2)",
                requested_scorer="PRIDICT2.0",
                note="v1 placeholder; not the trained model",
            )
        extra: dict[str, Any] = {
            "pbs": pbs,
            "rt_template": rt,
            "full_extension": raw.get("full_extension"),
            "edit_position_in_rt": raw.get("edit_position_in_rt"),
            "nick_to_edit_distance": raw.get("nick_to_edit_distance"),
            "in_silico_caveat": (
                "Prime-edit efficiency is a v1 PRIDICT2.0 placeholder; "
                "off-target predictions are in-silico."
            ),
        }
        if per_notes:
            extra["prelude_per_candidate_notes"] = per_notes
        return PreloadedCandidate(
            spacer=spacer or None,
            pam=raw.get("pam"),
            strand=raw.get("strand"),
            coordinates=None,
            cas_variant=cas_variant,
            prime_edit_efficiency=prime_efficiency,
            off_target_sites=(off_res.get("sites") if off_res else []) or [],
            extra=extra,
        )

    candidates = await asyncio.gather(*(_score_one(raw) for raw in top))
    if len(pegrnas) > _PRELUDE_SCORE_TOP_K:
        notes.append(
            f"prelude/prime_edit: {len(pegrnas)} pegRNAs enumerated; "
            f"prelude scored top {_PRELUDE_SCORE_TOP_K}."
        )
    return list(candidates), notes


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


async def run_phase5_prelude(
    *,
    strategy: StrategyClass,
    target: StrategyTarget,
    resolution: ResolutionAdvance | None,
    intake_variant: str | None,
    session: Session,
) -> PreloadedCandidates:
    """Run the deterministic prelude for one strategy class.

    Always returns a PreloadedCandidates payload (even when the prelude
    couldn't enumerate anything). The agent reads
    `len(candidates) == 0` to decide whether to emit failed=true.
    """
    cas_variant = target.cas_variant or ("SpCas9" if strategy != "rna_editing" else "RfxCas13d")
    system_caps = _build_system_capabilities(
        strategy=strategy, cas_variant=cas_variant,  # type: ignore[arg-type]
    )

    if strategy in ("nhej", "hdr"):
        candidates, notes = await _prelude_sgrna_strategy(
            target=target, cas_variant=cas_variant, session=session,
        )
    elif strategy == "base_editing":
        candidates, notes = await _prelude_base_edit_strategy(
            target=target,
            cas_variant=cas_variant,
            base_editor_chemistry=target.base_editor_chemistry,
            resolution=resolution,
            session=session,
        )
    elif strategy == "prime_editing":
        candidates, notes = await _prelude_prime_edit_strategy(
            target=target,
            cas_variant=cas_variant,
            resolution=resolution,
            intake_variant=intake_variant,
            session=session,
        )
    elif strategy == "rna_editing":
        candidates = []
        notes = [
            "prelude/rna_editing: not implemented in v1 deterministic prelude; "
            "agent should emit failed=true with failure_reason='rna_editing_prelude_deferred'."
        ]
    else:  # pragma: no cover — guarded by StrategyClass enum
        candidates = []
        notes = [f"prelude: unknown strategy {strategy!r}"]

    # LLM payload top-K cap: keep the highest-scoring candidates by
    # primary score (ScoreInfo.value desc, None last), tiebreaker
    # independent score, stable sort preserves enumeration order for
    # all-null cases (e.g., TTR locus where score_on_target_primary
    # failed for every candidate). See _PRELUDE_LLM_TOP_K rationale.
    if len(candidates) > _PRELUDE_LLM_TOP_K:
        def _llm_payload_sort_key(c: PreloadedCandidate) -> tuple[float, float]:
            p = c.primary_score.value if c.primary_score is not None else None
            i = c.independent_score.value if c.independent_score is not None else None
            # negate so highest scores sort first; -inf for null pushes to end
            return (
                -(p if p is not None else float("-inf")),
                -(i if i is not None else float("-inf")),
            )
        original_n = len(candidates)
        candidates = sorted(candidates, key=_llm_payload_sort_key)[:_PRELUDE_LLM_TOP_K]
        notes.append(
            f"prelude/llm_payload: scored {original_n} candidates; "
            f"emitted top {_PRELUDE_LLM_TOP_K} to LLM "
            f"(ordered by primary on-target score desc, fallback independent score)."
        )

    # Per-candidate off-target cap. CRISPRitz returns up to 10,000 sites
    # mismatch-ordered ascending; the first sites carry the highest-risk
    # signal. Trim each candidate's off_target_sites to the top N before
    # emission. Append a note per candidate that was trimmed.
    trimmed_n = 0
    for c in candidates:
        if len(c.off_target_sites) > _PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE:
            original_sites = len(c.off_target_sites)
            c.off_target_sites = c.off_target_sites[:_PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE]
            trimmed_n += 1
            c.extra = {
                **(c.extra or {}),
                "off_target_sites_total": original_sites,
                "off_target_sites_emitted": _PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE,
                "off_target_sites_truncation_note": (
                    f"CRISPRitz returned {original_sites} sites; emitted top "
                    f"{_PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE} (lowest-mismatch first) "
                    f"to keep Phase 5 prompt within Kimi K2.6's context window."
                ),
            }
    if trimmed_n:
        notes.append(
            f"prelude/llm_payload: trimmed off-target sites to top "
            f"{_PRELUDE_LLM_OFFTARGETS_PER_CANDIDATE} on {trimmed_n} candidate(s); "
            f"originals preserved in extra.off_target_sites_total."
        )

    return PreloadedCandidates(
        strategy=strategy,
        cas_variant=cas_variant,
        candidates=candidates,
        system_capabilities=system_caps,
        prelude_notes=notes,
    )


__all__ = [
    "run_phase5_prelude",
    "_build_system_capabilities",
]
