---
schema_version: v1
paper_id: banskota-2022-engineered-vlps-in-vivo-delivery
subsystem: delivery
source_title: Engineered virus-like particles for efficient in vivo delivery of therapeutic
  proteins
source_authors:
- Banskota S
- Raguram A
- Musunuru K
- Palczewski K
- Liu DR
source_year: 2022
source_venue: Cell
source_doi: 10.1016/j.cell.2021.12.021
license_tier: cc_by_redistributable
extraction_date: '2026-05-22'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1482
source_page_count: 33
source_word_count_estimate: 9900
---

## Bibliographic

Banskota S, Raguram A, Suh S, Du SW, Davis JR, Choi EH, Wang X, Nielsen SC, Newby GA, Randolph PB, Osborn MJ, Musunuru K, Palczewski K, Liu DR. 2022. "Engineered virus-like particles for efficient in vivo delivery of therapeutic proteins." *Cell* 185: 250–265. DOI: 10.1016/j.cell.2021.12.021. Research Article.

## Atomic Claims

- eVLPs are DNA-free virus-like particles that package and deliver base editor or Cas9 ribonucleoproteins (RNPs), not nucleic acid-encoded cargo (p. 250).
- The v4 (fourth-generation) eVLP architecture incorporates three engineering solutions: optimized protease-cleavable linker sequence, gag-cargo localization via nuclear export signals (NESs), and optimized gag-cargo:gag-pro-pol stoichiometry (25% gag-cargo plasmid) (pp. 252–253).
- v4 BE-eVLPs contain 11-fold more BE cargo protein molecules per particle than v1 BE-VLPs, and 19.2-fold more than v1 in the v3.4 intermediate (Fig. 3A, p. 254).
- v4 BE-eVLPs achieve 95% adenine base editing at the BCL11A enhancer in HEK293T cells at maximal dose, with 5.6-fold improvement in editing efficiency per unit volume versus v1 (Fig. 3C, p. 254).
- v4 Cas9-eVLPs achieve 4.7-fold improvement in indel frequencies per unit volume versus v1 Cas9-VLPs in HEK293T cells (Fig. S3F, p. 256).
- VLP cellular tropism is altered by envelope glycoprotein choice: VSV-G enables broad tropism; FuG-B2 (rabies virus envelope glycoprotein with VSV-G cytoplasmic domain) restricts transduction to Neuro-2a neuroblastoma cells but not 3T3 fibroblasts (Fig. 3F, p. 255).
- v4 BE-eVLPs show 12- to 900-fold lower Cas-dependent off-target editing than ABE8e plasmid transfection at comparable on-target efficiency, and >100-fold reduction in Cas-independent off-target editing (Fig. 3G–3H, p. 255).
- Purified v4 BE-eVLPs contain <0.03 molecules of BE-encoding DNA per VLP by qPCR; cellular lysate from v4 BE-eVLP-treated HEK293T cells shows no detectable BE-encoding DNA above background (<0.02 ng/μL) (Fig. 3I–3J, p. 255).
- In primary human T cells, v4 BE-eVLPs achieve 45%–60% disruption of B2M and CIITA splice sites (Fig. 4C, p. 256).
- In primary human RDEB fibroblasts (COL7A1 R185X mutation) and mouse MPS IH fibroblasts (Idua W392X), v4 BE-eVLPs achieve >95% correction with no viability difference versus untreated cells (Fig. 4A–4B, p. 256).
- Neonatal intracerebroventricular (P0 ICV) injection of v4 BE-eVLPs in mice yields 53% editing in GFP-positive cortical cells and 55% in GFP-positive mid-brain cells, but only 6.1% and 4.4% in bulk unsorted tissue due to limited transduction efficiency (Fig. 5B, p. 257).
- Systemic retro-orbital injection of 7 × 10^11 v4 BE-eVLPs in adult C57BL/6J mice achieves 63% editing in bulk liver at the Pcsk9 splice donor, with 78% reduction in serum Pcsk9 protein (Fig. 6B, 6E, p. 258).
- The 63% liver editing with v4 BE-eVLPs is 26-fold higher than v1 BE-VLP at the same dose and route (Fig. 6B, p. 258).
- Off-target editing at 14 CIRCLE-seq-nominated sites in liver was undetectable above background with v4 BE-eVLPs, versus 0.1%–0.3% at three sites with dual AAV8 delivery of ABE8e and sgRNA (Fig. 6D, p. 258).
- Serum ALT and AST levels remain within normal ranges after systemic v4 BE-eVLP injection; liver histology shows no morphological differences versus untreated (Fig. S6A–S6C, p. 258).
- Subretinal injection of v4 ABE8e-NG-eVLPs in rd12 mice achieves 21% R44X correction in RPE genomic DNA, 1.8-fold higher than ABE8e-NG lentivirus (11.5%), despite transient exposure (Fig. 7C, p. 259).
- ABE8e-NG-eVLPs and ABE8e-NG-LV both show substantial bystander editing at A3 and A8 positions, yielding missense mutations that fail to rescue visual function (Fig. 7C–7E, p. 260).
- v4 ABE7.10-NG-eVLPs achieve 12% R44X correction with virtually no bystander editing, including 11% perfect correction without bystander edits—9-fold better than ABE8e-NG-eVLP for perfect correction (Fig. 7F–7G, p. 260).
- ABE7.10-NG-eVLP treatment restores visual function by ERG to levels comparable with ABE7.10-NG-LV, but without detectable BE protein expression at 5 weeks post-injection (Fig. 7H–7J, p. 260).
- No RNA off-target editing detected in Mcm3ap or Perp transcripts with ABE8e-NG-eVLPs or ABE7.10-NG-eVLPs, versus detectable off-targets with lentiviral delivery (Fig. S7B–S7C, p. 261).
- eVLPs are produced by co-transfection of producer cells with four plasmids: cargo (BE), gag-pro-pol, envelope, and sgRNA; during production, eVLPs bud from cytoplasm and may nonspecifically package cellular proteins and RNAs (§Limitations, p. 262).
- v4 BE-eVLPs are spherical, 100–150 nm diameter by negative-stain TEM (Fig. S3A, p. 254).
- BE-eVLPs for in vivo use are concentrated 1000–3000-fold by ultracentrifugation with 20% sucrose cushion; cell culture eVLPs are concentrated 100-fold with PEG-it precipitation (§Methods, p. e3).

