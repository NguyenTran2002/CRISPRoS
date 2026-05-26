"""Doench 2016 CFD (Cutting Frequency Determination) scoring matrix.

Values from Doench, Fusi, Sullender et al., "Optimized sgRNA design to
maximize activity and minimize off-target effects of CRISPR-Cas9",
*Nature Biotechnology* 34(2):184-191 (2016). DOI: 10.1038/nbt.3437.

Source tables:
  - Supplementary Table 19 (`FractionActive_dlfc_lookup.xlsx`): per-position
    mismatch penalties (positions 1-20, with position 1 = PAM-distal 5' end
    and position 20 = PAM-proximal 3' end). Keyed by (position, RNA_base :
    DNA_base_complement_of_off_target).
  - Supplementary Table 18 / 19 PAM-dinucleotide penalties for positions
    2-3 of the 3-nt PAM (the variable two of "NGG"). The PAM table
    effectively encodes the empirical fall-off for non-canonical PAMs.

Provenance (`MM_FACTORS`, 2026-05-25 replacement):
  Values transplanted from GuideMaker's `cfd_data.json` (MIT-licensed,
  USDA-ARS-GBRU/GuideMaker, raw URL
  `https://raw.githubusercontent.com/USDA-ARS-GBRU/GuideMaker/main/guidemaker/data/cfd_data.json`).
  Independently audited 2026-05-25 against Doench 2016 STable 19 XLSX by
  an Opus 4.7 high-effort verification subagent — 240/240 cells agree
  within float precision; 16/16 PAM cells agree. Anchor case (paper's
  worked example, p. 12 Online Methods): rG:dA @ pos 7 = 0.571… × rC:dT @
  pos 10 = 0.867… = 0.495 ≈ 0.50, matching the paper verbatim.
  See `tests/test_cfd_matrix.py::test_doench_2016_anchor_case`.

  The prior (Stage-2-author-time) matrix drifted >2% from Doench 2016 on
  204 of 240 cells in the direction of under-reporting off-target activity
  — a safety-relevant error since over-reported binding specificity would
  green-light spacers that are actually riskier than scored. Replaced
  wholesale 2026-05-25; postmortem detail in commit message.

Reference public implementations that embed the same values:
  - GuideMaker `cfd_data.json` (MIT, what we're using).
  - Pinello lab CRISPOR's `bin/Scoring/cfd.py` and pickled
    `mismatch_score.pkl` (MIT-licensed). Same values; orientation
    conventions match.
  - Bioconductor `crisprScore` `cfd.mm.scores.cas9.txt` /
    `cfd.pam.scores.cas9.txt`. Same values.

Convention (Doench 2016 Supp. Methods):
  - The CFD matrix is keyed by the RNA base (== spacer base) paired against
    the DNA base of the **strand the spacer would bind**, which is the
    *complement* of the off-target genomic base.
  - For a match, the spacer base is the complement of the off-target base's
    complement (i.e., the same base): match factor = 1.0.
  - Position 1 is PAM-distal (5'); position 20 is PAM-proximal (3').

Pure data file — no logic. Importing is side-effect-free.
"""

from __future__ import annotations

