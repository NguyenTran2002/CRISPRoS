---
brief: source-briefs/clinical-pipeline/longhurst-2024-ntla-2002-klkb1-hae.md
source_pdf: papers/clinical-pipeline/longhurst-2024-ntla-2002-klkb1-hae.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7
verifier_effort: high
verification_date: '2026-05-23'
outcome: autofixed
findings_count: 3
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Location | Class | Issue | Resolution |
|---|----------|-------|-------|------------|
| 1 | Frontmatter `source_doi` | Numerical / bibliographic error | DOI listed as `10.1056/NEJMoa2405453`; PDF p. 432 prints DOI `10.1056/NEJMoa2309149`. | Autofixed: replaced with correct DOI `10.1056/NEJMoa2309149`. |
| 2 | Frontmatter `source_authors[2]` | Numerical / bibliographic error | Third author listed as `Petersen J`; PDF abstract author block and full appendix list `R.S. Petersen` (initials R.S.). The body Bibliographic block already wrote `Petersen RS` correctly — frontmatter was inconsistent with itself. | Autofixed: changed `Petersen J` to `Petersen RS`. |
| 3 | Trial-Status Reorganization > "Disease-target and program disambiguation" paragraph | Hallucination / enrichment NOT in source | Editorial paragraph named "fitusiran" as the RNA-silencing comparator "targeting KLKB1 mRNA" and attributed the 60% kallikrein-reduction threshold to "prior fitusiran trials." This is factually wrong: fitusiran targets *SERPINC1 / antithrombin* mRNA for hemophilia; it does NOT target KLKB1. The source nowhere names fitusiran. The actual prekallikrein RNA-targeting comparator referenced in the source (refs 6–7: Cohn 2020 NEJM, Fijen 2022 NEJM) is donidalorsen, an antisense oligonucleotide targeting prekallikrein. The 60% threshold comes from these donidalorsen trials, not fitusiran. | Autofixed: rewrote the paragraph to reference the prekallikrein-targeting antisense program (donidalorsen, source refs 6–7) without naming the wrong drug. Preserved the substantive distinction NTLA-2002 vs. chronic RNA-targeting therapy and preserved the 60% dose-selection-threshold claim with its correct provenance. |

## Escalations

None.

## Sampling Notes

Verified atomic claims against source PDF (printed pp. 432–441, all 10 pages read in two 5-page chunks). Sample size: 21 atomic claims + 3 reorganization-section paragraphs + 4 editorial notes + frontmatter bibliographic block.

Spot-checked claims (all clean unless flagged above):

- A. **Patient counts / dose cohorts:** 3/4/3 at 25/50/75 mg (Table 1, p. 436) ✓; n=10 received, n=11 screened (p. 435) ✓.
- B. **Patient demographics:** median age 51 (26–73), 6/10 male, 6 type I / 4 type II, 9/10 prior LTP, 6/10 concomitant LTP (Table 1, p. 436) ✓.
- C. **Historical attack rate:** median 6 (range 3–54) attacks in 90-day pre-screening (p. 435 text + Table 1) ✓.
- D. **Primary safety endpoint (DLTs / SAEs / grade ≥3):** none (p. 435) ✓.
- E. **AE breakdown:** IRR 7/10 (70%), fatigue 6/10 (60%), one grade-2 IRR (back pain) caused infusion interruption, others grade 1 (Table 2 p. 437 + text p. 435) ✓.
- F. **Lab kinetics:** ALT/AST grade-1 elevations in 60% (two per dose), peak day 1–15, resolve within 8 weeks (p. 435) ✓; D-dimer transient dose-dependent, returns by day 4; no prolonged aPTT (p. 435) ✓.
- G. **Pharmacodynamic kallikrein reduction:** −67% / −84% / −95% across 25/50/75 mg cohorts (abstract p. 432 + p. 436 text + Fig. 1 p. 437) ✓. Brief cites "Fig. 1, p. 437"; the figure is on p. 437, the quantitative text on p. 436 — within ±1 boundary tolerance.
- H. **Follow-up durations:** 13.1 / 5.7 / 9.3 months (25 / 50 / 75 mg) (p. 435) ✓.
- I. **Primary observation period attack reductions:** −91% / −97% / −80% wk 1–16 (Table 3, p. 438) ✓; overall −95% / −93% (all attacks / on-demand-leading attacks) at latest assessment (p. 437 text + Table 3, p. 438) ✓.
- J. **Prophylaxis withdrawal:** 6 patients, withdrawn 2.6–5.4 months post-dose, none reported attacks afterward; median 0.0 (0.0–1.3) attacks/month after withdrawal vs 3.5 (0.0–7.2) baseline (pp. 437–438) ✓.
- K. **Immunogenicity:** anti-Cas9 antibodies in all patients (one pre-existing, attributed to environmental Cas9 exposure); anti-LNP antibodies in one patient (p. 435) ✓.
- L. **Preclinical off-target:** no concerning off-target editing at clinically relevant exposures (p. 435 + Supplementary) ✓.
- M. **Dose selection for phase 2:** 25 mg + 50 mg selected; 60% kallikrein-reduction threshold prespecified per ref 7 (p. 438) ✓.
- N. **Mechanism:** LNP encapsulating Cas9 mRNA + sgRNA with 20-nt KLKB1-targeting sequence; hepatocyte LDLR-mediated uptake; NHEJ indels disrupt prekallikrein production (p. 433) ✓.
- O. **Geographic sites:** New Zealand, Netherlands, United Kingdom (p. 433) ✓.
- P. **Fletcher factor / congenital prekallikrein deficiency comparison** in Discussion (p. 439) ✓.

Page-citation accuracy: 21/21 atomic claim citations land on the printed page given or within ±1 page boundary tolerance. The Fig. 1 citation (text p. 436 → Fig. 1 p. 437) and the prophylaxis-withdrawal narrative (spans p. 437–438) are both within the documented Kimi K2.6 boundary-anchoring tolerance per `docs/source-use-policy-v1.md §4.4`.

Cross-system attribution check: no variant-attribution risk in this brief — single program (NTLA-2002), single sponsor (Intellia), no ambiguity between drug candidates. The one cross-program editorial about VERVE-101/102 and YOLT-101 is correctly framed as disambiguation, not attribution.

Flag flipped to `verified_by_human: true` per §3C delegation: all three findings were autofix-class (bibliographic correction × 2, hallucination-removal × 1), all applied inline, zero escalations.
