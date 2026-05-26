---
paper_id: komor-2016-programmable-base-editing
subsystem: strategy-taxonomy
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D4
status: clean
atomic_claims_total: 15
atomic_claims_sampled: 15
autofix_count: 0
escalation_count: 0
final_flag_state: true
---

## Findings

Numerical: 12 numerical checks performed, all MATCH PDF. No autofixes proposed; no Probe K-prime triggered.

| # | class | location | BEFORE | PDF quote (≥2 sentences) | brief quantity | PDF quantity | same? | AFTER | action |
|---|---|---|---|---|---|---|---|---|---|
| 1 | numerical | line 36 (BE1 cell efficiency) | "0.8%–7.7% C→T editing efficiency, a 5- to 36-fold decrease" | p. 421: "Although C to T editing in cells was observed for all cases, the efficiency of base editing was 0.8% to 7.7% of total DNA sequences, a large 5- to 36-fold decrease in efficiency compared to that of in vitro (Fig. 3b and Extended Data Fig. 4)." | BE1 HEK293T C→T at 6 loci | BE1 HEK293T C→T at 6 loci | yes | (unchanged) | none |
| 2 | numerical | line 38 (BE2 ~20% / ≤0.1%) | "up to ~20% of total DNA sequences and maintains indel frequencies ≤0.1%" | p. 421: "Editing efficiencies in human cells were on average threefold higher with BE2 than BE1, resulting in gene conversion efficiencies of up to 20% of total DNA sequenced (Fig. 3b). Importantly, BE1 and BE2 resulted in indel formation rates ≤ 0.1% (Fig. 3c and Extended Data Table 1)..." | BE2 human cells max efficiency + indel rate | BE2 human cells max efficiency + indel rate | yes | (unchanged) | none |
| 3 | numerical | line 40 (BE3 37% / 1.1% avg) | "up to 37% C→T conversion in HEK293T cells with indel frequencies averaging 1.1% across six loci" | p. 422: "Nicking the non-edited strand augmented base editing efficiency in human cells treated with BE3 by an additional two- to sixfold relative to BE2, resulting in up to 37% of total DNA sequences containing the targeted C→T conversion (Fig. 3b). Importantly, only a small frequency of indels, averaging 1.1% for the six tested loci, was observed from BE3 treatment (Fig. 3c and Extended Data Table 1)." | BE3 HEK293T max efficiency + avg indels across 6 loci | same | yes | (unchanged) | none |
| 4 | numerical | line 41 (Cas9+HDR + ratios) | "~0.5% C→T correction... ~4.3% indels; >1,000 / 23 / 0.17 ratios" | p. 422: "In contrast, when we treated cells with wild-type Cas9, sgRNA to target each of three loci, and a 200 nt ssDNA donor template to mediate HDR, we observed C→T conversion efficiencies averaging only 0.5%, with much higher indel formation averaging 4.3% (Fig. 3c). The ratio of allele conversion to NHEJ outcomes averaged > 1,000 for BE2, 23 for BE3, and 0.17 for wild-type Cas9 (Fig. 3c)." | Cas9+HDR avg correction + avg indel + conversion:NHEJ ratios | same | yes | (unchanged) | none |
| 5 | numerical | line 42 (APOE4 58–75%, 4.6–6.1% indels) | "58–75% of total DNA reads in immortalized mouse astrocytes with 4.6–6.1% indels" | p. 422–423: "We observed conversion of Arg158 to Cys158 in 58–75% of total DNA sequencing reads (Fig. 4a and Extended Data Fig. 8a)... We observed 4.6–6.1% indels at the targeted locus following BE3 treatment." | APOE4 BE3 conversion + indels in astrocytes | same | yes | (unchanged) | none |
| 6 | numerical | line 43 (TP53 Y163C 3.3–7.6% / ≤0.7%) | "3.3–7.6% of nucleofected HCC1954 human breast cancer cells with ≤0.7% indels" | p. 423: "We observed correction of the Tyr163Cys mutation in 3.3–7.6% of nucleofected HCC1954 cells (Fig. 4b, Extended Data Fig. 8b, and Supplementary Table 7), with ≤ 0.7% indel formation." | TP53 Y163C correction efficiency + indels | same | yes | (unchanged) | none |
| 7 | numerical | line 44 (off-target 16/34, 17/34, 12 dCas9 sites) | "34 known Cas9 off-target sites... 16–17 sites depending on editor generation... no off-target editing... at 12 known dCas9 binding-only sites" | p. 422: "we sequenced the top 34 known Cas9 off-target sites in humans, and the top 12 known dCas9 off-target binding sites for the six genomic loci... We observed detectable off-target base editing at a subset of known Cas9 off-target sites (16/34 for BE1 and BE2; and 17/34 for BE3), but no detectable base editing at the known dCas9 off-target sites." | off-target counts + dCas9 binding-site count | same | yes | (unchanged) | none |
| 8 | numerical | line 46 (ClinVar 300–900) | "300–900 clinically relevant human genetic diseases" | p. 423: "An additional 300–900 clinically known human genetic diseases that in principle are correctable by the base editors described in this work are shown in Extended Data Fig. 9 and Supplementary Table 8." | ClinVar count of correctable diseases | same | yes | (unchanged) | none |
| 9 | numerical | line 35 (processivity >93%) | ">93% of edited strands contain more than one C→U conversion" | ED Fig. 3 caption: "Shown are the percent of total reads for the most frequent nine sequences observed. The vast majority of edited strands (>93%) have more than one C converted to T." | BE1 processivity multi-C fraction | same | yes | (unchanged) | none |
| 10 | numerical | line 33 (5-nt window, positions 4–8) | "approximately 5 nt, typically protospacer positions 4–8 counting from the PAM-distal end" | p. 420: "The 16-residue XTEN linker offered a promising balance between these two characteristics, with an efficient deamination window of approximately 5 nt, typically from positions 4 to 8 within the protospacer, counting from the end distal to the protospacer-adjacent motif (PAM) as position 1." | activity window size + positions | same | yes | (unchanged) | none |
| 11 | numerical | line 32 (XTEN 16-aa) | "16-amino-acid XTEN linker" | p. 420: "The 16-residue XTEN linker offered a promising balance..." | XTEN linker length | same (residue ≡ amino acid) | yes | (unchanged) | none |
| 12 | numerical | line 32 (dCas9 D10A/H840A) | "dCas9, D10A/H840A" | p. 420: "Catalytically dead Cas9 (dCas9), which contains Asp10Ala and His840Ala mutations that inactivate its nuclease activity..." | dCas9 mutation pair | same | yes | (unchanged) | none |

