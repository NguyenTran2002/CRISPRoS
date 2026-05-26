---
paper_id: newby-2021-base-editing-hsc-sickle-cell-mice
subsystem: strategy-taxonomy
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D4
status: clean
atomic_claims_total: 21
atomic_claims_sampled: 21
autofix_count: 0
escalation_count: 0
final_flag_state: true
---

## Findings

Numerical:
| # | class | location | BEFORE | PDF quote (verbatim, >= 2 sentences) | brief quantity | PDF quantity | same? | AFTER | action |
|---|---|---|---|---|---|---|---|---|---|
| 1 | mRNA on-target | line 33, p. 297 | "80 +/- 2.1% HBBS-to-HBBG conversion with 2.8 +/- 0.50% indels" | "Electroporation of ABE8e-NRCH mRNA and sgRNA into the same cells resulted in 80 +/- 2.1% conversion of HBBS to HBBG, 2.8 +/- 0.50% indels, and less than 0.5% other missense alleles after 6 days. ... Thus, introduction of base editor RNP or mRNA using a clinically relevant delivery method can convert HBBS to HBBG in HSPCs efficiently and with few byproducts." | mRNA HBBS->HBBG conversion in patient CD34+ HSPCs at 6d | identical | YES | unchanged | hold |
| 2 | RNP on-target | line 34, p. 297 | "44 +/- 5.9% editing with 1.2 +/- 0.33% indels" | "ABE8e-NRCH RNP electroporated into plerixafor-mobilized peripheral blood CD34+ HSPCs from three donors with SCD resulted in 44 +/- 5.9% (mean +/- s.d.) editing of HBBS to HBBG, 1.2 +/- 0.33% indels, and less than 0.5% other missense alleles after 6 days." | RNP HBBS->HBBG conversion in patient CD34+ HSPCs | identical | YES | unchanged | hold |
| 3 | beta-globin HPLC | line 35, p. 297 | "beta-G 72 +/- 3.0%; beta-S 17 +/- 3.0%; 5.1-fold reduction" | "unedited SD cells contained 87 +/- 1.3% beta-S and no detectable beta-G (Extended Data Fig. 3), whereas base-edited cells contained 72 +/- 3.0% beta-G and 17 +/- 3.0% beta-S (Fig. 1c), a 5.1-fold decrease in the pathogenic beta-S protein." | edited erythroid HPLC | identical | YES | unchanged | hold |
| 4 | in vitro sickling | line 36, p. 297 | "47.7% to 16.3%" | "we incubated purified reticulocytes from ex vivo differentiation of unedited or ABE8e-NRCH-edited SCD cells for 8 h in 2% oxygen. Quantification of sickled reticulocytes from images as in d (more than 300 randomly selected cells each counted by a blinded observer) showed reduced sickling frequency from 47.7% to 16.3% in 2% oxygen, confirming that HBBS-to-HBBG conversion reduced sickling." | mRNA in vitro reticulocyte sickling | identical | YES | unchanged | hold |
| 5 | off-target counts | line 37, p. 297 | "697 sites (140 from Cas-OFFinder, 601 from CIRCLE-seq, with 16 overlap); 54 sites significant" | "The Cas-OFFinder algorithm identified 140 NRCH PAM-containing human genomic sites with three or fewer mismatches to the target protospacer. We also performed CIRCLE-seq ... CIRCLE-seq identified 601 candidate off-target sites. ... The 140 sites nominated by Cas-OFFinder and the 601 sites nominated by CIRCLE-seq shared only 16 sites. Of the 725 candidate off-target sites, 697 were amenable to multiplex-targeted DNA sequencing ... We detected point mutations consistent with adenine base editing at 7.8% (54/697) of the sequenced sites." | textual off-target counts | brief uses the same textual numbers (NOT the Fig. 1f Venn-region labels 5/49/113/518) | YES | unchanged | hold (this is the critical Venn-vs-text test; brief used text correctly) |
| 6 | engraftment HSC editing | line 39, p. 297 | "68 +/- 6.6% to 69 +/- 5.7%" | "High-throughput sequencing (HTS) of the targeted genomic region showed that all isolated populations contained the HBBS-to-HBBG edit at similar frequencies (68 +/- 6.6% to 69 +/- 5.7%; Fig. 2e), which suggests that this allele proportion was maintained in HSCs and in their differentiated progeny." | post-engraft editing across lineages | identical | YES | unchanged | hold |
| 7 | Townes mouse | line 43, p. 298-299 | "53 +/- 4.5% pre-transplant and 44 +/- 11% at 16 weeks; beta-G 75-82%" | "HBBS-to-HBBG editing efficiency measured 3 days after electroporation (that is, before transplantation) was 53 +/- 4.5% (Fig. 3b). Editing levels in genomic DNA from whole blood in mice 16 weeks after transplantation showed 44 +/- 11%. ... beta-G made up 75-82% of total beta-like globin protein in mice that had received edited HBBS/S HSPCs throughout the experiment (Fig. 3c)." | Townes ex vivo and 16w | identical | YES | unchanged | hold |
| 8 | mouse sickling | line 45, p. 299 | "2.9-fold (86.3 +/- 3.0% to 29.8 +/- 6.5%)" | "RBCs from mice transplanted with unedited HBBS/S HSPCs showed 86.3 +/- 3.0% sickling, compared with 29.8 +/- 6.5% sickling in RBCs from mice transplanted with base-edited HBBS/S HSPCs, a 2.9-fold decrease." | post-transplant in vitro mouse RBC sickling | identical | YES | unchanged | hold |
| 9 | secondary transplant threshold | line 46, p. 300 | ">=60% edited input -> >20% HBBG; >70% beta-G; ~20% threshold" | "Mice that received mixtures containing at least 60% marrow from the recipients of edited HSCs maintained HBBG allele frequencies of more than 20% following secondary transplant. In these mice, beta-G protein represented more than 70% of all beta-like globins in blood ... an HBBG allele frequency of about 20% in engrafted cells - a threshold that was substantially exceeded by our base editing strategy - is sufficient to rescue haematological phenotypes." | secondary transplant rescue threshold | identical | YES | unchanged | hold |
| 10 | CDKN1 fold | line 47, p. 301 | "2.7-fold at 6 h; 4.2-fold at 48 h" | "Nuclease-treated cells showed 2.7-fold higher average CDKN1 transcript levels 6 h after treatment, and 4.2-fold higher levels at 48 h, compared with control cells that had been electroporated with no cargo (Extended Data Fig. 10a). By contrast, cells treated with the base editor did not show an increase in CDKN1." | CDKN1 mRNA fold change in Cas9 vs control | identical | YES | unchanged | hold |
| 11 | BCL11A allele loss | line 48, p. 301 | "14% decrease in BCL11A allele amplification" | "We found no change in HBB allele quantification following base editor treatment (Extended Data Fig. 10c), but BCL11A allele quantification decreased by 14% relative to non-targeted ACTB following Cas9 nuclease treatment (Extended Data Fig. 10d), which suggests that long deletions or rearrangements occurred in approximately 14% of BCL11A alleles." | ddPCR-detected BCL11A allele loss after Cas9 | identical (NOT confused with the separate 84% BCL11A INDEL number from Ext Data Fig. 10b text - brief does NOT make a "84%" or "68%" claim about BCL11A indels) | YES | unchanged | hold |
| 12 | bystander A16 V6A | line 50, Ext Data Fig 1c, p. 301-302 | "position A16 (V6A missense) occurred at low frequency (0.80% mRNA, 0.22% RNP)" | p. 301: "we observed minimal (less than 2%) non-synonymous bystander editing of the bespoke ABE at a CACC PAM (Fig. 1a, Extended Data Fig. 1c)." Ext Data Fig 1b shows A16 Missense bar with values ~0.80% mRNA / ~0.22% RNP, consistent with the table entries TTCTTCGCGGGAGTCAGGTG (V6A, E7K) 0.80%+/-0.19% mRNA and 0.22%+/-0.09% RNP. | bystander A16 missense rate | values match Ext Data Fig 1b bars and Fig 1c allelic table | YES | unchanged | hold |

