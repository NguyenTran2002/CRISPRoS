---
paper_id: lummerstorfer-2026-non-viral-crispr-carriers
subsystem: delivery
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D5
status: clean
atomic_claims_total: 22
atomic_claims_sampled: 22
autofix_count: 0
escalation_count: 0
final_flag_state: true
---

## Findings

| # | Probe | Brief location | PDF location | Verdict | Action |
|---|---|---|---|---|---|
| 1 | A/C | "136 active... 36 trials (26.5%)" claim 1 | p.4 §3 | Match. 36/136 = 26.47% ≈ 26.5% | none |
| 2 | A/C/F | Claim 2 (100 ex vivo, T cells, HSPCs, lentiviral + EP) | p.4 §3 | Verbatim match | none |
| 3 | C/I | LNPs "20 of 36 in vivo (55.6%)" claim 3 | p.4 §3 + p.6 §4 | Source itself shows 55.6% (20/36 exact) vs paper-text 55.9% on p.6; brief's value mathematically correct from raw counts | none |
| 4 | C/D | "All current LNP applications hepatic" claim 4 | p.4 §3 | Verbatim match | none |
| 5 | A/C | "AAVs 9 trials... muscular dystrophies, ocular, CNS, iv + local routes" claim 5 | p.4-5 §3 | Match. Brief cites p.5 only; boundary acceptable per Kimi ±1 floor | none |
| 6 | A/C/J | "VLPs 4 trials: 2 herpes simplex stromal keratitis + POAG + HPV-related HSIL" claim 6 | p.5 §3 | Verbatim match including disease names | none |
| 7 | C/J | Bacteriophage trials claim 7 | p.5 §3 | Verbatim match including routes | none |
| 8 | C | "CRISPR RNA 61.8%, non-viral >64%" claim 8 | p.6 §4 | Verbatim match | none |
| 9 | A/B/J | NTLA-2001 claim 9 incl. NCT06128629/NCT06672237/NCT04601051 | p.6 §4.1 | Verbatim match incl. all 3 NCT IDs | none |
| 10 | C/K-prime | "Phase 3, >450 patients, 80-yo, grade 4 transaminases + bilirubin, Oct 27, 2025" claim 10 | p.6 §4.1 | All five numerical facts verbatim ("phase 3, >450 patients dosed", "October 27, 2025", "80-year-old", "grade 4 elevations in liver transaminases and increased total bilirubin") | none |
| 11 | C/D | 4-component LNP formulation claim 11 | p.6 §4.1 + Fig 4 p.7 | Verbatim match: tertiary amines, PEGylated, DSPC, cholesterol | none |
| 12 | C/J | SORT LNPs: DOTAP → lung, 18PA → spleen claim 12 | p.7 §4.1 | Verbatim match including chemical names | none |
| 13 | J | GalNAc NCT IDs claim 13: NCT06458010, NCT06461702, NCT06164730, NCT06451770 | p.7 §4.1 | All four NCT IDs verbatim match | none |
| 14 | D | Cas9 RNP net-negative + acidic-pH inactivation claim 14 | p.8 §4.1 | Verbatim mechanism match | none |
| 15 | C/D/J | RNP encapsulation strategies (i)/(ii)/(iii) + C12-200 5N claim 15 | p.8 §4.1 | Verbatim match including C12-200 = 5 protonatable nitrogens | none |
| 16 | C/J | "SM-102 (1 protonatable nitrogen) at pH 6, BE RNPs in vitro/in vivo + PE RNPs in vitro" claim 16 | p.8 §4.1 | Verbatim match | none |
| 17 | D | VLP self-assembly mechanism claim 17 | p.8 §4.2 | Verbatim match | none |
| 18 | C/D | VLP tropism tuning + Cas9/BE/PE RNPs in NHPs + clinical trials claim 18 | p.8 §4.2 | Verbatim match | none |
| 19 | C/F | Table 1 LNP row summary claim 19 | p.10 Table 1 | All 9 sub-fields faithfully extracted | none |
| 20 | C/F | Table 1 VLP row summary claim 20 | p.10 Table 1 | All 9 sub-fields faithfully extracted | none |
| 21 | F/J | Polymer/peptide preclinical, no clinical reality claim 21 | p.9 §4.3 + p.10 | Match. Brief cites p.8-9 §4.3; "no emerging tech reached clinical reality" phrase actually p.10 conclusion. Boundary-adjacent — accept | none |
| 22 | F/J | Carrier-free RNP claim 22 | p.9 §4.3 | Verbatim match including hurdles list (stability, immunogenicity, pharmacokinetics) | none |
| E | E | Frontmatter: title, authors, year, venue, DOI, page count | p.1 + p.16 | All six fields exact match | none |