## Delivery-Vehicle Reorganization

**VLP/eVLP vehicle class and core architecture.** The paper establishes an engineered virus-like particle (eVLP) platform built on a murine leukemia virus (MLV) retroviral scaffold. Unlike AAV or LNP vehicles, eVLPs are DNA-free: they package pre-formed ribonucleoproteins (RNPs) comprising base editor or Cas9 protein complexed with sgRNA. The v4 generation incorporates an MMLV gag-3xNES-cargo fusion with optimized protease-cleavable linker, wild-type MMLV gag-pro-pol at 3:1 stoichiometry, and pseudotyping envelope glycoprotein (VSV-G default, or alternatives such as FuG-B2) (pp. 252–253). Particle diameter is 100–150 nm (Fig. S3A, p. 254). Production requires transient co-transfection of four plasmids in 293T producer cells, with ultracentrifugation or PEG precipitation for concentration (§Methods, p. e3).

**Tissue tropism and biodistribution.** Tropism is envelope-dependent. VSV-G pseudotyping yields broad tropism enabling liver, spleen, and CNS access after systemic or intracerebroventricular injection, but with poor diffusion through brain extracellular space (particles ~3× larger than the space width) limiting bulk CNS editing to ~4–6% despite 53–55% in GFP-enriched transduced cells (pp. 257, 256). FuG-B2 pseudotyping redirects tropism specifically to neuronal cells (Neuro-2a transduction, no 3T3 fibroblast transduction) (Fig. 3F, p. 255). After systemic injection, editing distributes primarily to liver (63%) with minor spleen signal (4.3%) and negligible heart, skeletal muscle, lung, or kidney above background (Fig. 6C, p. 258). Subretinal injection achieves RPE transduction for ocular applications (p. 259).

