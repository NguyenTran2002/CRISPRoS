---
schema_version: v1
paper_id: pacesa-2024-past-present-future-crispr
subsystem: strategy-taxonomy
source_title: Past, present, and future of CRISPR genome editing technologies
source_authors:
- Pacesa M
- Pelea O
- Jinek M
source_year: 2024
source_venue: Cell
source_doi: 10.1016/j.cell.2024.01.042
license_tier: cc_by_redistributable
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1858
source_page_count: 25
source_word_count_estimate: 7500
---

## Bibliographic

Pacesa M, Pelea O, Jinek M. 2024. "Past, present, and future of CRISPR genome editing technologies." *Cell* 187: 1076-1100. DOI: 10.1016/j.cell.2024.01.042. Review article covering first-generation nuclease-based editing, second-generation DSB-free approaches (base editing, prime editing), and emerging third-generation technologies (transposases, recombinases, DNA polymerase editors, RNA editing, epigenome editing), with emphasis on therapeutic delivery challenges and applications in human medicine.

## Atomic Claims

- SpCas9, the archetypal Cas9 from *Streptococcus pyogenes*, recognizes an NGG PAM and cleaves the target strand (TS) and non-target strand (NTS) three nucleotides upstream of the PAM, generating blunt ends or 1-nt 5′ overhangs via its HNH and RuvC domains (Fig. 1, p. 1077).
- Cas12a requires a 5′-TTTV PAM (V = G, C, or A), processes its own crRNA without tracrRNA, and generates 5-nt 5′ overhangs via sequential cleavage using a single RuvC catalytic site; it remains catalytically active after cleavage to cleave additional ssDNA substrates in trans (p. 1077).
- End-joining repair of Cas9-induced DSBs produces reproducible indel outcomes dependent on local sequence context, comprising single-nucleotide insertions or small deletions (NHEJ) or larger MMEJ-mediated deletions (p. 1078).
- HDR for precise editing requires actively dividing cells (S/G2 phases), with efficiency dependent on repair template type, delivery method, cell type, and chromatin context (p. 1078).
- Off-target Cas9 activity occurs at sites with single base mismatches to multiple consecutive mismatches or indels in the guide-target heteroduplex; off-target cleavage frequency is lower in cells than in isolated genomic DNA (p. 1078).
- High-fidelity SpCas9 variants engineered by structure-based rational design eliminate specific protein-DNA contacts, slowing DNA cleavage rate and promoting off-target release (p. 1081).
- Directed evolution methods have yielded additional high-fidelity variants, but their efficiencies vary across DNA targets and applications, and no currently available variant is likely to be universally applicable (p. 1081).
- Truncated guide RNAs (17–18 nt rather than 20 nt) reduce SpCas9 off-target activity (p. 1082).
- 5′ end modifications of guide RNAs—secondary structures, unpaired nucleotides, hybrid RNA-DNA guides, and chemical modifications (2′-O-methyl, 2′-fluoro, phosphorothioate linkages)—increase specificity, though effects are highly position-dependent (p. 1082).
- Engineered SpCas9 variants with relaxed PAM specificities include VQR (NGAN), EQR (NGNG), VRER (NGCG), and near-PAM-less designs; these expand targeting scope but decrease specificity and on-target efficiency due to off-target sequestration (p. 1082).
- Cytosine base editors (CBEs) fuse nCas9 with APOBEC1 cytidine deaminase and UGI to mediate C-to-T conversion; adenine base editors (ABEs) use engineered TadA to mediate A-to-G conversion (p. 1082).
- BE editing windows are in the PAM-distal segment of the displaced non-target strand; base editing generates transition mutations without DSBs, enabling editing in HDR-deficient cells (p. 1082).
- Latest-generation ABE variants exhibit higher editing efficiencies and lower frequencies of Cas9-independent off-target editing than CBEs; new CBE variants have been engineered by directed evolution of ABE deaminase domains (p. 1082).
- Both ABEs and CBEs can generate undesired DSBs, deletions, and translocations at on-target loci, albeit at lower frequencies than canonical Cas9 nuclease editing (p. 1082–1083).
- The first-generation prime editor fuses Cas9 nickase (HNH-inactivated) with a wild-type MMLV reverse transcriptase; the pegRNA contains a 3′-terminal sequence extension complementary to the non-target strand and carrying the desired mutation, comprising a primer-binding site and an RT template (p. 1083).
- Subsequent prime editor design generations brought improvements by including engineered MMLV RT domains with enhanced thermostability and by introducing a second sgRNA to nick the non-edited strand to promote edit retention (p. 1083).
- Additional improvements have come from inhibiting the DNA mismatch repair pathway and improving nuclear localization, expression, and DNA nicking; stabilizing secondary structures added to the 3′ end of the pegRNA enhance prime editing efficiency (p. 1083).
- Prime editing efficiency is highly variable and often low depending on intended edit, target site sequence, and cell type (p. 1083).
- Prime editing does not entirely avoid on-target DSB generation, resulting in unintended and potentially genotoxic effects (p. 1083).
- Prime editor variants enable the generation of more extensive edits using pegRNA pairs (p. 1083).
- CRISPRi uses dCas9-KRAB fusions for transcriptional repression; CRISPRa uses dCas9-VP64 or histone-modifying enzymes for activation (p. 1083).
- dCas13-ADAR2 fusions enable A-to-I (read as G) RNA editing; dCas13-ADAR2 variant enables C-to-U RNA editing; dCas13 fusions with m6A writers enable epitranscriptomic editing (p. 1083–1084).
- Cas13a knockdown exhibits collateral cleavage activity; Cas7-11 system has been re-engineered for transcript knockdown without collateral cleavage (p. 1089).
- DNA polymerase editors: error-prone DNA polymerase fused to Cas9 nickase achieved continuous diversification in a tunable ~350 nt window (p. 1087); phage-derived DNA polymerase in trans with tethered linear DNA template enables >100 nt insertions (p. 1087); "click editing" uses HUH endonuclease-nCas9-DDP fusion with covalently attached "click DNA" templates for diverse substitutions, insertions, and deletions (p. 1087–1088).
- CRISPR-associated transposons (CASTs): type I and type V systems mediate RNA-guided DNA transposition in bacteria; type I CASTs show promising activity in human cells, type V CASTs remain inefficient (p. 1088).
- Engineered CRISPR integrases: prime editor-mediated installation of recombinase recognition sites enables subsequent serine recombinase insertion of multi-kilobase DNA sequences (p. 1087).
- Retroelement-based editing: Cas9 nickase-retargeted R2 non-LTR retrotransposon elements enable target-primed reverse transcription for large payload insertion (p. 1089).
- Epigenome editors: CRISPRoff uses DNA methyltransferases such as Dnmt3A or Dnmt3L in conjunction with KRAB transcriptional repressor domains to efficiently and persistently silence gene expression; CRISPRon combines Cas9 with the DNA demethylase TET1 and transcriptional activation domains to reactivate expression; histone acetyltransferases and deacetylases can also be used (p. 1089).
- Compact RNA-guided nucleases: ultracompact Cas12f (422 amino acids) engineered by deep mutational scanning and structure-guided design; IscB/IsrB and TnpB (collectively HEARO/OMEGA) as evolutionary ancestors of Cas9 and Cas12 encoded in prokaryotic transposable elements; eukaryotic Fanzors (400–700 amino acids) — all support programmable editing but require further engineering for efficiency and targeting scope (p. 1087).
- First approved CRISPR therapy: ex vivo Cas9 RNP electroporation of CD34+ HSPCs to disrupt BCL11A erythroid enhancer for sickle cell disease and β-thalassemia (p. 1085–1086).
- In vivo LNP delivery of Cas9 mRNA + sgRNA achieved first systemic CRISPR therapy: transthyretin amyloidosis (TTR knockout), with significant serum TTR reduction in clinical trial (p. 1086).
- In vivo LNP delivery of ABE mRNA + sgRNA targeting PCSK9 in non-human primates significantly decreased PCSK9 and LDL cholesterol; phase I clinical trials ongoing (p. 1086).
- GalNAc-LNP formulations enable non-LDLR dependent hepatic delivery for PCSK9 base editing (p. 1086).
- AAV5-delivered Cas9 + sgRNA via sub-retinal injection for CEP290-associated Leber congenital amaurosis type 10 restored vision in mice and non-human primates (p. 1086).
- Multiplexed base-edited CAR-T cells have been used to treat relapsed T cell leukemia, a previously incurable condition, in childhood patients (p. 1086).
- CRISPR-edited allogeneic CAR-T cells: TRAC-locus HDR insertion of CAR construct avoids GvHD; PDCD1/Regnase-1/TGFBR2 knockouts reduce exhaustion (p. 1086).
- Ex vivo CRISPR editing of iPSCs for type 1 diabetes: differentiated to pancreatic endoderm, encapsulated for implantation (p. 1086).

