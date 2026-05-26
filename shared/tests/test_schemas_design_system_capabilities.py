"""Schema tests for the Stage 7C Round 2 additions to shared.schemas.design.

Covers:
- SystemCapabilities / ScorerInfo / ScoreInfo / PreloadedCandidate /
  PreloadedCandidates models construct cleanly and round-trip JSON.
- CasVariant + BaseEditorChemistry enum tightening on StrategyTarget
  rejects free-string values and accepts only the enumerated set.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from shared.schemas.design import (
    PreloadedCandidate,
    PreloadedCandidates,
    ScoreInfo,
    ScorerInfo,
    SystemCapabilities,
)
from shared.schemas.phase_outputs import StrategyTarget


def _scorer(name: str, citation: str = "stub citation") -> ScorerInfo:
    return ScorerInfo(name=name, citation=citation, method="stub")


def test_scorer_info_extra_forbid() -> None:
    with pytest.raises(ValidationError):
        ScorerInfo(name="x", citation="x", method="x", extra_field="nope")  # type: ignore[call-arg]


def test_system_capabilities_round_trip_minimal() -> None:
    caps = SystemCapabilities(
        primary_scorer=_scorer("RuleSet1"),
        independent_scorer=_scorer("CRISPR-M"),
        off_target_enumerator=_scorer("CRISPRitz"),
        off_target_priors=_scorer("CRISPRoffT"),
    )
    payload = caps.model_dump()
    assert payload["primary_scorer"]["name"] == "RuleSet1"
    assert payload["base_editor_scorer"] is None
    assert payload["prime_editor_scorer"] is None
    assert payload["not_available_in_v1"] == []
    # JSON round-trip.
    recovered = SystemCapabilities.model_validate_json(caps.model_dump_json())
    assert recovered == caps


def test_score_info_value_optional_with_note() -> None:
    info = ScoreInfo(
        value=None,
        scale="zero_to_one",
        scorer_used="RuleSet1",
        scorer_used_citation="Doench 2014",
        requested_scorer="deepspcas9",
        note="HTTP 500 across retries",
    )
    assert info.value is None
    assert info.note == "HTTP 500 across retries"


def test_preloaded_candidate_accepts_partial_fields() -> None:
    cand = PreloadedCandidate(
        spacer="A" * 20,
        pam="NGG",
        strand="+",
        coordinates={"chrom": "chr11", "start": 5226000, "end": 5226020},
        cas_variant="SpCas9",
        primary_score=ScoreInfo(
            value=0.62,
            scale="zero_to_one",
            scorer_used="RuleSet1",
            scorer_used_citation="Doench 2014",
            requested_scorer="deepspcas9",
        ),
    )
    assert cand.independent_score is None
    assert cand.off_target_sites == []
    assert cand.extra == {}


def test_preloaded_candidates_round_trip() -> None:
    payload = PreloadedCandidates(
        strategy="nhej",
        cas_variant="SpCas9",
        candidates=[],
        system_capabilities=SystemCapabilities(
            primary_scorer=_scorer("RuleSet1"),
            independent_scorer=_scorer("CRISPR-M"),
            off_target_enumerator=_scorer("CRISPRitz"),
            off_target_priors=_scorer("CRISPRoffT"),
        ),
        prelude_notes=["enumerate: 0 candidates"],
    )
    recovered = PreloadedCandidates.model_validate_json(payload.model_dump_json())
    assert recovered.strategy == "nhej"
    assert recovered.prelude_notes == ["enumerate: 0 candidates"]


# ---------------------------------------------------------------------------
# StrategyTarget enum tightening
# ---------------------------------------------------------------------------


def test_strategy_target_accepts_enumerated_cas_variant() -> None:
    target = StrategyTarget(
        strategy="hdr",
        target_gene="HBB",
        target_region="chr11:5226000-5226200",
        cas_variant="SpCas9",
        base_editor_chemistry=None,
        rationale="Direct HDR correction at HBB locus.",
    )
    assert target.cas_variant == "SpCas9"


def test_strategy_target_rejects_free_string_cas_variant() -> None:
    with pytest.raises(ValidationError) as exc_info:
        StrategyTarget(
            strategy="base_editing",
            target_gene="HBB",
            target_region="chr11:5226000-5226200",
            cas_variant="PE2-Max",  # not in enum
            base_editor_chemistry="ABE8e",
            rationale="x",
        )
    msg = str(exc_info.value)
    assert "cas_variant" in msg


def test_strategy_target_accepts_nrch_and_kkh() -> None:
    """SpCas9_NRCH was unlocked in Round 1; SaCas9_KKH stays in the enum
    with v2-deferred dispatch behavior."""
    for variant in ("SpCas9_NRCH", "SaCas9_KKH"):
        StrategyTarget(
            strategy="base_editing",
            target_gene="HBB",
            target_region="chr11:5226000-5226200",
            cas_variant=variant,
            base_editor_chemistry="ABE8e",
            rationale="x",
        )


def test_strategy_target_base_editor_chemistry_enum_constrained() -> None:
    StrategyTarget(
        strategy="base_editing",
        target_gene="HBB",
        target_region="chr11:5226000-5226200",
        cas_variant="SpCas9",
        base_editor_chemistry="ABE8e",
        rationale="x",
    )
    with pytest.raises(ValidationError):
        StrategyTarget(
            strategy="base_editing",
            target_gene="HBB",
            target_region="chr11:5226000-5226200",
            cas_variant="SpCas9",
            base_editor_chemistry="ABEMax",  # not in enum
            rationale="x",
        )


def test_strategy_target_cas_variant_hint_field_removed() -> None:
    """Round 2: the old cas_variant_hint field is gone; extra='forbid' rejects it."""
    with pytest.raises(ValidationError):
        StrategyTarget(  # type: ignore[call-arg]
            strategy="hdr",
            target_gene="HBB",
            target_region="chr11:5226000-5226200",
            cas_variant_hint="SpCas9",  # gone
            rationale="x",
        )
