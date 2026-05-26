---
schema_version: v1
paper_id: anzalone-2019-prime-editing-search-and-replace
subsystem: strategy-taxonomy
source_title: Search-and-replace genome editing without double-strand breaks or donor
  DNA
source_authors:
- Anzalone AV
- Randolph PB
- Davis JR
source_year: 2019
source_venue: Nature
source_doi: 10.1038/s41586-019-1711-4
license_tier: derivative_fair_use
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1592
source_page_count: 30
source_word_count_estimate: 9000
---

## Bibliographic

Anzalone AV, Randolph PB, Davis JR, et al. "Search-and-replace genome editing without double-strand breaks or donor DNA." *Nature*. 2019;576(7785):149-157. DOI: 10.1038/s41586-019-1711-4. Primary research article introducing prime editing as a new CRISPR modality.

## Atomic Claims

- Prime editing uses a catalytically impaired Cas9 nickase (H840A) fused to an engineered reverse transcriptase (RT), programmed by a prime editing guide RNA (pegRNA) that specifies both the target site and the desired edit (p. 149).
- The pegRNA contains three elements: a spacer sequence for target binding, a primer binding site (PBS) that hybridizes to the nicked DNA strand, and an RT template encoding the desired edit (Fig. 1b, p. 150).
- PE1 uses wild-type M-MLV RT fused to the C-terminus of Cas9(H840A) nickase; editing efficiencies for transversions at five genomic sites reached 0.7–5.5% with minimal indels averaging 0.2 ± 0.1% (Fig. 2a, p. 151).
- PE2 incorporates an engineered M-MLV RT with D200N, L603W, T330P, T306K, and W313F mutations; the M3 trimutant intermediate (D200N/L603W/T330P) achieved a 6.8-fold average increase in transversion and insertion editing efficiency over PE1 across five genomic loci, and addition of T306K and W313F to give PE2 provided an additional 1.3- to 3.0-fold improvement; overall PE2 yielded a 1.6- to 5.1-fold average improvement in prime editing point mutation efficiency over PE1 across five genomic sites (Fig. 2a, p. 152; Extended Data Fig. 4, p. 161).
- PE3 uses a second sgRNA to nick the non-edited (complementary) DNA strand, increasing editing efficiency 1.5- to 4.2-fold compared to PE2, with efficiencies up to 55% at some sites; indels averaged 6.8% (Fig. 3b, p. 153).
- PE3b uses an edit-specific sgRNA that mismatches the unedited allele, delaying nicking until after editing occurs; this reduced indels 13-fold compared to PE3 (to 0.74%) without sacrificing editing efficiency (Fig. 3c, p. 153).
- PE3 successfully performed all 12 types of point mutation (transitions and transversions) at HEK3 positions +1 to +8 with 33 ± 7.9% average efficiency and 7.5 ± 1.8% indels using 10-nt RT templates (Fig. 4a, p. 154).
- PE3 achieved targeted insertions of 1 bp (32 ± 9.8% efficiency) and 3 bp (39 ± 16% efficiency), and deletions of 1 bp (29 ± 14%) and 3 bp (32 ± 11%) at seven genomic loci (Fig. 4f, p. 154).
- PE3 mediated precise deletions of 5–80 bp at HEK3 with 52–78% efficiency and 11 ± 4.8% indels (Fig. 4g, p. 154).
- PE3 installed a His6 tag (18 bp) at 65% efficiency, a FLAG tag (24 bp) at 18% efficiency, and an extended loxP site (44 bp) at 23% efficiency in HEK293T cells, with 3.0–5.9% indels (Fig. 5g, p. 156).
- PE3 corrected the sickle cell disease HBB E6V mutation (A•T-to-T•A transversion) with 44% efficiency and 4.8% indels; correction of mutant HBB back to wild-type achieved 26–52% efficiency with 2.8 ± 0.7% indels, or 58% with 1.4% indels using a PAM-modifying silent mutation (Fig. 5a, p. 155).
- PE3 installed the Tay-Sachs disease HEXA1278+TATC 4-bp insertion with 31% efficiency and 0.8% indels; correction back to wild-type with PE3b achieved 33% efficiency and 0.32% indels (Fig. 5b, p. 155).
- PE3 installed the protective PRNP G127V transversion with 53% efficiency and 1.7% indels (Fig. 5c, p. 156).
- PE3 achieved 7.1% average prime editing in primary mouse cortical neurons (post-mitotic, terminally differentiated cells) with 0.58% indels, versus 31% indels for Cas9 nuclease in the same lentiviral delivery system (Fig. 5d, p. 156).
- PE3 editing-to-indel ratios were on average 270-fold higher than Cas9-initiated HDR for HBB E6V and PRNP G127V edits in HEK293T cells (p. 156).
- Off-target editing at 16 known Cas9 off-target sites (4 per 4 protospacers) was detectable at only 3 of 16 sites for PE2/PE3, with only 1 site showing >1% efficiency; Cas9 nuclease with sgRNAs edited these same off-target sites at 16 ± 16% to 60 ± 26% efficiency (Extended Data Fig. 6h, p. 164).
- Cas9 with pegRNAs (but without RT) edited off-target sites at 4.4-fold lower efficiency than Cas9 with sgRNAs, demonstrating that pegRNA structure alone contributes to specificity (Extended Data Fig. 6g, p. 164).
- RNA-seq analysis showed PE2 minimally perturbed the transcriptome relative to Cas9(H840A) nickase or catalytically dead PE2 (PE2-dRT) controls (Extended Data Fig. 8c-k, p. 166; p. 156).
- Recommended pegRNA design parameters: PBS length of ~13 nt (test 8–17 nt), RT template length of ~10–16 nt (test various lengths), and avoid C as the first nucleotide of the 3' extension to prevent disruption of sgRNA scaffold structure (p. 152-153).
- Non-edited strand nicking for PE3/PE3b is recommended ~50 bp from the pegRNA-induced nick, with PE3b preferred when the edit falls within a second protospacer (p. 153).