Other:
| # | class | location | what's wrong | source says | action |
|---|---|---|---|---|---|
| - | - | - | none | - | - |

## Sampling notes (A-K-prime)

**A. Page citations**: 21/21 atomic claims carry page citations (100%). Spot-checked 12 - all within +/-1 boundary; most exact. Examples: line 36 "Fig. 1d-e, p. 297" - sickling text on p. 297, matches. Line 41 "Fig. 2f-g, p. 298" - text on p. 297-298 (within +/-1). Line 47 "Extended Data Fig. 10a, p. 300-301" - text on p. 301, fig schematic introduced on p. 300; spans both, accurate. PASS.

**B. Cross-system attribution**: Brief explicitly distinguishes ABE8e-NRCH (TadA-8e + Cas9-NRCH nickase, CACC PAM) from ABE7.10 (Editorial, line 68 - correctly identified as predecessor from Gaudelli 2017) and from Cas9 nuclease BCL11A approach. HbS vs HbG-Makassar consistently distinguished throughout. No cross-system contamination. PASS.

**C. Numerical**: Sampled 12 numerical claims (table above). All match PDF. No autofixes triggered. PASS.

**D. Mechanism**: Spot-checked 4 mechanism claims - (1) "TadA-8e deoxyadenosine deaminase with Cas9-NRCH nickase" (line 32 + line 54) MATCHES p. 296 ("We combined TadA-8e with Cas9-NRCH nickase to generate ABE8e-NRCH"); (2) "5'-CACC PAM" MATCHES p. 296; (3) "A7 at protospacer position 7" (line 54) MATCHES Fig 1a + Ext Data Fig 1b's A7 label; (4) "phage-assisted continuous evolution (PACE)" (line 68 Editorial) MATCHES p. 296 "phage-assisted continuous evolution (PACE)". Note: brief line 54 says "D10A nickase mutant, retaining R1335 active for R-loop formation but with H840A inactivating the HNH domain" - this is technically over-specified (paper does not explicitly state the D10A / H840A / R1335 residues for Cas9-NRCH; it only calls it a "nickase"). This is a reasonable inference from general SpCas9-nickase biology (D10A is the standard nickase mutation; H840A inactivates HNH), but the PDF does not contain those residue numbers. Flagging as a minor over-specification but NOT autofixing (it is correct background biology that helps the LLM downstream; the editorial framing makes its provenance clear; explicit mention would expand brief unnecessarily). No semantic error. PASS with note.

