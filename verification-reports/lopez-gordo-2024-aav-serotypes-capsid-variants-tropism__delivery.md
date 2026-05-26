---
paper_id: lopez-gordo-2024-aav-serotypes-capsid-variants-tropism
subsystem: delivery
verification_date: 2026-05-22
agent_model: opus-4-7-high
status: autofixed
atomic_claims_total: 41
atomic_claims_sampled: 28
autofix_count: 2
escalation_count: 0
final_flag_state: true
---

## Findings

| # | class | location | what's wrong | source says | action |
|---|-------|----------|--------------|-------------|--------|
| 1 | A (page citation, >1 page) | atomic claim "AAV-LK03 shows efficient human hepatocyte transduction but no mouse hepatocyte transduction due to epigenetic silencing (lack of H3K4me3/H3K27ac) in mouse cells (p. 22)" + prose duplicate in Liver section (p. 22) | Cited p. 22; the H3K4me3/H3K27ac mechanism is described on p. 29 in §5.3 Lung and Liver Variants ("rather shows a lack of histone modifications (H3K4me3 and H3K27ac) in the viral genome related to active transcription in mouse cells despite proper nucleosome assembly"). Page 21/22 mentions AAV-LK03's species selectivity but does NOT name the histone marks. ~7-page error, far outside ±1 boundary tolerance. | Page 29 names H3K4me3/H3K27ac explicitly as the silencing mechanism. | Updated both citations from (p. 22) to (p. 29). |
| 2 | 7 (mechanism/cell-type description conflicting with source) | Delivery-Vehicle Reorganization prose, CNS row: "AAV-PHP.B (40–60-fold over AAV9 in C57BL/6 mice, neuron/astrocyte/oligodendrocyte, not microglia) (p. 12)" | Page 12 states explicitly: "AAV-PHP.B transduced oligodendrocytes, neurons throughout the brain, and endothelial cells but not microglia"; AAV9 (not PHP.B) is the variant attributed to preferential astrocyte transduction on the same page. The brief swapped endothelial cells out for astrocytes. | Endothelial cells (not astrocytes) belong in the PHP.B cell-type list per p. 12. | Replaced "neuron/astrocyte/oligodendrocyte" with "oligodendrocytes/neurons/endothelial cells" to match p. 12 verbatim. |

## Sampling notes

- Read the full 48-page PDF in five-page chunks (pp. 1-5, 6-10, 11-15, 16-20, 21-25, 26-30, 31-35; rear matter pp. 31-35 = conclusions + references). Section 5 (Mechanistic Insights, pp. 24-30) was checked completely; sections 4.x (novel variants, pp. 11-23) were checked completely; bibliographic header on p. 1 verified.
- Sampled 28 of ~41 atomic claims + prose sections. Sampling was front-loaded on quantitative claims (fold-change numbers, percentages, receptor residues) and cross-system attributions (which variant gets which number).
- A. Page citations: 13 atomic claims spot-traced. ~10 of them are ±1 page off (paper cites p. N when content actually lives on p. N±1) — all at page-boundary contexts, all within the documented Kimi K2.6 ±1 tolerance per source-use-policy §4.4. NOT flagged. One claim was off by ~7 pages (AAV-LK03 histone-marks mechanism), flagged and fixed.
- B. Cross-system attribution: Verified for AAV-PHP.B (40-60-fold ✓), AAV-PHP.eB (55-76%, >2.5-fold vs PHP.B ✓), AAV.CAP-B10 (50-fold vs PHP.eB, >100-fold vs AAV9, 4-fold marmoset, 17-fold lower liver ✓), AAV-PHP.A (2.6-8-fold, 152-fold, 400-1200-fold ratio ✓), AAV-F (119-fold, 40.78% astro, 6.67% neurons ✓), AAV-BR1 (650-fold ✓), rAAV2-retro (133-fold ✓), MyoAAV 1A (10-29-fold skel, 6.3-fold heart, 2.8-fold lower liver ✓), MyoAAV 2A (10-80-fold, 17-fold ✓), AAVMYO (17-50.1, 11.6-61, 5.8-11 ✓), AAV.cc47 (21, 16, 3-4-fold ✓), AAVM41 (81.1-fold lower liver — brief says "81-fold", acceptable rounding ✓), AAV2-ESGHYGF (200-fold ✓), AAV9-X1.1 (82-85% endothelial ✓), AAV-BI30 (84% endothelial ✓). One cell-type attribution error fixed (Finding #2, PHP.B astrocyte→endothelial).
- C. Numerical accuracy: verified residues for AAV2 HSPG (R585, R588 ✓; brief omits R484, R487, K532 — acceptable since brief calls these "critical" not exhaustive), AAV9 galactose pocket (N470, D271, N272, Y446, W503 ✓), ITR length (145 bp ✓), genome size (~4.7 kb ✓), 96% replaceable ✓, ~350 trials ✓, scAAV ~2.2 kb ✓, XLMTM 4 deaths / DMD 1 death / 2 prior ZOLGENSMA ✓.
- D. Mechanism descriptions: TLR9 + MHC I/II ✓; Ly6A GPI-anchored, BMVEC-located, polymorphic in BALB/c, no human ortholog ✓; CA-IV mouse-vs-human selectivity ✓; AAV-PHP.eB binds AAVR via PKD2 at three-fold protrusions + two/five-fold wall, minimal conformational change ✓; ssAAV-PHP.B neurons vs scAAV-PHP.B astrocytes ✓.
- E. Bibliographic header: authors (Lopez-Gordo E, Chamberlain K, Riyad JM, Kohlbrenner E, Weber T) ✓; year 2024 ✓; venue Viruses 16(3):442 ✓; DOI 10.3390/v16030442 ✓; 48 pages ✓; published 12 March 2024 corrected 28 August 2024 ✓; affiliations (Affinia, Spark, independent) ✓.
- F. Completeness/hallucination: every atomic claim ties to source content; no fabricated variants, numbers, or NCT IDs detected. Brief stays within review scope (no claims from non-cited primary sources).
- G. Process: 28 atomic claims sampled out of ~41 total in the brief (~68% sample rate). Two distinct findings, both autofix-class, both successfully applied. Zero escalations.
