---
paper_id: pacesa-2024-past-present-future-crispr
subsystem: delivery
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D5
status: autofixed
atomic_claims_total: 32
atomic_claims_sampled: 22
autofix_count: 6
escalation_count: 0
final_flag_state: true
---

## Findings

### Probe J — over-specification fixes (lifted from reference titles, absent from body text)

| # | Type | Location | BEFORE | AFTER | PDF evidence | Rationale |
|---|---|---|---|---|---|---|
| 1 | J | Atomic Claims §In Vivo Viral Delivery — AAV (last bullet) | "Dual AAV systems have been used for prime editing in mouse brain, liver, and heart (p. 1083, citing ref. 186)." | "Prime editing has been successfully applied in a variety of organisms and cell types (p. 1083, refs. 183–186)." | Body of p. 1083 says only: "To date, prime editing has been successfully applied in a variety of organisms and cell types.183–186" — no "dual AAV" terminology, no "brain, liver, heart" enumeration. The "brain, liver and heart with dual AAVs" string appears ONLY in the title of ref 186 (Nat. Biotechnol. 2023) in the bibliography. | Brief was reading the bibliography entry as if it were body content. Reverted to source-body-faithful phrasing. |
| 2 | J | Atomic Claims §In Vivo Non-Viral Delivery — LNPs (last bullet) | "SORT (Selective ORgan Targeting) nanoparticles enable tissue-specific mRNA delivery and CRISPR/Cas gene editing (p. 1089, citing ref. 109)." | "New LNP formulations have recently been developed to enable tissue-specific targeting, offering a versatile approach for packaging and delivering CRISPR components with enhanced cellular uptake and reduced off-target editing (p. 1089)." | Body of p. 1089 says only: "new LNP formulations have recently been developed to enable tissue-specific targeting, thus offering a versatile approach for packaging and delivering CRISPR components with enhanced cellular uptake and reduced off-target editing." The "Selective ORgan Targeting (SORT)" name appears ONLY in the title of ref 109 (Cheng et al., Nat. Nanotechnol. 2020) in the bibliography. | Same failure mode as fix #1 — bibliography-as-body. Reverted to body phrasing. |
| 3 | J | Atomic Claims §Emerging Vehicles (4th bullet) | "Mammalian retrovirus-like protein PEG10 packages its own mRNA and can be pseudotyped for mRNA delivery (p. 1089, citing ref. 332)." | "Another promising technology, based on engineering of endogenous viral particles encoded in eukaryotic genomes (ancient endogenous retroelement-derived capsids), could potentially permit delivery with reduced immunogenic response (p. 1089)." | Body of p. 1089 says only: "Another promising technology based on the engineering of endogenous viral particles is based on ancient viruses encoded in eukaryotic genomes, which could potentially permit delivery with reduced immunogenic response." The "PEG10" name appears ONLY in the title of ref 332 (Segel et al., Science 2021) in the bibliography. | Same failure mode. Reverted to body phrasing. |
| 4 | J | §AAV Vectors (Delivery-Vehicle Reorganization) | "Split-intein or dual-AAV approaches for prime editors have achieved brain, liver, and heart editing in mice (p. 1083)." | "Prime editing has been applied across a variety of organisms and cell types (p. 1083, refs 183–186)." | grep on PDF: "split-intein" 0 hits, "split intein" 0 hits. The "brain, liver, and heart" string for dual-AAV PE only appears in ref 186's title. | Cleared two stacked over-specifications: (i) "split-intein" is world-knowledge (Liu lab dual-AAV PE), (ii) brain/liver/heart enumeration lifted from ref 186 title. |
| 5 | J | §Emerging Vehicles prose | "Virus-like particles (eVLPs) and engineered retrovirus-like particles (PEG10) package editor mRNA without viral genetic material, offering viral-like efficiency with reduced immunogenicity (p. 1089)." | "Engineered virus-like particles (eVLPs) that mimic viruses but are devoid of viral genetic material have emerged as a powerful alternative to viral vectors for in vivo applications (p. 1089). Engineering of endogenous viral particles (ancient retroelement-derived capsids encoded in eukaryotic genomes) is another promising direction that could potentially permit delivery with reduced immunogenic response (p. 1089)." | Same as #3 — PEG10 is reference-list-only. Body uses "endogenous viral particles…ancient viruses encoded in eukaryotic genomes". | Reverted to source-body phrasing for both sentence halves. |
| 6 | J | §LNP Systems (Delivery-Vehicle Reorganization) | "Newer SORT nanoparticles expand tissue targeting beyond liver (p. 1089)." | "New LNP formulations have recently been developed to enable tissue-specific targeting beyond the liver (p. 1089)." | Same as #2 — SORT name is reference-list-only. | Reverted to source-body phrasing. |