**Cargo capacity and payload composition.** eVLPs package protein-sgRNA RNPs, not DNA or mRNA. The cargo is limited to proteins that can be fused to gag and cleaved by MLV protease—demonstrated for base editors (ABE8e, ABE7.10-NG) and Cas9 nuclease. The v4 architecture increases cargo loading 11-fold versus v1, with ~1800 p30 capsid molecules per particle as reference (Fig. 3A, p. 254). sgRNA is co-packaged; v4 particles contain comparable sgRNA abundance to v3.4 despite lower absolute BE protein, suggesting similar active RNP numbers (p. 254). Multiplex editing with two sgRNAs is demonstrated (Fig. 3E, p. 254). The platform does not accommodate large DNA constructs or mRNA—this is inherent to the RNP packaging mechanism.

**Dosing regimen and repeat-dose feasibility.** Single-dose administration is demonstrated for all in vivo applications: systemic retro-orbital (liver/Pcsk9), neonatal ICV (CNS/Dnmt1), and subretinal (retina/Rpe65). No repeat dosing data are reported. The transient nature of RNP delivery (protein undetectable by 5 weeks post-subretinal injection) suggests no prolonged expression that would preclude redosing on pharmacological grounds, but immunogenicity against VLP components or cargo protein after repeat exposure is untested (p. 260).

**Safety and immune profile.** The DNA-free nature eliminates detectable cargo DNA in treated cells (<0.03 molecules/VLP, undetectable in cell lysate), removing insertional mutagenesis risk associated with AAV or integrating vectors (Fig. 3I–3J, p. 255). Transient RNP exposure yields minimal off-target editing: 12–900× reduction in Cas-dependent off-targets versus plasmid, >100× reduction in Cas-independent off-targets, and no detectable RNA off-target editing in ocular transcripts (pp. 255, 261). Systemic delivery of 7 × 10^11 v4 BE-eVLPs causes no elevation in liver enzymes (ALT/AST) and no histopathological changes (Fig. S6A–S6C, p. 258). However, nonspecific packaging of producer-cell proteins and RNAs is acknowledged as a limitation requiring further characterization (§Limitations, p. 262). Immunogenicity of MLV-derived particles in humans is not addressed.

## Analytical Notes

Editorial: This paper represents the first demonstration of therapeutic-level postnatal in vivo base editing using RNP-delivering VLPs, achieving liver editing efficiencies (>60%) comparable to state-of-the-art AAV-DNA and LNP-mRNA delivery for PCSK9, but with the safety advantages of transient, DNA-free delivery.

Editorial: The 26-fold improvement in liver editing efficiency from v1 to v4 architecture underscores that VLP engineering (linker optimization, NES-mediated cytoplasmic retention in producer cells, stoichiometry tuning) can overcome prior potency limitations that confined VLPs to ex vivo or local delivery applications.

Editorial: The ocular results highlight a critical payload-selection consideration for the delivery-feasibility subsystem: ABE8e-NG's wide editing window caused therapeutic failure despite high correction percentage, because bystander edits created missense mutations; the narrower-window ABE7.10-NG succeeded. This demonstrates that delivery vehicle efficiency must be paired with editor variant selection matched to the target sequence context.

Editorial: The CNS delivery data reveal a fundamental biodistribution constraint for VLPs (and likely other large viral particles): poor penetration through brain extracellular space limits bulk tissue editing even with direct intracerebroventricular injection. Future CNS applications may require convection-enhanced delivery, smaller particle designs, or intraparenchymal administration.

Editorial: The tropism-switching capability (VSV-G broad vs. FuG-B2 neuronal-restricted) positions eVLPs as a modular platform where envelope glycoprotein selection enables tissue targeting, analogous to pseudotyped lentiviral vectors but without genomic integration risk.

Editorial: For clinical translation, the production methodology (four-plasmid co-transfection, ultracentrifugation purification) will need GMP-compatible scale-up; the acknowledgment of nonspecific cellular protein/RNA co-packaging suggests that regulatory qualification of eVLP product purity will be critical.
