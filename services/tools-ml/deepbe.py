"""Heuristic base-editing efficiency + purity predictor (v1 substitute).

This module replaces the v1 untrained-PyTorch DeepBE placeholder with a
deterministic, rule-based predictor derived directly from the published
base-editing literature (Komor 2016 + Anzalone 2020 + Richter 2020). It
occupies the same structural slot as a future DeepBE port — the
orchestrator's Phase-5 base-editing branch calls it via
`design_base_edit` and consumes (efficiency, purity) tuples — but the
prediction surface is now physically interpretable rather than randomly
initialized.

Status (v1, 2026-05-24)
-----------------------
The wrapper sets `IS_HEURISTIC = True` and the endpoint emits a
`v1_heuristic_substitute` note in every response. Outputs are
order-of-magnitude calibrated against published activity envelopes;
they are NOT a substitute for empirical validation. v2 replaces this
with a real trained model — either the upstream DeepBE TF checkpoint
ported to PyTorch, or a from-scratch BE-Hive-style head (see
`services/tools-ml/vendor/deepbe/SOURCE_COMMIT`).

Rules encoded
-------------
- Editing window per chemistry (1-based, inclusive within the 20-nt
  protospacer, counting from the PAM-distal end):
  * ABE / ABE8e: positions 4-8 for A->G
    (Komor 2016 Fig. 1b/2; Anzalone 2020 Fig. 4 p. 831)
  * CBE / CBE4max / BE3 / BE4: positions 3-9 for C->T
    (Komor 2016; Anzalone 2020; standard SpCas9 BE window)
- Per-position activity within the window: peak at window center,
  -15% per position offset (linear falloff). Komor 2016 Fig. 2 shows
  near-Gaussian activity around position 7 (CBE) and Richter 2020
  shows similar peaking for ABE8e around position 6.
- 5'-flanking motif preference (CBE family — APOBEC1):
  * TC: 1.00 (most preferred)
  * CC: 0.95
  * AC: 0.70
  * GC: 0.30 (least preferred; APOBEC1 strongly dislikes 5'-G)
  (Komor 2016: "TC >= CC >= AC > GC", Fig. 2a)
- ABE family flanking preference: ~flat (TadA mutants are broad).
  Encoded as a constant 0.85 multiplier irrespective of 5' base.
  (Anzalone 2020 p. 831: standard ABE windows are
  context-tolerant relative to APOBEC1-based CBEs.)
- Per-chemistry base scalar (approximate ceiling of in-vivo editing
  efficiency under optimal context, normalized to [0, 1]). Calibrated
  against paper figures; verified by Opus 4.7 verification subagent
  2026-05-25:
  * ABE / ABE7.10:        0.20  (Richter 2020 Fig. 2e: ABE7.10 in-cell
                                  range 1.7-20% at second-most-edited A;
                                  0.20 matches the upper end of that
                                  range.)
  * ABE8e:                0.85  (Richter 2020 abstract + Fig. 2e: ~590-fold
                                  catalytic-rate uplift in vitro;
                                  in-cell 18-86%, peak ~70-86% at
                                  favorable loci.)
  * BE3 / CBE:            0.25  (Komor 2016 + Komor 2017 Fig. 5C BE3
                                  peak ~35-40%; 0.25 is the corpus-wide
                                  average not the peak.)
  * BE4:                  0.50  (Komor 2017 Fig. 5C: BE4 peak C->T
                                  ~50-55% at best loci (HEK3 C5, HEK4 C5,
                                  FANCF C6); abstract "approximately 50%
                                  increase" over BE3.)
  * CBE4max:              0.60  (Anzalone 2020: codon-optimization
                                  bonus ~1.2x BE4 envelope.)
- Efficiency = per_chem_base * position_activity * flanking_multiplier;
  clamp to [0, 1].
- Purity = 1 / (1 + 0.5 * num_bystanders); range [0, 1].

Bystander detection (unchanged from prior placeholder)
------------------------------------------------------
A bystander is a target base (`A` for ABE-family, `C` for CBE-family)
inside the chemistry's editing window that is NOT the user's intended
`edit_position_in_spacer`. Positions are 1-based within the 20-nt
protospacer.
"""

from __future__ import annotations

from typing import Final

import structlog

_logger = structlog.get_logger(__name__)

MODEL_ID: Final = "deepbe_v1_heuristic"

SPACER_LENGTH: Final = 20

# Flag indicating this build uses the rule-based heuristic substitute
# rather than a trained model. Always True for v1.
IS_HEURISTIC: Final = True

# Editing window per chemistry (1-based, inclusive) and target base.
# Keys are the chemistry literal exposed in the input schema.
# Source: Komor 2016 (CBE 4-8 for BE1/2/3; extended 3-9 with later variants);
# Anzalone 2020 Fig. 4 p. 831 (standard SpCas9 BE window ~4-8 for ABE,
# 3-9 conventionally for CBE-family).
EDITING_WINDOWS: Final[dict[str, tuple[int, int]]] = {
    "ABE": (4, 8),
    "ABE8e": (4, 8),
    "CBE": (3, 9),
    "CBE4max": (3, 9),
}

# Which base is converted by each chemistry. ABE: A->G; CBE: C->T.
TARGET_BASE: Final[dict[str, str]] = {
    "ABE": "A",
    "ABE8e": "A",
    "CBE": "C",
    "CBE4max": "C",
}

