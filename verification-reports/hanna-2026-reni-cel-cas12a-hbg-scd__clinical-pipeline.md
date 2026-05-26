---
brief_id: hanna-2026-reni-cel-cas12a-hbg-scd
subsystem: clinical-pipeline
source_pdf: papers/clinical-pipeline/hanna-2026-reni-cel-cas12a-hbg-scd.pdf
verifier_model: claude-opus-4-7-1m
verifier_effort: high
verification_date: '2026-05-23'
sample_size: 23
findings_count: 1
autofixed: 1
escalated: 0
flag_flipped: true
outcome: AUTOFIXED
---

## Findings

| # | Claim location | Issue class | Severity | Action | Notes |
|---|----------------|-------------|----------|--------|-------|
| 1 | Atomic Claims, "Last red-cell transfusion" line | Missing/incorrect inline citation (Table reference) | minor | autofixed | Brief cited "(Table 1, p. 1285)"; source text on p. 1284 cites Table S5 explicitly. Table 1 on p. 1285 does NOT include a last-red-cell-transfusion row (it lists demographics, baseline labs, mobilization/apheresis, busulfan/dose, engraftment medians, follow-up). Fixed to "(Table S5, p. 1284)". |

## Escalations

None.

## Sampling notes

Verified 23 atomic claims + 4 paragraphs of trial-status reorganization + 4 editorial notes against the full 11-page PDF (read in two chunks: pp. 1–6 and pp. 7–11).

**Spot-checks (verified clean against PDF):**

- A. **Cas12a vs Cas9 attribution** — Brief correctly attributes reni-cel to engineered AsCas12a nuclease (pp. 1282–1283, 1289). The brief's repeated emphasis that reni-cel is "NOT Cas9" is faithful to the source. Comparator framing — exa-cel uses Cas9 to disrupt the BCL11A erythroid enhancer; lovo-cel uses lentiviral introduction of an antisickling HBB variant; risto-cel uses an adenine base editor at the same HBG1/HBG2 BCL11A binding sites — all confirmed against p. 1282 and p. 1289.
- B. **HBG promoter target geometry** — "distal CCAAT box and BCL11A binding site ~110 bp upstream of transcriptional start site of HBG1 and HBG2" verbatim-equivalent to p. 1283 ("located approximately 110 bp upstream of the transcriptional start site of HBG1 and HBG2"). The brief's framing that this mimics HPFH rather than editing the BCL11A enhancer is consistent with p. 1282.
- C. **Editing percentages** — 77.2±7.2% at release in 31 infused drug products (3 patients got two lots); month-6 86.6±4.6% BM CD34+ (n=16) and 74.1±9.7% PBNCs (n=17); no off-target in six lots — all confirmed (p. 1285).
- D. **Hb/HbF/F-cell trajectories** — Total Hb 9.8±1.7 → 13.8±1.9 g/dL by month 6 (n=18); HbF 2.5±2.5% → 48.1±3.2% by month 4 (n=20); F cells 99.3±0.9% by month 6 (n=18) — confirmed (p. 1284). Fig 1A/1B citations to p. 1286 confirmed; figure spans 1286.
- E. **VOE outcomes** — Pre-infusion 4.6±2.6/year; 27/28 VOE-free post; the one patient with two severe VOEs had 21 severe VOEs pre-enrollment, COVID-19 with chest/hip/back pain on day 197, second VOE on day 262 — all confirmed (pp. 1285, 1287–1288, Fig 2).
- F. **Safety profile** — All 28 had ≥1 AE; 27 (96%) grade 3–4; 12 (43%) SAE (26 events); febrile neutropenia 11 (39%), stomatitis 11 (39%), mucosal inflammation 10 (36%); grade 4 ARDS day 11 onset, resolved by day 21, possibly related to reni-cel/busulfan; grade 3 eosinophilic gastroenteritis day 47, ongoing; grade 2 sinusoidal obstruction syndrome day 12, resolved with defibrotide within 13 days — all confirmed (pp. 1287, 1289 Table 2).
- G. **Discontinuation framing** — Termination December 2024 due to Editas reassessment of clinical development priorities (specifically transition to in vivo gene editing), not safety/efficacy — confirmed (p. 1282). 9 enrolled-but-untreated patients, 2 with insufficient CD34+ collection, 7 manufactured through expanded access — confirmed (p. 1283). Parallel β-thalassemia study reference (NEJM 2026;394:1292–301) confirmed as reference 43 (p. 1291).

**Notes on page citations near boundaries (±1 page tolerance per policy):**

- Brief's "(Fig. 1A, p. 1286)" and similar — Fig 1 spans p. 1286 with the description text starting on p. 1284. Citing the figure page is consistent across the brief and within policy.
- Editing-percentage text (claim 7) appears on p. 1285 right column running into p. 1286; brief cites p. 1286 (Fig 1C is on p. 1286). Within ±1 page tolerance; left as-is.

**One finding autofixed** (Table 1 → Table S5 and p. 1285 → p. 1284 for the last-red-cell-transfusion line). All other sampled claims passed; the brief is faithful to the source on the load-bearing Cas12a-vs-Cas9 attribution, HBG1/HBG2 promoter target geometry, and reni-cel-vs-risto-cel disambiguation. Flag flipped to `verified_by_human: true`.