## Strategy-Mapping Reorganization

**Point substitutions and small indels without DSBs — base editing and prime editing.** For precise single-nucleotide changes where scarless outcome is desired and DSB-associated genotoxicity must be avoided, cytosine base editors (CBEs) and adenine base editors (ABEs) convert cytosine to thymine and adenine to guanine respectively within an editing window on the PAM-distal non-target strand, without requiring homology templates or dividing cells (p. 1082). Latest-generation ABEs outperform CBEs in efficiency and Cas9-independent off-target profiles; new CBEs engineered by directed evolution of ABE deaminase domains address this asymmetry (p. 1082). Both modalities retain risk of on-target DSB byproducts, deletions, and translocations, though at lower frequencies than canonical nuclease-based Cas9 editing (p. 1082–1083). For insertions, deletions, or point mutations, prime editing uses a Cas9 nickase fused with a reverse transcriptase and a pegRNA-encoded template to install insertions of up to 40 bp, deletions of up to 80 bp, or point mutations as far as 30 bp from the Cas9 nicking site; efficiency varies dramatically by target and cell type, and on-target DSBs are not fully eliminated (p. 1083). Adding a second sgRNA to nick the non-edited strand promotes retention of the edit. Prime editor systems also enable the generation of more extensive edits using pegRNA pairs (p. 1083).

