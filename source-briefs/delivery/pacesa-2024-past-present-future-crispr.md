---
schema_version: v1
paper_id: pacesa-2024-past-present-future-crispr
subsystem: delivery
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
word_count: 1707
source_page_count: 25
source_word_count_estimate: 7500
---

## Bibliographic
Pacesa M, Pelea O, Jinek M. "Past, present, and future of CRISPR genome editing technologies." Cell. 2024;187:1076–1100. DOI: 10.1016/j.cell.2024.01.042. Review article covering CRISPR delivery vehicles, editing modalities, and clinical translation status.

## Atomic Claims

### General Delivery Constraints
- Delivery of CRISPR components is limited by "specific constraints of the delivery vectors and target cells or organisms" (p. 1078).
- Pre-existing anti-Cas9 antibodies and reactive T cells have been identified in humans, and Cas9 immunity has been associated with compromised therapeutic outcomes in canine and non-human primate disease models (p. 1080).
- Strategies for overcoming pre-existing immunity include engineering Cas9 to eliminate immunogenic epitopes, modulating immune responses, and limiting duration of Cas9 expression (p. 1080).

### Ex Vivo Delivery — Electroporation/Nucleofection
- Electroporation (nucleofection) or liposome-mediated transfection remain the most widely used delivery modalities for ex vivo applications in cultured cells due to their high efficiencies (p. 1080).
- Cas9 and guide RNA components can be delivered as RNA, plasmid DNA, or in vitro reconstituted ribonucleoprotein (RNP) complexes for ex vivo applications (p. 1080).
- Transient RNP-based delivery has become the preferred choice for ex vivo therapeutic applications, as long-term Cas9 expression from plasmids can result in high off-target editing rates and random plasmid integration (p. 1080).
- For germline genome editing in model organisms, Cas9 RNPs or mRNA are typically delivered via microinjection or electroporation (p. 1080).
- Cas9 RNP electroporation has been used for therapeutic genome editing of CD34+ hematopoietic stem cells for sickle cell disease and β-thalassemia (p. 1086).
- In primary human T cells, HDR editing efficiencies exceeding 80%–90% were achieved with engineered ssDNA repair templates used in conjunction with small-molecule DNA repair modulators, with RNP delivery (p. 1079).

### In Vivo Viral Delivery — AAV
- AAVs remain the preferred vectors for in vivo delivery due to low immunogenicity, high transduction efficiency, and diverse cell tropism (p. 1080).
- AAVs are relatively small viruses with limited (~4.7 kb) cargo packaging capacity (p. 1080).
- It is difficult to package genes encoding SpCas9 (4.2 kb) and its sgRNA (~100 nt) into a single AAV vector unless ultracompact promoters are used (p. 1080).
- Much focus has been on adapting smaller Cas9 orthologs and compact Cas12-family enzymes to overcome AAV packaging limits (p. 1080–1081).
- AAV9 vectors have been used for muscle-directed delivery of Cas9 and guide RNAs to restore dystrophin expression in Duchenne muscular dystrophy animal models (p. 1086).
- AAV9-mediated delivery of CBE (cytosine base editor) into the brain was used to rescue spinal muscular atrophy in a mouse model (p. 1086).
- AAV5 vectors packaged with Cas9 driven by tissue-specific promoters, alongside guide RNAs, were delivered via sub-retinal injection to restore vision in Leber congenital amaurosis type 10 in mice and non-human primates (p. 1086).
- Prime editing has been successfully applied in a variety of organisms and cell types (p. 1083, refs. 183–186).

