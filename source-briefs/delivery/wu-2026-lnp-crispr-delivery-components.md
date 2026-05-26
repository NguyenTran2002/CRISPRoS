---
schema_version: v1
paper_id: wu-2026-lnp-crispr-delivery-components
subsystem: delivery
source_title: Lipid Nanoparticles for Delivery of CRISPR Gene Editing Components
source_authors:
- Wu F
- Li N
- Xiao Y
- Palanki R
- Yamagata H
- Mitchell MJ
- Han X
source_year: 2026
source_venue: Small Methods
source_doi: 10.1002/smtd.202401632
license_tier: derivative_fair_use
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1186
source_page_count: 24
source_word_count_estimate: 7200
---

## Bibliographic

Wu F, Li N, Xiao Y, Palanki R, Yamagata H, Mitchell MJ, Han X. "Lipid Nanoparticles for Delivery of CRISPR Gene Editing Components." *Small Methods*. 2026;10:2401632. DOI: 10.1002/smtd.202401632. Review article summarizing LNP formulation chemistry, extrahepatic targeting strategies, and preclinical/clinical applications for CRISPR delivery.

## Atomic Claims

- Standard LNP formulation comprises four components: ionizable lipid, phospholipid, cholesterol, and PEG-lipid, combined via microfluidic mixing (p. 2401632-2).
- Ionizable lipids become protonated in acidic endosomes to enable endosomal escape; biodegradable ester or disulfide linkers reduce toxicity (§2.1, p. 2401632-3).
- DLin-MC3-DMA, SM-102, and ALC-0315 are ionizable lipids used in approved clinical LNP products (§2.1, p. 2401632-3).
- FTT5 (biodegradable TT3 derivative) showed 1.32-fold higher editing efficiency than TT3 for ABE mRNA/PCSK9 sgRNA delivery at matched dose (§2.1, p. 2401632-3).
- Lead ionizable lipid 11-10-8 achieved ~30% TTR editing at 1 mg kg⁻¹, versus ~7% for FDA-approved MC3-LNP at same dose (§2.1, p. 2401632-4).
- DSPC-containing LNPs show enhanced endocytosis in vitro versus DOPE; DOPE-containing LNPs preferentially accumulate in liver, while DSPC shifts distribution toward spleen (§2.2, p. 2401632-4–5).
- Multi-tailed ionizable phospholipid 9A1P9 achieved 40- and 965-fold higher transfection efficacy than DSPC and DOPE, respectively, with highest splenic gene editing (§2.2, p. 2401632-5).
- β-sitosterol LNP formulation showed 2.5-fold higher gene editing efficiency than cholesterol-containing LNP for Cas9 mRNA delivery (§2.3, p. 2401632-5–6).
- SORT LNPs achieve organ-selective targeting by supplementing with cationic lipids (lung, apparent pKa >9), anionic lipids (spleen, pKa 2–6), or standard ionizable lipids (liver, pKa 6–7) (§3.2, p. 2401632-8).
- SORT LNPs achieved >70% lung stem cell editing in activatable tdTomato mice after single dose (§3.2, p. 2401632-8).
- 306-N16B lung-targeted LNP transfected 33.6% of pulmonary endothelium but only 1.5% epithelial cells and 1.9% macrophages (§3.3, p. 2401632-8).
- Anti-CD117-LNPs encapsulating ABE system rescued 88% of HSCs with sickle cell disease at 10 pg/cell dose (§3.4, p. 2401632-10).
- Clinical trial NTLA-2001 (CRISPR/Cas9 targeting TTR): no serious adverse events; highest TTR reduction 87% at 0.3 mg kg⁻¹; Phase II showed 91% median serum TTR reduction (§4.1.4, p. 2401632-16).
- NTLA-2002 (targeting KLKB1 for hereditary angioedema): reduced monthly angioedema episodes by average 95% (§4.1.4, p. 2401632-16).
- VERVE-101 (LNP-based base editing for familial hypercholesterolemia): doses of 0.45 and 0.6 mg kg⁻¹ showed 47%, 59%, and 84% serum PCSK9 reduction; four minor infusion reactions and two adverse cardiovascular events reported (§4.1.4, p. 2401632-16).
- GalNAc-LNPs deliver via asialoglycoprotein receptor pathway rather than LDLR, enabling efficacy in LDLR-deficient patients; optimized GalNAc-LNPs increased Angptl3 editing from 5% to 61% in LDLR-deficient NHPs (§4.1.4, p. 2401632-17).
- mRNA is the predominant cargo choice for LNP gene editing due to facile packaging and decent editing efficiency; plasmids are limited by large size, RNPs by encapsulation challenges (§4.1.3, p. 2401632-16).
- N1-methylpseudouridine (m1Ψ)-modified mRNA induces less innate immunogenicity than pseudouridine (Ψ) and produces more protein (§4.1.3, p. 2401632-16).
- LNPs with 2.5% DMG-PEG2000 demonstrated better RNP encapsulation and delivery efficiency both in vitro and in vivo (§4.2.5, p. 2401632-17).

## Delivery-Vehicle Reorganization