**Loss-of-function knockouts — nuclease-induced indels or base editor stop codons.** For gene disruption, SpCas9 or Cas12a nucleases generating DSBs repaired by error-prone end-joining produce predictable indel signatures dependent on local sequence context, suitable for genome-wide screening or targeted knockout (p. 1077–1078). Alternative PAM SpCas9 variants (VQR, EQR, VRER, near-PAM-less) and Cas12a orthologs expand targetable loci but trade specificity for scope (p. 1082). For therapeutic applications requiring minimal genotoxicity, ABEs or CBEs can install premature stop codons precisionly without DSBs, an approach validated in pooled screening and therapeutic contexts (p. 1082). High-fidelity nuclease variants and chemically modified guides reduce off-target cleavage for applications where DSBs are unavoidable (p. 1081–1082).

**Large insertions and gene-sized payloads — emerging third-generation technologies.** HDR-dependent knockin is restricted to dividing cells and suffers from inverse scaling of efficiency with insert size (p. 1087). Prime editing accommodates only tens of nucleotides. For larger payloads, CRISPR-associated transposases (CASTs) and engineered CRISPR-integrase systems represent emerging solutions: CASTs naturally integrate DNA in bacteria; type I CASTs show initial activity in human cells (p. 1088). Engineered prime editor-recombinase systems install recombinase att sites for subsequent multi-kilobase serine recombinase-mediated insertion (p. 1087). Retroelement-based target-primed reverse transcription (TPRT) using Cas9-nickase redirected R2 elements offers another programmable large-payload route (p. 1089). DNA polymerase editors—error-prone polymerases, phage-derived polymerases with tethered templates, or HUH endonuclease-linked "click DNA" systems—enable templated diversification or precise substitution without DSB repair dependence (p. 1087–1088). All three approaches remain preclinical with efficiency and specificity limitations.

**Expression modulation without permanent genome alteration — transcriptional and epigenetic control, RNA editing.** For reversible, non-heritable changes or contexts where permanent editing is undesirable, CRISPRi (dCas9-KRAB) and CRISPRa (dCas9-VP64, histone modifiers) enable targeted repression or activation at promoters and enhancers; off-target binding is more promiscuous than cleavage (p. 1083). CRISPRoff/CRISPRon enable heritable but reversible DNA methylation-based silencing and reactivation without sequence alteration (p. 1089). RNA editing via dCas13-ADAR achieves transient A-to-I or C-to-U transcript correction without genomic modification, attractive for acute diseases; Cas7-11 offers collateral-cleavage-free knockdown (p. 1083–1084, 1089).

**Delivery modality constraints dictate editing strategy.** For ex vivo therapeutics, electroporated RNP complexes minimize off-target and plasmid integration risks; this is the basis of approved SCD/β-thalassemia therapy and CAR-T engineering (p. 1085–1086). For in vivo liver targeting, LNP formulations (standard or GalNAc-conjugated for LDLR-independent uptake) deliver Cas9 or ABE mRNA + sgRNA, achieving systemic editing as demonstrated for TTR and PCSK9 (p. 1086). AAV vectors remain commonly used for in vivo non-liver tissues but are size-limited, driving demand for compact editors (Cas12f, IscB/IsrB, TnpB, Fanzors) that can be efficiently packaged into viral vectors (p. 1086, 1087). Cell-penetrating peptides, bacterial contractile injection systems, and engineered virus-like particles represent emerging non-viral delivery modalities (p. 1089).

## Analytical Notes

- Editorial: This review is a comprehensive canonical taxonomy source for CRISPR strategy selection, providing explicit mechanism-to-outcome mapping across first-, second-, and third-generation technologies with therapeutic context.
- Editorial: The paper frames the prime-editor second-sgRNA nick on the non-edited strand as the mechanism that promotes edit retention, a distinction critical for subsystem reasoning about scarless versus indel-bearing outcomes.
- Editorial: The latest-generation ABE versus CBE performance asymmetry noted here motivates strategy-preference ordering for point substitution applications where off-target and efficiency are weighted.
- Editorial: The emerging DNA polymerase editor class (distinct from RT-based prime editing) represents a new modality not yet captured in many strategy-taxonomy frameworks; this review provides early mechanistic classification.
- Editorial: CAST versus engineered integrase versus retroelement TPRT distinction is essential for subsystem reasoning about large-payload insertion strategies—these are competing non-HDR paradigms with different efficiency and specificity profiles in mammalian cells.
- Editorial: Delivery section emphasizes that organ restriction (liver via LNP versus other tissues via AAV or emerging modalities) is now the primary bottleneck, not editor precision, shifting strategy selection from editor choice to delivery-vector matching.
