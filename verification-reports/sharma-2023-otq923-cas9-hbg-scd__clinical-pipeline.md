---
brief_id: sharma-2023-otq923-cas9-hbg-scd
subsystem: clinical-pipeline
source_pdf: papers/clinical-pipeline/sharma-2023-otq923-cas9-hbg-scd.pdf
verifier_model: claude-opus-4-7-1m
verifier_effort: high
verification_date: '2026-05-23'
sample_size: 28
findings_count: 2
autofixed: 2
escalated: 0
flag_flipped: true
outcome: AUTOFIXED
---

## Findings

| # | Claim location | Issue class | Severity | Action | Notes |
|---|----------------|-------------|----------|--------|-------|
| 1 | Frontmatter `source_venue: NEJM Evidence` | Numerical/identifier error (source unambiguous) | major | autofixed | Source PDF header (p. 820) and citation block both read "New England Journal of Medicine" / "N Engl J Med 2023;389:820-32." This is NEJM proper, NOT NEJM Evidence (a separate Massachusetts Medical Society journal). Fixed to "New England Journal of Medicine". |
| 2 | Frontmatter `source_doi: 10.1056/EVIDoa2200008` | Numerical/identifier error (source unambiguous) | major | autofixed | Source PDF citation block (p. 820) reads "DOI: 10.1056/NEJMoa2215643". The brief's body bibliographic block correctly carries the NEJMoa2215643 DOI; only the frontmatter was wrong. Fixed to "10.1056/NEJMoa2215643". |

## Escalations

None.

## Sampling notes

Verified 28 atomic claims + 5 paragraphs of trial-status reorganization + 4 editorial notes against the full 13-page PDF (read in three chunks: pp. 1–5, pp. 6–10, pp. 11–13).

**Spot-checks (verified clean against PDF):**

- A. **Cas9 vs Cas12a attribution** — Brief correctly attributes OTQ923 to a Streptococcus pyogenes Cas9 ribonucleoprotein with gRNA-68 (p. 821: "ribonucleoprotein complex consisting of Streptococcus pyogenes Cas9 protein–single guide RNA (gRNA-68)"). Contrast with sister brief hanna-2026-reni-cel-cas12a-hbg-scd (engineered AsCas12a, distal CCAAT box ~110 bp upstream): different enzyme, different cis target. Brief correctly preserves both axes of disambiguation.
- B. **gRNA-68 target geometry** — "246 bp upstream of transcriptional start in HBG1 and HBG2" confirmed verbatim against p. 821 ("a site that is 246 bp upstream of the transcriptional start in each of the nearly identical tandem HBG1 and HBG2 genes"). Distinct from BCL11A erythroid-enhancer disruption (exa-cel) and from the BCL11A-binding site ~110 bp upstream of HBG1/HBG2 (reni-cel, risto-cel).
- C. **5-kb deletion frequency** — "48.8 to 87.4% of alleles in preclinical studies" confirmed against Fig. 1 legend on p. 823 ("48.8 to 87.4% alleles"). Brief cites pp. 821-822; actual figure-legend text is on p. 823. This is within the documented ±1 page boundary tolerance (the surrounding main-text narrative about the 5-kb deletion does begin on p. 821); left as-is.
- D. **Preclinical editing/F-cell/HbF numerics** — All four 5-tuples confirmed verbatim against p. 824:
  - Healthy donor on-target 80.5±9.8%; SCD patient on-target 85.8±14.7%
  - Healthy F cells 60.5±6.8% (edited) vs 22.9±3.5% (mock); SCD F cells 65.4±12.1% vs 39.6±12.4%
  - Healthy HbF protein 20.9±0.2% vs 12.0±0.3%; SCD HbF protein 26.2±2.9% vs 16.1±2.3%
- E. **Three-participant clinical numerics (Table 1, p. 826)** — All confirmed:
  - Ages/sex/genotype (22M, 21M, 24F; all βS/βS)
  - Cell doses (2.80, 5.99, 5.04 million cells/kg)
  - Batch editing efficiencies (84% / 78,75,73% / 87,82%)
  - Neutrophil engraftment (Day 26 / 20 / 18); platelet engraftment (Day 44 / 29 / 29)
  - AE counts (36 / 16 / 45); zero OTQ923-related per investigators
  - Follow-up (18 / 12 / 6 months)
