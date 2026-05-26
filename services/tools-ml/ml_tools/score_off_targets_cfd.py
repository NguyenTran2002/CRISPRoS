"""POST /tools/score_off_targets_cfd — Doench 2016 CFD off-target scoring.

Pure-Python implementation of the Cutting Frequency Determination score
from Doench, Fusi, Sullender et al., *Nat Biotechnol* 34(2):184-191 (2016).
DOI: 10.1038/nbt.3437. The mismatch and PAM matrices live in
`services/tools-ml/cfd_matrix.py` (Supp. Tables 18 + 19).

Algorithm (per Doench 2016 Supp. Methods):
  1. Align the 20-nt spacer to the 20-nt off-target site position-by-position.
     Position 1 = PAM-distal 5' end; position 20 = PAM-proximal 3' end.
  2. For each position i with spacer base s and off-target base o:
       - If s == o:               factor = 1.0
       - Else: factor =
             MM_FACTORS[(i, f"r{rna(s)}:d{complement(o)}")]
         The CFD matrix is keyed on the RNA base (== spacer base) paired
         against the DNA base of the **spacer-binding** strand, which is
         the complement of the off-target genomic base.
  3. If a 3-nt PAM is provided, multiply by PAM_FACTORS[pam[1:3].upper()];
     Doench's table only varies on the last two PAM nucleotides.
  4. Return the product. CFD is bounded in [0, 1].

No model load, no external binary — pure Python.
"""

from __future__ import annotations

import structlog
from cfd_matrix import DNA_COMPLEMENT, DNA_TO_RNA, MM_FACTORS, PAM_FACTORS
from fastapi import APIRouter, HTTPException

from shared.schemas.design import ScoreOffTargetsCfdInput, ScoreOffTargetsCfdOutput

router = APIRouter()
_logger = structlog.get_logger(__name__)


@router.post(
    "/score_off_targets_cfd",
    response_model=ScoreOffTargetsCfdOutput,
)
async def score_off_targets_cfd(
    payload: ScoreOffTargetsCfdInput,
) -> ScoreOffTargetsCfdOutput:
    score, n_mismatches = _compute_cfd(
        spacer=payload.spacer.upper(),
        off_target_site=payload.off_target_site.upper(),
        pam=payload.pam.upper() if payload.pam is not None else None,
    )
    _logger.debug(
        "cfd_scored",
        spacer=payload.spacer,
        n_mismatches=n_mismatches,
        cfd_score=score,
        pam=payload.pam,
    )
    return ScoreOffTargetsCfdOutput(
        spacer=payload.spacer,
        off_target_site=payload.off_target_site,
        pam=payload.pam,
        cfd_score=score,
        n_mismatches=n_mismatches,
    )


def _compute_cfd(*, spacer: str, off_target_site: str, pam: str | None) -> tuple[float, int]:
    """Compute the CFD score and mismatch count.

    Strict 20-nt alignment; both inputs uppercase ACGT (spacer) / ACGTN
    (off_target_site). Raises HTTPException(422) on N in spacer (validated
    upstream) or unknown bases.
    """
    if len(spacer) != 20 or len(off_target_site) != 20:
        raise HTTPException(
            status_code=422,
            detail=f"spacer and off_target_site must each be 20 nt; "
            f"got {len(spacer)} and {len(off_target_site)}",
        )

    score = 1.0
    n_mismatches = 0
    for idx, (s, o) in enumerate(zip(spacer, off_target_site, strict=True), start=1):
        if s == o:
            continue
        # 'N' in off-target is treated as a mismatch with neutral 1.0 factor
        # (we have no evidence either way). Position still counts as a
        # mismatch in n_mismatches for transparency.
        if o == "N":
            n_mismatches += 1
            continue
        if s not in DNA_TO_RNA or o not in DNA_COMPLEMENT:
            raise HTTPException(
                status_code=422,
                detail=f"unrecognized base at position {idx}: spacer={s!r}, off_target={o!r}",
            )
        rna = DNA_TO_RNA[s]
        dna_comp = DNA_COMPLEMENT[o]
        key = (idx, f"r{rna}:d{dna_comp}")
        factor = MM_FACTORS.get(key)
        if factor is None:
            # Sanity check: matrix should cover every (position, rN:dX) where
            # X is not the complement of the matching base. Missing key here
            # means the matrix has a hole; surface as a 500-class error.
            raise HTTPException(
                status_code=500,
                detail=f"CFD matrix missing entry for {key}",
            )
        score *= factor
        n_mismatches += 1

    if pam is not None:
        pam_key = pam[1:3].upper()
        # PAM table only covers ACGT; N at PAM positions falls back to 1.0
        # (no penalty) on the principle of conservative scoring when the
        # caller cannot disambiguate.
        if "N" not in pam_key:
            pam_factor = PAM_FACTORS.get(pam_key)
            if pam_factor is None:
                raise HTTPException(
                    status_code=422,
                    detail=f"unrecognized PAM bases: {pam!r}",
                )
            score *= pam_factor

    # Clamp to [0, 1] defensively. The product of [0,1] factors is in [0,1],
    # but float arithmetic can yield 1.0000000000000002.
    if score < 0.0:
        score = 0.0
    elif score > 1.0:
        score = 1.0
    return score, n_mismatches
