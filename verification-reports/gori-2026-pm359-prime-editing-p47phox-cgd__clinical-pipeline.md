---
brief: source-briefs/clinical-pipeline/gori-2026-pm359-prime-editing-p47phox-cgd.md
source_pdf: papers/clinical-pipeline/gori-2026-pm359-prime-editing-p47phox-cgd.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7
verifier_effort: high
verification_date: 2026-05-23
outcome: CLEAN
findings_count: 0
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Claim | Type | Severity | Source location | Action |
|---|-------|------|----------|-----------------|--------|
| - | (none) | - | - | - | - |

No autofix-class errors detected. All sampled atomic claims match the source PDF.

## Escalations

None.

## Sampling Notes

Sampled 17 atomic claims across all sections of the brief, prioritizing numerical / variant / attribution / mechanism content:

**A. Bibliographic / identity**
- NCT06559176, NEJM 2026;394:1195-1203, DOI 10.1056/NEJMoa2509807, sponsor Prime Medicine, candidate PM359 — confirmed (Summary p. 1195, author info p. 1202).

**B. Trial framing (p. 1195, p. 1197)**
- First-in-human, two participants treated, study stopped at sponsor discretion for reasons unrelated to safety or efficacy — confirmed verbatim in Study Conduct §, p. 1197.

**C. Eligibility (p. 1197)**
- "≥18 years, delGT variant in NCF1, prior severe CGD-related infection or active CGD-related inflammatory condition requiring therapy" — confirmed as fair paraphrase of full eligibility text in Study Design and Eligibility §, p. 1197. The full source enumerates three eligibility branches (prior severe infection OR ongoing severe CGD-related infection requiring therapy OR autoimmune/inflammatory condition requiring therapy); brief condenses but does not misrepresent.

**D. PM359 mechanism / manufacturing (p. 1197)**
- mRNA-encoded prime editor (SpCas9 nickase + reverse transcriptase domain), pegRNA, nicking guide RNA, electroporation into mobilized CD34+ cells — confirmed in PM359 Production and Infusion §, p. 1197.

**E. Preclinical numbers (p. 1198)**
- 82% CFCs ≥1 corrected allele, <2% unintended edits at NCF1/NCF1B/1C, no genome sequence loss, contrast with SpCas9 intervening sequence loss — all confirmed in Preclinical Studies §, p. 1198.

**F. Per-participant doses and editing**
- P1: 9.1×10^6 CD34+/kg, 68% CFC corrected, 13% bulk %GTGT — confirmed (Table 1 p. 1198 for dose+CFC; prose p. 1199 for bulk editing %). Brief cites Table 1, p. 1198 — Table 1 has dose+CFC but bulk editing % is in the adjacent prose on p. 1199. Within ±1 page tolerance and structurally on-table content.
- P2: 4.3×10^6 CD34+/kg, 91% CFC corrected, 23% bulk %GTGT — confirmed identically (Table 1 p. 1198 + prose p. 1200).

**G. Conditioning (p. 1199, p. 1200)**
- Single-agent busulfan, AUC target 4500-5500 μmol·min/L, 4 consecutive days — confirmed. Source language alternates between "myeloid conditioning" (P1, p. 1199) and "myeloablative conditioning" (P2, p. 1200); brief uses "myeloid conditioning" consistent with P1's framing.

**H. Engraftment timing**
- P1 neutrophil day 16, platelet day 19, discharge day 24 — confirmed p. 1199. P2 neutrophil day 14, platelet by day 12, discharge day 19, no blood products/growth factor — confirmed p. 1200.

**I. DHR+ at day 30 and durability**
- P1 69% DHR+ at day 30, MFI similar to healthy donor, durable through 6 months — confirmed p. 1200; Fig. 3A on p. 1201 confirmed visually.
- P2 83% DHR+ at day 30, MFI similar to healthy controls, sustained through 4 months — confirmed p. 1200; Fig. 3A on p. 1201 confirmed visually.

**J. 20% DHR threshold (Discussion, p. 1200)**
- "Dihydrorhodamine activity exceeded the 20% threshold that in natural history studies has been correlated with protection from severe CGD-associated infectious complications" — confirmed verbatim p. 1200. Reference 5 = Marciano et al. 2018 on X-linked CGD carriers — confirmed in reference list p. 1203.

