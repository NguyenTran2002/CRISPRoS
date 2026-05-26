---
paper_id: hou-2021-lipid-nanoparticles-mrna-delivery
subsystem: delivery
verification_date: '2026-05-24'
agent_model: opus-4-7-high
verification_round: D5
status: autofixed
atomic_claims_total: 31
atomic_claims_sampled: 24
autofix_count: 3
escalation_count: 0
final_flag_state: true
---

## Findings table

### Non-numerical autofixes (Probe J / Probe F)

| # | Section | Location | Issue class | Before | After |
|---|---|---|---|---|---|
| 1 | Atomic Claim (RNA-LPX) | brief atomic-claim list | J: wrong attribution / hallucinated formulation mapping | "RNA-LPX (RNA-lipoplex) systemic cancer vaccine, using cationic liposome-mRNA, has been applied as mRNA-4157 (personalized neoantigen vaccine, phase II, NCT03897881) and FixVac (four non-mutated melanoma antigens, phase I, NCT02410733) (pp. 1088–1089)." | "FixVac, a systemic cancer vaccine based on the RNA-LPX (RNA-lipoplex) cationic liposome-mRNA formulation, encodes four non-mutated melanoma antigens (phase I, NCT02410733) (p. 1088)." |
| 2 | ### Cargo Capacity and Payload Composition | synthesis section | J: world-knowledge import (AAV size limit not from this paper) | "The LNP platform does not have a strict size limit like AAV (~4.7 kb), enabling delivery of large mRNA transcripts and even multiple mRNAs simultaneously (e.g., mRNA-2752 encoding three cytokines) (p. 1089)." | "The LNP platform also enables delivery of multiple mRNAs simultaneously (e.g., mRNA-2752 encoding three cytokines) (p. 1089)." |
| 3 | ### Safety and Immune Profile | synthesis section | J: over-specification ("HPLC" vs source's "chromatographic") | "mRNA modifications (m1ψ) and purification strategies (HPLC removal of dsRNA) are critical for reducing innate immune sensing by TLRs and RIG-I-like receptors (p. 1087)." | "mRNA modifications (m1ψ) and chromatographic purification (to remove dsRNA) are critical for reducing innate immune sensing by TLRs and RIG-I-like receptors (p. 1087)." |

### Probe K-prime (numerical autofixes)

None applied. The "4.7 kb" number in fix #2 is a removal of an unsourced AAV-comparison number, not a value swap; no PDF quantity is being changed.

## Sampling notes

**A. Page citations.** Sampled ~24 of 31 (p. N) markers across atomic claims and synthesis sections (~77%). Observed multiple 1-page boundary drifts (acceptable per Kimi K2.6 floor): DOTAP/MegaFectin claim cites p. 1080, actual p. 1078–1079 (1-2 page); MC3/Onpattro cites p. 1080, actual p. 1081 (1 page); BHEM-Cholesterol cites p. 1080, actual p. 1081 (1 page); DSPC/DOPE cites p. 1082, actual p. 1082 ✓; PEG2000-DMG cites p. 1083, actual p. 1084 (1 page); in utero claim cites p. 1085, actual p. 1086 (1 page). All within or at the ±1 page floor; no >1-page drifts requiring autofix.

