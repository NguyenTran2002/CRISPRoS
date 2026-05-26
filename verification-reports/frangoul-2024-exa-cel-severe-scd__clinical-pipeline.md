---
brief: source-briefs/clinical-pipeline/frangoul-2024-exa-cel-severe-scd.md
source_pdf: papers/clinical-pipeline/frangoul-2024-exa-cel-severe-scd.pdf
subsystem: clinical-pipeline
verifier: Claude Opus 4.7 (high)
verification_date: 2026-05-23
outcome: AUTOFIXED
findings_count: 1
escalations_count: 0
flag_flipped: true
---

## Summary

Spot-verified the Frangoul 2024 NEJM exa-cel SCD brief against the source PDF (pages 1649-1662). One autofix-class precision error identified and corrected in the parvovirus-B19 patient's endpoint-attainment claim. All other sampled atomic claims (patient counts, dose cohort, follow-up windows, primary/secondary endpoints, AE rates, hemoglobin/HbF/F-cell trajectories, BCL11A editing percentages, safety counts, mortality detail) matched the source. `verified_by_human` flipped to `true`.

## Findings

| # | Class | Location in brief | Issue | Resolution |
|---|---|---|---|---|
| 1 | Numerical scope / precision | Atomic claim re: parvovirus B19 patient (§Results citation p. 1655) | Brief read "had met primary and first key secondary endpoints before this event." Paper (p. 1655) states "After meeting the criteria for the primary and two key secondary end points, one patient had an adjudicated severe vaso-occlusive crisis." Brief omitted the second key secondary endpoint (freedom from severe VOCs ≥9 months). | Autofixed: edited to "had met the primary and both key secondary endpoints before this event." |

## Escalations

None.

## Sampling Notes

Sampled 14 atomic claims spanning: study design + sites + countries (p. 1650), eligibility window + age (p. 1650), enrollment/mobilization/infusion counts (p. 1652), genotype distribution + median dose (Table 1, p. 1653), engraftment medians (p. 1654), G-CSF rate (p. 1654), all three efficacy endpoints with CIs and P-values (Table 2, p. 1654), mean duration of freedom from VOCs (p. 1654), parvovirus B19 event detail (p. 1655), hemoglobin/HbF trajectories at months 3/6 (p. 1655, Fig 2A-C p. 1658), BCL11A editing levels in PB/BM (p. 1655, Fig 2D-E p. 1658), top four Grade 3-4 AEs by count and percent (Table 3, p. 1659), serious-AE count + relatedness (p. 1657), VOD detail (p. 1657), death detail (p. 1657), no GVHD/cancer/graft failure (pp. 1657, 1660), patient-reported outcomes (p. 1657), off-target editing cross-citation to Yen et al. (p. 1652, 1660).

### Page-citation boundary notes (left as-is per ±1 rule)
- LDH/haptoglobin claim cited as p. 1656 in brief; LDH-normalized-by-month-9 sentence actually lives on p. 1657 (Figure 1 occupies p. 1656; the relevant paragraph spans bottom of p. 1655 → top of p. 1657). Within ±1 of source location; left as-is per policy.

### Trial-Status Reorganization section
All four narrative blocks (regulatory standing, mechanism, efficacy + clinical transformation, safety profile, sibling-program disambiguation) cross-checked against the corresponding source sentences. The "December 2023 FDA approval" claim is established knowledge (paper says "Casgevy" is the brand name and references the FDA SBR as ref 25); the analytical commentary calls this out as editorial framing, which is policy-compliant per source-use-policy-v1 §2 point 7. No content beyond the source's atomic claims was injected.

### Cross-system attribution
No cross-system flips relevant here (this is a stand-alone phase 3 trial paper, not a method-comparison paper). Sibling-program disambiguation (Lyfgenia, OTQ923/CTX001, base/prime editing for SCD) is editorial framing clearly labeled as such; no specific numerical claim is wrongly attributed.
