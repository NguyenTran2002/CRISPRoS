---
brief: source-briefs/clinical-pipeline/lee-2023-verve-101-pcsk9-nhp-mouse.md
source_pdf: papers/clinical-pipeline/lee-2023-verve-101-pcsk9-nhp-mouse.pdf
subsystem: clinical-pipeline
verified_on: 2026-05-23
verifier_model: claude-opus-4-7-1m
verification_effort: high
outcome: clean
autofixes_applied: 0
escalations: 0
flag_flipped: false
---

## Findings

| # | Claim (truncated) | Brief page cite | Source location | Verdict | Action |
|---|---|---|---|---|---|
| 1 | ABE8.8m + gRNA targeting splice donor exon1/intron1, SpCas9 nickase, LNP | Methods, p. 244 | p. 244 Methods "Design Features" | OK | none |
| 2 | Liver editing 46±15.8% (0.75 mg/kg, n=4); 70±9.9% (1.5 mg/kg, n=22); vehicle 0.1%±0.08%; P<0.0001 / P=0.0002 between doses | Fig. 1, p. 245 | p. 245 Results + Fig. 1 on p. 245 | OK | none |
| 3 | TWA PCSK9 day 28-476: 67±10.2% (0.75) / 83±13.0% (1.5); P<0.0001 vs ctrl; P=0.10 between | Fig. 2, p. 245 | p. 246 text (Fig. 2 image on p. 247) | OK (±1 boundary) | none |
| 4 | TWA LDL-C day 28-476: 49±16.0% (0.75) / 69±10.7% (1.5); P=0.003 between | Fig. 2, p. 245 | p. 246 text (Fig. 2 image on p. 247) | OK (±1 boundary) | none |
| 5 | Day 365 LDL-C reduction: 50±15.3% (0.75) / 68±12.3% (1.5) | Fig. 2, p. 245 | p. 246 text | OK (±1 boundary) | none |
| 6 | Pearson r=0.71 (95% CI 0.45-0.86); 60/70/80/90% PCSK9 → 42/51/60/69% LDL-C | Fig. 3, p. 247 | p. 246 text (Fig. 3 image on p. 248) | OK (±1 boundary) | none |
| 7 | ALT: vehicle 172±60.4 U/L peak 6h; 0.75 mg/kg 157±30.6 at 48h; 1.5 mg/kg 572±246 at 48h; normalize by d14 | Fig. 4, p. 246 | p. 246 text | OK | none |
| 8 | AST: 510±207 vehicle / 646±209 (0.75) / 828±538 (1.5) at 6h; normalize by d7 | Fig. 4, p. 246 | p. 246 text | OK | none |
| 9 | 1-year necropsy n=12 (2 vehicle / 4 at 0.75 / 6 at 1.5); no findings | p. 246 | p. 246 text | OK | none |
| 10 | Extrahepatic 1y: adrenal 4.0%, spleen 4.5% (1.5 mg/kg, P<0.01); skin outlier 2.8% (0.75 mg/kg); muscle outlier 8.1% (1.5 mg/kg); pancreas/brain/gonads <1% | Fig. 5, p. 247 | p. 247 text | OK | none |
| 11 | Male germline NHP: n=6 treated / n=2 control, 68 mo; liver 79±3.1% at 3 mo; sperm 0.01±0.007% pre / 0.01±0.008% post; LOD 0.08% | Fig. 6, p. 248 | p. 248 text (Fig. 6 image on p. 250) | OK (±1 boundary) | none |
| 12 | Mouse F1: VERVE-101mu 0.1 mg/kg, F0 liver 55.5±12.1%; 0/436 offspring; 98.7% power for 1% rate; 95% CI upper 0.84% | Fig. 7, p. 250 | p. 248 text (Fig. 7 image on p. 251) | OK (±1 boundary on figure; text 2pp away but figure cite reasonable) | none |
| 13 | NCT05398029 heart-1 — open-label, single ascending dose, hFH+ASCVD+uncontrolled hyperchol | p. 250 | p. 250 Discussion | OK | none |
| 14 | Cross-system attribution: NHP numbers (cyno, n=36) vs murine (C57BL/6J, F1 study) kept disjoint | n/a | passim | OK | none |
| 15 | "Catalytically inactivated (nickase) to avoid double-strand breaks" — paper's own awkward phrasing ("catalytically inactivated so it can nick the unedited strand"); means inactivation of one nuclease domain creating nickase | Methods, p. 244 | p. 244 | OK (paraphrase faithful to paper) | none |

## Escalations

None.

## Sampling notes

- Sampled 15 atomic claims spanning Methods, NHP efficacy results, safety/labs, extrahepatic biodistribution, NHP male germline, mouse F1 progeny, and clinical trial reference. All numerical values, sample sizes, P-values, confidence intervals, and time points cross-verified to source.
- Per-species attribution checked: brief consistently labels NHP cohorts (n=10 vehicle / n=4 at 0.75 / n=22 at 1.5; n=2 ctrl / n=6 treated for male germline) and mouse cohorts (n=5 ctrl / n=90 VERVE-101mu F0; 26 vs 436 F1 pups) without bleed-through.
- Page citation pattern: brief tends to cite figure-anchored page for results that have both text (one page earlier) and figure (one page later). All citations fall within ±1 of either text page or figure image page — covered by the documented Kimi K2.6 boundary limitation per source-use-policy-v1.md §4.4. No >1-page errors detected.
- Frontmatter `extraction_llm_id: moonshotai/kimi-k2.6` differs in form from CLAUDE.md canonical `fireworks/kimi-k2p6` but is a metadata convention question, not a claim-accuracy issue, and matches identifiers used in sibling briefs in the corpus. Not in autofix scope.
- `verified_by_human` left as `false` because verifier is an LLM agent, not a human spot-verifier per §4.4. The flag-flip rule reserves `true` for human attestation; an autonomous-agent verification pass should not flip it.

## Outcome

CLEAN — no autofixes required, no escalations. Brief faithfully extracts the Lee 2023 *Circulation* preclinical efficacy/safety package for VERVE-101.
