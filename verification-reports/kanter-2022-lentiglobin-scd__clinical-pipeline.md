---
brief: source-briefs/clinical-pipeline/kanter-2022-lentiglobin-scd.md
source_pdf: papers/clinical-pipeline/kanter-2022-lentiglobin-scd.pdf
subsystem: clinical-pipeline
verifier_model: Claude Opus 4.7 (High)
verification_date: 2026-05-23
outcome: AUTOFIXED
findings_count: 3
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Brief claim (truncated) | Issue | Source location | Action |
|---|---|---|---|---|
| 1 | "Sickle hemoglobin levels were approximately 50% from 6 to 36 months after infusion, compared with 30-40% in persons with sickle trait (p. 622)." | Page citation off by 2 pages (>±1 boundary). Source text lives on p. 620; Fig. 1C (graphical) on p. 622. | p. 620 (text); Fig. 1C p. 622 | Autofixed citation to `(p. 620; Fig. 1C, p. 622)`. |
| 2 | "Among 8 adolescent patients with ≥6 months follow-up, median total hemoglobin was 13.4 g/dL and median HbAT87Q was 5.9 g/dL at last visit (p. 622)." | Page citation off by 2 pages (>±1 boundary). | p. 620 | Autofixed citation from p. 622 → p. 620. |
| 3 | "After LentiGlobin infusion, 12 patients (34%) had at least one serious adverse event; most frequent were abdominal pain, drug withdrawal syndrome (opiate), nausea, and vomiting (6% each) (Table 2, p. 626)." | SAE narrative + 6%-each statement lives on p. 623; Table 2 on p. 626 lists grade ≥3 (not serious) AEs. SAE breakdown is in Table S4 (supplementary). Citation to Table 2 alone is misleading. | p. 623 (text) | Autofixed citation to `(p. 623; Table 2, p. 626)`. |

## Escalations

None.

## Sampling notes

Verified 25 atomic claims from the bullet list plus the four narrative blocks (Program Identity, Mechanism, Efficacy, Safety, Disambiguation). All factual content cross-checks cleanly against the PDF: trial design (11 U.S. sites, phase 1-2, Group C ≥4 severe VOEs in 24 mo), patient counts (43 collected / 35 infused / 29 TPVOE / 25 with ≥6 mo follow-up), engraftment medians (neutrophil 20 d, platelet 36 d), drug-product metrics (CD34+ 6.9×10⁶/kg, VCN 3.7, transduction 80%), Hb dynamics (8.5 → ≥11.0 g/dL, HbAT87Q ≥5.1 g/dL, ≥40% of total Hb, 85±8% red cells, 15% escape fraction), VOE outcomes (zero severe VOEs in TPVOE vs 3.5/yr median pre-enrollment; 12% with any VOE post-infusion), hemolysis-marker normalization, the 27-y-o cardiac-arrest death narrative, safety (no VOLD / no graft failure / no RCL / no insertional oncogenesis in Group C; no unique insertion site >3.8%; MECOM/LMO2 not top 10), the two α-globin-deletion patients with trisomy 8 / amended-to-anemia, no strokes post-infusion, and the Group A two-AML history (median 5.1 y follow-up, AML at 3 y and 5.5 y). Adverse-event proportions (grade ≥3 during conditioning 91% and post-infusion 97%; stomatitis 69%, thrombocytopenia 66%, neutropenia 54%, febrile neutropenia 43%) match Table 2 exactly. The three attributed AEs (grade 2 leukopenia + grade 1 ↓DBP possibly-related; grade 2 febrile neutropenia definitely-related; all resolved <1 week) match p. 623-624 and the Table 2 footnote on p. 626.

No cross-attribution risk between βA-T87Q and HbF was found: the brief correctly distinguishes "minimal fetal hemoglobin production" (p. 620, citing Fig. 1C) from the βA-T87Q-attributable Hb gains, and the editorial disambiguation note explicitly contrasts LentiGlobin/bb1111 (βA-T87Q gene addition) against exa-cel/Casgevy (BCL11A enhancer disruption → HbF reactivation).

Remaining ±1 page-boundary issues left in place per policy:
- Claim "HbAT87Q contributed at least 40% of total hemoglobin and was distributed across a mean (±SD) of 85±8% of red cells (p. 622)" — the ≥40% statement is on p. 620 (text) and visible in Fig. 1C labels (p. 622); the 85±8% datum is on p. 623 with reference to Fig. 1D. ±1 boundary in both directions; left as-is.
- "Median total hemoglobin increased from 8.5 g/dL at baseline to ≥11.0 g/dL from 6 months through 36 months after infusion (Fig. 1C, p. 622)" — explicit figure cite; figure on p. 622, narrative text on p. 620. Within ±1 boundary, acceptable.
- "Median HbAT87Q level was at least 5.1 g/dL from 6 months through 36 months (Fig. 1B, p. 622)" — figure on p. 622; narrative on p. 620. ±1 boundary, acceptable.
- "Fig. 3B, p. 623" — figure 3 spans p. 624; ±1 boundary, acceptable.
- "(Fig. 3A, p. 624)" — figure 3 is on p. 624; correct.

Flag flipped to `verified_by_human: true` — all findings autofix-class, all applied, zero escalations.