### LNP Vehicle Class and Core Formulation
LNPs are the sole delivery vehicle class reviewed. The canonical four-component architecture comprises: (1) ionizable lipid for mRNA entrapment and endosomal escape; (2) phospholipid/structural lipid (DSPC or DOPE); (3) cholesterol or analog (β-sitosterol, hydroxycholesterol derivatives); and (4) PEG-lipid (DMG-PEG2000 or ALC-0159) (§2, p. 2401632-2–6). Microfluidic mixing is preferred for in vivo applications due to batch-to-batch reproducibility; pipette mixing suffices for high-throughput in vitro screening (§2, p. 2401632-2). Fifth-component strategies add permanently cationic or anionic lipids (SORT LNPs), targeting ligands, or excipients (tannins, poly-γ-glutamic acid, ATP, hyaluronan) to redirect tropism or enhance endosomal escape (§2.5, p. 2401632-6–7).

### Tissue Tropism and Biodistribution
Intravenous LNPs intrinsically accumulate in liver via ApoE-LDLR-mediated hepatocyte uptake (§Introduction, p. 2401632-1). Extrahepatic strategies include: (a) local administration (intratumoral, intratracheal/nebulization, subretinal, intracerebroventricular, intramuscular/subcutaneous); (b) SORT LNPs with appended cationic lipids for lung (pKa >9) or anionic lipids for spleen (pKa 2–6); (c) cell/tissue-selective ionizable lipids (e.g., imidazole for T cells, piperazine for Kupffer cells and splenic macrophages/dendritic cells, 7C1 for lung endothelium, neurotransmitter-derived lipids for brain); and (d) surface conjugation with antibodies, peptides, aptamers, or small molecules (§3, p. 2401632-7–10). Lung-selective 306-N16B achieves 33.6% pulmonary endothelial transfection with minimal epithelial or macrophage uptake (§3.3, p. 2401632-8). Anti-CD117-LNPs target hematopoietic stem cells; BM-homing LNPs with covalent lipid species transfect at least 14 bone marrow cell types (§3.4, p. 2401632-10).

### Cargo Capacity and Payload Composition
Three cargo formats are deliverable: plasmid DNA, mRNA/sgRNA, and RNP (Fig. 5, p. 2401632-9). Plasmids are limited by large size and require nuclear entry. mRNA/sgRNA is most common due to good LNP compatibility; co-formulation of Cas9 mRNA with sgRNA is standard for liver editing (§4.1.1, p. 2401632-10–11). RNPs offer fastest editing and lower off-target/immunogenic risk but are challenging to encapsulate due to pH sensitivity; solutions include additional cationic lipids, neutral buffers, or ssODN-mediated charge complexation (§4.1.1, p. 2401632-15). Prime editing mRNA (~6.5 kb) presents heightened degradation risk during LNP formulation (§4.1.2, p. 2401632-16).

### Dosing Regimen and Repeat-Dose Feasibility
Biodegradable ionizable lipids (ester/disulfide bonds) are emphasized for multi-dosing safety and rapid payload clearance (§2.1, p. 2401632-3). Fast-degrading LNPs improve safety profiles in repeat-dose settings (§4.1.1, p. 2401632-11). Clinical dosing examples: NTLA-2001 at 0.3 mg kg⁻¹; VERVE-101 at 0.45–0.6 mg kg⁻¹; NTLA-2002 at 25–75 mg total dose (§4.1.4 + Table 1, p. 2401632-13/16). Preclinical studies demonstrate sustained editing: TCL053 LNP maintained muscle editing >1 year after intramuscular injection (§4.2.4, p. 2401632-18); ABE8.8-LNP showed stable PCSK9/LDL-C reduction for 8 months in NHPs (§4.1.4, p. 2401632-16).

### Safety and Immune Profile
Pre-existing anti-PEG antibodies accelerate LNP clearance and may trigger hypersensitivity, complicating clinical translation (§2.4, p. 2401632-6). RNPs reduce immunogenicity versus mRNA or plasmid formats (§4.1.1, p. 2401632-15). Chemical modifications of cargo enhance safety: m1Ψ-modified mRNA reduces TLR3 activation and innate immunogenicity versus Ψ-modified mRNA; 2′-O-methyl and phosphorothioate modifications on sgRNA improve stability without disrupting RNP formation (§4.1.3, p. 2401632-16). In NTLA-2001 clinical trials, liver enzymes (AST/ALT) were transiently elevated and returned to baseline; no serious adverse events were observed (§4.1.4, p. 2401632-16). VERVE-101 reported two adverse cardiovascular events among infusion-related reactions (§4.1.4, p. 2401632-16).

## Analytical Notes

Editorial: This review is a comprehensive formulation-centric resource rather than a primary experimental paper; all efficacy numbers are cited from referenced studies and should be traced to original sources for subsystem critical-path decisions.

Editorial: The liver-vs-extrahepatic framing dominates the review's organizational logic, reflecting the field's central delivery challenge. For delivery-feasibility reasoning, the SORT LNP and cell-selective ionizable lipid strategies represent the most transferable paradigms for non-liver CRISPR indications.

Editorial: The GalNAc-LNP data for LDLR-deficient NHPs (§4.1.4) is clinically significant for familial hypercholesterolemia populations unresponsive to conventional ApoE-dependent LNP hepatocyte targeting; this directly informs VERVE-102/201 program design.

Editorial: The RNP encapsulation efficiency problem (§4.1.1) remains a persistent delivery feasibility barrier; the 2.5% DMG-PEG2000 optimization for RNP packaging (§4.2.5) is a notable recent advance but absolute efficiency values in vivo remain modest compared to mRNA formats.

Editorial: Prime editing LNP delivery is identified as especially challenging due to large mRNA size and lipid-mRNA covalent adduct formation during formulation; the 12.97% PCSK9 reduction in immunodeficient mice (§4.1.2) suggests prime editing LNPs require substantial further optimization for clinical translation.
