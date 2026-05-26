"""POST /tools/design_base_edit -- base-editing design + scoring.

Phase-5 design tool for the base_editing strategy class. Enumerates
candidate 20-nt protospacers on BOTH strands of the target region where
the user's `edit_position` (or its complement) places the editable base
inside the chemistry's editing window (positions 4-8 for ABE-family,
3-9 for CBE-family), scores each with the rule-based heuristic
substitute (`deepbe.score_base_edit`), and returns up to 5 candidates
ranked by predicted efficiency.

Strand semantics
----------------
The desired edit may require acting on either strand depending on the
target base.
  * ABE family converts A->G; therefore the editable base on the chosen
    strand must be `A`. If the user's edit position on the sense strand
    is `T`, the natural path is to put an `A` on the antisense strand
    inside the window (i.e., enumerate spacers on the minus strand).
  * CBE family converts C->T; therefore the editable base on the chosen
    strand must be `C`. If the user's sense-strand position is `G`, the
    natural path is to put a `C` on the antisense strand inside the
    window.

The Sickle Cell Disease canary (HBB E6V correction) requires editing
the antisense strand because the sickle mutation (GAG -> GTG) is a
T on the sense strand and an A on the antisense.

v1 scope notes
--------------
  * Scores are computed by a deterministic literature-derived heuristic
    (`deepbe.IS_HEURISTIC = True`), not a trained model. Endpoint emits
    a `v1_heuristic_substitute` note in every response.
  * Full 63-variant outcome distribution collapsed to a single
    (efficiency, purity) tuple per candidate. Deferred to v2.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import deepbe
import structlog
from fastapi import APIRouter, HTTPException

from shared.schemas.design import (
    BaseEditCandidate,
    DesignBaseEditInput,
    DesignBaseEditOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)

MAX_CANDIDATES: int = 5

# DNA complement (uppercase). N is not allowed by the schema but
# defensively passed through.
_COMPLEMENT: dict[str, str] = {"A": "T", "T": "A", "C": "G", "G": "C", "N": "N"}


def _reverse_complement(seq: str) -> str:
    return "".join(_COMPLEMENT.get(b, "N") for b in reversed(seq.upper()))


# Per-nickase PAM predicates. Each takes the PAM string read off the
# strand (3 nt for SpCas9 family; longer PAMs would require both a
# different PAM length AND a different spacer length and are not
# enabled in v1). Returns True iff the PAM matches the nickase's
# canonical recognition motif.
#
#   * SpCas9         -> NGG (positions 1='N', 2='G', 3='G')
#   * SpCas9_NG      -> NG  (positions 1='N', 2='G'; we read 3 nt but
#                            only constrain position 2)
#   * SpCas9_NRCH    -> NCN (position 2='C'; positions 1 + 3 = any).
#                      Per RESUME spec — the canonical ABE8e-NRCH
#                      pairing relevant to HBB E6V Makassar correction.
#   * SaCas9_KKH     -> NNNRRT (6 nt; requires 21-nt protospacer +
#                      separate read window). Deferred to v2; returns
#                      False as a stub so SaCas9_KKH yields 0 candidates
#                      with the "sacas9_kkh_v2_deferred" note.
_PAM_PATTERN_FUNCS: dict[str, Callable[[str], bool]] = {
    "SpCas9": lambda pam: len(pam) == 3 and pam[1] == "G" and pam[2] == "G",
    "SpCas9_NG": lambda pam: len(pam) >= 2 and pam[1] == "G",
    "SpCas9_NRCH": lambda pam: len(pam) == 3 and pam[1] == "C",
    "SaCas9_KKH": lambda pam: False,  # v2-deferred; see note above
}


@router.post(
    "/design_base_edit",
    response_model=DesignBaseEditOutput,
)
async def design_base_edit(payload: DesignBaseEditInput) -> DesignBaseEditOutput:
    region = payload.target_region_sequence.upper()
    region_len = len(region)
    edit_pos = payload.edit_position  # 1-based within target_region_sequence (sense strand)
    if edit_pos > region_len:
        raise HTTPException(
            status_code=422,
            detail=(f"edit_position {edit_pos} exceeds target_region_sequence length {region_len}"),
        )

    chemistry = payload.base_editor_chemistry
    window = deepbe.EDITING_WINDOWS.get(chemistry)
    target_base = deepbe.TARGET_BASE.get(chemistry)

    notes: list[str] = []
    if deepbe.IS_HEURISTIC:
        notes.append("v1_heuristic_substitute")
    if payload.cas_nickase == "SaCas9_KKH":
        notes.append("sacas9_kkh_v2_deferred")

    if window is None or target_base is None:
        notes.append(f"unknown_chemistry_{chemistry}_no_candidates")
        return DesignBaseEditOutput(
            target_region_sequence=payload.target_region_sequence,
            edit_position=edit_pos,
            base_editor_chemistry=chemistry,
            cas_nickase=payload.cas_nickase,
            candidates=[],
            notes=notes,
        )

    # Sense-strand vs antisense-strand reachability:
    #   ABE-family: target_base = "A". Sense reachable iff sense[edit_pos] == "A";
    #     antisense reachable iff sense[edit_pos] == "T" (becomes "A" on minus
    #     strand at the mirrored position).
    #   CBE-family: target_base = "C". Sense reachable iff sense[edit_pos] == "C";
    #     antisense reachable iff sense[edit_pos] == "G".
    sense_base = region[edit_pos - 1]
    sense_reachable = sense_base == target_base
    antisense_reachable = _COMPLEMENT.get(sense_base) == target_base

    if not (sense_reachable or antisense_reachable):
        notes.append(
            f"edit_position_base_{sense_base}_does_not_match_target_{target_base}_on_either_strand"
        )

    raw_candidates = await asyncio.to_thread(
        _enumerate_and_score_both_strands,
        region=region,
        edit_pos=edit_pos,
        chemistry=chemistry,
        window=window,
        sense_reachable=sense_reachable,
        antisense_reachable=antisense_reachable,
        cas_nickase=payload.cas_nickase,
    )

    # Rank by predicted_efficiency * predicted_purity descending,
    # cap at MAX_CANDIDATES. Composite ranking surfaces designs that
    # balance activity and product purity (per Anzalone 2020 decision
    # tree p. 834 — bystander burden is part of editor selection).
    raw_candidates.sort(
        key=lambda c: c["predicted_efficiency"] * c["predicted_purity"],
        reverse=True,
    )
    top = raw_candidates[:MAX_CANDIDATES]

    candidates = [BaseEditCandidate.model_validate(c) for c in top]
    if not candidates:
        notes.append("no_spacer_placed_edit_position_in_window")

    _logger.debug(
        "deepbe_designed",
        edit_position=edit_pos,
        chemistry=chemistry,
        candidates=len(candidates),
        sense_reachable=sense_reachable,
        antisense_reachable=antisense_reachable,
    )
    return DesignBaseEditOutput(
        target_region_sequence=payload.target_region_sequence,
        edit_position=edit_pos,
        base_editor_chemistry=chemistry,
        cas_nickase=payload.cas_nickase,
        candidates=candidates,
        notes=notes,
    )


def _enumerate_and_score_both_strands(
    *,
    region: str,
    edit_pos: int,
    chemistry: str,
    window: tuple[int, int],
    sense_reachable: bool,
    antisense_reachable: bool,
    cas_nickase: str,
) -> list[dict[str, Any]]:
    """Enumerate forward- and reverse-strand candidate spacers.

    Forward strand: spacers read 5'->3' along `region`; PAM is the
    3 nt immediately 3' of the spacer in `region`.

    Reverse strand: spacers read 5'->3' along the reverse complement
    of `region`. We compute against the reverse complement and report
    back coordinates in the original (sense) coordinate frame so the
    caller sees `window_start`/`window_end` in sense coordinates.
    """
    out: list[dict[str, Any]] = []
    if sense_reachable:
        out.extend(
            _enumerate_one_strand(
                strand_sequence=region,
                edit_pos_on_strand=edit_pos,
                chemistry=chemistry,
                window=window,
                strand_label="+",
                region_len=len(region),
                strand_is_forward=True,
                cas_nickase=cas_nickase,
            )
        )
    if antisense_reachable:
        rc_region = _reverse_complement(region)
        # On the reverse-complement string, the residue corresponding to
        # sense position `edit_pos` lives at 1-based position
        # `len(region) - edit_pos + 1`.
        rc_edit_pos = len(region) - edit_pos + 1
        out.extend(
            _enumerate_one_strand(
                strand_sequence=rc_region,
                edit_pos_on_strand=rc_edit_pos,
                chemistry=chemistry,
                window=window,
                strand_label="-",
                region_len=len(region),
                strand_is_forward=False,
                cas_nickase=cas_nickase,
            )
        )
    return out


def _enumerate_one_strand(
    *,
    strand_sequence: str,
    edit_pos_on_strand: int,
    chemistry: str,
    window: tuple[int, int],
    strand_label: str,
    region_len: int,
    strand_is_forward: bool,
    cas_nickase: str,
) -> list[dict[str, Any]]:
    """Enumerate 20-nt protospacers on one strand, score each.

    A spacer starting at 1-based position `s` on the strand covers
    positions [s, s+19]; the edit position falls at offset
    (edit_pos_on_strand - s + 1) within the spacer (1-based). We retain
    offsets in [window_lo, window_hi]. PAM is the 3 nt immediately 3'
    of the spacer on the same strand.

    Window coordinates returned are always in the SENSE/region frame
    so the caller can map between strands consistently.
    """
    lo, hi = window
    min_start = max(1, edit_pos_on_strand - hi + 1)
    max_start = edit_pos_on_strand - lo + 1

    # Resolve the per-nickase PAM predicate up-front. Unknown nickase
    # falls back to a constant-False predicate (yields 0 candidates,
    # never errors out — defensive against future schema extensions
    # that forget to wire the dispatcher entry).
    pam_predicate = _PAM_PATTERN_FUNCS.get(cas_nickase, lambda pam: False)

    out: list[dict[str, Any]] = []
    for s in range(min_start, max_start + 1):
        spacer_end = s + 20 - 1  # 1-based inclusive
        pam_start = spacer_end + 1
        pam_end = pam_start + 2  # 3 nt PAM
        if spacer_end > len(strand_sequence):
            continue
        if pam_end > len(strand_sequence):
            continue
        spacer = strand_sequence[s - 1 : spacer_end]
        pam = strand_sequence[pam_start - 1 : pam_end]
        # Reject any spacer containing non-ACGT.
        if any(b not in {"A", "C", "G", "T"} for b in spacer):
            continue
        # Filter to the PAM motif for the requested nickase, via the
        # module-level dispatcher (`_PAM_PATTERN_FUNCS`). SpCas9 -> NGG;
        # SpCas9_NG -> NG; SpCas9_NRCH -> NCN; SaCas9_KKH -> v2-deferred
        # stub returning False (separately notes-tagged in the handler).
        if not pam_predicate(pam):
            continue
        edit_pos_in_spacer = edit_pos_on_strand - s + 1
        eff, pur = deepbe.score_base_edit(spacer, chemistry, edit_pos_in_spacer)
        bystanders = deepbe.enumerate_bystander_positions(
            spacer, edit_pos_in_spacer, chemistry
        )
        # Window endpoints in the strand's own frame.
        win_lo_strand = s + lo - 1
        win_hi_strand = s + hi - 1
        # Project back to sense/region coordinates.
        if strand_is_forward:
            window_start = win_lo_strand
            window_end = win_hi_strand
        else:
            # Strand position p on the reverse-complement corresponds to
            # sense position region_len - p + 1. The window in strand
            # frame spans [win_lo_strand, win_hi_strand]; on the sense
            # frame this becomes [region_len - win_hi_strand + 1,
            # region_len - win_lo_strand + 1].
            window_start = region_len - win_hi_strand + 1
            window_end = region_len - win_lo_strand + 1
        out.append(
            {
                "spacer": spacer,
                "pam": pam,
                "strand": strand_label,
                "window_start": window_start,
                "window_end": window_end,
                "predicted_efficiency": eff,
                "predicted_purity": pur,
                "bystander_positions": bystanders,
            }
        )
    return out
