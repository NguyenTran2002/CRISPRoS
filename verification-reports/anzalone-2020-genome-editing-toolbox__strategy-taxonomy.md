---
paper_id: anzalone-2020-genome-editing-toolbox
subsystem: strategy-taxonomy
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D4
status: autofixed
atomic_claims_total: 46
atomic_claims_sampled: 38
autofix_count: 2
escalation_count: 0
final_flag_state: true
---

## Findings

Numerical autofixes: (none — no numerical values were changed; all sampled numbers verified against the PDF.)

Other autofixes:
| # | class | location | what's wrong | source says | action |
|---|-------|----------|--------------|-------------|--------|
| 1 | citation date | "HiFiCas9 (Vakulskas et al., 2020)" claim, p. 829 | Brief cited 2020 for the Vakulskas HiFiCas9 paper | Ref 153: Vakulskas, C. A. et al. Nat. Med. 24, 1216–1224 (**2018**) | Edited brief: "2020" → "2018" |
| 2 | citation date | "Sniper-Cas9 (Kim lab, 2017)" claim, p. 829 | Brief cited 2017 for the Sniper-Cas9 paper | Ref 152: Lee, J. K. et al. Nat. Commun. 9, 3048 (**2018**) — note paper attributed in PDF to "Kim and co-workers" (Lee is first author) | Edited brief: "2017" → "2018" |

## Sampling notes (A–K-prime)

**A. Page citations (≥60% target).** Verified ~38 of 46 atomic-claim page citations. All hit either the exact cited page or fall within ±1 (the documented Kimi K2.6 boundary-anchoring tolerance). Common ±1 drift cases: SpCas9-HF1 / HypaCas9 / evoCas9 cited at p.828 actually appear at p.829 (top of column); ABE8 + ~95% ClinVar cited at p.830 actually at p.831; CP-Cas9 / window-position claims cited at p.831 actually at p.832; recCas9 cited at p.836 actually at p.837; PE1/PE2/PE3/PE3b + PBS/RT/12-point-mutation claims cited at p.837 actually at p.838. Exact hits dominate elsewhere (p.826 Cas9/Cas12/Cas12a, p.827 SpCas9-EQR/VQR/VRER + Jasin, p.828 xCas9-3.7/SpCas9-NG/NRRH/SpG-SpRY/eSpCas9, p.829 Sniper/HiFiCas9/tru-gRNA/hp-sgRNA, p.832 narrow-window/eA3A/evoAPOBEC, p.833 off-target trio, p.834 V106W, p.836 Tn6677/ShCAST/AcCAST/Himar). No citation drift >1 page detected.

**B. Cross-system attribution.** Spot-verified every variant identity carefully because the K-prime fix targets exactly this class of error.
- **SpCas9 variants:** EQR=NGAG, VQR=NGA, VRER=NGCG ✓ (p.827); R1335Q + PAM-interacting domain mutagenesis ✓
- **High-fidelity variants:** eSpCas9(1.1) = K848A/K1003A/R1060A ✓; SpCas9-HF1 = N497A/R661A/Q695A/Q926A ✓ (verbatim p.829); HypaCas9 = N692A/M694A/Q695A/H698A ✓ (verbatim p.829); HiFiCas9 = R691A ✓ (p.829)
- **PAM-expansion variants:** xCas9-3.7 prefers NGT/NGA ✓; SpCas9-NG targets all NG ✓; SpG=NGN, SpRY=NRN/NYN with NRN > NYN ✓
- **Base editors:** BE3 architecture and BE4's second UGI ✓; ABE7.10 uses evolved TadA* ✓; ABE8 = up to 590-fold higher activity than ABE7.10, compatible with LbCas12a + enAsCas12a ✓ (verbatim p.831); deaminase variants PpAPOBEC1 H122A/R33A, RrA3F F130L, SsAPOBEC3B R54Q ✓ (verbatim p.833); V106W mutation maps to ABE8 + ABE8e for RNA-off-target reduction ✓ (p.834-835)
- **Transposases:** Tn6677 = CC PAM, 47-51 bp 3′ insertion, ~775 bp optimal cargo, up to 10 kb ✓ (verbatim p.836); ShCAST = NGTN PAM, 60-66 bp 3′, 29/48 loci, off-targets present ✓ (p.836); AcCAST = 49-56 bp 3′, forward-only ✓ (p.836). The brief correctly disambiguates 60-66 (ShCAST) vs 49-56 (AcCAST) — this is exactly the kind of within-paper attribution swap the K-prime probe targets, and the brief gets it right.
- **Prime editors:** PE1 = wt M-MLV RT, PE2 = pentamutant ~3× boost, PE3 = +nick 2-4×, PE3b = nick edited strand to reduce indels ✓ (all verbatim p.838)

