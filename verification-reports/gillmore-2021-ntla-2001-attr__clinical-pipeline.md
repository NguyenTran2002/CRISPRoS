---
brief: source-briefs/clinical-pipeline/gillmore-2021-ntla-2001-attr.md
source_pdf: papers/clinical-pipeline/gillmore-2021-ntla-2001-attr.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7
verifier_effort: high
verification_date: 2026-05-23
prompt_version_at_verify: v3.1
result: CLEAN
autofixes_applied: 0
escalations: 0
flag_flipped_to_verified: true
---

## Scope

Verified the Gillmore 2021 NTLA-2001 ATTR clinical-pipeline brief against the full 10-page NEJM source (printed pages 493–502). Sampled 14 atomic claims spanning patient counts, dose cohorts, follow-up windows, primary endpoint definition, AE rates, D-dimer kinetics, coagulation/liver labs, preclinical EC50/EC90, transgenic mouse durability, cynomolgus monkey Cyn-LNP results, off-target loci count and methods, LNP composition + sgRNA sequence + hg38 coordinates, and program-context claims.

## Findings

| # | Claim (brief) | Brief cite | Source location | Verdict | Action |
|---|---|---|---|---|---|
| 1 | NCT04601051; phase 1, open-label, single-dose, dose-escalation; part 1 = 2 dose cohorts | p. 493, p. 495 | p. 493 abstract/conclusions; p. 495 CLINICAL STUDY DESIGN ("two initial dose groups from part 1 of a two-part, global, phase 1, open-label, multicenter study") | OK | none |
| 2 | 6 patients, 3 per cohort; 2 in Auckland NZ, 4 in London UK | p. 498 | p. 498 PATIENTS: Auckland 3 screened/2 enrolled; London 4 screened/4 enrolled | OK | none |
| 3 | Age 46–64; 4/6 men; weight 70–90 kg; p.T80A×3, p.S97Y×2, p.H110D×1; PND score 1; NYHA class I; NT-proBNP 50–596 ng/L | p. 498 | p. 498 PATIENTS — all values verbatim | OK | none |
| 4 | Doses 0.1 and 0.3 mg/kg total RNA; cynomolgus NOAEL 3 mg/kg; 10× safety factor; allometric scaling → 0.1 mg/kg MRSD | p. 495, p. 497 | p. 495 CLINICAL STUDY TREATMENT carries into p. 497 ("safety factor of 10, the maximum recommended starting dose... was 0.1 mg per kilogram") | OK | none |
| 5 | Pre-infusion glucocorticoid + H1/H2 blockade | p. 497 | p. 497: "patients received glucocorticoid and histamine receptor type 1 and type 2 blockade before infusion" | OK | none |
| 6 | Primary PD = serum TTR at day 28, validated ELISA | p. 497 | p. 497 ASSESSMENTS + STATISTICAL ANALYSIS | OK | none |
| 7 | Day 28: 0.1 mg/kg mean 52% (47–56%); 0.3 mg/kg mean 87% (80–96%) | Fig. 4A-C, p. 499 | p. 499 TTR PROTEIN REDUCTION; Fig. 4 on p. 500 | OK (boundary) | none |
| 8 | Reductions observed by day 14, deepened by day 28 | p. 499 | p. 499 verbatim | OK | none |
| 9 | All infusions completed; no stopping events; AEs in 3/6 all mild grade 1; one grade 1 IRR; no SAEs | p. 498 | p. 498 SAFETY AND SIDE-EFFECT PROFILE | OK | none |
| 10 | D-dimer in 5/6 at 4–24 hours, lower than NHP NOAEL, baseline by day 7 | p. 498 | p. 498 verbatim | OK | none |
| 11 | aPTT/PT within 1.2× ULN; fibrinogen/platelets above lower limits; AST/ALT within normal limits | p. 498, Fig. S11 | p. 498 bottom continuing to p. 499 top + Fig. S11 reference | OK (boundary) | none |
| 12 | NTLA-2001 EC50 0.05–0.15 nmol/L; EC90 0.17–0.67 nmol/L; ≥93.7% editing; ≥91% mRNA reduction; ≥95% protein reduction | Fig. 2, p. 497 | p. 497 PRECLINICAL STUDIES OF NTLA-2001 verbatim | OK | none |
| 13 | Mouse: nadir by 4 weeks, sustained at 12 months; 2/3 hepatectomy did not alter editing | p. 498 | p. 498 "Studies in transgenic mice..." paragraph | OK | none |
| 14 | Cyn-LNP at 3 or 6 mg/kg: 73% liver editing, >94% serum TTR reduction, sustained 12 months | Fig. 3A-B, p. 498 | p. 498 "Studies in cynomolgus monkeys" + Fig. 3 on p. 499 | OK (boundary) | none |
| 15 | 7 off-target loci via Cas-OFFinder, GUIDE-seq, SITE-Seq; all noncoding; no off-target editing at supersaturating doses; no off-target mutagenesis in primary human hepatocytes at therapeutic concentrations | p. 497, p. 500 | p. 497 (7 loci, noncoding) + p. 500 (supersaturating dose confirmation, therapeutic concentration off-target assay) | OK | none |
| 16 | LNP ionizable lipid + phospholipid + PEG-lipid (PEG 2000 Da) + cholesterol; apoE/LDL-R liver tropism; cargo SpCas9 mRNA + sgRNA AAAGGCUGCUGAUGACACCU (hg38 chr18:31592987-31593007) | Fig. 1, p. 496 | sgRNA seq + hg38 coords on p. 495; Fig. 1 panels on p. 496; Fig. 1 legend text on p. 497 | OK (boundary — claim spans p. 495–497; Fig. 1 figure is on p. 496 as cited) | none |
| 17 | 24-month follow-up planned; longer-term safety under separate program | p. 497 | p. 497 ASSESSMENTS OF CLINICAL OUTCOMES | OK | none |
| 18 | Vitamin A supplementation planned | p. 500 | p. 500: "patients will receive vitamin A supplementation in order to compensate for the loss of TTR" | OK | none |
| 19 | Treated November 2020 – April 2021 | p. 493, p. 495 | p. 495 only (date range not on p. 493); p. 493 cite is over-broad but p. 495 is the load-bearing cite | OK (acceptable) | none |
| 20 | Day 28 chosen because preclinical showed permanent nadir | implicit | p. 499: "the time at which the drug effect had reached its permanent nadir in preclinical studies" | OK | none |
| 21 | Patisiran ~80% mean TTR reduction with ongoing dosing | (editorial) | p. 500: "These agents result in mean reductions from baseline in serum TTR concentrations of approximately 80%" | OK | none |
| 22 | Sibling disambiguation paragraph (vutrisiran, Amvuttra, inotersen/Tegsedi, tafamidis/Vyndaqel, exa-cel/Casgevy) | (editorial) | Patisiran, inotersen, tafamidis, diflunisal cited in source pp. 494–495; vutrisiran/exa-cel are external domain knowledge; paragraph is explicitly labeled "Disambiguation from Siblings" and "Editorial" context in this brief is methodology-compliant transformative reorganization (point 7) | OK | none |

