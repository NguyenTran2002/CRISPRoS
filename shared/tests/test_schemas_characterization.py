"""Tests for shared/schemas/characterization.py."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from shared.schemas.characterization import (
    IN_SILICO_CAVEAT,
    AlphaMissenseScore,
    CharacterizeVariantEffectInput,
    CharacterizeVariantEffectOutput,
    Esm2Score,
    GnomadConstraint,
    LookupUniprotDomainsInput,
)


def test_gene_symbol_only_ok() -> None:
    model = LookupUniprotDomainsInput(gene_symbol="HBB")
    assert model.gene_symbol == "HBB"
    assert model.uniprot_id is None


def test_uniprot_id_only_ok() -> None:
    model = LookupUniprotDomainsInput(uniprot_id="P68871")
    assert model.uniprot_id == "P68871"
    assert model.gene_symbol is None


def test_neither_set_raises() -> None:
    with pytest.raises(ValidationError):
        LookupUniprotDomainsInput()


def test_both_set_raises() -> None:
    with pytest.raises(ValidationError):
        LookupUniprotDomainsInput(gene_symbol="HBB", uniprot_id="P68871")


def test_protein_position_zero_rejected() -> None:
    with pytest.raises(ValidationError):
        LookupUniprotDomainsInput(gene_symbol="HBB", protein_position=0)


# ---- characterize_variant_effect schemas -----------------------------------


def test_characterize_variant_effect_input_minimal() -> None:
    model = CharacterizeVariantEffectInput(hgvs_p="p.Glu7Val", gene_symbol="HBB")
    assert model.hgvs_p == "p.Glu7Val"
    assert model.gene_symbol == "HBB"
    assert model.transcript_id is None


def test_characterize_variant_effect_input_requires_gene_symbol() -> None:
    with pytest.raises(ValidationError):
        CharacterizeVariantEffectInput(hgvs_p="p.E6V", gene_symbol="")


def test_alphamissense_pathogenicity_range() -> None:
    AlphaMissenseScore(am_pathogenicity=0.5, am_class="ambiguous", transcript_id=None)
    with pytest.raises(ValidationError):
        AlphaMissenseScore(am_pathogenicity=1.5, am_class="ambiguous", transcript_id=None)


def test_alphamissense_class_enum() -> None:
    with pytest.raises(ValidationError):
        AlphaMissenseScore(
            am_pathogenicity=0.5,
            am_class="bogus_class",  # type: ignore[arg-type]
            transcript_id=None,
        )


def test_esm2_score_pinned_model_id() -> None:
    Esm2Score(llr=-1.2, model_id="facebook/esm2_t33_650M_UR50D")
    with pytest.raises(ValidationError):
        Esm2Score(
            llr=-1.2,
            model_id="some/other-model",  # type: ignore[arg-type]
        )


def test_characterize_variant_effect_output_shape() -> None:
    inp = CharacterizeVariantEffectInput(hgvs_p="p.Glu7Val", gene_symbol="HBB")
    out = CharacterizeVariantEffectOutput(
        query=inp,
        alphamissense=None,
        esm2=None,
        gnomad_constraint=None,
        deferred_components=["logofunc"],
        in_silico_caveat=IN_SILICO_CAVEAT,
    )
    assert out.logofunc is None
    assert "logofunc" in out.deferred_components
    assert "In-silico predictions only" in out.in_silico_caveat


def test_characterize_variant_effect_output_rejects_non_none_logofunc() -> None:
    inp = CharacterizeVariantEffectInput(hgvs_p="p.Glu7Val", gene_symbol="HBB")
    with pytest.raises(ValidationError):
        CharacterizeVariantEffectOutput(
            query=inp,
            alphamissense=None,
            esm2=None,
            logofunc="anything",  # type: ignore[arg-type]
            gnomad_constraint=None,
            deferred_components=["logofunc"],
            in_silico_caveat=IN_SILICO_CAVEAT,
        )


def test_gnomad_constraint_all_optional() -> None:
    c = GnomadConstraint(
        gene_symbol=None, transcript_id=None, pli=None, loeuf=None, mis_z=None, syn_z=None
    )
    assert c.pli is None