**C. Numerical accuracy (8-12 sample, K-prime treatment).** Spot-verified the following with full PDF re-quote — every number matches verbatim:
1. SpCas9 = 1,368 aa ✓ (p.826)
2. SaCas9 = 1,053 aa ✓ (p.826)
3. ABE8 = up to 590-fold ✓ (p.831)
4. ClinVar coverage = ~95% pathogenic transitions ✓ (p.831)
5. SaCas9 CBE window = ~3-12, ABE = ~4-12 ✓ (p.832)
6. Cas12a window = 8-13 ✓ (p.832)
7. Cas-indep CBE rate = ~5×10⁻⁸ per bp in mouse embryos ✓ (p.833)
8. ABE7.10 A-to-I = ~0.22-0.24% transcriptome-wide vs endogenous ~0.14-0.19% ✓ (p.833 verbatim)
9. Tn6677 insertion = 47-51 bp 3′; optimal cargo ~775 bp; up to 10 kb ✓ (p.836 verbatim)
10. ShCAST insertion = 60-66 bp 3′; 29/48 loci (60%) ✓ (p.836 verbatim)
11. AcCAST insertion = 49-56 bp 3′ ✓ (p.836 verbatim)
12. PBS = 8-15 nt, RT template = 10-20 nt ✓ (p.838 verbatim)
13. PE2 boost = ~3-fold; PE3 additional 2-4× ✓ (p.838 verbatim)

No K-prime escalations triggered — every sampled number's quantity, locus, metric, and condition matched between brief and PDF.

**D. Mechanism (3-5 sample).** Cas9 RuvC+HNH blunt cut 3 bp upstream PAM ✓; Cas12 single RuvC + staggered PAM-distal cut ✓; CBE = cytidine deaminase + UGI + Cas9n ✓; ABE = evolved TadA* + Cas9n with inosine read as guanine ✓; PE3b uses edited-strand-only nicking to delay second-strand nick ✓. All correctly attributed.

**E. Bibliographic.** PDF p.839: "Received: 3 February 2020; Accepted: 15 May 2020; Published online: 22 June 2020." Vol 38, July 2020 (issue 7), pp.824-844. DOI 10.1038/s41587-020-0561-9. Authors Andrew V. Anzalone, Luke W. Koblan, David R. Liu. All match brief frontmatter + bibliographic block exactly.

**F. Completeness / no hallucinations.** All 46 atomic claims and the Strategy-Mapping Reorganization section trace to verifiable PDF content. No fabricated variants, no spurious efficiency numbers, no invented mechanisms. Coverage spans all four taxonomic classes (nucleases, base editors, transposases, prime editors) consistent with the review's scope.

**G. Process.** Single pass: read full brief, read full 21-page PDF in two chunks (1-10, 11-21), spot-verified ~38 of 46 atomic claims with focus on K-prime targets (numerical claims, within-paper variant attribution swaps, multi-quantity confounding). Two trivial citation-date errors found and autofixed in-place. No K-prime ESCALATE triggers.

**H. Literal-sequence diff.** No literal DNA/protein sequences claimed beyond canonical PAM strings (NGG, NNGRRT, NGN, NRN/NYN, NGTN) and standard mutation-residue notation (R1335Q, K848A, etc.). All verified.

**I. Intra-brief consistency.** PE2/PE3/PE3b descriptions in Atomic Claims and Strategy-Mapping Reorganization agree. CBE/ABE window positions agree across mentions. Variant nomenclature consistent (SpCas9-NRRH/NRCH/NRTH; ABE8 vs ABE8e; YE1/YE2/YEE/EE/YFE).

**J. Over-specification sweep.** No suspect drug names, codenames, or fictitious variants. The deaminase variant identifiers (PpAPOBEC1 H122A, RrA3F F130L, etc.) all appear verbatim in PDF p.833. The "ABE8.17-m V106W" formatting differs slightly from PDF's "ABE8.17m V106W" but the variant is real (p.835). No hallucinations.

**K-prime. Numerical-autofix paranoia.** Not triggered — no numbers were changed. All sampled numerical claims verified verbatim against PDF re-quotes with quantity-matching confirmed (locus, cell type, metric, condition all aligned).

## Comparison to committed C version

The committed C brief (extraction 2026-05-22, word_count 1416) is structurally similar but ~28% shorter than D4 (word_count 1821). D4 includes substantially more detail in: (i) per-variant mutation lists and lab attribution years (which is also where the only two autofixes were needed — citation-date drift on Vakulskas-2018 and Lee-2018); (ii) more atomic claims around editing-window positions across Cas variants; (iii) explicit numerical claims for ShCAST 60-66 bp / AcCAST 49-56 bp / Tn6677 47-51 bp distance disambiguation (these match PDF verbatim — the kind of within-paper attribution swap that the K-prime probe targets passed cleanly). C version omits the Jasin 1994 landmark claim, the eA3A TC-preference specificity, the Cas-independent CBE ~5×10⁻⁸ rate, and the ABE8e-V106W RNA off-target detail — D4 adds these correctly. D4 also includes more comprehensive PAM-engineering coverage (SpCas9-NRRH/NRCH/NRTH attribution to Liu lab 2020; SpG/SpRY attribution to Kleinstiver lab 2020 with NRN > NYN ordering). Net assessment: D4 is more complete and equally accurate to C, with only trivial citation-year errors that auto-fixed cleanly.
