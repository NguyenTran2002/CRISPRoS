---
schema_version: v1
paper_id: raguram-2022-therapeutic-in-vivo-delivery-gene-editing
subsystem: delivery
source_title: Therapeutic in vivo delivery of gene editing agents
source_authors:
- Raguram A
- Banskota S
- Liu DR
source_year: 2022
source_venue: Cell
source_doi: 10.1016/j.cell.2022.03.045
license_tier: cc_by_redistributable
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1682
source_page_count: 22
source_word_count_estimate: 6600
---

## Bibliographic

Raguram A, Banskota S, and Liu DR (2022). "Therapeutic in vivo delivery of gene editing agents." *Cell* 185, 2806–2827. DOI: 10.1016/j.cell.2022.03.045. Review article comprehensively surveying viral (AAV, lentivirus, adenovirus), lipid nanoparticle (LNP), and virus-like particle (VLP) delivery systems for CRISPR-based gene editing agents in vivo.

## Atomic Claims

- AAV is a ~25 nm non-enveloped icosahedral virus with packaging capacity of ~5 kb of single-stranded DNA, leaving ~4.7 kb for transgene cassette after ITR requirements (p. 2810).
- Split-intein dual-AAV protein trans-splicing achieves 4.5-fold higher base editing efficiency than mRNA trans-splicing across multiple tissues in mice (p. 2810).
- Dual-AAV split-intein delivery achieved up to 30% correction of LMNA mutation in HGPS mouse heart tissue (p. 2810).
- Dual-AAV9 ABE targeting Pcsk9 achieved 60% base editing in mouse liver, with 6.8-fold reduction in serum Pcsk9 and 3.3-fold reduction in serum cholesterol (p. 2810).
- Single-AAV CjCas9 (2.95 kb, PAM N4RYAC) achieved 20% indels in retina/RPE cells in mouse AMD model (p. 2811).
- Single-AAV SaCas9 (3.2 kb) with one or two sgRNA cassettes used in ongoing clinical trial for LCA10 (CEP290) via subretinal administration (p. 2811).
- Self-inactivating CRISPR-Cas9 AAV systems using guide RNAs targeting the Cas9 enzyme achieve temporal control but incomplete editor extinction, with cleaved AAV products found integrated at on-target genomic locus (p. 2811).
- Davidson lab's Xon small-molecule-controlled alternative splicing system enables drug-regulated AAV transgene expression; a smaller Xon version fits with SaCas9 in single AAV (p. 2811).
- Lentiviral vectors accommodate up to 10 kb cargo DNA and efficiently transduce both dividing and non-dividing cells; integrase-deficient lentiviral vectors (IDLVs) persist episomally with residual genomic integration frequency (p. 2812).
- Intravenously administered LNPs predominantly accumulate in liver via ApoE lipoprotein coating and LDL receptor-mediated hepatocyte uptake (p. 2813).
- LNP-delivered SpCas9 mRNA with chemically modified sgRNA achieved 80% editing and undetectable serum Pcsk9 in mice (p. 2813).
- TT3-based lipid-like nanoparticles achieved 30% indels at Pcsk9 in mouse liver (p. 2813).
- Bioreducible LNPs with disulfide bonds achieved 20% editing of Pcsk9 and 39% editing of Angptl3 in mouse liver (p. 2813).
- Phase 1 clinical trial of an mRNA LNP approach for in vivo liver editing in patients with hereditary transthyretin amyloidosis: 0.1 mg/kg dose yielded 53% serum TTR reduction, 0.3 mg/kg yielded 87% reduction, with minimal adverse effects reported (p. 2814).
- Cynomolgus monkey preclinical data for LNP-Cas9-mRNA targeting TTR: 73% TTR disruption in liver, >94% serum TTR protein reduction sustained over 12 months (p. 2814).
- LNP-delivered ABE mRNA achieved >60% base editing to disrupt PCSK9 splice site in cynomolgus monkeys, with 90% sustained serum PCSK9 knockdown over >8 months and 60% blood cholesterol reduction (p. 2815).
- SORT LNPs redirect delivery from liver to lung or spleen by adding fifth charged lipid component; lung-targeting SORT LNPs achieved 15% editing of bulk lung tissue with Cas9 mRNA/sgRNA (p. 2815).
- Anti-CD5 antibody-conjugated LNPs targeted T cells for transient CAR generation in vivo (Rurik et al. 2022) but not yet applied to gene editing agents (p. 2815).
- VLPs derived from retroviral scaffolds package mRNA or protein/RNP cargo transiently, avoiding DNA-based risks of persistent expression or genomic integration (p. 2816).
- MS2 coat protein/MS2 aptamer system packages 5–6 copies of mRNA per VLP, improved over Ψ packaging limited to ~2 copies (p. 2816).
- Engineered VLPs (eVLPs) based on Moloney MLV with optimized protease-cleavable linker, nuclear export sequences, and component stoichiometry achieved: >95% editing in HEK293T, 3T3 fibroblasts >80%, Neuro-2a >90%, primary human/mouse fibroblasts >90%, primary human T cells 50–60% (p. 2818).
- eVLP systemic IV delivery in mice: 63% Pcsk9 editing in liver, 78% serum Pcsk9 knockdown; subretinal injection achieved 20–30% RPE editing in genetic blindness model with functional improvement (p. 2818).
- eVLP local brain injection achieved 5% bulk editing, 60% editing in VLP-transduction-enriched cells (p. 2818).
- eVLPs showed substantially minimized off-target DNA base editing in mouse liver relative to AAV delivery and minimized off-target RNA base editing in mouse retina relative to lentiviral delivery (p. 2818).
- PEG10-based SEND platform packages desired mRNA cargos including Cas9; uses endogenous mammalian protein scaffold potentially offering reduced immunogenicity versus retroviral VLPs (p. 2819).

