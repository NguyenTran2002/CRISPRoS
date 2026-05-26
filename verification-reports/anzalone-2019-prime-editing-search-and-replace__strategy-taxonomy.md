---
paper_id: anzalone-2019-prime-editing-search-and-replace
subsystem: strategy-taxonomy
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D4  # B4 at temp=0.95 + V3+K-prime prompt
status: autofixed
atomic_claims_total: 20
atomic_claims_sampled: 17
autofix_count: 2
escalation_count: 0
final_flag_state: true
---

## Findings

| # | class | location | what's wrong | source says | action |
|---|-------|----------|--------------|-------------|--------|
| 1 | cross-system attribution + numerical | Atomic Claim #4 (PE2 description) | Brief said "this pentamutant RT improved transversion and insertion editing efficiency 6.8-fold over PE1 at elevated temperatures and 1.6- to 5.1-fold average improvement across five genomic sites". The 6.8-fold belongs to the M3 trimutant (D200N/L603W/T330P), NOT to PE2 (pentamutant). | p. 152 verbatim: "Introduction of D200N, L603W and T330P into M-MLV RT, hereafter referred to as M3, led to a 6.8-fold average increase in transversion and insertion editing efficiency across five genomic loci in HEK293T cells compared to PE1 (Extended Data Fig. 4)." Then: "We tested additional RT mutations... addition of T306K and W313F to M3 improved editing efficiency an additional 1.3-fold to 3.0-fold for six transversion or insertion edits across five genomic sites (Extended Data Fig. 4)." And: "On average, PE2 led to a 1.6- to 5.1-fold improvement in the efficiency of prime editing point mutations over PE1." | Rewrote claim #4 to attribute 6.8-fold to M3 trimutant, the 1.3- to 3.0-fold delta to T306K+W313F addition (M3→PE2), and the 1.6- to 5.1-fold overall PE2 vs PE1 improvement. Removed the spurious "at elevated temperatures" qualifier (the 6.8 number is at standard HEK293T conditions, not specifically at elevated T). |
| 2 | cross-system attribution (internal-consistency) | Strategy-Mapping Reorganization, point-substitutions paragraph | Brief said "PE2 achieves modest efficiencies (1.6- to 6.8-fold improved over PE1)" — repeats the same M3 vs PE2 conflation as claim #4. | p. 152: PE2 over PE1 is "1.6- to 5.1-fold" per the dedicated sentence. The 6.8-fold belongs to M3. | Edited to "1.6- to 5.1-fold improved over PE1 across five genomic sites". Now consistent with the rewritten claim #4 and with the Analytical-Notes editorial that explicitly says "Do not conflate PE2 efficiency numbers with PE1 or M3 numbers". |

## Sampling notes (A–K-prime)

**A. Page citations** — Spot-checked ~15 of ~20 page markers against verbatim PDF text. All ±1 page or better. p. 149 abstract, p. 150 (pegRNA Fig 1b), p. 151 (PE1 0.7-5.5%, 0.2 ± 0.1%), p. 152 (M3, PE2, 6.8-fold, 1.6-5.1-fold), p. 153 (PE3 1.5-4.2-fold, 55%, 6.8% indels; PE3b 13-fold, 0.74%), p. 154 (33 ± 7.9%, 7.5 ± 1.8%; 1bp/3bp ins/del numbers; 52-78% deletions; combination 55%/6.4%), p. 155 (HBB E6V 44%/4.8%, 26-52%/2.8%, 58%/1.4%; HEXA 31%/0.8%, PE3b 33%/0.32%), p. 156 (PRNP 53%/1.7%; neurons 7.1%/0.58%; Cas9 31%; 270-fold; His6 65%, FLAG 18%, loxP 23%, 3.0-5.9% indels). Off-target Ext Data Fig 6h cited at p. 164 (extended data — plausible); textual statement of "3 of 16, only 1 >1%" verified on p. 154. All within tolerance.

**B. Cross-system attribution** — One error caught and fixed (the M3 vs PE2 6.8-fold attribution). Also verified: HBB E6V 44%/4.8% is INSTALLATION (T·A→A·T transversion creating the disease allele in WT HEK293T cells), 26-52% / 58% are CORRECTION (A·T→T·A back to WT) — brief correctly distinguishes both directions ("install" and "correction back to wild-type"). PE3 indels of 6.8% are for "sgRNA with the highest editing efficiency" specifically, not a global average — brief paraphrases as "averaged 6.8%" which is slightly loose but conveys the right magnitude. PE3 abstract range "20-50% with 1-10% indels" not directly quoted in brief; specific numbers used instead. PRNP G127V correctly attributed as protective (not pathogenic) variant.

**C. Numerical accuracy** — Sampled 12 numbers (PE1 efficiency/indels, M3 6.8-fold, PE2 1.6-5.1-fold, PE3 1.5-4.2-fold and 55% and 6.8%, PE3b 13-fold and 0.74%, 33 ± 7.9%, 7.5 ± 1.8%, 32 ± 9.8%, 39 ± 16%, 52-78%, 11 ± 4.8%, His6 65%, FLAG 18%, loxP 23%, 3.0-5.9% indels, HBB 44%/4.8%, 26-52%, 2.8 ± 0.70%, 58%/1.4%, HEXA 31%/0.8%, 33%/0.32%, PRNP 53%/1.7%, neurons 7.1%/0.58% vs Cas9 31%, 270-fold, 16/60/48/4.3% Cas9 off-target, 3/16 off-target). All match PDF verbatim except the M3/PE2 conflation noted in Findings #1.