## Strategy-Mapping Reorganization

**Point substitutions (all 12 types: transitions and transversions):** Prime editing (PE2/PE3/PE3b) is the primary modality. The system uses Cas9(H840A) nickase fused to engineered M-MLV RT and a pegRNA encoding the desired base change in its RT template. PE2 achieves modest efficiencies (1.6- to 5.1-fold improved over PE1 across five genomic sites) with very low indels (~0.2–1%). PE3 adds a second nick on the non-edited strand to boost efficiency 1.5- to 4.2-fold (up to 55% at some sites) at the cost of higher indels (~7%). PE3b uses an edit-specific second sgRNA that mismatches the unedited allele, preserving PE3-like efficiency while reducing indels 13-fold to <1%. All 12 point mutation types were demonstrated at positions +1 to +8 from the nick site, with efficiencies generally highest for edits near the nick and declining with distance (though long-range edits to +33 were achieved with 34-nt RT templates at ~36% efficiency). For transitions specifically, base editors (BE4max, ABEmax) remain more efficient when the target lies within their editing window and bystander edits are acceptable; prime editing excels when bystander edits must be avoided or PAM positioning is suboptimal for base editors (Extended Data Fig. 6, p. 164).

**Small insertions (1–3 bp, up to 44 bp tested):** Prime editing installs insertions by encoding the additional sequence in the pegRNA RT template. Efficiencies range from ~15–65% depending on insertion length, with 1-bp insertions at ~32% and 3-bp at ~39% (Fig. 4f, p. 154). Longer insertions (18–44 bp) encoding epitope tags showed declining efficiency with length: His6 (18 bp) at 65%, FLAG (24 bp) at 18%, loxP (44 bp) at 23% (Fig. 5g, p. 156). This is scarless and DSB-free, contrasting with HDR which requires donor templates and generates high indel burdens. No other DSB-free modality achieves targeted insertions.