### In Vivo Non-Viral Delivery — Lipid Nanoparticles (LNPs)
- Cas9 mRNA in combination with synthetic guide RNAs, or in vitro reconstituted RNP particles, can be delivered in vivo using non-viral approaches such as lipid-based nanoparticles (LNPs) (p. 1080).
- LNPs are generally safer and exhibit lower immunogenicity than viral-based vectors (p. 1080).
- LNPs are internalized by endocytosis; contents either escape the endosome and are transferred into the nucleus, or are degraded by the lysosome, limiting their efficiency (p. 1080).
- New LNP formulations have recently emerged that result in improved efficiency of tissue-specific and organ targeting (p. 1080).
- LNP-mediated delivery of Cas9 mRNA and synthetic sgRNAs to knock out the TTR gene in the liver demonstrated significant reduction of serum TTR levels in a clinical trial, representing "the first successful case of a systemically delivered in vivo CRISPR gene therapy" (p. 1086).
- LNP-based systemic delivery of CRISPR ABEs (adenine base editors) targeting PCSK9 in the liver significantly decreased PCSK9 levels and serum LDL cholesterol in non-human primates without affecting germline tissues (p. 1086).
- An enhanced therapeutic strategy uses encapsulation of ABE mRNA together with PCSK9-specific sgRNAs within LNPs uniquely formulated with multivalent N-acetylgalactosamine (GalNAc) ligands, improving uptake by liver cells in patients with deficient LDL receptors (p. 1086).
- New LNP formulations have recently been developed to enable tissue-specific targeting, offering a versatile approach for packaging and delivering CRISPR components with enhanced cellular uptake and reduced off-target editing (p. 1089).

### Emerging and Alternative Delivery Vehicles
- Cell-penetrating peptides have shown considerable potential for delivery of CRISPR enzymes, particularly in editing primary human lymphocytes, neuronal cells, and airway epithelia (p. 1089).
- Bacterial contractile injection systems have been re-engineered to permit transient and cell-specific delivery of protein cargo including genome editor nucleases, with high efficiencies (p. 1089).
- Engineered virus-like particles (eVLPs) that mimic viruses but are devoid of viral genetic material have emerged as a powerful alternative to viral vectors for in vivo applications (p. 1089).
- Another promising technology, based on engineering of endogenous viral particles encoded in eukaryotic genomes (ancient endogenous retroelement-derived capsids), could potentially permit delivery with reduced immunogenic response (p. 1089).
- De novo designed protein cages are being developed for modular delivery of gene editor complexes to biological environments not accessible to natural systems (p. 1089).

### Delivery-Cargo Compatibility by Editor Type
- First-generation DSB-dependent editors (Cas9, Cas12a nucleases): can be delivered as DNA, mRNA, or RNP; DSB-based editing has genotoxicity concerns including large deletions, chromosomal rearrangements, and p53 activation (pp. 1077–1078, 1081).
- Base editors (BEs): modular fusions of nCas9 with deaminase enzymes; CBEs mediate C-to-T conversion, ABEs mediate A-to-G conversion; can generate DSBs, deletions, and translocations at on-target locus at lower frequencies than canonical nuclease-based Cas9 editing (pp. 1082–1083).
- Prime editors (PEs): Cas9 nickase with engineered reverse transcriptase; enable insertions up to ~40 bp, deletions up to ~80 bp, and point mutations without HDR; variable efficiency depending on edit, target site, and cell type; does not entirely avoid on-target DSB generation (pp. 1083–1084).
- CRISPRi/a transcriptional modulators: dCas9 fusions with KRAB or VP64 domains; suffer from considerable off-target activity due to more promiscuous DNA binding than cleavage (p. 1084).
- RNA editors: Cas13-based systems for transcript targeting; transient effects without permanent genetic changes (p. 1084).

## Delivery-Vehicle Reorganization

### LNP Systems: Clinical Lead for Liver-Targeted In Vivo Editing
LNPs represent the most clinically advanced non-viral delivery platform for CRISPR therapeutics. The TTR amyloidosis clinical trial established the first successful systemic in vivo CRISPR gene therapy using LNP-encapsulated Cas9 mRNA plus synthetic sgRNA, achieving significant serum TTR reduction (p. 1086). For familial hypercholesterolemia, LNP delivery of ABE mRNA with PCSK9 sgRNA reduced LDL cholesterol in NHPs (p. 1086). GalNAc-conjugated LNPs improve hepatic uptake even with deficient LDL receptors (p. 1086). New LNP formulations have recently been developed to enable tissue-specific targeting beyond the liver (p. 1089). The principal limitation is endosomal escape efficiency; LNP contents are frequently lysosomally degraded (p. 1080). LNPs enable repeat dosing and avoid pre-existing anti-Cas9 immunity concerns associated with AAV, though immunogenicity to LNP components requires monitoring.