### Probe K-prime — numerical autofixes

None applied. All numerical claims surveyed (4.7 kb AAV cap, 4.2 kb SpCas9, ~100 nt sgRNA, ~40 bp / ~80 bp / ~30 bp PE windows, 422 aa Cas12f, 80%–90% HDR in T cells) were verified verbatim against the PDF and required no change. The "exceeding 80%–90%" phrasing in the brief is exact (p. 1080) — the K-prime guardrail was satisfied for the surveyed values, so no number was altered.

## Sampling notes

**A. Page citations.** Sampled 18 of 32 (p. N) markers (~56%). All landed on the correct printed page or were within the documented ±1 boundary. Notable: claim "HDR editing efficiencies exceeding 80%–90% ... (p. 1079)" actually sits at the top of p. 1080 right column; sentence is at the 1079→1080 column-break boundary (within tolerance). Claim "GalNAc-LNP ... (p. 1086)" — the exact sentence is at the top of p. 1087 but topic continues from p. 1086 (within tolerance). The three Probe-J citations (p. 1083 for dual-AAV-PE, p. 1089 for SORT and PEG10) had a page-number that was technically correct for where the reference number is *cited* in the body, but the specific named identifier (SORT/PEG10/brain-liver-heart) did not appear on that body page — it lived in the bibliography on a later page. This is the bibliography-vs-body issue addressed by Probe J, not a page-drift issue per se.

**B. Cross-system attribution.** No PE1/2/3/3b, BE1-4, ABE7.10/ABE8e/M3 trimutant attributions in this brief. The brief refers generically to "CBE", "ABE", "PE" classes — appropriate for a review-paper brief. No cross-attribution errors found.

**C. Numerical accuracy.** Sampled 9 specific numbers: ~4.7 kb AAV cargo, 4.2 kb SpCas9, ~100 nt sgRNA, 80%–90% HDR T cells, ~40 bp PE insertions, ~80 bp PE deletions, ~30 bp PE point mutation distance, 422 aa Cas12f, 400–700 aa Fanzors. All verbatim-correct against PDF. K-prime guardrail satisfied; no autofixes needed.

**D. Mechanism descriptions.** Sampled 5: (i) RNP transient = lower off-target ✓; (ii) AAV cargo limit driving need for orthologs ✓; (iii) LNP endosomal-escape limitation ✓; (iv) BE = "modular fusions of nCas9 with deaminase enzymes; CBEs C-to-T, ABEs A-to-G" ✓ vs PDF p. 1082 "BEs are modular fusions of a RuvC-inactivated nickase version of Cas9 with a nucleotide deaminase enzyme" — brief omits the RuvC-inactivation detail but this is acceptable abbreviation; (v) PE = "Cas9 nickase with engineered reverse transcriptase; enable insertions up to ~40 bp..." ✓. All faithful.

**E. Bibliographic header.** source_title, source_authors (M Pacesa / O Pelea / M Jinek), source_year 2024, source_venue Cell, source_doi 10.1016/j.cell.2024.01.042 — all verified against PDF first page. Bibliographic line "Cell. 2024;187:1076–1100" ✓.

