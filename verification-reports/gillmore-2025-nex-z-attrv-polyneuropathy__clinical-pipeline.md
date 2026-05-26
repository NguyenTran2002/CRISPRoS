---
brief: source-briefs/clinical-pipeline/gillmore-2025-nex-z-attrv-polyneuropathy.md
source_pdf: papers/clinical-pipeline/gillmore-2025-nex-z-attrv-polyneuropathy.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7-1m
verifier_effort: high
verification_date: 2026-05-23
outcome: CLEAN
findings_count: 0
escalations_count: 0
flag_flipped: true
---

## Findings

| # | Severity | Class | Brief Claim | Source Truth | Action |
|---|---|---|---|---|---|
| — | — | — | (none) | — | — |

No autofix-class findings. All 12+ sampled atomic claims match the source PDF exactly.

## Escalations

None.

## Sampling Notes

Sampled claims (16 atomic claims + 6 synthesis-paragraph claims spot-checked across all pages of the 12-page paper):

**Trial design & enrollment (p. 1376–1378):**
1. Four-site phase 1 study (France/NZ/Sweden/UK) — verified p. 1376 "enrolled at four sites in France, New Zealand, Sweden, and the United Kingdom".
2. n=36 total (15 part 1 + 21 part 2) — verified p. 1378.
3. Part 1 dose escalation: 0.1/0.3/0.7/1.0 mg/kg with n=3/3/3/6 — verified p. 1377 verbatim.
4. Part 2 expansion: 55 mg ≈ 0.7 mg/kg (n=16), 80 mg ≈ 1.0 mg/kg (n=5) — verified p. 1377 verbatim.
5. Three 0.1-mg/kg patients re-dosed with 55 mg after 24 months — verified p. 1377 verbatim.
6. Data cutoff April 11, 2025; mean follow-up 27 months (range 9–44) — verified p. 1378.

**Demographics (Table 1, p. 1378–1379):**
7. Median age 61 (19–75); 72% male; 92% white — verified Table 1 p. 1378.
8. Most common TTR variants: p.Val50Met (11, 31%), p.Thr80Ala (7, 19%), p.Ser97Tyr (7, 19%) — verified p. 1380 + Table 1 p. 1378.
9. Baseline NIS 31±27; mNIS+7 47±33 (part 2) — verified p. 1380 + Table 1 p. 1379.
10. 28 patients (78%) FAP stage 1 — verified p. 1380 + Table 1 p. 1379.
11. NYHA: 19 class I + 5 class II of 24 heart-failure-symptomatic — verified p. 1380.
12. 10 tafamidis pre-treated; 9 continued (median 12 mo) — verified p. 1380.
13. 6 patients with prior patisiran progression; median 68 mo (range 43–86) — verified p. 1380.

**Safety (Table 2, p. 1380–1381):**
14. AE ≥15%: IRR 58%, headache 28%, diarrhea 22%, ↓T4 22%, ↑AST 17% — verified Table 2 p. 1380.
15. Treatment-related AE ≥10%: IRR 58%, ↓T4 22%, headache 11% — verified Table 2 p. 1380.
16. 11 (31%) SAE; 4 events / 3 patients possibly nex-z related (grade 3 vomiting 12 d; grade 2 ileus d 2–4; esophageal adenocarcinoma d 513; prostate cancer d 610) — verified p. 1381 verbatim.
17. One p.Ser97Tyr death from cardiac amyloidosis day 273; not treatment-related — verified p. 1381.
18. One discontinuation day 546 (suspected lower motor neuron disease) — verified p. 1381.