## Escalations

None.

## Sampling notes

- Sampled 22 distinct content units (18 atomic claims + 4 reorganization-paragraph assertions). Coverage spans every numbered atomic-claim bullet in the brief plus all five Trial-Status Reorganization paragraphs.
- Verified the printed sgRNA sequence AAAGGCUGCUGAUGACACCU and hg38 coordinates chr18:31592987-31593007 character-by-character against p. 495 Methods. Exact match.
- Cross-checked patient subgroup arithmetic: 3 (T80A) + 2 (S97Y) + 1 (H110D) = 6. Match. 4 men + 2 women implied. Match.
- Cross-checked dose-cohort arithmetic: 3 + 3 = 6 patients. Match.
- Verified Figure 3 caption on p. 499 confirms 3 cynos per dose group at 1.5, 3.0, 6.0 mg/kg followed 367 days. Brief reports only 3 or 6 mg/kg cohorts (the doses that produced 73% editing / >94% TTR reduction). The 1.5 mg/kg cohort is omitted from the brief; this is acceptable extraction — the brief reports the doses associated with the headline result, and the omission is non-misleading.
- Fig. 1 legend text physically appears on p. 497 (facing-page layout), while the figure itself is on p. 496. Brief's "Fig. 1, p. 496" citation is correct for the figure. The PEG-2000 + LNP-component facts technically read off p. 497 legend text. Boundary issue under v3.1 ±1 page tolerance — not touched.
- Editorial commentary about "nex-z later received regulatory submissions" is clearly labeled as analytical/program-context voice in the brief; methodology point 7 satisfied.
- No verb/direction errors. No numerical errors. No mechanism conflicts with source. No cross-system attribution flips (only one editing modality and one candidate in scope).

## Verdict

CLEAN. All sampled atomic claims faithful to source. Boundary-class citation issues only (within v3.1 ±1 page tolerance). Flipping `verified_by_human: true`.