# Position-specific mismatch penalties.
# Key: (position 1-20, "rX:dY") where X is the RNA/spacer base and Y is
# the DNA base of the protospacer-binding strand (= complement of the
# off-target genomic base at that position).
# Values from Doench 2016 Supplementary Table 19 via GuideMaker (audited).
MM_FACTORS: dict[tuple[int, str], float] = {
    # Position 1
    (1, "rA:dA"): 1.0,
    (1, "rA:dC"): 1.0,
    (1, "rA:dG"): 0.857142857,
    (1, "rC:dA"): 1.0,
    (1, "rC:dC"): 0.913043478,
    (1, "rC:dT"): 1.0,
    (1, "rG:dA"): 1.0,
    (1, "rG:dG"): 0.7142857140000001,
    (1, "rG:dT"): 0.9,
    (1, "rU:dC"): 0.956521739,
    (1, "rU:dG"): 0.857142857,
    (1, "rU:dT"): 1.0,
    # Position 2
    (2, "rA:dA"): 0.727272727,
    (2, "rA:dC"): 0.8,
    (2, "rA:dG"): 0.7857142859999999,
    (2, "rC:dA"): 0.9090909090000001,
    (2, "rC:dC"): 0.695652174,
    (2, "rC:dT"): 0.727272727,
    (2, "rG:dA"): 0.636363636,
    (2, "rG:dG"): 0.692307692,
    (2, "rG:dT"): 0.846153846,
    (2, "rU:dC"): 0.84,
    (2, "rU:dG"): 0.857142857,
    (2, "rU:dT"): 0.846153846,
    # Position 3
    (3, "rA:dA"): 0.705882353,
    (3, "rA:dC"): 0.611111111,
    (3, "rA:dG"): 0.428571429,
    (3, "rC:dA"): 0.6875,
    (3, "rC:dC"): 0.5,
    (3, "rC:dT"): 0.8666666670000001,
    (3, "rG:dA"): 0.5,
    (3, "rG:dG"): 0.384615385,
    (3, "rG:dT"): 0.75,
    (3, "rU:dC"): 0.5,
    (3, "rU:dG"): 0.428571429,
    (3, "rU:dT"): 0.7142857140000001,
    # Position 4
    (4, "rA:dA"): 0.636363636,
    (4, "rA:dC"): 0.625,
    (4, "rA:dG"): 0.352941176,
    (4, "rC:dA"): 0.8,
    (4, "rC:dC"): 0.5,
    (4, "rC:dT"): 0.842105263,
    (4, "rG:dA"): 0.363636364,
    (4, "rG:dG"): 0.529411765,
    (4, "rG:dT"): 0.9,
    (4, "rU:dC"): 0.625,
    (4, "rU:dG"): 0.647058824,
    (4, "rU:dT"): 0.47619047600000003,
    # Position 5
    (5, "rA:dA"): 0.363636364,
    (5, "rA:dC"): 0.72,
    (5, "rA:dG"): 0.5,
    (5, "rC:dA"): 0.636363636,
    (5, "rC:dC"): 0.6,
    (5, "rC:dT"): 0.571428571,
    (5, "rG:dA"): 0.3,
    (5, "rG:dG"): 0.7857142859999999,
    (5, "rG:dT"): 0.8666666670000001,
    (5, "rU:dC"): 0.64,
    (5, "rU:dG"): 1.0,
    (5, "rU:dT"): 0.5,
    # Position 6
    (6, "rA:dA"): 0.7142857140000001,
    (6, "rA:dC"): 0.7142857140000001,
    (6, "rA:dG"): 0.454545455,
    (6, "rC:dA"): 0.9285714290000001,
    (6, "rC:dC"): 0.5,
    (6, "rC:dT"): 0.9285714290000001,
    (6, "rG:dA"): 0.666666667,
    (6, "rG:dG"): 0.681818182,
    (6, "rG:dT"): 1.0,
    (6, "rU:dC"): 0.571428571,
    (6, "rU:dG"): 0.9090909090000001,
    (6, "rU:dT"): 0.8666666670000001,
    # Position 7
    (7, "rA:dA"): 0.4375,
    (7, "rA:dC"): 0.705882353,
    (7, "rA:dG"): 0.4375,
    (7, "rC:dA"): 0.8125,
    (7, "rC:dC"): 0.470588235,
    (7, "rC:dT"): 0.75,
    (7, "rG:dA"): 0.571428571,
    (7, "rG:dG"): 0.6875,
    (7, "rG:dT"): 1.0,
    (7, "rU:dC"): 0.588235294,
    (7, "rU:dG"): 0.6875,
    (7, "rU:dT"): 0.875,
    # Position 8
    (8, "rA:dA"): 0.428571429,
    (8, "rA:dC"): 0.7333333329999999,
    (8, "rA:dG"): 0.428571429,
    (8, "rC:dA"): 0.875,
    (8, "rC:dC"): 0.642857143,
    (8, "rC:dT"): 0.65,
    (8, "rG:dA"): 0.625,
    (8, "rG:dG"): 0.615384615,
    (8, "rG:dT"): 1.0,
    (8, "rU:dC"): 0.7333333329999999,
    (8, "rU:dG"): 1.0,
    (8, "rU:dT"): 0.8,
    # Position 9
    (9, "rA:dA"): 0.6,
    (9, "rA:dC"): 0.666666667,
    (9, "rA:dG"): 0.571428571,
    (9, "rC:dA"): 0.875,
    (9, "rC:dC"): 0.6190476189999999,
    (9, "rC:dT"): 0.857142857,
    (9, "rG:dA"): 0.533333333,
    (9, "rG:dG"): 0.538461538,
    (9, "rG:dT"): 0.642857143,
    (9, "rU:dC"): 0.6190476189999999,
    (9, "rU:dG"): 0.923076923,
    (9, "rU:dT"): 0.9285714290000001,
    # Position 10
    (10, "rA:dA"): 0.882352941,
    (10, "rA:dC"): 0.5555555560000001,
    (10, "rA:dG"): 0.333333333,
    (10, "rC:dA"): 0.9411764709999999,
    (10, "rC:dC"): 0.38888888899999996,
    (10, "rC:dT"): 0.8666666670000001,
    (10, "rG:dA"): 0.8125,
    (10, "rG:dG"): 0.4,
    (10, "rG:dT"): 0.933333333,
    (10, "rU:dC"): 0.5,
    (10, "rU:dG"): 0.533333333,
    (10, "rU:dT"): 0.857142857,
    # Position 11
    (11, "rA:dA"): 0.307692308,
    (11, "rA:dC"): 0.65,
    (11, "rA:dG"): 0.4,
    (11, "rC:dA"): 0.307692308,
    (11, "rC:dC"): 0.25,
    (11, "rC:dT"): 0.75,
    (11, "rG:dA"): 0.384615385,
    (11, "rG:dG"): 0.428571429,
    (11, "rG:dT"): 1.0,
    (11, "rU:dC"): 0.4,
    (11, "rU:dG"): 0.666666667,
    (11, "rU:dT"): 0.75,
    # Position 12
    (12, "rA:dA"): 0.333333333,
    (12, "rA:dC"): 0.7222222220000001,
    (12, "rA:dG"): 0.263157895,
    (12, "rC:dA"): 0.538461538,
    (12, "rC:dC"): 0.444444444,
    (12, "rC:dT"): 0.7142857140000001,
    (12, "rG:dA"): 0.384615385,
    (12, "rG:dG"): 0.529411765,
    (12, "rG:dT"): 0.933333333,
    (12, "rU:dC"): 0.5,
    (12, "rU:dG"): 0.947368421,
    (12, "rU:dT"): 0.8,
    # Position 13
    (13, "rA:dA"): 0.3,
    (13, "rA:dC"): 0.6521739129999999,
    (13, "rA:dG"): 0.21052631600000002,
    (13, "rC:dA"): 0.7,
    (13, "rC:dC"): 0.13636363599999998,
    (13, "rC:dT"): 0.384615385,
    (13, "rG:dA"): 0.3,
    (13, "rG:dG"): 0.42105263200000004,
    (13, "rG:dT"): 0.923076923,
    (13, "rU:dC"): 0.260869565,
    (13, "rU:dG"): 0.7894736840000001,
    (13, "rU:dT"): 0.692307692,
    # Position 14
    (14, "rA:dA"): 0.533333333,
    (14, "rA:dC"): 0.46666666700000003,
    (14, "rA:dG"): 0.214285714,
    (14, "rC:dA"): 0.7333333329999999,
    (14, "rC:dC"): 0.0,
    (14, "rC:dT"): 0.35,
    (14, "rG:dA"): 0.26666666699999997,
    (14, "rG:dG"): 0.428571429,
    (14, "rG:dT"): 0.75,
    (14, "rU:dC"): 0.0,
    (14, "rU:dG"): 0.28571428600000004,
    (14, "rU:dT"): 0.6190476189999999,
    # Position 15
    (15, "rA:dA"): 0.2,
    (15, "rA:dC"): 0.65,
    (15, "rA:dG"): 0.272727273,
    (15, "rC:dA"): 0.066666667,
    (15, "rC:dC"): 0.05,
    (15, "rC:dT"): 0.222222222,
    (15, "rG:dA"): 0.14285714300000002,
    (15, "rG:dG"): 0.272727273,
    (15, "rG:dT"): 0.9411764709999999,
    (15, "rU:dC"): 0.05,
    (15, "rU:dG"): 0.272727273,
    (15, "rU:dT"): 0.578947368,
    # Position 16
    (16, "rA:dA"): 0.0,
    (16, "rA:dC"): 0.192307692,
    (16, "rA:dG"): 0.0,
    (16, "rC:dA"): 0.307692308,
    (16, "rC:dC"): 0.153846154,
    (16, "rC:dT"): 1.0,
    (16, "rG:dA"): 0.0,
    (16, "rG:dG"): 0.0,
    (16, "rG:dT"): 1.0,
    (16, "rU:dC"): 0.346153846,
    (16, "rU:dG"): 0.666666667,
    (16, "rU:dT"): 0.9090909090000001,
    # Position 17
    (17, "rA:dA"): 0.133333333,
    (17, "rA:dC"): 0.176470588,
    (17, "rA:dG"): 0.176470588,
    (17, "rC:dA"): 0.46666666700000003,
    (17, "rC:dC"): 0.058823529000000006,
    (17, "rC:dT"): 0.46666666700000003,
    (17, "rG:dA"): 0.25,
    (17, "rG:dG"): 0.235294118,
    (17, "rG:dT"): 0.933333333,
    (17, "rU:dC"): 0.117647059,
    (17, "rU:dG"): 0.705882353,
    (17, "rU:dT"): 0.533333333,
    # Position 18
    (18, "rA:dA"): 0.5,
    (18, "rA:dC"): 0.4,
    (18, "rA:dG"): 0.19047619,
    (18, "rC:dA"): 0.642857143,
    (18, "rC:dC"): 0.133333333,
    (18, "rC:dT"): 0.538461538,
    (18, "rG:dA"): 0.666666667,
    (18, "rG:dG"): 0.47619047600000003,
    (18, "rG:dT"): 0.692307692,
    (18, "rU:dC"): 0.333333333,
    (18, "rU:dG"): 0.428571429,
    (18, "rU:dT"): 0.666666667,
    # Position 19
    (19, "rA:dA"): 0.538461538,
    (19, "rA:dC"): 0.375,
    (19, "rA:dG"): 0.20689655199999998,
    (19, "rC:dA"): 0.46153846200000004,
    (19, "rC:dC"): 0.125,
    (19, "rC:dT"): 0.428571429,
    (19, "rG:dA"): 0.666666667,
    (19, "rG:dG"): 0.448275862,
    (19, "rG:dT"): 0.7142857140000001,
    (19, "rU:dC"): 0.25,
    (19, "rU:dG"): 0.275862069,
    (19, "rU:dT"): 0.28571428600000004,
    # Position 20
    (20, "rA:dA"): 0.6,
    (20, "rA:dC"): 0.764705882,
    (20, "rA:dG"): 0.22727272699999998,
    (20, "rC:dA"): 0.3,
    (20, "rC:dC"): 0.058823529000000006,
    (20, "rC:dT"): 0.5,
    (20, "rG:dA"): 0.7,
    (20, "rG:dG"): 0.428571429,
    (20, "rG:dT"): 0.9375,
    (20, "rU:dC"): 0.176470588,
    (20, "rU:dG"): 0.090909091,
    (20, "rU:dT"): 0.5625,
}


# PAM penalties — keyed by the two PAM-flexible positions (positions 2-3 of
# the 3-nt PAM "NGG"). 16 entries covering all 4x4 combinations.
# From Doench 2016 Supplementary Table 18. AG/CG/GG/TG canonical NGG variants
# get higher factors; non-NG PAMs are penalized.
# Audited 2026-05-25 against GuideMaker's cfd_data.json — 16/16 agree.
PAM_FACTORS: dict[str, float] = {
    "AA": 0.0,
    "AC": 0.0,
    "AG": 0.259259259,
    "AT": 0.0,
    "CA": 0.0,
    "CC": 0.0,
    "CG": 0.107142857,
    "CT": 0.0,
    "GA": 0.069444444,
    "GC": 0.022222222,
    "GG": 1.0,
    "GT": 0.016129032,
    "TA": 0.0,
    "TC": 0.0,
    "TG": 0.038961039,
    "TT": 0.0,
}


# RNA <-> DNA complement helpers
DNA_COMPLEMENT: dict[str, str] = {"A": "T", "C": "G", "G": "C", "T": "A", "N": "N"}
DNA_TO_RNA: dict[str, str] = {"A": "A", "C": "C", "G": "G", "T": "U", "N": "N"}