- F. **Baseline vs on-treatment hematology** — All numerics confirmed against p. 825:
  - P1 baseline 10.0 g/dL Hb / 0.4% HbF / 4.0% F cells; on-treatment months 12-18 = 10.3-11.9 g/dL, 25.0-26.8% HbF, 78.1-87.8% F cells
  - P2 screening 7.6 g/dL Hb / 4.2% HbF / 20.4% F cells (before monthly exchange transfusions); on-treatment 10.1-11.5 g/dL with transient drop to 8.6 g/dL post-hip-arthroplasty, 23.0-25.3% HbF, 80.4-86.8% F cells
  - P3 baseline 8.3 g/dL Hb / 1.4% HbF / 6.2% F cells; on-treatment months 4-6 = ~10.5 g/dL, 19.0-23.4% HbF, 69.7-85.6% F cells
- G. **Safety/off-target** — 279 potential off-target sites, 1% sensitivity at median 34,840× coverage (p. 825) ✓. Pan-Heme cancer panel v1.0, no abnormalities (p. 825) ✓. Bone marrow at 1 year: cellular marrow, balanced trilineage, normal myeloid-erythroid ratio, no dysplasia (p. 827) ✓.
- H. **Cohort framing** — As of March 27, 2023 data-cutoff: 16 consented, 3 received OTQ923, 4 partial dose manufactured but not infused, 9 ineligible/withdrawn/not started (p. 825) ✓.
- I. **Eligibility criteria** — Ages 18-40, confirmed SCD, plus ≥1 severity indicator (≥3 VOC OR ≥2 ACS in previous 2 years, recurrent priapism, history of stroke, long-term transfusions, or red-cell alloimmunization) (p. 823) ✓.
- J. **Conditioning and manufacturing** — Myeloablative busulfan PK-targeted to AUC 80-100 mg×hour/liter (p. 824) ✓. Plerixafor mobilization, cryopreserved apheresis product (p. 824) ✓. Cryopreserved-product framing repeated on p. 830 for "access in low-resource settings" ✓.
- K. **VOC/hemolysis post-infusion** — P1 (VOC + ACS at 17 mo, recurrent intermittent priapism, mild hemolysis, worsening osteonecrosis), P2 (VOC at 12 mo, mild hemolysis, persistent osteonecrosis), P3 (VOC at 9 mo after cutoff, mild hemolysis, persistent osteonecrosis) — confirmed against Table 1 (p. 826) and p. 827 narrative ✓. "Ongoing mild hemolysis" on p. 829 ✓.
- L. **Editorial bibliographic frontmatter mismatch** — Brief's body bibliographic block correctly states "*New England Journal of Medicine*. 2023;389(9):820-832. DOI: 10.1056/NEJMoa2215643." Only the YAML frontmatter `source_venue` and `source_doi` were wrong (the brief's own internal `## Bibliographic` section was right). The internal inconsistency between frontmatter and body is what triggered the autofix; resolved by editing the frontmatter to match the source PDF and the brief's own body.

**Notes on page citations near boundaries (±1 page tolerance per policy):**

- Brief's "(pp. 821-822, Fig. 1B)" for the ~5-kb deletion / HBG2-HBG1 fusion outcome — the figure (Fig. 1B) is on p. 822 and the descriptive figure legend with the "48.8 to 87.4% alleles" frequency lives on p. 823. Within ±1 page tolerance at the figure-legend boundary; left as-is.
- Brief's "(pp. 821-822)" for the mechanism paragraph in Trial-Status Reorganization — the 246-bp claim is on p. 821 and the 5-kb deletion / fusion claim spans pp. 821-823. Acceptable.

**Two findings autofixed** (frontmatter `source_venue` and `source_doi` corrected to match the source PDF and the brief's own internal bibliographic block). Both findings are unambiguous identifier errors. The brief is otherwise faithful to the source on the load-bearing Cas9-vs-Cas12a attribution, HBG1/HBG2 promoter target geometry (246 bp upstream, not the BCL11A binding site ~110 bp upstream used by reni-cel/risto-cel), OTQ923-vs-exa-cel mechanistic disambiguation, and all extracted clinical numerics. Flag flipped to `verified_by_human: true` per §3C authority (all findings were autofix-class identifier corrections with zero escalations).
