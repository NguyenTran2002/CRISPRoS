---
schema_version: v1
paper_id: komor-2016-programmable-base-editing
subsystem: strategy-taxonomy
source_title: Programmable editing of a target base in genomic DNA without double-stranded
  DNA cleavage
source_authors:
- Komor AC
- Kim YB
- Packer MS
- Zuris JA
- Liu DR
source_year: 2016
source_venue: Nature
source_doi: 10.1038/nature17946
license_tier: derivative_fair_use
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 998
source_page_count: 17
source_word_count_estimate: 5100
---

## Bibliographic

Komor AC, Kim YB, Packer MS, Zuris JA, Liu DR. 2016. "Programmable editing of a target base in genomic DNA without double-stranded DNA cleavage." *Nature* 533:420-424. DOI: 10.1038/nature17946. Primary research article introducing cytidine base editing (C→T/G→A).

## Atomic Claims

- The first-generation base editor BE1 comprises rat APOBEC1 fused via a 16-amino-acid XTEN linker to the N-terminus of catalytically dead Streptococcus pyogenes Cas9 (dCas9, D10A/H840A) (§Methods, p. 424).
- BE1 mediates guide-RNA-programmed cytidine deamination in vitro with an activity window of approximately 5 nt, typically protospacer positions 4–8 counting from the PAM-distal end (Fig. 1b, p. 420; Fig. 2, p. 421).
- In vitro, BE1 edits all NC sequence contexts (TC ≥ CC ≥ AC > GC) with maximum efficiency when the target C is at or near position 7; editing is substantially reduced when the 5′ flanking base is G (Fig. 2a, p. 421).
- BE1 is processive: on substrates with multiple Cs in the window, >93% of edited strands contain more than one C→U conversion (Extended Data Fig. 3, p. 425).
- In HEK293T cells, BE1 achieves only 0.8%–7.7% C→T editing efficiency at six genomic loci, a 5- to 36-fold decrease versus in vitro (Fig. 3b, p. 422; Extended Data Fig. 4, p. 425).
- The second-generation base editor BE2 (APOBEC1–XTEN–dCas9–UGI) appends uracil DNA glycosylase inhibitor (UGI) to the C-terminus of BE1 to block base-excision repair reversion of U:G to C:G (Fig. 3a, p. 422).
- BE2 raises human-cell editing efficiency to up to ~20% of total DNA sequences and maintains indel frequencies ≤0.1% (Fig. 3b,c, p. 422; Extended Data Table 1, p. 428).
- The third-generation base editor BE3 (APOBEC1–XTEN–dCas9(A840H)–UGI) restores a single catalytic histidine in the Cas9 HNH domain to nick the non-edited G-containing strand, directing mismatch repair to favor T:A outcomes (Fig. 3a, p. 422).
- BE3 achieves up to 37% C→T conversion in HEK293T cells with indel frequencies averaging 1.1% across six loci (Fig. 3b,c, p. 422).
- Wild-type Cas9 plus 200-nt ssDNA HDR template achieves only ~0.5% C→T correction at three matched loci with ~4.3% indels; the allele-conversion-to-NHEJ ratio is >1,000 for BE2, 23 for BE3, and 0.17 for Cas9+HDR (Fig. 3c, p. 422).
- BE3 converts APOE4 to APOE3r (Cys158) in 58–75% of total DNA reads in immortalized mouse astrocytes with 4.6–6.1% indels; nearby silent C→T conversions occur within the editing window (Fig. 4a, p. 423).
- BE3 corrects the cancer-associated TP53 Y163C mutation in 3.3–7.6% of nucleofected HCC1954 human breast cancer cells with ≤0.7% indels (Fig. 4b, p. 423).
- Off-target base editing at 34 known Cas9 off-target sites is detected for 16–17 sites depending on editor generation, but no off-target editing is detected at 12 known dCas9 binding-only sites; no genome-wide untargeted C→T mutagenesis is evident (Extended Data Fig. 7, p. 426).
- Editing efficiencies of BE2 and BE3 persist through approximately five cell divisions in HEK293T cells (Extended Data Fig. 6, p. 426).
- Analysis of ClinVar indicates 300–900 clinically relevant human genetic diseases are in principle correctable by the C→T/G→A base editors described (Extended Data Fig. 9, p. 427).

## Strategy-Mapping Reorganization

**Point substitutions (C→T or G→A): cytidine base editing.** The paper establishes a complete cytidine-to-thymidine editing modality for point-mutation correction without double-strand breaks or donor templates. Three successive architectures are presented. BE1 provides proof-of-concept: dCas9 R-loop exposure of ssDNA allows APOBEC1-mediated cytidine deamination within a ~5-nt window, but cellular uracil excision limits efficiency. BE2 adds C-terminal UGI to suppress BER reversion, yielding ≤0.1% indels and ~20% peak efficiency—optimal when scarless outcome and minimal indel burden are paramount. BE3 further incorporates a Cas9 nickase mutation (H840A→H, retaining D10A) to nick the non-edited strand, biasing mismatch repair toward T:A fixation and achieving ~37% efficiency at the cost of ~1% indels. All three generations require an NGG PAM and edit positions 4–8 of the protospacer; processivity creates multiplex C→T edits when multiple Cs occupy the window. The system is therefore appropriate for disease alleles where the pathogenic C or complementary G falls within the window and silent bystander edits are tolerable.

**Comparison to HDR-mediated point substitution.** The paper directly contrasts base editing with wild-type Cas9 plus ssDNA HDR templates at matched loci. HDR achieves <1% correction with >4% indels, whereas BE3 achieves >10-fold higher correction with <2% indels. Base editing is thus preferred over HDR for C→T/G→A conversions in mammalian cells, particularly non-dividing or transfection-resistant cell types where HDR is inefficient.

**Disease-relevant variant classes.** APOE4-to-APOE3r conversion demonstrates correction of a common risk-factor allele with >50% efficiency despite three target Cs in the window; silent bystander edits preserve protein coding. TP53 Y163C correction demonstrates feasibility for dominant-negative oncogenic mutations, though efficiency drops to single-digit percentages in a hard-to-transfect cancer line. Both cases confirm the modality is viable for pathogenic missense and risk-allele point variants fitting the C→T/G→A change class and NGG PAM proximity.

## Analytical Notes

- Editorial: This paper is the canonical foundational source for cytidine base editing (C·G → T·A) and establishes the BE1/BE2/BE3 nomenclature adopted across the field.
- Editorial: The BE3 architecture (deaminase–XTEN–Cas9 nickase–UGI) directly foreshadows later cytidine base editor generations (BE4, BE4max) that replace the nickase with engineered variants and add additional UGI copies; readers seeking current state-of-the-art efficiency should consult Nishida et al. 2016 (Science) and Rees et al. 2017 (Nature Communications).
- Editorial: The paper does not address adenine base editing (A·T → G·C); that orthogonal modality was introduced by Gaudelli et al. 2017 (Nature). A complete point-substitution toolkit requires both papers.
- Editorial: Processivity within the ~5-nt window is a recurrent design constraint: for disease targets with multiple Cs, the user must assess whether bystander edits are silent, tolerated, or potentially pathogenic. The APOE4 example shows a case where they are silent; other loci may not be so fortunate.
- Editorial: The off-target analysis is limited to previously known Cas9 off-target sites; unbiased genome-wide methods (e.g., CIRCLE-seq, SITE-seq) were not yet standard in 2016. Later work demonstrates that APOBEC1 itself has transcriptome-wide and limited genome-wide off-target RNA/DNA deamination activity.