## Delivery-Vehicle Reorganization

### Vehicle Class: AAV (Adeno-Associated Virus)

AAV is the most clinically mature viral vector, with FDA-approved therapies and established safety profiles for gene augmentation. For gene editing, the ~4.7 kb cargo limit is the critical constraint: canonical SpCas9 alone exceeds this capacity, forcing dual-AAV or small-Cas strategies. Dual-AAV split-intein systems achieve 9–60% editing across liver, eye, CNS, heart, and skeletal muscle, with 4.5-fold higher efficiency for protein trans-splicing versus mRNA trans-splicing (p. 2810). Single-AAV approaches using compact Cas orthologs (SaCas9 3.2 kb, CjCas9 2.95 kb, Nme2Cas9 3.24 kb, SauriCas9 3.18 kb) reduce manufacturing complexity and total dose, with ongoing LCA10 clinical trial using SaCas9 subretinally (p. 2811). Tissue tropism is serotype-dependent: AAV9 for cardiac/skeletal muscle plus liver, engineered variants expanding CNS and muscle access. Persistent episomal expression creates safety liabilities—prolonged Cas9 expression risks off-target editing and immune-mediated clearance of edited cells. Temporal control strategies include self-inactivating guides, drug-responsive Xon splicing switches, and tissue-specific miRNA/Acr regulation (p. 2811).

### Vehicle Class: LNP (Lipid Nanoparticle)

