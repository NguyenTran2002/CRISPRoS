---
brief: source-briefs/clinical-pipeline/lummerstorfer-2026-non-viral-crispr-carriers.md
source_pdf: papers/delivery/lummerstorfer-2026-non-viral-crispr-carriers.pdf
subsystem: clinical-pipeline
verified_on: 2026-05-23
verifier: Claude Opus 4.7 (1M)
outcome: AUTOFIXED
findings_count: 1
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Claim location | Issue | Class | Resolution |
|---|---|---|---|---|
| 1 | Atomic Claim line 43 (RNP pH formulation): "...inactivated at the acidic pH (~4) used for RNA-LNP production (§4.1, p. 7–8)." | Hallucinated numerical value. Source (p. 8) says only "acidic pH range" without specifying a pH value. The "~6" milder condition is correctly cited from p. 8 ("formulating LNPs at milder conditions around pH 6"), but "~4" for RNA-LNP production pH is not in the paper. | Class 5 (enrichment not in source — review-paper aggressive) | Autofix — removed parenthetical "(~4)". Surrounding clause preserved. |

## Sampling Notes

Sampled 14 atomic claims (claims A–G coverage) plus the five Trial-Status Reorganization paragraphs and four Editorial notes.

Verified against source:
- **Pipeline counts (p. 4)**: 250+ gene-editing trials, 136 CRISPR active, 100 ex vivo / 36 in vivo — verbatim match.
- **LNP modality counts (p. 4)**: 20 LNP, 9 AAV, 4 VLP, 2 bacteriophage — verbatim match (also confirmed via Figure 3, p. 5).
- **GalNAc NCT list (p. 4)**: NCT06458010, NCT06461702, NCT06164730, NCT06451770 — all four match. (Note: same list also recurs on p. 7 in Kasiewicz citation context.)
- **AAV indications (p. 4–5)**: muscular dystrophies, ocular, CNS — match.
- **VLP NCT list (p. 5)**: HSV stromal keratitis NCT06474416/NCT06474442, glaucoma NCT06465537, HPV-HSIL NCT07170254 — verbatim match.
- **Bacteriophage NCTs (p. 5)**: NCT06938867 oral gavage haematologic malignancies; NCT05488340 intraurethral+IV UTI — verbatim match.
- **Nex-z NCTs (p. 6)**: NCT06128629, NCT06672237, NCT04601051 — verbatim match. "Persist for years" claim matches.
- **N-of-1 newborn base-editing (p. 6)**: matches; Musunuru et al. 2025 referenced.
- **Oct 27 2025 phase-3 death (p. 6)**: 80-year-old, grade 4 transaminase elevation, increased total bilirubin, >450 patients dosed, FDA clinical hold — all match.
- **Non-viral majority (p. 6)**: >64% non-viral, 55.9% LNP, 8.8% VLP, 61.8% CRISPR RNA — verbatim match.
- **Table 1 (p. 10)**: LNP "phase 3, 3 years follow-up" and VLP "phase 2, robust preclinical" — verbatim match. Safety risk lists (innate immune, pseudo-allergic, hepatotoxicity, transaminase elevation, anti-PEG for LNP; adaptive immune, pre-existing immunity for VLP) — match.
- **Casgevy ex vivo (§4.3 p. 9)**: brief cites §4.3 p. 9 — "in vivo administration of the biomolecules alone is not common" verbatim on p. 9; the ex-vivo nature of Casgevy is established on p. 2 but the §4.3/p. 9 citation correctly anchors the in-vivo-uncommon claim. Acceptable.
- **NTLA-2002 = lonvoguran ziclumeran for hereditary angioedema**: brief notes "mentioned in references". Main text p. 6 cites "Cohn et al. 2025; Jiang et al. 2025" without naming NTLA-2002; the explicit NTLA-2002 = lonvo-z = hereditary angioedema mapping appears in the Magerl 2025 reference title on p. 14. Citation "(§4.1, p. 6; reference list p. 14)" is accurate.
- **December 2025 cutoff**: matches p. 4 "As of December 2025".

Page-boundary citations checked: none of the ±1-page boundary cases triggered.

Cross-system attribution: no variant-specific numerical envelopes claimed (this is a landscape review without per-program efficacy numbers); the brief's Editorial #1 correctly notes this absence.

Framing differentiation: the clinical-pipeline framing emphasizes trial counts, NCT identifiers, program disambiguation (NTLA-2001 vs NTLA-2002), regulatory standing, and the phase-3 safety event. The delivery sibling brief at source-briefs/delivery/ would presumably emphasize LNP/VLP/AAV mechanistic and formulation content. No fabricated trial data detected.

## Escalations

None.
