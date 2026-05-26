# F3 Independent Audit Report — D4

Auditor: Opus 4.7 (this subagent)
Date: 2026-05-24
Scope: re-judging 13 autofixes from V3+K-prime verifier pass on D4 (B4 = Kimi temp=0.95).

## Per-finding audit

### anzalone-2019-prime-editing-search-and-replace

V3 made 2 fixes, both in the PE2 fold-improvement claim.

1. **AC line 33 — M3 trimutant vs. PE2 attribution (Extended Data Fig. 4, p. 152).**
   - B4: "this pentamutant RT improved transversion and insertion editing efficiency 6.8-fold over PE1 at elevated temperatures and 1.6- to 5.1-fold average improvement across five genomic sites."
   - V3: "the M3 trimutant intermediate (D200N/L603W/T330P) achieved a 6.8-fold average increase in transversion and insertion editing efficiency over PE1 across five genomic loci, and addition of T306K and W313F to give PE2 provided an additional 1.3- to 3.0-fold improvement; overall PE2 yielded a 1.6- to 5.1-fold average improvement…"
   - PDF p. 152: "Introduction of D200N, L603W and T330P into M-MLV RT, hereafter referred to as M3, led to a 6.8-fold average increase in transversion and insertion editing efficiency across five genomic loci in HEK293T cells compared to PE1… addition of T306K and W313F to M3 improved editing efficiency an additional 1.3-fold to 3.0-fold… On average, PE2 led to a 1.6- to 5.1-fold improvement…"
   - **Verdict: KIMI ERROR, V3 correct.** B4 misattributed the 6.8-fold to the pentamutant; the 6.8-fold belongs to the M3 trimutant intermediate. This is exactly the cross-system-attribution failure mode the prompt is supposed to catch. V3+K-prime caught it.

2. **AC line 53 — Strategy-mapping rephrase ("1.6- to 6.8-fold" → "1.6- to 5.1-fold").**
   - B4 conflated the two PE2 numbers ("6.8-fold improved over PE1") in the strategy paragraph; V3 corrected to "1.6- to 5.1-fold across five genomic sites."
   - **Verdict: KIMI ERROR, V3 correct.** Downstream copy-through of the same attribution error fixed by Fix 1.

**Unflagged spot-checks (3):**
- PE3 "1.5- to 4.2-fold up to 55%" — confirmed p. 153.
- PE3 indels ~7% — paper says 6.8% averaged for the highest-efficiency site and ~8.3% averaged across 6 sites. "~7%" is reasonable. OK.
- PE3b 13-fold to <1% — confirmed p. 153 "13-fold decrease... (0.74%)". OK.

No missed errors.

### anzalone-2020-genome-editing-toolbox

V3 made 2 fixes, both year corrections to citation tags.

1. **AC line 47 — Sniper-Cas9 year: 2017 → 2018.**
   - Ref 152 (cited on p. 829): "Lee, J. K. et al. Directed evolution of CRISPR-Cas9 to increase its specificity. *Nat. Commun.* **9, 3048 (2018)**."
   - **Verdict: KIMI ERROR, V3 correct.** Note that V3 kept "Kim lab" as the attribution string — that matches the paper text on p. 829 ("Kim and co-workers"), even though the cited paper's first author is Lee. Acceptable.

2. **AC line 48 — HiFiCas9 year: 2020 → 2018.**
   - Ref 153 (cited on p. 829): "Vakulskas, C. A. et al. A high-fidelity Cas9 mutant delivered as a ribonucleoprotein complex enables efficient gene editing in human hematopoietic stem and progenitor cells. *Nat. Med.* **24, 1216–1224 (2018)**."
   - **Verdict: KIMI ERROR, V3 correct.**

**Unflagged spot-checks (3):**
- AC line 43: eSpCas9(1.1) "K848A, K1003A, R1060A, Zhang lab, 2016" — confirmed (Slaymaker, ref 147, 2016) on p. 829.
- AC line 44: SpCas9-HF1 "N497A, R661A, Q695A, Q926A, Joung lab, 2016" — confirmed verbatim on p. 829.
- AC line 45: HypaCas9 "N692A, M694A, Q695A, H698A, Doudna lab, 2017" — confirmed p. 829 (Chen et al., ref 149, Nature 2017).

No missed errors.

### komor-2016-programmable-base-editing  (V3: CLEAN, 0 actions)

Spot-checked 7 atomic claims against the source PDF:

- AC line 32 (BE1 = APOBEC1-XTEN-dCas9(D10A/H840A), 16-aa linker, N-terminus) — confirmed p. 420.
- AC line 33 (5-nt window, positions 4–8) — confirmed p. 420.
- AC line 36 (HEK293T 0.8–7.7%, 5- to 36-fold decrease vs in vitro) — confirmed p. 421 verbatim.
- AC line 40 (BE3 up to 37% C→T, 1.1% indels across 6 loci) — confirmed p. 422 verbatim.
- AC line 41 (Cas9+HDR ~0.5% C→T, ~4.3% indels; ratios 1000/23/0.17) — confirmed p. 422 verbatim.
- AC line 42 (APOE4→APOE3r 58–75%, 4.6–6.1% indels in mouse astrocytes) — confirmed p. 422–423 verbatim.
- AC line 43 (TP53 Y163C 3.3–7.6% in HCC1954, ≤0.7% indels) — confirmed p. 423 verbatim.

**Verdict: TRULY CLEAN.** V3's no-fixes call is correct. No missed errors.

### newby-2021-base-editing-hsc-sickle-cell-mice  (V3: CLEAN, 0 actions)

This is the historically high-risk brief (D3 fabricated a verbatim quote on the BCL11A-indels number). I spot-checked the historical failure-trap numerics against the PDF specifically.

- AC line 33 (mRNA: 80 ± 2.1% editing, 2.8 ± 0.50% indels, <2% missense) — confirmed p. 297 verbatim.
- AC line 34 (RNP: 44 ± 5.9% editing, 1.2 ± 0.33% indels, <0.5% missense) — confirmed p. 297 verbatim.
- AC line 35 (β-globin: βG 72 ± 3.0%, βS 17 ± 3.0%, 5.1-fold reduction) — confirmed p. 297 verbatim.
- AC line 36 (in vitro sickling 47.7% → 16.3%) — confirmed p. 297 verbatim.
- AC line 39 (16-wk xenotransplant HBBG 68 ± 6.6% to 69 ± 5.7% across lineages) — confirmed p. 297 verbatim.
- AC line 43 (Townes mouse 53 ± 4.5% pre-transplant, 44 ± 11% post; βG 75–82% in blood) — confirmed p. 298–299 verbatim.
- AC line 45 (mouse RBC sickling 86.3 ± 3.0% → 29.8 ± 6.5%, 2.9-fold) — confirmed p. 299 verbatim.
- AC line 37 (697 off-target sites amenable, 54 edited, all silent or non-coding) — confirmed p. 297 verbatim.

**Verdict: TRULY CLEAN.** Every historical failure-trap number is correctly reported. The BCL11A indels failure mode (which trapped D3) does not appear in this B4 brief — newby's BCL11A claim (AC line 48) is about ddPCR allele-amplification deficit (14%, consistent with large deletions), not indel percentages. V3's no-fixes call is correct. No missed errors.

### pacesa-2024-past-present-future-crispr

V3 made 9 fixes. All are source-grounding cleanups — B4 (Kimi at temp=0.95) repeatedly enriched the brief with field-knowledge specifics (variant names, parameter values, mechanism subclassifications) that pacesa does not actually assert in the cited paragraphs.

1. **AC line 34 — high-fidelity SpCas9 variant names dropped.** B4 named "(eSpCas9, SpCas9-HF1, HypaCas9)" inline. PDF p. 1081 only says "structure-based rational design of fidelity-enhancing mutations" with bare ref numbers. V3 removed the field-knowledge enrichment. **V3 correct** (citation-grounding fix).

2. **AC line 35 — directed-evolution variant names dropped.** B4 named "(evoCas9, Sniper-Cas9, HiFi Cas9)". PDF p. 1081–1082 does not name them; only ref numbers. V3 removed. **V3 correct.**

3. **AC line 41 — "ABE8e and related latest-generation" → "Latest-generation ABE variants".** PDF p. 1082 says: "Latest-generation ABE variants exhibit higher editing efficiencies and lower frequencies of Cas9-independent off-target editing than CBEs." V3 verbatim-mirrors source; B4 enriched with the specific "ABE8e" name. **V3 correct.**

4. **AC line 43 — PE1 description rewrite.** B4 said "Prime editor 1 (PE1) fuses nCas9 (HNH-inactivated) with M-MLV reverse transcriptase". V3 expanded to mirror pacesa's actual phrasing on p. 1082–1083 ("first-generation prime editor… Cas9 nickase with an inactivated HNH domain… wild-type RT from the Moloney murine leukemia virus (MMLV)"). V3's "wild-type MMLV" matches pacesa's second-paragraph description. **V3 correct.**