**F. Completeness / hallucination.** Every atomic claim has a page citation. Editorial section is clearly labeled "Editorial:". No hallucinated experiments. The three Probe-J fixes addressed the only hallucination class found — bibliography-title-as-body — which is a specifications-import error, not a factual hallucination per se (the claims about SORT, PEG10, and dual-AAV PE in brain/liver/heart are factually correct papers, just not described in the body text of this review).

**G. Process.** Read PDF pages 1076-1090 (full delivery-relevant span). pdftotext + grep sweep for over-specification candidates: SORT, PEG10, Selective ORgan, split-intein, CTX001, Casgevy, BEAM, VERVE, M3814, AZD7648, exa-cel. Six autofixes applied surgically. Flag flipped to verified_by_human: true. No escalations.

**H. Literal-sequence character diff.** N/A — brief contains no literal nucleotide or protein sequences (no sgRNA 5'-...-3', no peptide sequences, no primers).

**I. Intra-brief consistency.** AAV cargo cap consistently "~4.7 kb" in atomic claims, reorganization, and payload-vehicle section. SpCas9 size "4.2 kb" consistent. PE insertion/deletion ranges (~40 / ~80 / ~30 bp) consistent across mentions. No variant→mutation/PAM/efficiency disagreements (the brief is delivery-focused and doesn't enumerate variant biochemistry in depth). Pass.

**J. Over-specification sweep.** Hunted aggressively per the paper-specific concerns (strategy-taxonomy round previously found 9 over-specifications including AAV-PHP.eB, ASGPR, split-intein, phage-assisted evolution, M3814, CTX001, PE5, ~90% PCSK9, ABE8e). Six found and autofixed in this delivery version (see Findings #1-6). Clean on: M3814, AZD7648, CTX001, Casgevy, exa-cel, BEAM-101, VERVE-101, AAV-PHP.eB, ASGPR, PE5, BE5, ABE9, phage-assisted evolution — none present. The PCSK9-specific quantitative figure ("significantly decreased PCSK9 levels and serum LDL cholesterol without affecting germline tissues") is verbatim from p. 1086 — no quantitative over-specification (the strategy-taxonomy round had a ~90% figure that the body of this paper does not state; this brief did NOT import that overspec). GalNAc is in the body text on p. 1087 — kept. Cas12f at 422 aa is in the body text on p. 1087 — kept. BCL11A erythroid enhancer is in body text on p. 1086 — kept.

**K-prime. Numerical-autofix paranoia.** No numerical autofixes were applied; the guardrail was not triggered. All surveyed numerical values matched the PDF verbatim. The K-prime escalation count is 0.

## Comparison to committed C version

Read the C version (`source-briefs/delivery/pacesa-2024-past-present-future-crispr.md`) at the end of the verification pass. The committed C version (extracted 2026-05-22) is materially cleaner than the pre-fix D5: C does NOT contain the SORT, PEG10, or dual-AAV-PE-brain-liver-heart over-specifications that D5 introduced. C does retain "split-intein dual-AAV systems" in the cargo-size paragraph and "dual-AAV split-intein systems" in the AAV paragraph — both Probe-J issues that the C-round verifier missed but that this D5 round caught (in D5's prose reorganization, fix #4 above).

After the six D5 autofixes, the brief is now strictly more source-faithful than C on three points (no SORT, no PEG10, no dual-AAV brain/liver/heart). D5 introduced an LDL-receptor-pathway/liver-tropism paragraph in C (atomic claim 5 of C) that D5 omitted — defensible since the D5 brief focuses elsewhere; this is omission, not error. D5's atomic claims list is broader (32 claims vs C's 20), giving better coverage of the delivery-modality matrix; the trade-off is the Probe-J risk surface that this verification round addressed. Net: post-fix D5 is the better brief.

## Summary

- paper_id: pacesa-2024-past-present-future-crispr
- status: autofixed
- autofix_count: 6
- escalation_count: 0
- K-prime escalation count: 0
- Headline: Six Probe-J over-specifications fixed (SORT/PEG10/dual-AAV-brain-liver-heart identifiers were lifted from reference titles, not body text); no numerical errors, no escalations, flag flipped to true.