**Small deletions (1–80 bp):** Prime encoding deletions by omitting sequence from the RT template relative to the genomic target. Deletions of 1–3 bp achieved ~29–32% efficiency (Fig. 4f, p. 154). Remarkably, precise deletions of 5–80 bp at HEK3 reached 52–78% efficiency with ~11% indels (Fig. 4g, p. 154). This exceeds the typical scope of base editing (which does not delete) and avoids DSB-associated damage of nuclease-based approaches. The high efficiency for larger deletions likely reflects that removing PAM-proximal sequence prevents Cas9 re-binding, favoring edit retention.

**Combination edits (substitutions + indels simultaneously):** PE3 installed combinations such as insertion+deletion+point mutation at 55% average efficiency with 6.4% indels (Fig. 4h, p. 154). This versatility is unique to prime editing among DSB-free methods.

**Loss-of-function knockouts:** While not the focus of this paper, the PE3 system's ability to make precise deletions and insertions could generate frameshifts. However, standard CRISPR-Cas9 nuclease remains the simplest and most efficient approach for gene disruption via NHEJ-mediated indels. Prime editing's advantage is precision, not knockout efficiency.

**Expression-level modulation (not directly addressed):** Prime editing in this study does not target regulatory elements or epigenetic modification. The RT fusion lacks transcriptional activator/repressor domains; this is a DNA sequence editor, not an expression modulator.

**Cell-type and delivery considerations:** Prime editing was demonstrated in HEK293T (highest efficiency), K562, U2OS, HeLa (15–30% editing with favorable editing:indel ratios), and primary mouse cortical neurons (7.1% editing, 0.58% indels). Lentiviral delivery with split-intein PE2 was used for neurons, suggesting potential for in vivo applications. The editing:indel ratio advantage over HDR was maintained across all tested cell lines (Fig. 5e-f, p. 156).

## Analytical Notes

- Editorial: This paper is the canonical source for prime editing mechanism and the PE1→PE2→PE3→PE3b progression. It establishes the foundational pegRNA architecture (spacer-PBS-RT template) that defines the modality.
- Editorial: The PE2 versus PE3 versus PE3b distinction is critical for downstream strategy selection. PE2 for minimal indels with acceptable efficiency; PE3 for maximum efficiency when some indels are tolerable; PE3b for high efficiency with minimal indels when the edit permits design of an edit-specific second nick.
- Editorial: The comparison to base editing (Extended Data Fig. 6) is nuanced: base editors remain superior for simple transitions at single target cytosines/adenines within their editing windows, but prime editing becomes preferable for transversions, when bystander edits must be avoided, or when PAM positioning is unfavorable for base editors.
- Editorial: The comparison to HDR is decisive: prime editing achieves comparable or better editing efficiency with dramatically lower indels (270-fold better editing:indel ratio for some edits), without requiring exogenous donor DNA templates. This eliminates donor delivery challenges and template-mediated genotoxicity risks.
- Editorial: The 89% ClinVar coverage claim (p. 157) derives from the observation that 85–99% of pathogenic insertions, deletions, indels, and duplications in ClinVar are ≤30 bp (Extended Data Fig. 11, p. 169), which falls within prime editing's demonstrated scope. This is a theoretical upper bound, not an experimentally validated correction rate.
- Editorial: Off-target data (Extended Data Fig. 6h) shows prime editing's triple-hybridization requirement (spacer, PBS, and RT product complementarity) provides substantial specificity improvement over Cas9 nuclease, but genome-wide off-target assessment (e.g., GUIDE-seq, CIRCLE-seq) was not performed in this study.
- Editorial: The M-MLV RT engineering (D200N/L603W/T330P/T306K/W313F) in PE2 is specifically the pentamutant designated PE2; earlier variants (M3 = D200N/L603W/T330P) showed intermediate improvement. Do not conflate PE2 efficiency numbers with PE1 or M3 numbers.