**D. Mechanism** — pegRNA tri-element architecture (spacer/PBS/RT template); Cas9 H840A nickase fused to M-MLV RT; non-edited strand nicking biases mismatch repair toward edit; PE3b uses edit-specific second sgRNA. All accurate per Figs. 1, 3. RT template design rule (avoid 3'-terminal C due to G81 stacking) verified on p. 153 / Ext Data Fig 5.

**E. Bibliographic header** — Frontmatter: paper_id correct; authors AV/PB/JR match (truncated to three, real list goes Sousa, Koblan, Levy, Chen, Wilson, Newby, Raguram, Liu); year 2019, venue Nature, DOI 10.1038/s41586-019-1711-4, vol 576 pp 149-157 all correct. Bibliographic block has full author list omitted (just "et al.") — acceptable.

**F. Completeness** — All major paper findings covered (PE1/PE2/PE3/PE3b, 12 point mutation types, ins/del scope, epitope tags, 3 disease loci, neurons, off-target, ClinVar 89%, base editing comparison, HDR comparison). No fabricated content detected after the M3/PE2 fix. Brief does not include the ClinVar 89% claim in atomic claims (only mentions in Analytical Notes/Strategy section without verbatim claim) — this is a minor under-coverage relative to the C version, but not a fabrication.

**G. Process** — Read brief in full, then pp. 1-9 and 10-20 of PDF (covering main text pp. 149-157 + methods + Ext Data Figs 1-6). Applied K-prime quote-and-quantity check on the M3/PE2 fix: verified PDF p. 152 sentence-by-sentence to confirm the 6.8-fold is M3-vs-PE1 and the 1.6-5.1-fold is PE2-vs-PE1; quantity match confirmed before applying edit.

**H. Literal-sequence diff** — Brief contains no DNA/RNA sequences requiring character-diff (only conceptual descriptions like "D200N/L603W/T330P/T306K/W313F"). All RT mutation symbols verified against p. 152 and Ext Data Fig 4 panel a list.

**I. Intra-brief consistency** — One inconsistency caught by this probe and fixed: the Analytical-Notes editorial said "Do not conflate PE2 efficiency numbers with PE1 or M3 numbers" while claim #4 and the strategy-mapping section did exactly that. After the two edits, claim #4 + strategy-mapping paragraph + editorial all agree that PE2 vs PE1 is 1.6-5.1-fold and M3 vs PE1 is 6.8-fold. HBB E6V mentioned in three places (claim #11, strategy-mapping disease section, and editorial) — all consistent on install=44%/4.8%, correct=26-52%/58% with silent.

**J. Over-specification sweep** — No suspect identifiers detected. No model/cell-line names appear that aren't in the PDF (HEK293T, K562, U2OS, HeLa, mouse cortical neurons all match p. 154-156). DNMT1 and HEK3/EMX1/FANCF/RNF2/HEK4/VEGFA/RUNX1 loci all from the paper.

**K-prime (numerical-autofix paranoia)** — Applied to the one numerical autofix (M3 6.8-fold attribution). Followed all four steps: opened PDF p. 152 explicitly via Read(pages=1-9); located the verbatim two-sentence quote ("Introduction of D200N, L603W and T330P into M-MLV RT, hereafter referred to as M3, led to a 6.8-fold average increase in transversion and insertion editing efficiency across five genomic loci in HEK293T cells compared to PE1 (Extended Data Fig. 4)." and "On average, PE2 led to a 1.6- to 5.1-fold improvement in the efficiency of prime editing point mutations over PE1."); explicitly identified the quantities — brief's original "6.8-fold over PE1" referred to PE2 (pentamutant) editing efficiency vs PE1, but the PDF's 6.8-fold refers to M3 (trimutant) editing efficiency vs PE1; these are DIFFERENT physical quantities (different RT variants, same comparator); the correct PE2-vs-PE1 number is 1.6- to 5.1-fold from the dedicated PE2 sentence. The fix reassigns the 6.8 to M3 and keeps 1.6-5.1 for PE2, plus the 1.3-3.0-fold M3→PE2 delta. K-prime escalation count: 0 (the fix was applied, not blocked, because the source quote and quantity-mismatch were both confirmed verbatim).

## Comparison to committed C version

(Read C ONLY at end.)

C version (committed, verified_by_human=true, 18 atomic claims) and D4 (B4 + autofix, 20 atomic claims) agree on all core numerical claims for PE1/PE3/PE3b, HBB/HEXA/PRNP installations and corrections, off-target rates, neuron efficiency, and 270-fold ratio. C version's claim #4 says simply "PE2 contains an engineered M-MLV RT with five mutations (D200N, L603W, T330P, T306K, W313F); it improved editing efficiency 1.6- to 5.1-fold over PE1" — C deliberately omits the 6.8-fold number to avoid the exact attribution trap that D4 fell into and that this verification fixed. After the autofix, D4 claim #4 now adds richer detail (M3 trimutant intermediate explicitly named, the 1.3-3.0-fold M3→PE2 delta cited) while keeping the same PE2-vs-PE1 1.6-5.1-fold headline number. D4 has two additional atomic claims that C does not: the off-target Cas9-pegRNA-vs-Cas9-sgRNA 4.4-fold differential (D4 claim #17), and the recommended pegRNA design parameters (D4 claim #19) — both verified against pp. 152-154. C has slightly more cautious phrasing on the 89% ClinVar coverage; D4 only references it in the Analytical Notes. Both briefs land at verified_by_human=true after the D4 autofix.
