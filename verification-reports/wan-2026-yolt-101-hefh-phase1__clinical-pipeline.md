---
brief_path: source-briefs/clinical-pipeline/wan-2026-yolt-101-hefh-phase1.md
source_pdf: papers/clinical-pipeline/wan-2026-yolt-101-hefh-phase1.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7-1m
verification_date: 2026-05-23
outcome: autofixed
findings_count: 3
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Location | Class | Issue | Source check | Action |
|---|----------|-------|-------|--------------|--------|
| 1 | YAML `source_authors` (lines 8–16) | Autofix-class 2 (numerical/factual error, source unambiguous) | YAML listed 9 authors with **wrong initials** ("Wan T, Tang G, Lin H, Lu Y, Long Y, Wang H, Wu Q, Yang Y, Xia X"). PDF first page shows 16 authors with different initials. | Source p. 1045 (front matter) lists: Ping Wan, Siyuan Tang, Dongni Lin, Yuming Lu, Mei Long, Ling Xiao, Yanhong Jiang, Jiaoyang Liao, Xiaoying Ma, Ying Liu, Wensu Yu, Michael Ott, Zi Jun Wang, Yuxuan Wu, Taihua Yang, Qiang Xia. The brief's `Bibliographic` paragraph (line 32) already had the correct list — only the YAML was wrong. | **Fixed**: replaced the 9-entry YAML with the full 16-author list using correct surname-initial form (Wan P, Tang S, Lin D, Lu Y, Long M, Xiao L, Jiang Y, Liao J, Ma X, Liu Y, Yu W, Ott M, Wang ZJ, Wu Y, Yang T, Xia Q). |
| 2 | Atomic claim, line 61 | Autofix-class 2 (numerical error, source unambiguous) | Brief said "Long-term follow-up planned from **year 2** through year 15". Extended Data Fig. 8 shows long-term follow-up runs "Week 53 to Year 15" with the first long-term visit at **1.5 Y**, not Year 2. | Extended Data Fig. 8b: long-term follow-up panel labeled "Week 53 to Year 15", with study-visit markers at 1.5Y, 2Y, 2.5Y, … 15Y. | **Fixed**: changed to "from week 53 (~1.5 years) through year 15". |
| 3 | Trial-Status Reorganization, line 76 (VERVE disambiguation) | Autofix-class 5 (hallucination / mechanism description NOT in source) | Brief stated YOLT-101 uses "hpABE5 (rather than the BE system in VERVE's programs)". This is misleading — VERVE-101 is itself an adenine base editor (per Lee 2023, Musunuru 2021); both YOLT-101 and VERVE-101 are ABE systems. The source nowhere contrasts the *editor* variants — it contrasts LNP composition + GalNAc presence (p. 1048–1049). | Source p. 1048–1049 attributes the VERVE-101 vs YOLT-101 safety difference to "different ionizable lipid" and absent GalNAc conjugation, not to a BE-vs-ABE distinction. The brief's parenthetical implied VERVE uses a non-ABE base editor, which is wrong. | **Fixed**: reworded to "hpABE5 (a hpTadA-derived adenine base editor distinct from the ABE variant used by VERVE)". Preserves the editor-differentiation point without the false BE-vs-ABE implication. |

## Escalations

None.

## Sampling notes

Sampled 16 atomic claims plus 5 reorganization paragraphs across the A–G checklist surface:

- **A. Patient counts / cohort sizes**: 8 screened, 6 enrolled, 2 excluded (unstable angina; recommended for stenting); cohorts 0.2 mg/kg n=1, 0.4 mg/kg n=2, 0.6 mg/kg n=3 — all match Fig. 1 p. 1046.
- **B. Demographics**: median age 48 (range 34–62); median weight 67.3 kg (range 51.5–79.5); 3F/3M; all Asian-Chinese — all match p. 1046 text + Extended Data Table 1.
- **C. LDLR mutations**: c.1448G>A most frequent (1 in 0.4 mg/kg, 1 in 0.6 mg/kg); other mutations c.817+1G>C, c.973T>C, c.817+1_817+50del, c.1476_1477CT — match p. 1046 + Extended Data Table 1.
- **D. Baseline lipids**: PCSK9 598.7 ± 126.7 μg/L; LDL-C 4.82 ± 0.57 mmol/L (186.9 ± 22.0 mg/dL) — match p. 1047.
- **E. Safety**: no grade ≥3 AEs, no SAEs, no deaths, no discontinuations — match Table 2 p. 1048. Treatment-related AEs 5/6 (83.3%); IRRs at 8–10h resolving <24h; ALT/AST elevations in 3/6 with 2 in 0.6 mg/kg >3× ULN resolving in ~1 month; chest pain in 1 patient (0.4 mg/kg, ASCVD history) at ~6h — all match p. 1047.
- **F. Hematology / inflammatory**: WBC return ≤2d; platelet nadir d3–7, recovery ≤2wk; nadirs 95×10⁹/L and 93×10⁹/L; transient IL-6/IL-1β/IL-8/CRP/TNF; B cells / Th cells normalize 24h / 2wk; no changes in C3/C4/IFN-γ/NK/Ts — all match p. 1047 + Extended Data Figs. 3–5.
- **G. PCSK9 / LDL-C efficacy**: 0.4 mg/kg PCSK9 decreases 8.6/15.8/30.4/34.4% at wk1/2/4/24; 0.6 mg/kg PCSK9 decreases 55.9±25.7 / 64.2±9.0 / 75.8±7.1% with sustained 74.4±13.5% at wk24; 0.4 mg/kg LDL-C 12.9/20.2/33.9/23.3% at d7/wk2/wk4/wk24; 0.6 mg/kg LDL-C 33.2±14.6 / 38.1±18.1 / 48.9±18.4 / 52.3±16.7% — all match p. 1048 verbatim. Cross-trial comparisons (inclisiran 60.7%/38.1%; evolocumab 56–61%) match p. 1048.
- **Mechanism**: hpABE5 derived from *Hafnia paralvei* TadA via AlphaFold + 759-candidate screen + iterative saturation mutagenesis; A-to-G at PCSK9 exon 1 splice donor; GalNAc/ApoE dual-targeting LNP; EC90 2–2.5 ng/mL — all match p. 1046 + Extended Data Fig. 1.
- **Off-target**: 62 candidates from Digenome-seq/CIRCLE-seq/GUIDE-seq; 7 by two methods, 1 by all three; targeted seq + WGS + RNA-seq + PacBio all negative — match p. 1046 + Extended Data Fig. 2.

### Page-citation hygiene

A few citations sit at the p. 1046 ↔ p. 1047 boundary (CCTA / ASCVD claim, baseline PCSK9/LDL-C means). The corresponding source text spans both pages or is fully on p. 1047. These are within the documented ±1 page Kimi K2.6 boundary tolerance and were **left untouched** per the autofix policy.

Extended Data figure citations point to "p. 1051" (references page) since Nature's extended data section lacks printed page numbers; this is the project's standing convention and was not flagged.

### Conclusion

All three findings were autofix-class and resolved inline. Zero escalations. `verified_by_human` flipped to `true` per §3C of the orchestrator's authority taxonomy.