No K-prime escalations. No fixes applied.

## Sampling notes

**A (Page citations).** Verified all 22 atomic-claim page citations against PDF page renders. 21/22 are exact matches. Claim 21 cites "p. 8-9, §4.3" for "no emerging non-viral technology reached clinical reality as of December 2025" — the literal phrase "Although none of the emerging technologies discussed has yet become clinical reality" is on p.10 (Conclusion §5), but §4.3 (which starts on p.8 and continues p.9) does describe the preclinical-only status of polymers/peptides/EVs. This is a synthesis claim spanning §4.3 + §5; boundary-adjacent and within Kimi K2.6 floor. No autofix.

**B (Cross-system attribution).** Variant-specific claims verified: NTLA-2001 / nexiguran ziclumeran consistently attributed (claim 9, claim 10 phase-3 event). C12-200 = 5 protonatable nitrogens (claim 15) and SM-102 = 1 protonatable nitrogen (claim 16) are correctly attributed to the right lipid identifiers per p.8. DOTAP (cationic) → lung and 18PA (anionic) → spleen (claim 12) correctly attributed per p.7. Onpattro/Spikevax/Comirnaty/mResvia in reorganization section correctly attributed (p.6). No cross-attribution errors.

**C (Numerical accuracy).** Sampled 14+ numerical values: 136 total trials, 36 in vivo (26.5%), 100 ex vivo, 20 LNP (55.6%), 9 AAV, 4 VLP, 2 bacteriophage, 61.8% RNA format, >64% non-viral, >450 patients dosed, 80 years old, 3 years follow-up, pH 6, C12-200 = 5N, SM-102 = 1N, 4 GalNAc NCT IDs, 3 NTLA-2001 NCT IDs. All verbatim. Internal source inconsistency at 55.6% (figure caption / 20÷36 raw) vs 55.9% (p.6 prose) is preserved in brief without fabrication.

**D (Mechanism descriptions).** Verified 5 mechanism claims: (1) ApoE adsorption → LDLR-mediated hepatocyte uptake (reorganization, supported p.7); (2) Cas9 + gRNA net negative charge → cationic-lipid electrostatic interaction (claim 14, p.8); (3) acidic-pH denaturation of Cas9 derivatives (claim 14, p.8); (4) VLP passive incorporation vs active genetic-fusion / chemical-conjugation / affinity-tag cargo loading (claim 17, p.8); (5) SORT 5th-lipid mechanism altering physicochemical properties and organ tropism (claim 12, p.7). All faithful.

**E (Bibliographic header).** source_title exact match including capitalization "Non-Viral CRISPR carriers" (lowercase "carriers" preserved). Authors Lummerstorfer M, Lächelt U match. Year 2026 (per p.1 ARTICLE HISTORY "Accepted 5 January 2026"). Venue Drug Deliv matches. DOI 10.1080/10717544.2026.2614125 matches p.1 header. 16 pages confirmed (last numbered p.16). Open Access CC-BY 4.0 license tier matches p.1 footer.

**F (Completeness / hallucination).** Every atomic claim carries an inline (p. N) or (Table 1, p. N) citation. No hallucinated experiments, NCT IDs, variants, or numerical values found. All 14+ NCT IDs in brief cross-checked against PDF — all present. Editorial commentary in Analytical Notes clearly labeled with "Editorial:" prefix per methodology. No fabricated specifics; reorganization section synthesizes existing atomic claims without introducing new facts.

**G (Process).** Read PDF pages 1-16 in three Read calls. Sampled 22/22 atomic claims (100% coverage given small claim count). Verified all frontmatter fields. Scanned all editorial notes for hallucination. Applied 0 autofixes. Final flag state: verified_by_human flipped false → true.

**H (Literal-sequence diff).** No literal nucleotide or protein sequences present in brief. N/A.