Other:
| # | class | location | what's wrong | source says | action |
|---|---|---|---|---|---|
| 1 | page-cite (ED figs) | lines 35, 36, 38, 44, 45, 46 | ED Fig. 3/4/6/7/9 cited at p. 425–428 — these online-only Extended Data displays carry no printed journal page numbers | ED figures appear in the PDF after p. 424 references but lack printed page numbers | accepted per v3.1 policy (CLAUDE.md notes ±1-page error at boundaries; ED-fig pseudo-paging is a known limitation, downstream impact nil) |
| 2 | Probe I (BE3 mutation consistency) | lines 32, 39, 50 | scanned all mentions: BE1 = dCas9 D10A/H840A (line 32); BE3 = APOBEC1–XTEN–dCas9(A840H)–UGI (line 39 — matches PDF verbatim); strategy section says "Cas9 nickase mutation (H840A→H, retaining D10A)" (line 50) — semantically correct (H840A reverted to H, D10A retained); no occurrence of erroneous "H840A nickase" or "H840H" anywhere in brief | n/a — consistent | none |
| 3 | Probe J (over-spec sweep) | none found | no spurious cell-line, dose, or assay specifics not in the PDF | n/a | none |
| 4 | bibliographic | line 28 | authors, year, journal, vol, pages, DOI | p. 420 + p. 424 confirm all | none |
| 5 | mechanism | lines 38, 39, 41 | APOBEC1 N-terminus, UGI C-terminus, A840H restoration creating non-edited-strand nickase, MMR bias toward T:A | all consistent with PDF p. 420–422 prose + Fig. 3a schematic | none |

## Sampling notes (A–K-prime)

- **A (page-cite coverage):** 15/15 atomic claims carry a (Fig/Section, p. N) citation = 100% (≥60% threshold cleared).
- **B (cross-system attribution):** BE1/BE2/BE3 chain correct; APOBEC1 N-term placement vs C-term loss confirmed (p. 420 — "amino terminus, but not the carboxy terminus"); 16-aa XTEN linker confirmed; A840H restoration creating BE3 nickase confirmed verbatim (p. 422). No misattribution between generations.
- **C (numerical):** 12 distinct numerical sample checks; all MATCH (table above). Probe K-prime not triggered — no autofix proposed.
- **D (mechanism):** 4 mechanism samples: ssDNA R-loop exposure for APOBEC1 substrate (p. 420); UGI blocks UDG-initiated BER reversion (p. 421); A840H restoration nicks non-edited G-strand, biasing MMR (p. 422); processivity of APOBEC1 within 5-nt window yields multi-C conversions (p. 421 + ED Fig. 3). All MATCH.
- **E (bibliographic):** Komor AC, Kim YB, Packer MS, Zuris JA, Liu DR. 2016. Nature 533:420–424. DOI 10.1038/nature17946 — confirmed against p. 420 title page + p. 424 acknowledgements/references panel.
- **F (completeness/hallucination):** No fabricated quantities. APOE3r shorthand "(Cys158)" on line 42 is a fair compression of "Arg112 and Cys158" — the target residue being converted is Cys158, so anchoring the variant by Cys158 is correct. APOE4 "three target Cs in window" assertion in strategy section matches the PDF (C5 + 3rd-position-of-codon-158 + 1st-position-of-Leu159 silent edits per p. 422 prose).
- **G (process):** Read brief, then PDF pp. 1–17 in three chunks. Probe K-prime paranoia exercised on every numerical claim — full sentence quoted, quantity-identified, match confirmed before deciding "no change".
- **H (literal-sequence diff):** No verbatim DNA/protein sequence reproductions in the brief that require diff against PDF beyond the dCas9 D10A/H840A and dCas9(A840H) mutation strings — both verified above.
- **I (intra-brief BE3 consistency):** PASS. Every BE3 mention is internally consistent. No occurrence of "H840A nickase" (wrong — that's dCas9), no "H840H" (nonsensical). The (A840H) parenthetical and the "H840A→H" prose render the same fact.
- **J (over-specification sweep):** PASS. No fabricated specifics.
- **K-prime (numerical autofix paranoia):** Not invoked — no autofix proposed.

## Comparison to committed C version

Both D4 and committed C are factually clean against the PDF. Notable D4 inclusions: explicit `dCas9(A840H)` notation (verbatim from p. 422), explicit Cas9+HDR APOE4 figures (0.1–0.3% / 26–40% indels), explicit average-44%-across-6-of-7-loci in-vitro figure. Strategy section's `(H840A→H, retaining D10A)` is unconventional but semantically equivalent to the standard A840H notation. No disagreements; D4 is at parity with the committed reference.