LNPs represent the most clinically advanced non-viral platform, with FDA approval for intravenous siRNA delivery to hepatocytes (Adams et al., 2018) and intramuscular mRNA COVID-19 vaccine delivery (Baden et al., 2021; Polack et al., 2020). For gene editing, LNPs predominantly target liver after IV administration via ApoE-LDLR-mediated hepatocyte uptake. Encapsulated cargo is typically modified mRNA (N1-methylpseudouridine) plus chemically modified sgRNAs (2'O-methylation, phosphorothioate linkages), though some formulations package Cas9 RNPs (SORT LNPs with cationic lipids) (p. 2815). Liver editing efficiencies are high: 80% Pcsk9 disruption in mice, >60% PCSK9 base editing in NHPs with 90% sustained protein knockdown, and first human in vivo gene editing clinical data showing dose-dependent 53–87% serum TTR reduction with good safety (p. 2814). Non-liver delivery remains the critical gap. Local injection achieves retinal/inner ear access; systemic redirection uses SORT LNPs (lung 15% editing, spleen) or antibody conjugation (anti-CD5 for T cells, not yet for editing). LNPs enable repeat dosing and transient expression, minimizing off-target and immunogenicity risks versus viral persistence.

### Vehicle Class: Lentivirus and Adenovirus

Lentiviruses offer the largest cargo capacity (~10 kb) and transduce dividing and non-dividing cells, but genomic integration risk and residual integration in IDLVs limit in vivo gene editing applications despite ex vivo CAR-T success (p. 2812). Subretinal ABE delivery achieved 15% editing and visual function restoration in Rpe65 mouse model, but clinical translation faces genotoxicity, immunogenicity, and manufacturing cost barriers (p. 2812). Adenovirus (36 kb capacity, high titers) achieved 28% Pcsk9 base editing and 58–36% prime editing in neonatal/adult mouse liver, but strong immunogenicity generates neutralizing antibodies and T cell-mediated cytotoxicity, compromising repeat dosing and edited cell persistence (p. 2812–2813).

### Vehicle Class: VLP/Virus-Like Particles

VLPs occupy an intermediate niche, combining viral delivery efficiency with non-viral transient cargo kinetics. Retroviral-derived VLPs package mRNA via Ψ or MS2cp/MS2apt systems (5–6 copies/mRNA per particle) or protein/RNP via gag-fusion with protease-cleavable linkers. Early RNP-VLPs showed >90% in vitro editing but <10% in vivo. Engineered VLPs (eVLPs) with optimized linker cleavage, nuclear export sequences, and stoichiometry achieve the highest reported RNP-VLP in vivo efficiencies: 63% hepatic Pcsk9 editing IV, 20–30% RPE editing subretinally with functional rescue, and broad cell-type coverage in vitro (p. 2818). Critically, eVLPs minimize off-target DNA and RNA editing versus persistent AAV and lentiviral delivery. PEG10-based SEND platform offers a fully human protein scaffold potentially reducing immunogenicity, though in vivo editing efficiency requires further development (p. 2819). Tropism is modular via envelope glycoprotein exchange, but large-scale manufacturing and additional organ delivery validation are needed for clinical translation.

### Cargo Composition and Dosing Implications

| Vehicle | Cargo format | Persistence | Repeat dose | Key tissue(s) | Maturity |
|--------|-------------|-------------|-------------|-------------|----------|
| AAV | ssDNA (episomal) | Years | No (immunity) | Liver, retina, CNS, muscle | Clinical (LCA10) |
| LNP | mRNA + sgRNA (or RNP) | Days | Yes | Liver (IV); lung/SORT; local eye/ear | Clinical (transthyretin amyloidosis) |
| Lentivirus | RNA→integrated DNA | Permanent | No | Ex vivo > in vivo | Clinical (ex vivo) |
| Adenovirus | dsDNA (episomal) | Weeks-months | No | Liver | Preclinical |
| VLP | mRNA or RNP protein | Hours-days | Likely yes | Liver, retina; modular | Preclinical |

The choice between vehicles hinges on target tissue accessibility, required editing duration (transient for safety, persistent for correction), payload size (base editors ~1 kb smaller than prime editors, fitting dual-AAV more readily), and immune considerations. For liver targets, LNPs are now clinically validated with superior safety for transient editing; AAV offers higher efficiency but with persistence liabilities. For non-liver systemic delivery, engineered AAV capsids and SORT LNPs are competing approaches, with VLPs as an emerging hybrid. For local ocular delivery, subretinal AAV (clinical) and VLP (preclinical) both achieve therapeutic editing levels.

## Analytical Notes

Editorial: This review is authored by David Liu's group, who developed base editors, prime editors, and eVLPs; the favorable framing of VLP/eVLP technology and the detailed discussion of its advantages should be read with awareness of this intellectual and commercial interest (Liu is cofounder of Beam, Prime, and Nvelop Therapeutics).

Editorial: The hereditary transthyretin amyloidosis (Gillmore et al., 2021) clinical data cited here represents the first published evidence of systemic in vivo CRISPR editing in humans, establishing LNP-mRNA as the current benchmark for liver-targeted therapeutic gene editing.

Editorial: The comparison between dual-AAV9 (60% Pcsk9 editing, persistent expression) and LNP-ABE (>60% PCSK9 in NHPs, transient mRNA) for PCSK9 lowering is consequential—LNP transient expression achieved comparable efficacy without permanent foreign protein expression, supporting the shift toward non-viral delivery for liver indications where repeat dosing may be needed.

Editorial: The eVLP hepatic efficiency (63% Pcsk9) approaching AAV/LNP levels while maintaining transient RNP kinetics is a notable advance; however, the technology remains preclinical with manufacturing scale-up unproven, distinguishing it from the clinical maturity of AAV and LNP platforms.

Editorial: The authors explicitly note that efficient systemic non-liver delivery remains the major unsolved challenge across all platforms; this gap determines which tissues are accessible for in vivo gene editing in the near term (liver, eye) versus longer-term development (CNS, muscle, HSC in vivo).