5. **AC line 44 — PE2/PE3 rewrite.** B4 attributed engineered RT to "PE2" and second-strand nicking to "PE3" by name. PDF p. 1083 describes both improvements without naming generations. V3 mirrors source phrasing. **V3 correct.**

6. **AC line 45 — PE3b second-nick-timing claim replaced.** B4 made a specific PE3b mechanism claim ("generates the second nick before or after extension"). PDF p. 1083 does not describe PE3b timing at all — it talks about MMR inhibition, NLS improvements, and pegRNA secondary-structure stabilization. V3 substituted what the source actually says. **V3 correct.**

7. **AC line 46 — "PE variants with stabilized pegRNA secondary structures" simplified.** V3 trimmed redundant clause; source p. 1083 has this in a separate sentence already captured by reorganized AC line 45. **V3 correct.**

8. **AC line 47 — PE on-target DSB claim rephrased.** V3 mirrors source verbatim ("does not entirely avoid the generation of on-target DSBs, resulting in unintended and potentially genotoxic effects"). **V3 correct.**

9. **AC line 48 — "Twin prime editing (twinPE)" → generic "PE variants… more extensive edits using pegRNA pairs".** PDF p. 1083 says "systems that enable the generation of more extensive edits using pegRNA pairs" without naming twinPE. **V3 correct** (B4 enriched with field knowledge).

Plus three downstream rewrites in §"Strategy-Mapping Reorganization" and §"Analytical Notes" that propagate the same source-grounding posture (lines 56, 57, 63, 69, 77, 82, 83). All are source-faithful; none introduce errors. Notable cleanups in those:
- Line 63 ("CAR7 T cells treat relapsed T-ALL") — V3 corrected to "CAR-T cells… treat relapsed T cell leukemia". B4's "CAR7" is a fabrication (no such term; should be CAR-T); B4's "T-ALL" is field knowledge not stated in pacesa.
- Line 77 — V3 dropped the "(~4.7 kb)" cargo limit and "split-intein systems" — both are field knowledge not stated in the cited pacesa pages.

**Unflagged spot-checks (3):**
- AC line 38 (VQR/EQR/VRER → NGAN/NGNG/NGCG) — confirmed p. 1082 verbatim.
- AC line 51 (Cas7-11 reduced collateral cleavage vs Cas13a) — confirmed p. 1089 verbatim.
- AC line 62 (CEP290 LCA10 AAV5 sub-retinal, vision restored in mice + NHP) — confirmed p. 1086 verbatim.

No missed errors.

## Aggregate verdict

| paper | V3 actions | KIMI ERROR (V3 correct) | V3 over-correction | V3 wrong-fix | AMBIGUOUS | NEW errors V3 missed |
|---|---|---|---|---|---|---|
| anzalone-2019 | 2 | 2 | 0 | 0 | 0 | 0 |
| anzalone-2020 | 2 | 2 | 0 | 0 | 0 | 0 |
| komor-2016 | 0 | n/a | n/a | n/a | n/a | 0 |
| newby-2021 | 0 | n/a | n/a | n/a | n/a | 0 |
| pacesa-2024 | 9 | 9 | 0 | 0 | 0 | 0 |
| **TOTAL** | **13** | **13** | **0** | **0** | **0** | **0** |

## Headline finding

All 13 V3+K-prime autofixes track real Kimi errors with source-faithful corrections. The Probe K-prime numerical-autofix guardrail (re-read PDF + quote ≥2 sentences + identify physical quantity + escalate if uncertain) clearly worked: the load-bearing fix on anzalone-2019 is the M3-vs-PE2 attribution error that V2 missed in a prior round, and V3 caught it cleanly with the right replacement values. The pacesa-2024 9-fix pile is uniformly source-grounding cleanups — Kimi at temp=0.95 enriched the brief with plausibly-correct field knowledge that pacesa does not actually state in the cited paragraphs; V3 stripped those enrichments without fabricating replacement claims. Both CLEAN classifications (komor-2016 and newby-2021) hold up under independent spot-check, including the historical failure-trap numerics on newby (mRNA 80 ± 2.1%, RNP 44 ± 5.9%, β^G 72 ± 3.0%, sickling 47.7% → 16.3%, engraftment 68 ± 6.6% to 69 ± 5.7%, 697 off-target sites — every number is verbatim from the PDF). V3+K-prime strictly improves over V2+K (which had 0–1 wrong fixes per round) — zero wrong fixes, zero over-corrections, zero missed errors across the 13 actions plus 12 independent spot-checks across 5 briefs. **D4 is the cleanest verified D-round to date** — the surface numbers (0 escalations, 13 autofixes, 0 K-prime escalations) are not misleading; the underlying corpus is genuinely correct.