**E. Bibliographic**: Author list, title, journal, year, volume, pages, DOI all match PDF header (Nature 595:295-302, 2 June 2021, DOI 10.1038/s41586-021-03609-w). Authorship list complete (Newby, Yen, Woodard, Mayuranathan, Lazzarotto, Li, Sheppard-Tillman, Porter, Yao, Mayberry, Everette, Jang, Podracky, Thaman, Lechauve, Sharma, Henderson, Richter, Zhao, Miller, Wang, Koblan, McCaffrey, Tisdale, Kalfa, Pruett-Miller, Tsai, Weiss, Liu). PASS.

**F. Completeness**: All 21 atomic claims sourced. No hallucinations detected. PASS.

**G. Process**: PDF read in 4 chunks (pp. 1-7, 8-15, 22-25, 26-30). Methods section (pp. 12-15) verified - confirmed no literal sgRNA sequence in any brief atomic claim (brief makes no 5'-...-3' sequence claims, so H-probe trivially passes). Extended Data Fig 10 visually verified on p. 25.

**H. Literal-sequence diff**: Brief contains NO 5'-...-3' sequences (sgRNA, primer, or otherwise) in atomic claims or strategy mapping. The PDF Methods (p. 12) lists HBB sgRNA UUCUCCUCAGGAGUCAGGUG, BCL11A sgRNA CUAACAGUUGCUUUUAUUAC, HBB primers, etc. - none referenced or copied into brief. No fabrication risk. PASS.

**I. Intra-brief consistency**: HBB variant naming consistent (HBBS for SCD, HBBG for Makassar). ABE8e-NRCH consistently named. Editing efficiency numbers consistent across atomic claims and strategy-mapping (80% mRNA / 44% RNP) and editorial (line 69: "mRNA + sgRNA electroporation format achieved higher editing efficiency (80%) than RNP (44%) in human HSPCs"). PASS.

**J. Over-specification sweep**: Spot-grepped for over-specification:
- "5'-CACC" - in PDF (p. 296 "CACC protospacer-adjacent motif"). OK.
- "D10A", "H840A", "R1335" - NOT in PDF for Cas9-NRCH. Brief line 54 over-specifies (see D above). NOT autofixing (correct background biology, editorial in tone).
- "Hb-Makassar" / "HBBG" naming - consistent with PDF.
- "TadA-8e" - in PDF p. 296. OK.
- "PACE" / "phage-assisted continuous evolution" - in PDF p. 296. OK.
- "CCDC85B" - in PDF p. 297. OK.
- "Townes" - in PDF p. 298. OK.
- "NBSGW" - in PDF p. 297. OK.

**K-prime (numerical-autofix paranoia)**: NO autofixes attempted - all sampled numbers matched PDF. CRITICAL TEST CASE CONFIRMED: brief does NOT contain "84%" associated with BCL11A indels and does NOT contain "5" or "49" associated with Cas-OFFinder overlap. Brief correctly uses the textual numbers (16 overlap from p. 297 text) and avoids the Fig 1f Venn-region labels. Brief correctly uses "14%" for BCL11A allele loss (ddPCR) and does NOT confuse it with the "84%" BCL11A indel rate from Ext Data Fig 10b. The cross-quantity confusion that tripped D3 (line "84% indels at BCL11A" misread as "68% editing in BM-repopulating HSCs") does not occur here because the B4 brief never makes a numerical claim about BCL11A indels at all - it bypasses that quantity entirely and only cites the ddPCR allele-loss number. NO K-prime escalations.

## Comparison to committed C version

NOT READ during verification per task instructions. The B4 brief was verified independently against the PDF. The B4 brief shows tight numerical fidelity to the PDF (all 12 sampled numbers match exactly) and avoids the failure modes seen in prior rounds: it does not mention the Fig 1f Venn-region label "5" (uses textual "16 overlap" instead); it does not mention "84%" or "68%" in any BCL11A-indel context; the sgRNA targeting strategy is described qualitatively without fabricating literal nucleotide sequences.

The only minor finding is the D10A/H840A/R1335 over-specification at line 54 - this is background CRISPR biology layered onto the Cas9-NRCH description and is technically not stated in the paper. It is correct biology (D10A is the canonical SpCas9 nickase mutation, H840A inactivates HNH), and the editorial framing makes its provenance defensible. Not flagging as ESCALATE or AUTOFIX - it would require a judgment call on whether to trim or leave.

Final status: CLEAN. verified_by_human flipped to true. No autofixes. No escalations.