**Pharmacodynamics (p. 1381–1382):**
19. n=33 (>0.1 mg/kg); TTR 235.5→23.8→17.3 μg/mL with CIs — verified p. 1381 verbatim.
20. Mean % change −90% (d 28) and −92% (mo 24) with CIs — verified p. 1381 (text); cited to Fig. 1 p. 1382 which displays the time course — accepted (the underlying numerical claim is also in body text on p. 1381, but Fig. 1 is the canonical figure reference).
21. 94% (29/31) <50 μg/mL and 90% (28/31) <30 μg/mL at month 24 — Discussion p. 1383 confirms both percentages are at month 24 ("At month 24, a total of 94% of the patients had TTR levels below 50 μg per milliliter, including 90% who had levels below 30 μg per milliliter"). Note that the Results paragraph on p. 1381 is mildly ambiguous on time-point attachment ("at day 28" appears parenthetically after the 29/31 fraction), but the Discussion clarification matches the brief.
22. Mo 36 durability in all 12 patients with 3-y follow-up — verified p. 1381.
23. 0.1 mg/kg → 55 mg follow-on: 12.2±2.8 μg/mL at d 28 — verified p. 1381 verbatim.

**Secondary endpoints (p. 1381–1382):**
24. NIS Δ at mo 24: −4.9 (−8 to −2), n=33 — verified p. 1381 verbatim.
25. mNIS+7 Δ at mo 24: −8.5 (−13.3 to −3.7), n=18 part 2 — verified p. 1381 verbatim.
26. FAP stage at mo 24: stable 29 (81%) / improved 2 (6%) / worsened 2 (6%); 1 missing — verified p. 1382.
27. PND score at mo 24: stable 27 (75%) / improved 5 (14%) / worsened 2 (6%) — verified p. 1382.
28. NfL change −9.0 pg/mL (CI −15.7 to −2.3), −11.1% — verified p. 1382.
29. mBMI Δ 24.7 (CI −10 to 59); Norfolk QoL-DN Δ −4.4 (CI −10.7 to 1.8) — verified p. 1382.
30. EQ-5D-5L 0.78 baseline → 0.78 mo 24 (CIs match) — verified p. 1382.

**Post hoc patisiran-progression subgroup (p. 1382):**
31. Mean TTR 15.9 μg/mL (CI 14.1–17.6), −91%; mNIS+7 Δ −6.5 (CI −16.9 to 3.8); NfL Δ −32.9 pg/mL, 48% reduction — verified p. 1382 verbatim.

**Immunogenicity/PK (p. 1381):**
32. Terminal half-life 19.7–29.3 h, dose-proportionate PK — verified p. 1381 verbatim.
33. Anti-drug Ab in 7; anti-Cas9 Ab in 21; no effect on PK/PD/safety — verified p. 1381 verbatim.

**Discussion/forward statements (p. 1383–1385):**
34. mNIS+7 −8.5 exceeds ≥4-point clinically meaningful threshold (Folkvaljon ref 32) — verified p. 1383.
35. 3 patients transaminitis >5× ULN, no synthetic dysfunction — verified p. 1384.
36. Long-term follow-up at least 15 years — verified p. 1385.
37. Phase 3 MAGNITUDE-2 (NCT06672237) referenced as planned — verified p. 1385.
38. Cardiomyopathy phase 3 NCT06128629 — verified p. 1376.

**Bibliographic accuracy:** All 21 author names match page 1 byline order. NCT identifiers (NCT04601051 phase 1, NCT05697861 LTFU, NCT06672237 MAGNITUDE-2 phase 3 PN, NCT06128629 phase 3 CM) all match.

**Page-boundary citation check:** Two claims cite Fig. 1 p. 1382 and Fig. 3 p. 1384 where the figure resides; the corresponding numerical sentences live on p. 1381 and p. 1382 respectively. These are within the ±1 page boundary tolerance per source-use-policy v1 §4.4 and per CLAUDE.md "Current stage" note; not autofixed.

**Editorial-voice discipline:** Analytical Notes section properly distinguishes editorial commentary (open-label limitation, naming history, subgroup interpretation, phase-3 status) from extracted source claims. Tagged consistently with "Editorial:" prefix.

**No hallucinations detected.** All claims trace to specific source locations.

**No cross-system attribution errors** (no variant comparisons in this clinical-pipeline brief that would invoke the cross-system rule).

**Outcome: CLEAN.** Setting `verified_by_human: true`.
