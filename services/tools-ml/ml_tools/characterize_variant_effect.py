"""POST /tools/characterize_variant_effect — variant characterization facade.

Composes AlphaMissense + gnomAD constraint (one gnomAD GraphQL call) with
CPU ESM-2 log-likelihood-ratio inference into a single Phase-3 output.
LoGoFunc is deferred in v1 and always reported as None with
`"logofunc"` in `deferred_components`.

NOTE on HBB E6V vs Glu7Val: the canonical sickle-cell variant is "E6V"
under legacy numbering but "p.Glu7Val" under modern HGVS-p (the methionine
initiator shifts the position by one). This facade does NOT reconcile that;
it parses whatever position the caller provides and uses that index into
the UniProt canonical sequence. Canonicalization is the orchestrator's job.
"""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from esm2 import MODEL_ID, compute_variant_llr, parse_hgvs_p
from fastapi import APIRouter, HTTPException
from gnomad_client import GnomadClient, get_gnomad_client
from uniprot_client import UniprotClient, get_uniprot_client

from shared.schemas.characterization import (
    IN_SILICO_CAVEAT,
    AlphaMissenseScore,
    CharacterizeVariantEffectInput,
    CharacterizeVariantEffectOutput,
    Esm2Score,
    GnomadConstraint,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/characterize_variant_effect",
    response_model=CharacterizeVariantEffectOutput,
)
async def characterize_variant_effect(
    payload: CharacterizeVariantEffectInput,
) -> CharacterizeVariantEffectOutput:
    try:
        wt_aa, position, var_aa = parse_hgvs_p(payload.hgvs_p)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    gnomad = get_gnomad_client()
    uniprot = get_uniprot_client()
    return await _resolve(payload, wt_aa, position, var_aa, gnomad, uniprot)


async def _resolve(
    payload: CharacterizeVariantEffectInput,
    wt_aa: str,
    position: int,
    var_aa: str,
    gnomad: GnomadClient,
    uniprot: UniprotClient,
) -> CharacterizeVariantEffectOutput:
    gnomad_task = asyncio.create_task(
        gnomad.variant_with_constraint(
            gene_symbol=payload.gene_symbol,
            transcript_id=payload.transcript_id,
            protein_consequence=payload.hgvs_p,
        )
    )
    sequence_task = asyncio.create_task(uniprot.fetch_canonical_sequence(payload.gene_symbol))

    gnomad_block = await gnomad_task
    protein_sequence = await sequence_task

    alphamissense = _build_alphamissense(gnomad_block)
    gnomad_constraint = _build_constraint(gnomad_block, payload)
    esm2 = await _maybe_compute_esm2(protein_sequence, position, wt_aa, var_aa)

    _logger.info(
        "characterize_variant_effect_done",
        gene_symbol=payload.gene_symbol,
        hgvs_p=payload.hgvs_p,
        has_alphamissense=alphamissense is not None,
        has_esm2=esm2 is not None,
        has_constraint=gnomad_constraint is not None,
    )

    return CharacterizeVariantEffectOutput(
        query=payload,
        alphamissense=alphamissense,
        esm2=esm2,
        logofunc=None,
        gnomad_constraint=gnomad_constraint,
        deferred_components=["logofunc"],
        in_silico_caveat=IN_SILICO_CAVEAT,
    )


def _build_alphamissense(
    gnomad_block: dict[str, Any] | None,
) -> AlphaMissenseScore | None:
    if gnomad_block is None:
        return None
    am = gnomad_block.get("alphamissense")
    if not isinstance(am, dict):
        return None
    value = am.get("value")
    if not isinstance(value, int | float):
        return None
    value_f = float(value)
    if not 0.0 <= value_f <= 1.0:
        return None
    flags = am.get("flags") if isinstance(am.get("flags"), list) else []
    am_class = _classify_alphamissense(value_f, flags if isinstance(flags, list) else [])
    transcript_id = gnomad_block.get("transcript_id")
    return AlphaMissenseScore(
        am_pathogenicity=value_f,
        am_class=am_class,
        transcript_id=transcript_id if isinstance(transcript_id, str) else None,
    )


def _classify_alphamissense(
    value: float, flags: list[Any]
) -> Any:  # Literal narrowing happens at the model boundary
    """Map a pathogenicity score to AlphaMissense's three-class output.

    Prefer the flag string when gnomAD reports it (canonical AM thresholds);
    otherwise apply the published cutoffs (0.34 / 0.564).
    """
    for f in flags:
        if not isinstance(f, str):
            continue
        lowered = f.lower()
        if lowered in {"likely_benign", "ambiguous", "likely_pathogenic"}:
            return lowered
    if value < 0.34:
        return "likely_benign"
    if value < 0.564:
        return "ambiguous"
    return "likely_pathogenic"


def _build_constraint(
    gnomad_block: dict[str, Any] | None,
    payload: CharacterizeVariantEffectInput,
) -> GnomadConstraint | None:
    if gnomad_block is None:
        return None
    raw = gnomad_block.get("constraint")
    if not isinstance(raw, dict):
        return None
    return GnomadConstraint(
        gene_symbol=_coerce_optional_str(gnomad_block.get("gene_symbol")) or payload.gene_symbol,
        transcript_id=_coerce_optional_str(gnomad_block.get("transcript_id"))
        or payload.transcript_id,
        pli=_coerce_optional_float(raw.get("pli")),
        loeuf=_coerce_optional_float(raw.get("loeuf")),
        mis_z=_coerce_optional_float(raw.get("mis_z")),
        syn_z=_coerce_optional_float(raw.get("syn_z")),
    )


async def _maybe_compute_esm2(
    protein_sequence: str | None,
    position: int,
    wt_aa: str,
    var_aa: str,
) -> Esm2Score | None:
    if protein_sequence is None:
        return None
    if position < 1 or position > len(protein_sequence):
        _logger.info(
            "esm2_position_out_of_range",
            position=position,
            sequence_length=len(protein_sequence),
        )
        return None
    # Run the (potentially long-blocking) CPU forward pass in a thread so we
    # don't pin the event loop on a single uvicorn worker.
    llr = await asyncio.to_thread(
        compute_variant_llr,
        protein_sequence=protein_sequence,
        position=position,
        wildtype_aa=wt_aa,
        variant_aa=var_aa,
    )
    return Esm2Score(llr=llr, model_id=MODEL_ID)


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def _coerce_optional_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    return None