**B. Cross-system attribution.** No CRISPR variant attribution claims (PE/BE/Cas9 variants) — this is an LNP review. Did identify one wrong-vehicle attribution: mRNA-4157 (Table 1 i.m., NOT described as RNA-LPX in this paper) was incorrectly grouped with FixVac under RNA-LPX. Per the methodology this is more of a Probe J / Probe F error class but the impact is analogous. Autofixed (fix #1).

**C. Numerical accuracy.** Sampled 10 numerical claims and verified verbatim against PDF: 1990 in vivo proof-of-concept (p. 1078 ✓); MRT5005 11.1/13.6/22.2% PPFEV1 at 16 mg day 8 (p. 1090 ✓); mRNA-1944 0.1/0.3/0.6 mg/kg → 2.0/7.9/10.2 µg/ml CHKV-IgG, 69-day half-life (p. 1088 ✓); DSPC ~54°C / DOPE ~30°C (p. 1082 ✓); 5% w/v sucrose/trehalose, 3 months in vivo (p. 1086 ✓); BNT162b2 storage −60° to −80°C → −15° to −25°C 2 weeks (p. 1086 ✓); mRNA-2752 22 patients, 6 stable disease, 1 with 52% reduction (p. 1089 ✓); FixVac >75% immune response after 8 immunizations, >35% regression with anti-PD1 (p. 1089 ✓); mRNA-1273 timeline 1 month / 2-5-6 months / 1 year EUA (p. 1087 ✓); MC3 / SM-102 / ALC-0315 component identities (p. 1081 ✓). All correct.

**D. Mechanism descriptions.** Sampled 4 mechanism claims: ionizable lipid pH-switchable protonation for endosomal escape ✓; DSPC cylindrical-lamellar vs DOPE conical-H(II)-inverted-hexagonal ✓; apolipoprotein E mediated hepatic uptake ✓; PEG-lipid accelerated blood clearance via anti-PEG antibodies ✓. All faithful to source.

**E. Bibliographic header.** Verified frontmatter: Hou X, Zaks T, Langer R, Dong Y ✓; year 2021 ✓; Nat Rev Mater ✓; DOI 10.1038/s41578-021-00358-0 ✓; bibliographic line "Nature Reviews Materials 6: 1078-1094" ✓ (PDF copyright page shows Vol 6, December 2021, pp. 1078-1094).

**F. Completeness / hallucination.** Every atomic claim has an inline (p. N) or (Table N) citation ✓. Analytical Notes are clearly labeled "Editorial:" ✓. One major hallucination caught: mRNA-4157 attribution to RNA-LPX (autofixed). One world-knowledge import caught: AAV ~4.7 kb size-limit comparison (autofixed). One over-specification caught: "HPLC" vs source's "chromatographic" (autofixed).

**G. Process.** Read PDF pages 1-17 (full paper, 17 pp.). Sampled 24/31 atomic claims directly against PDF. Applied 3 surgical Edits in-place. Flipped verified_by_human → true. 0 escalations.

**H. Literal-sequence character diff.** No literal nucleotide or protein sequences in brief. N/A.

**I. Intra-brief consistency.** Cross-checked variant mentions across atomic claims + synthesis sections: SM-102 = Lipid H (both mentions agree); ALC-0315 in BNT162b2 (consistent); MC3 = DLin-MC3-DMA (consistent); mRNA-2752 cytokines (OX40L + IL-23 + IL-36γ — three consistent mentions); MRT5005 = inhaled CFTR (consistent); NTLA-2001 = i.v. transthyretin (consistent). No internal disagreements.

**J. Over-specification sweep.** Grepped brief for plausibly-imported world knowledge:
- "4.7 kb" AAV size limit — NOT in this paper, autofixed (#2)
- "HPLC" — paper says "chromatographic", autofixed (#3)
- mRNA-4157 / RNA-LPX coupling — NOT in this paper, autofixed (#1)
- Other identifiers checked and confirmed in PDF: CTX001 (not present in brief), BEAM-101 (not present), VERVE-101 (not present), Casgevy (not present). Good — brief did not import Stage-3 clinical-pipeline codenames.
- All lipid names (DOTMA, DOTAP, DOPE, DSPC, BHEM-Cholesterol, DC-Cholesterol, L319, MC3, DLin-MC3-DMA, SM-102, ALC-0315, Lipid H, PEG2000-DMG, PEG2000-DSG, OF-Deg-Lin, OF-C4-Deg-Lin) verified present in PDF ✓.
- All NCT identifiers (NCT04601051, NCT03375047, NCT03829384, NCT03323398, NCT03739931, NCT02410733, NCT03897881) verified in Tables 1-2 ✓.

**K-prime. Numerical-autofix paranoia.** No numerical values were changed (only a removal in fix #2 of an off-paper AAV reference). K-prime 5-step protocol not triggered. Zero K-prime escalations.

## Comparison to committed C version

Read `source-briefs/delivery/hou-2021-lipid-nanoparticles-mrna-delivery.md` at end. Notable differences:

- **C version makes the same AAV ~4.7 kb error** (line 67: "The LNP platform does not have the strict size constraints of AAV (~4.7 kb)..."). The Kimi-temp-1.0 D5 brief inherited the identical world-knowledge import. This is a latent residual in the committed corpus that warrants escalation to the operator for a future C-corpus patch (out of scope for this verifier round, which only touches the scratch/ D5 brief).
- C version does NOT make the mRNA-4157 / RNA-LPX wrong-attribution error — C correctly omits mRNA-4157 from the RNA-LPX framing and just discusses mRNA-2416 / mRNA-2752 dosing schedules.
- C version does NOT use "HPLC" — uses "chromatographic" matching the source. D5 introduced the HPLC over-specification, autofixed back to source phrasing.
- C version has fewer atomic claims (24 vs 31) and is slightly more concise overall (1603 vs 1719 word count). Both pass coverage of the key Hou content.
- C version page citation accuracy is similar (multiple 1-page drifts present in both; e.g., C's "alteration of alkyl length... p. 1090" — actual p. 1091; D5's "barcoded nanoparticles... p. 1091" — actual p. 1091 ✓ better than C here).
- Net assessment: D5 is comparable-quality to C after the 3 autofixes; the inherited AAV claim is a corpus-wide latent issue, not a D5 regression vs C.
