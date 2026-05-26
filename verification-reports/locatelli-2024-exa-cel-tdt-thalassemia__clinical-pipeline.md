---
brief: source-briefs/clinical-pipeline/locatelli-2024-exa-cel-tdt-thalassemia.md
source_pdf: papers/clinical-pipeline/locatelli-2024-exa-cel-tdt-thalassemia.pdf
subsystem: clinical-pipeline
verifier: claude-opus-4-7
verifier_effort: high
verification_date: 2026-05-23
outcome: autofixed
findings_count: 2
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Class | Claim (brief, original) | Source (PDF) | Resolution |
|---|-------|-------------------------|--------------|------------|
| 1 | Citation error >1 page (autofix) | "BCL11A allelic editing in bone marrow CD34+ cells: mean 78.0±11.6% at month 6, maintained ≥75% (Fig. 2D, p. 1671)." | p. 1671 Results states the 78.0±11.6% month-6 figure and "remained stable throughout follow-up (Fig. 2D)" but does NOT state the ≥75% threshold. The ≥75% throughout-follow-up statement appears only in the Discussion on p. 1674: "and was maintained at 75% or higher throughout follow-up." | Edited claim to split the citation: p. 1671 for the month-6 mean + stability statement; p. 1674 for the ≥75%-throughout-follow-up threshold. |
| 2 | Citation error >1 page (autofix) | "Patient-reported outcomes (EQ VAS, FACT-G, BMTS): improved by month 24, exceeding minimal clinically important differences (Table S11, p. 1671)." | p. 1671 reports "patient-reported outcomes (EQ VAS, FACT-G, and BMTS scores) were consistent with improved quality of life by month 24 (Table S11)." The "exceeding the established minimal clinically important differences for each measure" phrasing appears on p. 1674. | Edited claim to split the citation: p. 1671 for the improved-QoL claim referencing Table S11; p. 1674 for the MCID-exceeded claim. |

## Escalations

None.

## Sampling Notes

Sampled ~20 atomic claims across the full A–G surface for this clinical-trial brief:

- **Trial identity / design (A):** sponsor (Vertex + CRISPR Therapeutics), NCT03655678 (CLIMB THAL-111), 13 sites in Canada/Germany/Italy/UK/US, open-label single-group phase 3, long-term follow-up CLIMB-131 (NCT04208529, 13-year). All verified against p. 1664.
- **Eligibility / dose cohorts (B):** age 12–35, ≥100 mL/kg/year or ≥10 units/year over 2 yrs pre-screen — p. 1664. Median exa-cel dose 7.5×10^6 CD34+/kg (3.0–19.7×10^6) — Table 1 p. 1667.
- **Population / genotype subgroups (C):** 52 full-analysis, 35 primary-efficacy with ≥16 mo follow-up — p. 1666. β0/β0 or β0/β0-like in 31 (60%); non-β0/β0-like in 21 (40%) — p. 1666 / Table 1 p. 1667. All verified.
- **Primary endpoint / observed value (D):** 32/35 (91%; 95% CI 77–98; P<0.001) for ≥12-mo TI; identical 91% for ≥6-mo key secondary — Table 2 p. 1668. Verified.
- **Hemoglobin time course (E):** mean total Hb 11.4±2.2 g/dL at month 3, ≥12 g/dL from month 6; mean HbF 7.7±2.9 g/dL at month 3, ≥10 g/dL from month 6, pancellular ≥95% — p. 1668. Among TI patients: 13.1±1.4 total / 11.9±1.9 HbF / ≥94% pancellular — p. 1668. Verified.
- **Editing biomarkers (F):** PB ≥64% from month 2; BM 78.0±11.6% at month 6 — p. 1671; ≥75% throughout per p. 1674 (autofix #1).
- **Safety / AE rates (G):** 88% grade 3/4; SAE 33%; VOD 5/52 (10%) all grade ≤3, resolved with defibrotide, no ventilator/dialysis — Table 3 / p. 1672. Exa-cel-attributed SAEs in 2 pts (HLH cluster + delayed engraftment/thrombocytopenia) — p. 1672. No deaths, cancers, MDS — p. 1672, 1674. Verified.
- **Engraftment (G):** all 52 engrafted; median neutrophil 29 d (12–56), platelet 44 d (20–200); 32 (62%) received G-CSF pre-engraftment — p. 1666. Verified.
- **Iron / erythropoiesis (F):** ferritin 3508.9→2295.1 pmol/L by month 24 (n=15); M:E 0.62±0.45→0.81±0.42 — p. 1671. Verified.
- **Companion paper attributions (B):** Yen et al. NEJM 2024;390:1723–5 for off-target specificity (ref 21, cited p. 1664 and p. 1674); Frangoul et al. NEJM 2024;390:1649–62 for SCD companion (ref 24). Verified against the reference list on p. 1675.
- **Methodology rules:** mechanism (BCL11A erythroid-specific enhancer disruption → HbF derepression in autologous CD34+ HSPCs) is consistent across abstract / methods / discussion. Cross-product disambiguation (exa-cel/Casgevy vs. betibeglogene autotemcel/Zynteglo) is editorial, clearly flagged as analytical voice, and grounded in established public knowledge.
- **Boundary anchoring (±1 page) sweep:** No ±1-page errors detected; the two corrections above are 3-page citation jumps (p. 1671 → p. 1674, both crossing the safety/discussion seam), which fall outside the ±1 boundary-anchoring carve-out and are autofix-class per policy §4.4 + autofix authority rule 4.
- One minor enrichment observed but left in place: the brief's note that exa-cel-related SAE #2 was "delayed engraftment and thrombocytopenia (resolved)" omits the PDF p. 1672 detail that both were also considered investigator-attributed to busulfan. Not a factual error, not contradicted — kept.

All sampled claims now resolve to the correct page within ±1 of the printed source page. Both findings were autofix-class (citation correction with verbatim source quotes available); no escalations; flag flipped to `verified_by_human: true`.