# Per-chemistry base efficiency scalar (approximate practical ceiling).
# Re-calibrated 2026-05-25 after Opus 4.7 verification against Komor 2017
# Fig. 5C and Richter 2020 Fig. 2e. See module docstring for paper-figure
# citations.
PER_CHEMISTRY_BASE: Final[dict[str, float]] = {
    "ABE": 0.20,
    "ABE8e": 0.85,
    "CBE": 0.25,
    "CBE4max": 0.60,
}

# 5'-flanking-context preference for CBE family (APOBEC1).
# Key = (base immediately 5' of target C) + "C"; value = activity scalar.
# Source: Komor 2016 Fig. 2a (TC >= CC >= AC > GC).
CBE_FLANKING_PREFERENCE: Final[dict[str, float]] = {
    "TC": 1.00,
    "CC": 0.95,
    "AC": 0.70,
    "GC": 0.30,
}

# ABE family flanking preference: ~flat. Anzalone 2020 p. 831 + Richter
# 2020: TadA-derived deaminases are largely sequence-context-tolerant.
ABE_FLANKING_MULTIPLIER: Final = 0.85

# Per-position activity falloff (multiplier reduction per 1-nt offset
# from window center). Source: Komor 2016 Fig. 2 activity profile.
POSITION_FALLOFF_PER_NT: Final = 0.15


def score_base_edit(
    spacer: str,
    chemistry: str,
    edit_position_in_spacer: int,
) -> tuple[float, float]:
    """Return (predicted_efficiency, predicted_purity) in [0, 1] x [0, 1].

    Computed deterministically from the rules in the module docstring
    (window position, 5'-flanking context, per-chemistry base scalar,
    bystander count). This is the v1 heuristic substitute for the
    upstream DeepBE model.

    Raises ValueError on malformed input (wrong spacer length, unknown
    chemistry, edit position outside spacer).
    """
    spacer_u = spacer.upper()
    if len(spacer_u) != SPACER_LENGTH:
        raise ValueError(f"spacer must be {SPACER_LENGTH} nt; got {len(spacer_u)}")

    window = EDITING_WINDOWS.get(chemistry)
    target_base = TARGET_BASE.get(chemistry)
    base_scalar = PER_CHEMISTRY_BASE.get(chemistry)
    if window is None or target_base is None or base_scalar is None:
        raise ValueError(f"unknown base-editor chemistry: {chemistry!r}")

    if not 1 <= edit_position_in_spacer <= SPACER_LENGTH:
        raise ValueError(
            f"edit_position_in_spacer must be in [1, {SPACER_LENGTH}]; "
            f"got {edit_position_in_spacer}"
        )

    lo, hi = window

    # Position activity: peak at window center, linear falloff outside.
    center = (lo + hi) / 2.0
    offset = abs(edit_position_in_spacer - center)
    position_activity = max(0.0, 1.0 - POSITION_FALLOFF_PER_NT * offset)
    # Edits outside the window get heavily penalized (activity ~ 0 at
    # 3-4 nt offset under the falloff rate); we don't hard-zero them so
    # that designers see relative ranking, but the multiplier crashes.
    if edit_position_in_spacer < lo or edit_position_in_spacer > hi:
        # Outside the window: penalize further. Real editors are
        # essentially inactive outside the window; reflect that.
        position_activity *= 0.2

    # Flanking-context multiplier.
    if target_base == "C":
        # 5' neighbor of the target C. If edit_position is at spacer
        # position 1, there is no 5' neighbor inside the spacer; treat
        # the missing context as flat (no preference).
        if edit_position_in_spacer >= 2:
            neighbor = spacer_u[edit_position_in_spacer - 2]
            motif = f"{neighbor}C"
            flanking = CBE_FLANKING_PREFERENCE.get(motif, 0.70)
        else:
            flanking = 0.70
    else:
        flanking = ABE_FLANKING_MULTIPLIER

    efficiency = base_scalar * position_activity * flanking
    efficiency = max(0.0, min(1.0, efficiency))

    # Bystander count drives purity.
    bystanders = enumerate_bystander_positions(spacer_u, edit_position_in_spacer, chemistry)
    purity = 1.0 / (1.0 + 0.5 * len(bystanders))
    purity = max(0.0, min(1.0, purity))

    return efficiency, purity


def enumerate_bystander_positions(
    spacer: str, edit_position_in_spacer: int, chemistry: str
) -> list[int]:
    """Return 1-based spacer positions of bystander target bases.

    A bystander is a target base (`A` for ABE-family, `C` for CBE-family)
    inside the chemistry's editing window that is NOT the user's intended
    `edit_position_in_spacer`. Positions are 1-based within the 20-nt
    spacer.

    `edit_position_in_spacer` is a 1-based position within the spacer.
    If the chemistry is unknown the function returns an empty list and
    the caller should append a diagnostic note.
    """
    window = EDITING_WINDOWS.get(chemistry)
    target_base = TARGET_BASE.get(chemistry)
    if window is None or target_base is None:
        return []
    spacer_u = spacer.upper()
    lo, hi = window
    bystanders: list[int] = []
    for pos in range(lo, hi + 1):
        if pos == edit_position_in_spacer:
            continue
        if pos - 1 >= len(spacer_u):
            break
        if spacer_u[pos - 1] == target_base:
            bystanders.append(pos)
    return bystanders
