"""Tests for shared.prompts: prompt-construction surface."""

from __future__ import annotations

from shared.prompts import (
    BASE_SYSTEM_PROMPT,
    EIGHT_POINT_PREAMBLE,
    PROMPT_VERSION,
    build_prompt,
)
from shared.schemas.source_brief import LicenseTier, Subsystem


def test_prompt_version_pinned() -> None:
    assert PROMPT_VERSION == "v3.1"


def test_base_template_includes_page_convention_rules() -> None:
    assert "PAGE-CITATION CONVENTION" in BASE_SYSTEM_PROMPT
    assert "printed journal page number" in BASE_SYSTEM_PROMPT
    # v3 dropped the PDF-index reconciliation block — the gateway no longer
    # injects synthetic page markers, so there is no PDF index to disambiguate.
    assert "PDF index" not in BASE_SYSTEM_PROMPT


def test_base_template_includes_cross_system_attribution_rules() -> None:
    assert "CROSS-SYSTEM ATTRIBUTION" in BASE_SYSTEM_PROMPT
    # Spot-check named-variant traps are listed.
    assert "PE1" in BASE_SYSTEM_PROMPT and "PE3" in BASE_SYSTEM_PROMPT
    assert "ABE7.10" in BASE_SYSTEM_PROMPT and "ABE8e" in BASE_SYSTEM_PROMPT


def test_eight_point_preamble_contains_all_eight() -> None:
    for n in range(1, 9):
        assert f"{n}." in EIGHT_POINT_PREAMBLE


def test_base_template_includes_format_rules() -> None:
    assert "OUTPUT FORMAT RULES" in BASE_SYSTEM_PROMPT
    assert "No YAML" in BASE_SYSTEM_PROMPT


def test_build_prompt_each_subsystem_has_unique_framing() -> None:
    s_sys, _ = build_prompt(Subsystem.STRATEGY_TAXONOMY)
    d_sys, _ = build_prompt(Subsystem.DELIVERY)
    c_sys, _ = build_prompt(Subsystem.CLINICAL_PIPELINE)

    assert "edit-strategy" in s_sys.lower() or "editing modalities" in s_sys.lower()
    assert "edit-strategy" not in d_sys.lower()
    assert "delivery vehicles" in d_sys.lower()
    assert "delivery vehicles" not in c_sys.lower()
    assert "clinical-trial status" in c_sys.lower()


def test_build_prompt_includes_eight_point_preamble() -> None:
    sys, _ = build_prompt(Subsystem.DELIVERY)
    # Spot-check a verbatim phrase from the preamble.
    assert "transformatively reorganized" in sys
    assert "facts are not copyrightable" in sys


def test_build_prompt_user_contains_bibliographic_header_when_meta_given() -> None:
    # Avoid importing scripts.briefs_manifest in this test by constructing
    # a tiny stand-in. We rely on duck typing.
    class _Meta:
        source_title = "Exa-cel for Severe SCD"
        source_authors = ["Frangoul H", "Locatelli F"]
        source_year = 2024
        source_venue = "NEJM"
        source_doi = "10.1056/NEJMoa2309676"
        license_tier = LicenseTier.DERIVATIVE_FAIR_USE
        source_page_count = 14

    sys, user = build_prompt(Subsystem.CLINICAL_PIPELINE, _Meta())  # type: ignore[arg-type]
    assert "Exa-cel for Severe SCD" in user
    assert "Frangoul H" in user
    assert "10.1056/NEJMoa2309676" in user
    assert "Target subsystem: clinical-pipeline" in user
    # Page-count-aware budgeting kicks in (14 pages ≈ 14 * 300 * 0.18 = 756 → 1500 floor).
    assert "words" in sys


def test_build_prompt_user_falls_back_without_meta() -> None:
    sys, user = build_prompt(Subsystem.STRATEGY_TAXONOMY, None)
    assert "Target subsystem: strategy-taxonomy" in user
    assert "Paper:" not in user