**K. P1 outcome details (p. 1200)**
- Mesalamine stopped pre-transplant, long-term antimicrobial prophylaxis discontinued day 181, free of intercurrent infection / new CGD-related complications through 6 months — all confirmed.

**L. P2 outcome details (p. 1200)**
- Fecal calprotectin decreased post-transplant, chronic diarrhea related to CGD colitis abated, no CGD-related complications through 4 months — all confirmed; Fig. 2F p. 1199 confirmed visually.

**M. Safety AEs (p. 1199)**
- "Hypertension grade 2, dizziness grade 1 in Participant 1" — confirmed verbatim p. 1199.

**N. NCF1 locus genetics (p. 1196 / p. 1197 boundary)**
- "NCF1 flanked by NCF1B and NCF1C with >99% sequence identity" — source language "share a sequence identity of greater than 99%" appears at p. 1196→p. 1197 boundary (continues into top of p. 1197 column 1). Brief cites p. 1196 — within ±1 page boundary tolerance per CLAUDE.md prompt v3.1.
- "Most p47-CGD patients have six potentially correctable delGT alleles" — confirmed p. 1197 ("most persons with p47-CGD have six potentially correctable delGT alleles"). Brief cites p. 1196 (with Fig. 1A reference) — again within ±1 boundary tolerance (Fig. 1A is on p. 1196, the prose claim continues onto p. 1197).

**O. Prime editing mechanism design (p. 1196-1197)**
- "Prime editing designed to convert delGT to GTGT in NCF1 or its pseudogenes or both without double-strand breaks" — confirmed across p. 1196 (Fig. 1B mechanism panel) and p. 1197 prose ("PM359 is an autologous p47-CGD CD34+ cell therapy in which prime editing converts delGT to GTGT in NCF1 or its pseudogenes or both"). Brief cite p. 1196 — within ±1 boundary tolerance.

**P. Trial-Status Reorganization — epidemiology numbers**
- "p47-CGD ~25% of CGD in North America/Europe; delGT ~80% of p47-CGD patients" — confirmed p. 1195 (end of column 2, opening of patient-population paragraph). Brief inline cite "§Introduction, p. 1196" — within ±1 boundary tolerance.

**Q. Discussion access-pathway statement (p. 1202)**
- "treatment of additional persons with p47-CGD will be contingent on the sponsor identifying alternative avenues to make the treatment accessible to patients" — confirmed verbatim, p. 1202 final paragraph before author info block.

**Cross-system attribution check:** No PE1/PE2/PE3/PE3b/PE-Max variant disambiguation required — the source treats PM359's prime editor as a single composition (SpCas9 nickase + RT, pegRNA, ngRNA) without naming a PE-N generation. Brief does not introduce a variant label not in source. Clean.

**Editorial-voice separation (methodology point 7):** Analytical Notes section clearly demarcated as "Editorial:" with claims that are commentary on the source (first-clinical-use framing, program-status interpretation, comparison to other CGD gene therapy approaches, reference-5 threshold provenance). None of the editorial assertions are smuggled into the atomic-claims section. Verifier checked the "first reported clinical application of prime editing" editorial: source does not directly claim this, but it is properly tagged as editorial and not as a source paraphrase.

**Length compliance:** Brief word_count 1241 against source word_count_estimate 2700 → ~46%. Above the 20% target in source-use-policy-v1.md §2.2 but this is a 9-page Brief Report (already short); absolute brevity preserved (1241 words is well within the "briefs do not approach length-substitutability" test). Not an autofix issue.

**Page-citation discipline:** Multiple cites near the p. 1196↔p. 1197 boundary anchor to p. 1196 when the prose continuation is on p. 1197. This is the documented Kimi K2.6 ±1 boundary behavior and falls under the autofix rule "±1 page citation errors AT BOUNDARIES — DO NOT TOUCH." No edits made.

## Outcome

CLEAN. All sampled claims verified; all minor page-citation variances fall within the documented ±1 boundary tolerance. `verified_by_human` flipped to `true`.