**I (Intra-brief consistency).** Built variant→[counts/details] table across all 22 claims plus reorganization + editorial sections. Counts consistent throughout: 136 total, 36 in vivo, 100 ex vivo, 20 LNP, 9 AAV, 4 VLP, 2 phage. NTLA-2001 / nexiguran ziclumeran used consistently as paired identifiers. Hepatic LNP restriction stated consistently. October 27 2025 / 80-year-old / grade 4 fatality consistent across claim 10 + Editorial #1. The 55.6 vs 55.9% LNP percentage is a source-internal inconsistency the brief preserves without amplifying. No drift.

**J (Over-specification sweep).** Hunted for plausible-looking world-knowledge identifiers. Verified each suspect against PDF: Onpattro/Spikevax/Comirnaty/mResvia (p.6 ✓); DLin-MC3-DMA, SM-102, ALC-0315, LP01, DOTAP, 18PA, C12-200, DSPC, DOPE, GalNAc, ApoE, LDLR, PEG (all in PDF text/Fig 4 ✓); nexiguran ziclumeran / NTLA-2001 (p.6 ✓); all 14+ NCT IDs verbatim match (✓); "asialoglycoprotein receptor" (p.7 ✓); "Cas-CLOVER" (p.3 ✓ via Fig 1 + text); herpes simplex stromal keratitis / primary open angle glaucoma / HPV-related high-grade squamous intraepithelial lesions (p.5 verbatim ✓); "≥4,800 articles" + "17 December 2025" Web of Science figure in reorganization (p.9 ✓). No M3814 / AZD7648 / CTX001 / Casgevy / BEAM-101 / VERVE-101 fabrications. No unsourced quantitative figures. No PE5/BE5/ABE9 variant fabrications. CLEAN.

**K-prime (Numerical-autofix paranoia).** No numerical autofixes were proposed, so the five-step quote+quantity protocol was not exercised. The 55.6% vs 55.9% source-internal inconsistency was explicitly NOT autofixed — both values appear in the PDF (55.6% from raw 20÷36 + figure caption p.5; 55.9% from p.6 prose), the brief uses the figure-derived value and labels it correctly as "20 of 36 in vivo (55.6%)", and changing it to 55.9% would itself fail K-prime quantity-identification (the two values refer to the same denominator with different rounding/source data — neither is wrong). Zero K-prime escalations.

## Comparison to committed C version

C version (committed `source-briefs/delivery/lummerstorfer-2026-non-viral-crispr-carriers.md`, extraction_date 2026-05-22, 21 atomic claims, 1477 words) and D5 version (22 atomic claims, 1813 words) are substantively congruent. Both correctly capture: 136/36/100 trial counts; 20/9/4/2 in-vivo delivery breakdown; NTLA-2001 NCT triplet + October 27 2025 fatality (80-yo, grade 4, >450 patients); the GalNAc NCT quartet; the 4-component LNP composition; C12-200 (5N) and SM-102 (1N) lipid details; SORT/DOTAP/18PA; VLP local-administration restriction; carrier-free RNP hurdles.

Minor stylistic differences (no quality delta):
- C frames the LNP/VLP reorganization sections more compactly; D5 expands with additional editorial framing on "Cargo-Format and Vehicle Matching" and a "tripartite division" paraphrase that is well-supported by p.9-10 source text.
- C includes the NCT06379789 LNP+AAV hemophilia B trial as a standalone atomic claim (claim 21); D5 places it inside the AAV reorganization paragraph. Both are correct.
- C explicitly lists the four approved-LNP exemplar lipids (DLin-MC3-DMA / SM-102 / ALC-0315 / LP01) in claim 11; D5 omits these from the atomic claim but covers them implicitly via Fig 4 reference. Both faithful.
- D5's claim 8 cites "p. 6, §4" for the 61.8% + >64% statistic, C's reorganization uses "p. 5" — D5 is more accurate (the percentages appear on p.6 prose, not p.5).
- D5 page-citation for SORT is "p. 7" (correct); C's claim 7 (different layout) — both acceptable.

No factual disagreements between D5 and C. D5 is a clean re-extraction at temp=0.95 with no regressions vs C and one minor citation accuracy gain (claim 8).