### AAV Vectors: Preferred for Tissue-Specific In Vivo Delivery Despite Cargo Limits
AAVs remain the preferred viral vector due to low immunogenicity, high transduction efficiency, and broad tropism (p. 1080). However, the ~4.7 kb packaging ceiling creates a fundamental constraint: SpCas9 alone occupies 4.2 kb, necessitating dual-AAV strategies or ultra-compact promoters for single-vector packaging (p. 1080). Muscle (AAV9 for Duchenne muscular dystrophy), retina (AAV5 subretinal injection for Leber congenital amaurosis), and CNS (AAV9 for spinal muscular atrophy rescue) represent validated tissue targets (p. 1086). Pre-existing immunity and anti-Cas9 adaptive immune responses compromise therapeutic outcomes in large animal models (pp. 1080, 1086). Prime editing has been applied across a variety of organisms and cell types (p. 1083, refs 183–186). Compact Cas12f variants (422 amino acids) and engineered orthologs are actively being developed to fit within single AAV capsids (pp. 1081, 1087).

### Ex Vivo Electroporation/RNP: Standard of Care for Cell Therapies
For hematopoietic stem cell and T cell therapies, electroporation of Cas9 RNP has become the preferred modality. Transient RNP delivery minimizes off-target effects and plasmid integration risks compared to plasmid-based expression (p. 1080). The approved sickle cell therapy (ex vivo HSC editing for BCL11A enhancer disruption) and CAR-T manufacturing workflows rely on this approach (pp. 1080, 1086). HDR efficiencies >80% in primary T cells require optimized repair templates plus small-molecule modulators (p. 1079). Ex vivo editing enables quality control prior to patient infusion, mitigating some delivery uncertainties.

### Emerging Vehicles: VLPs/eVLPs, Cell-Penetrating Peptides, and Engineered Systems
Engineered virus-like particles (eVLPs) that mimic viruses but are devoid of viral genetic material have emerged as a powerful alternative to viral vectors for in vivo applications (p. 1089). Engineering of endogenous viral particles (ancient retroelement-derived capsids encoded in eukaryotic genomes) is another promising direction that could potentially permit delivery with reduced immunogenic response (p. 1089). Bacterial contractile injection systems enable transient, cell-type-specific protein delivery with high efficiency (p. 1089). Cell-penetrating peptides show particular promise for lymphocyte, neuronal, and airway epithelium access (p. 1089). De novo protein cages aim for customizable targeting to tissues inaccessible to natural systems (p. 1089). These platforms remain preclinical; cytotoxicity, off-target biodistribution, and manufacturing scalability require rigorous validation.

### Payload-Vehicle Matching by Edit Type
Nuclease-based editors requiring DSB formation face the highest safety hurdles due to genotoxicity and p53 activation, favoring transient RNP or mRNA delivery over sustained expression. Base editors and prime editors, which reduce or eliminate DSBs, are increasingly preferred for in vivo applications but impose larger cargo demands—PE fusions (~6–7 kb) exceed single-AAV capacity, necessitating split systems or dual-AAV delivery (pp. 1080, 1083). RNA editors (Cas13 systems) offer transient, non-genotoxic intervention for acute indications but require sustained expression for therapeutic effect, complicating delivery design (p. 1084).

## Analytical Notes

Editorial: This review provides a high-level landscape rather than quantitative biodistribution or dose-response data; specific NHP or clinical trial numbers (TTR reduction percentages, PCSK9 lowering) are referenced to prior publications rather than reported de novo.

Editorial: The TTR amyloidosis LNP study (Gillmore et al., 2021, NEJM) and PCSK9 ABE NHP study (Rothgangl et al., 2021, Nat Biotechnol) are the foundational precedents for systemically delivered in vivo CRISPR therapeutics; this review synthesizes rather than extends them.

Editorial: The emphasis on "delivery as the remaining bottleneck" (p. 1080, p. 1089) aligns with the broader field consensus that editor engineering has outpaced delivery vector development, particularly for non-hepatic tissues and post-mitotic cells.

Editorial: The discussion of pre-existing Cas9 immunity in humans (p. 1080) and compromised outcomes in NHP/canine models underscores that immunogenicity assessment should be integrated into delivery feasibility for any in vivo program, regardless of vector choice.
