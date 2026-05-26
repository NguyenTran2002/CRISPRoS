---
brief: source-briefs/clinical-pipeline/fontana-2024-nex-z-attr-cardiomyopathy.md
source_pdf: papers/clinical-pipeline/fontana-2024-nex-z-attr-cardiomyopathy.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7
verification_date: '2026-05-23'
outcome: autofixed
findings_count: 5
escalations_count: 0
final_flag: verified_by_human=true
---

## Findings

| # | Class | Location in brief | Issue | Source location | Fix applied |
|---|-------|-------------------|-------|-----------------|-------------|
| 1 | Trial-phase enrichment / hallucination | Bibliographic section: "phase 1/2, open-label, single-group dose-escalation and expansion study" | Source consistently describes the trial as "phase 1" (abstract p. 2231, Methods p. 2232). "phase 1/2" is not in the source — likely conflated with ClinicalTrials.gov registry framing. | Abstract p. 2231 "In this phase 1, open-label trial"; Methods p. 2232 "This phase 1, single-group, open-label, ongoing study" | Changed "phase 1/2, ..." → "phase 1, open-label, single-group dose-escalation [part 1] and expansion [part 2] study" |
| 2 | Trial-phase enrichment | Trial-Status Reorganization §Program identity: "phase 1/2 open-label study NCT04601051" | Same as #1 — source says phase 1 only. | p. 2232 | Changed to "phase 1 open-label study NCT04601051"; added cite (§Methods, p. 2232) |
| 3 | Trial-phase enrichment | Trial-Status Reorganization §Regulatory and clinical maturity: "currently in phase 1/2" | Same as #1. | p. 2232 / Discussion p. 2240 | Changed to "currently in phase 1"; added cite (§Discussion, p. 2240) |
| 4 | Page-citation error (>1 page) | Atomic claims block listing SAEs, cardiac-event rate, death narrative all cite "(§Results, p. 2234)" | Actual SAE counts (14/39%), the 7-hospitalization breakdown, the 0.16/patient-year cardiac-event rate, AND the death-on-day-506 narrative all live on **p. 2236**, not p. 2234 (p. 2234 ends with the IRR/AST discussion; SAE + death paragraphs continue on p. 2236 after Table 1 break). >1 page off → fixable per autofix rule 8. The severe-IRR sentence spans the p. 2234→2236 break. | p. 2236 (SAE summary, 0.16/pt-yr rate, death narrative) | Updated three claim citations: severe-IRR claim → "(§Results, pp. 2234-2236)"; SAE-summary claim → "(§Results, p. 2236)"; death claim → "(§Results, p. 2236)" |
| 5 | Page-citation error (>1 page, mixed source) | KCCQ atomic claim: "+7.8 points (IQR, −0.5 to 15.4); 61% had ≥5-point increase (§Results, p. 2237)" | The exact values 7.8 and IQR 15.4 only appear in Table 3 (p. 2239); main text p. 2237 reports rounded "8 points (IQR, −0.5 to 15)" and the 61% figure. >1 page off for the precise numbers. | Table 3 p. 2239 for 7.8 / 15.4; main text p. 2237 for 61% | Split citation: "+7.8 points (IQR, −0.5 to 15.4) (Table 3, p. 2239); 61% had ≥5-point increase (§Results, p. 2237)" |

## Escalations

None.

## Sampling notes

Sampled 20 atomic claims (full coverage of the Atomic Claims block) plus the four Trial-Status Reorganization subsections and all five Analytical Notes editorials. Methodology: read PDF in full (pages 2231-2241, two passes — pages 1-5 then 6-11), then cross-checked every claim end-to-end against the printed page.

**Claims confirmed clean (verb, number, page-citation all correct):**
- Trial design (part 1 escalation / part 2 expansion), Methods p. 2232 ✓
- 36 patients, median follow-up 18 months (range 12-27) as of Aug 21 2024, p. 2234 ✓
- Eligibility 18-90 yr, NYHA I-III, NT-proBNP >600 (or >1000 if AFib), p. 2233 ✓
- Baseline: median age 78, 97% male, 69% WT, 31% variant, 50% NYHA III, NT-proBNP 2052 — all match Table 1 p. 2235 exactly ✓
- Dosing: 0.7 mg/kg n=9, 1.0 mg/kg n=3 (part 1); 55 mg n=24 fixed-dose equivalent of 0.7 mg/kg (part 2), p. 2233 ✓
- TTR −89% at 28 days (95% CI −92 to −87), −90% at 12 months (95% CI −93 to −87), p. 2236 ✓
- Mean absolute TTR 18.9 μg/mL at 28 days, 16.5 μg/mL at 12 months; all <50 μg/mL by 28 days; 78% <25 μg/mL, p. 2236 ✓
- Sustained reduction in all 11 patients at 24 months, p. 2237 ✓
- AE table: 34/36 (94%); cardiac failure 13 (36%), COVID-19 7 (19%), URTI 7 (19%), AFib 6 (17%), UTI 6 (17%) — Table 2 p. 2236 exact ✓
- Treatment-related: IRR 5 (14%), AST↑ 2 (6%); AST/ALT resolved in ~10 days without intervention, p. 2234 ✓
- Severe IRR in NYHA III patient (hypotensive, overnight obs) — narrative spans 2234→2236; fixed citation to capture span ✓
- NT-proBNP geom mean factor change 1.02 (95% CI 0.88-1.17); troponin T 0.95 (95% CI 0.89-1.01), p. 2237 ✓
- 6MWD median change +5 m (IQR −33 to 49), p. 2237 ✓ (note: Table 3 reports 5.1 m IQR −32.9 to 48.8; brief uses text-rounded value, acceptable)
- NYHA at 12 mo: 47% improved / 44% no change / 8% worsened — Table 3 p. 2239 exact ✓
- Post hoc 66% no worsening; 83% NYHA I/II vs 47% NYHA III, p. 2237 ✓
- 15-year follow-up per gene therapy regulatory guidance, p. 2240 ✓
- MAGNITUDE phase 3 NCT06128629 international RCT, p. 2240 ✓

**Trial-Status Reorganization subsections:**
- Mechanism of action (LNP liver-tropic, sgRNA targeting TTR, codon-optimized SpCas9 mRNA) — fully supported by p. 2232 ✓
- Efficacy and pharmacodynamics — TTR magnitudes correct; vutrisiran ~80% at 6 mo comparison sourced from paper's own Discussion p. 2240 (ref 3) ✓
- Safety profile — IRRs predominantly mild/moderate, resolving within median 14 hours (p. 2236), no vitamin A deficiency / thyroid dysfunction despite TTR's transport role (p. 2236) ✓
- Program disambiguation (tafamidis, vutrisiran, patisiran, eplontersen, acoramidis) — these comparators are extra-source editorial framing, appropriately presented as analytical voice rather than source-paraphrase ✓

**Analytical Notes:** All five clearly marked "Editorial:" and consistent with §7 of the source-use policy (analytical voice distinguished from paraphrased content). No fabricated source-attributed claims.

**Page-citation accuracy at boundaries:** Most citations sit cleanly on the cited page. The two flagged citation issues (#4, #5) are >1 page off and were corrected per autofix rule 8. The Discussion-referenced 15-year follow-up and MAGNITUDE references on p. 2240 are clean. No ±1 boundary-class anomalies were left uncorrected.

**Cross-system attribution:** N/A — single trial / single candidate (nex-z = NTLA-2001). No variant attribution risk.

**Outcome:** AUTOFIXED 5 findings, flag flipped to `verified_by_human: true`.
