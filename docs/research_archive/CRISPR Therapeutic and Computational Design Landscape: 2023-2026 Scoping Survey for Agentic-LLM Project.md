# CRISPR Therapeutic & Computational Design Landscape (2023–2026): A Scoping Survey for an Agentic-LLM Final Project

**TL;DR**
- The clinical CRISPR landscape changed materially in 2023–2025: Casgevy (exa-cel) is the first approved CRISPR therapy (FDA 2023 SCD; 2024 TDT), several base-editing programs are now in Phase 1/2 or 3 (BEAM-101/risto-cel, VERVE-101/-102, NTLA-2001/nex-z), the first prime-editing therapy (PM359, Prime Medicine) was dosed in a patient in 2024, and a fully bespoke n-of-1 base-editing therapy was used in a CPS1-deficient infant (Musunuru et al., NEJM 2025). The dominant clinical edit strategy is still SpCas9 + DSB at an HSPC-accessible regulatory locus (BCL11A enhancer, HBG1/2 promoter); base editing is the fastest-growing modality; prime editing is at proof-of-concept; CRISPRa/i and epigenome editing remain almost entirely preclinical.
- The project as scoped is **technically feasible but largely redundant with CRISPR-GPT (Qu et al., *Nat. Biomed. Eng.* 2025/2026, biorxiv 2024.04.25.591003)**, an LLM agent with multi-mode natural-language design across knockout/base-editing/prime/epi-editing, an integrated 288-task gene-editing benchmark, and a published Stanford wet-lab validation. To be novel, the user must either (a) explicitly differentiate on therapy-design reasoning over monogenic disease (CRISPR-GPT is research-experiment-oriented, not therapy-design-oriented), (b) push hard on a rigorous evaluation rubric (faithfulness, citation grounding, hallucination on real ClinVar variants), or (c) become the first system that explicitly reasons about *delivery and tissue accessibility constraints*. Sickle cell is now an over-saturated demo case (≥4 SCD CRISPR programs in clinic, sgRNAs and biology are public), but it remains the cleanest *deep-eval* case because everything is published and benchmarkable; pair it with a less-trodden disease (cystic fibrosis F508del, DMD exon-skip, or an in-vivo liver target like TTR/PCSK9) to demonstrate breadth.
- Doench Rule Set 2 (Azimuth) and CFD are not obsolete, but they are no longer state of the art. Modern benchmarks (Zhang et al., *Brief. Bioinform.* 2023; Konstantakos et al., 2022; DeepMEns 2024) consistently show DeepSpCas9, DeepHF, and CRISPRon outperforming Rule Set 2 on large datasets, while CRISPOR still ships Doench-2016/Azimuth + CFD as defaults in the public web tool. For a 2026 system, plan to expose CFD + at least one deep model (DeepSpCas9 or CRISPRon) and treat Rule Set 2 as a baseline, not the gold standard. CRISPR-addressable monogenic-disease space is widely cited as ~89% of ClinVar pathogenic variants by prime editing in principle (Anzalone et al., *Nature* 2019), ~30–60% by base editing depending on PAM/window, but the *delivery-accessible* fraction in 2026 is a small fraction of that — overwhelmingly ex-vivo HSPCs, hepatocytes via LNP, and retina via AAV.

---

## 1. Clinical-Stage CRISPR Therapies (as of mid-2026)

| Product | Sponsor | Disease | Target gene / locus | Cas / editor | Edit strategy | Status (2026) |
|---|---|---|---|---|---|---|
| **Casgevy (exa-cel; CTX001)** | Vertex / CRISPR Therapeutics | Sickle cell disease (SCD) and transfusion-dependent β-thalassemia (TDT) | *BCL11A* +58 erythroid enhancer (GATA1 motif) | SpCas9 RNP, electroporation into autologous CD34+ HSPCs | NHEJ → indels disrupting GATA1 binding, derepress *HBG1/2* → HbF | **FDA-approved Dec 2023 (SCD), Jan 2024 (TDT)**; warning for off-target editing risk added Aug 2025 (FDA Casgevy package insert, 2025 update). |
| **Reni-cel (renizgamglogene autogedtemcel; EDIT-301)** | Editas Medicine | SCD; TDT | *HBG1*/*HBG2* promoter (BCL11A binding site) | AsCas12a (Acidaminococcus Cas12a) RNP, ex-vivo HSPCs | NHEJ → mimics HPFH | Phase 1/2 RUBY (NCT04853576) and EDITHAL (NCT05444894); positive NEJM publications in SCD and β-thalassemia (Sharma et al., *NEJM* 2025, 10.1056/NEJMoa2415550 and 2501277). |
| **BEAM-101 (ristoglogene autogetemcel; risto-cel)** | Beam Therapeutics | SCD | *HBG1/2* promoter | Adenine base editor (ABE) ex-vivo, CD34+ HSPCs | A•T→G•C base edit, recreates HPFH-like SNP | Phase 1/2 BEACON (NCT05456880); 17 patients with HbF >60% at EHA 2025 (Beam press release, Dec 2025; Nat. Biotechnol. *News & Views*, 2024 doi:10.1038/s41587-024-02517-4). |
| **VERVE-101 / VERVE-102** | Verve Therapeutics (Lilly partnership) | Heterozygous familial hypercholesterolemia / ASCVD | *PCSK9* (splice-donor A→G) | Adenine base editor (ABE) mRNA + sgRNA in LNP (VERVE-102 uses GalNAc-LNP) | In-vivo liver base editing | VERVE-101 first human PoC at AHA 2023; VERVE-102 Heart-2 Phase 1b ongoing 2025 with up to 69% LDL-C reduction (Verve Form 8-K 2025; CGTLive April 2025). |
| **VERVE-201** | Verve | Homozygous FH | *ANGPTL3* | ABE in GalNAc-LNP | In-vivo liver base editing | Phase 1b Pulse-1 (NCT06164730 family); ongoing. |
| **NTLA-2001 / nexiguran ziclumeran (nex-z)** | Intellia / Regeneron | ATTR amyloidosis (hereditary and wild-type, with cardiomyopathy and polyneuropathy) | *TTR* | SpCas9 mRNA + sgRNA in LNP, IV | In-vivo liver knockout (NHEJ) | Phase 3 MAGNITUDE (cardiomyopathy) and MAGNITUDE-2 (hereditary) enrolling. First-in-human published Gillmore et al., *NEJM* 2021 384:493. |
| **PM359** | Prime Medicine | Chronic granulomatous disease (CGD) | *NCF1* | Prime editor (autologous HSPCs) | Prime editing (precise base correction) | First-ever prime-editing patient dosed; preliminary efficacy reported May 2025 (CRISPR Medicine News, May 21, 2025). |
| **k-abe (n-of-1, "Baby KJ")** | CHOP / Penn (Musunuru, Ahrens-Nicklas) | CPS1 deficiency | *CPS1* | Adenine base editor in LNP | In-vivo liver base editing | Compassionate-use n=1; first patient dosed Feb 2025; Musunuru et al., *NEJM* 2025, 10.1056/NEJMoa2504747. |
| **HG302 / GEN6050X / CRD-TMH-001** | Huidagene; others | Duchenne muscular dystrophy | *DMD* exon 50/51 skip | Cas12Max / dual-AAV CBE / dCas9 activation | Exon skipping or activation | Early clinical (first patient HG302 Dec 2024; review: Padmaswari et al., *J. Neuromuscul. Dis.* 2025). |
| **Lyfgenia (lovotibeglogene autotemcel; lovo-cel)** | bluebird bio | SCD | Adds *HBB^A-T87Q* via BB305 lentivirus | **Lentiviral gene addition – NOT CRISPR** | Gene addition, not editing | FDA-approved Dec 2023; black-box warning for hematologic malignancy (FDA press release Dec 8, 2023; Lyfgenia HCP product info). **The user must NOT classify Lyfgenia as a CRISPR therapy.** |

**Published / disclosed sgRNA sequences.** The primary published guides are:
- **Casgevy/exa-cel** — sg1617, targets the +58-kb *BCL11A* erythroid enhancer disrupting a TGN7-9WGATAR (GATA1/TAL1) motif. The original mapping was Canver et al., *Nature* 2015 (PMID 26375006). The Frangoul et al. *NEJM* 2021 (10.1056/NEJMoa2031054) paper places the spacer sequence in the Supplementary Appendix and confirms NGG PAM. Independent characterizations of "sg1617" appear in Wu et al., *Nat. Med.* 2019;25:776 and the Bauer-lab academic protocol NCT06647979. The exa-cel guide is widely reported in academic literature as targeting position chr2:60,495,265 (hg19) within the +58 DHS; the FDA Casgevy package insert (FDA media 174615) describes the mechanism but does not redisclose the spacer.
- **DeWitt et al., *Sci. Transl. Med.* 2016** — "G10" sgRNA targeting *HBB* near the E6V (rs334) sickle SNP, used with single-stranded oligonucleotide donor for HDR. This is the academic foundation of the direct-correction strategy.
- **Newby/Liu, *Nature* 2021** (10.1038/s41586-021-03609-w) — ABE8e-NRCH + sgRNA targeting the SCD codon for HBB^S → HBB^G-Makassar (E6V → E6A). Spacer sequence given in Supplementary.
- **Everette/Newby/Liu, *Nat. Biomed. Eng.* 2023** (10.1038/s41551-023-01026-0) — pegRNA for prime editing the *HBB* SCD allele back to wild-type in patient HSPCs, 15–41% correction.
- **Anzalone et al., *Nature* 2019** — original PE3 pegRNAs for installing/correcting *HBB* E6V (44%/26–52% correction in HEK293T).
- **VERVE-101/102** — adenine base-editor sgRNA targeting *PCSK9* splice-donor (A→G in canonical donor, ablating exon 1 splicing); described in Musunuru et al., *Nature* 2021 (10.1038/s41586-021-03534-y) and Lee et al., *Circulation* 2023 (10.1161/CIRCULATIONAHA.122.062132). Verve confirms VERVE-101 and -102 share the *same* guide RNA, differing only in LNP delivery.
- **NTLA-2001** — sgRNA targeting *TTR* exon 2/3 for inactivation; Gillmore et al., *NEJM* 2021;385:493.

> **Flag (contested/sparse):** Several sponsors (Vertex, Editas, Beam) have not published the exact 20-nt spacer sequences in the FDA labels; the public sequence for sg1617 is inferred from Bauer-lab academic publications, not from the Vertex IND. For an LLM agent that "outputs" a guide RNA for SCD, treat the academic Bauer/Canver sg1617 spacer as the canonical reference, not a redisclosure of the proprietary Casgevy sequence.

---

## 2. Edit-Strategy Taxonomy (2023–2026)

Reviews now consistently use a four-class taxonomy (Pacesa, Pelea & Jinek, *Cell* 2024, 187:1076; Anzalone, Koblan & Liu, *Nat. Biotechnol.* 2020, 38:824; Flugel et al., *Nat. Rev. Bioeng.* 2025; Cetin et al., *Expert Rev. Mol. Med.* 2025; Xu et al., *J. Transl. Med.* 2024 22:1257):

1. **CRISPR nucleases (DSB-based)** — SpCas9, SaCas9, Cas12a; repair via NHEJ (knockout, splice/regulatory disruption) or HDR with template (precise correction; rare in vivo). **Largest clinical share** today: Casgevy, Reni-cel, NTLA-2001, most DMD candidates.
2. **Base editors** — CBEs (C→T) and ABEs (A→G); Cas9 nickase + deaminase. Dominant in vivo modality (Verve, Beam-101, KJ-CPS1) because no DSB.
3. **Prime editors** — Cas9 nickase + reverse transcriptase + pegRNA; can install all 12 substitutions, small indels, and (with PASSIGE/PASTE) gene-sized integrations. PM359 is the first in clinic; Prime Medicine and Beam preclinical pipelines are ramping.
4. **Epigenome editing / CRISPRa / CRISPRi / RNA editing** — dCas9-fused VPR/KRAB/p300/DNMT3A. Predominantly research stage; CRD-TMH-001 (DMD dCas9-VPR; NCT05514249) is one of the very few clinical examples and reported equivocal data.

**Approximate clinical-pipeline share (Feb 2026, from CRISPR Medicine News register tracking ~250 trials, ~150 active):** ~60–65% classic Cas9/Cas12a + DSB; ~25–30% base editing; ~3–5% prime editing; <5% combined CRISPRa/i, epigenome editors, RNA editors, CRISPR-CAST/transposases. Phase 3 trials are essentially all SpCas9 + DSB at hemoglobinopathy loci or *TTR*; Casgevy is the only approved product. (CRISPR Medicine News Clinical Trials Register, 2026; Innovative Genomics Institute "CRISPR Clinical Trials: A 2025 Update".)

---

## 3. sgRNA Scoring Functions in 2024–2026

**Is Doench 2016 (Rule Set 2 / Azimuth) still standard? Mostly yes as a default and reference, but no longer state of the art.**

- **CRISPOR** (Haeussler et al., *Genome Biol.* 2016; Concordet & Haeussler, *NAR* 2018) still defaults its on-target column to **Doench 2016 / Azimuth 2.0** (an updated implementation of Rule Set 2) and its off-target specificity column to the **CFD score** (Doench et al., *Nat. Biotechnol.* 2016) plus the legacy **MIT** score for ranking. The CRISPOR manual (Otago archive 2020 PDF; current site crispor.gi.ucsc.edu, 2024+) explicitly says "we do not recommend the other algorithms anymore" for the public default. CRISPOR also exposes Moreno-Mateos (T7-transcribed guides), DeepCpf1 for Cas12a, and saCas9 efficiency.
- The Bioconductor **crisprScore** package (Hoberecht et al., 2022; current vignette 2024) bundles Rule Set 1, Azimuth (Rule Set 2), DeepHF, DeepSpCas9, CRISPRater, DeepCpf1 (enPAM+GB), CRISPRai, CasRx-RF, and CFD. It is the most current canonical package and what the user should integrate.
- **Modern benchmarks**: Zhang et al., *Brief. Bioinform.* 2023 (PMID 37930031, "Benchmarking deep learning methods for predicting CRISPR/Cas9 sgRNA on- and off-target activities") evaluates 10 deep models on 9 public datasets; Konstantakos et al., *Brief. Bioinform.* 2022 ("Using traditional ML and DL methods…", 24:bbad131) benchmarks 11 models. Both find **DeepHF, DeepSpCas9, and CRISPRon** consistently among the best generalizers; DeepCRISPR is now considered weaker than Rule Set 2/Azimuth in independent tests (Kim et al., *Sci. Adv.* 2019, eaax9249). Newer entrants since 2024: DeepMEns (Ding et al., *Brief. Funct. Genomics* 2024, elae043), CrnnCrispr (Zhu et al., *IJMS* 2024), ChromeCRISPR (biorxiv 2025.04.16.649183) — all incrementally beat DeepSpCas9 on individual test sets.
- **Off-target**: **CFD** (Doench 2016) remains the field default and still has the highest AUC (~0.91 on 4-mismatch validated datasets in the original CRISPOR paper). Newer deep-learning off-target scorers — CRISPR-Net, CRISTA, DeepCRISPR-OT, CRISPR-IP — outperform CFD in benchmarks (Zhang 2023) but have not displaced CFD operationally because they are slower, harder to deploy, and less interpretable. For high-stakes therapeutic design, the field uses **empirical genome-wide assays** (GUIDE-seq, CIRCLE-seq, CHANGE-seq, ONE-seq, Digenome-seq) instead of in-silico scoring (used by Verve for VERVE-101 — 244 sites tested by ONE-seq + Digenome-seq).
- **Deprecated/avoid**: MIT crispr.mit.edu site (offline since ~2018); the original Sanger WGE; many tools cited in pre-2020 reviews (sgRNA Scorer 2.0, CRISPRpred — outperformed in modern benchmarks).

**Practical guidance for the project**: expose CFD as the default off-target score and at least one of {DeepSpCas9, CRISPRon, DeepHF} for on-target. Carry Rule Set 2 (Azimuth) as a baseline. **Do not rely solely on Rule Set 2** — the user's pre-2024 LLM training data probably overweights it.

---

## 4. Cas Variants in Clinical or Near-Clinical Use

| Variant | PAM | Clinical / preclinical use | Key reference |
|---|---|---|---|
| **SpCas9 (wild-type)** | NGG | Casgevy (sg1617); NTLA-2001; most academic SCD work | Jinek et al., *Science* 2012; Frangoul *NEJM* 2021 |
| **SaCas9** (small, AAV-friendly) | NNGRRT | DMD AAV approaches (preclinical); Editas EDIT-101 LCA10 (now discontinued) | Ran et al., *Nature* 2015; Maeder et al., *Nat. Med.* 2019 |
| **AsCas12a (Cpf1)** | TTTV | **Reni-cel (Editas, RUBY/EDITHAL)** — only Cas12a in late-stage clinical use | Sharma et al., *NEJM* 2025 |
| **enCas12a** | expanded TTYN | CRISPR-GPT in vitro use; preclinical | Kleinstiver lab |
| **SpCas9-NG** | NG | Preclinical; expands target range | Nishimasu, *Science* 2018 |
| **xCas9** | NG, GAA, GAT | Largely supplanted by SpG/SpRY | Hu et al., *Nature* 2018 |
| **SpG** | NGN | Preclinical; broader targeting | Walton et al., *Science* 2020 |
| **SpRY** ("near-PAMless") | NRN > NYN | Used in academic SCD-correction prime editing (Liao et al., *Nat. Commun.* 2022, ABE8e-SpRY); preclinical | Walton et al., *Science* 2020 |
| **eSpCas9 / SpCas9-HF1 / HiFi Cas9** | NGG | Higher fidelity for therapeutics; HiFi Cas9 used in Porteus/Stanford gcHBB-SCD program (Cromer et al., *Nat. Med.* 2021) | Slaymaker, *Science* 2016; Vakulskas, *Nat. Med.* 2018 |
| **ABE8e variants (ABE8e-NRCH, ABE8e-SpRY)** | NRCH / NRN | Newby 2021 SCD HSPC; Liao 2022 β-thalassemia | Newby et al., *Nature* 2021 |
| **Cas13 (RfxCas13d, CasRx)** | n/a (RNA targeting) | RNA-editing programs (e.g., Wave, HuidaGene HG202 for retinal disease) | Konermann, *Cell* 2018 |
| **OpenCRISPR-1** | NGG | **AI-designed**; only proof-of-concept in human cells; >400 mutations from SpCas9; open-source on GitHub (Profluent-AI/OpenCRISPR) | Ruffolo, Nayfach, Gallagher, Bhatnagar et al., *Nature* 2025; Profluent press release Apr 22, 2024 |

**OpenCRISPR-1 specifics**: trained ProGen2 on 26.2 Tb of microbial genomes (CRISPR–Cas Atlas: 1.2M operons, 240k Cas9s); 350k generated proteins; 209 tested in human cells; OpenCRISPR-1 is a drop-in NGG SpCas9 replacement compatible with canonical sgRNAs and base/prime/epi editing fusions. It is **not** in clinical use.

> **Flag (sparse):** AI-designed gene editors are still scientifically nascent (one peer-reviewed paper); claims of "improved specificity vs. SpCas9" should be reported as the authors' result, not as established fact.

---

## 5. Existing LLM / Agentic Tools for CRISPR Design

This is the most important section for project novelty. **A direct competitor exists.**

- **CRISPR-GPT** (Qu, Huang, Cousins, … Cong, *Nat. Biomed. Eng.* 2025; correction Feb 2026; preprint biorxiv 2024.04.25.591003 v1 Apr 2024 → v4 July 2025; arxiv 2404.18021; code github.com/cong-lab/crispr-gpt-pub). The flagship academic system. Multi-agent (User-Proxy / LLM Planner / Task Executor / Tool Provider). Three modes (Meta / Auto / Q&A). Supports knockout, base editing, prime editing, CRISPRa/i. Tasks include CRISPR system selection, sgRNA design with on/off-target scoring via external tools, delivery method recommendation, protocol drafting, NGS analysis. Validated wet-lab in lung adenocarcinoma (Cas12a knockout of 4 genes) and melanoma (dCas9 activation of 2 genes). Published evaluation framework: **Gene-editing Bench, 288 test cases**. Stanford Medicine press release Sept 2025 explicitly frames CRISPR-GPT as a "copilot for non-specialists" — i.e., the same design center as the user's project.
- **GeneGPT** (Jin, Yang, Chen, Lu, *Bioinformatics* 2024 40:btae075; arxiv 2304.09667; github.com/ncbi/GeneGPT). NCBI tool-augmented LLM for genomics QA via NCBI E-utils / BLAST APIs. Solves the **GeneTuring** benchmark (450 questions, 9 categories) at 0.83 vs. ChatGPT 0.12. Critical reference design pattern (in-context API demos + augmented decoding). **Does not design CRISPR therapies**, but its tool-use scaffold is exactly what the user needs.
- **BioChatter** (Lobentanzer et al., *Nat. Biotechnol.* 2024; biorxiv 2305.06488; github.com/biocypher/biochatter). General-purpose open-source Python framework: prompt engineering, KG querying via BioCypher, RAG, model chaining. Not CRISPR-specific but a strong substrate for the user's UI and orchestration layer.
- **Profluent ProGen2 / Protein2PAM / proseLM / ProGen3** (Profluent media releases 2023–2025) — protein-design LLMs for Cas-family generation. These are *generative model* services, not user-facing CRISPR-therapy chat agents. OpenCRISPR-1 is the artifact, not an interface.
- **Generic "ChatGPT for CRISPR" content** — there are blog posts and a few small GitHub repos (e.g., several "CRISPR-ChatGPT plugin" projects under <100 stars), but no serious published agentic systems besides CRISPR-GPT and GeneGPT.
- **Commercial design platforms** that use LLMs as front-end/co-pilots: Benchling AI, Synthego CRISPRevolution Design Tool, IDT Alt-R Predesign — all use ML for guide ranking but do **not** expose a true agentic LLM that orchestrates multi-step therapy reasoning. No end-to-end "natural-language → CRISPR therapy proposal" commercial product is in the public literature.
- **General biomedical agents**: TxAgent (Shi et al., 2025), GenoTEX, ToolAgent, and Coscientist (Bran et al., *Nat. Mach. Intell.* 2024) — do not specifically target CRISPR therapy design.

> **Flag (direct overlap):** CRISPR-GPT is the user's nearest competitor and explicitly markets to "any scientist via natural conversation" and "non-experts." The user must read both the Nature Biomedical Engineering paper and the bioRxiv to identify gaps. Promising gaps (i.e., places CRISPR-GPT does *not* go deep): explicit *therapeutic* reasoning (delivery, accessible cell types, regulatory-relevant off-target review); reasoning over patient variants from ClinVar; faithfulness/hallucination evaluation on *clinical* outputs; matching strategies to *delivery constraints* per disease; prime-editing pegRNA design with full PBS/RTT optimization (Anzalone & Liu space).

---

## 6. Evaluation Methodologies

### 6a. sgRNA design benchmark datasets

- **Doench 2014/2016** (Doench et al., *Nat. Biotechnol.* 2014;32:1262 and 2016;34:184) — the canonical FC + RES datasets (~5,000 sgRNAs across 15 genes) underlying Rule Set 1/2 and Azimuth.
- **Moreno-Mateos 2015** (*Nat. Methods* 12:982) — T7-transcribed in-vitro guides, zebrafish-relevant; CRISPRscan (crisprscan.org, last updated 2024) is the live tool.
- **Kim HT_Cas9_Train/Test** (Kim et al., *Sci. Adv.* 2019, eaax9249) — 12,832 target sequences in human cells; underlies DeepSpCas9 training/evaluation. **Currently the most-used large-scale benchmark for SpCas9 on-target.**
- **DeepHF dataset** (Wang et al., *Nat. Commun.* 2019;10:4284) — ~60,000 sgRNAs across 20,000 genes; WT-SpCas9, eSpCas9, SpCas9-HF1.
- **GUIDE-seq, CIRCLE-seq, CHANGE-seq** datasets (Tsai 2015; Tsai 2017; Lazzarotto et al., *Nat. Biotechnol.* 2020) — gold-standard off-target experimental ground truth, used for off-target scorer evaluation.
- **Newer (2023–2026)**: Guide-Bench/CRISPR-Bench fragments inside Zhang et al. *Brief. Bioinform.* 2023; ChromeCRISPR (2025) reuses the DeepHF data; no consensus 2025 "next-gen" benchmark has emerged. **For prime editing**, benchmarks remain dataset-poor — Mathis et al., *Cell* 2024 (Doman/Liu) and Yu et al., *Nat. Biotechnol.* 2023 (DeepPrime) are current standards.

### 6b. Variant ↔ validated-sgRNA databases

- **ClinVar** (NCBI) — primary pathogenic-variant source; ~75,000+ pathogenic/likely-pathogenic SNVs as of 2024 (Liu group analysis).
- **GenomeCRISPR** — partly *deprecated*; iCSDB (Choi et al., *NAR* 2021;49:D956) calls it "obsolete." Use only as a historical resource.
- **BioGRID ORCS** — *active*, current build version 2.0.18 (Feb 2024 update per re3data.org), 2,217 screens / 418 publications / 825 cell lines; orcs.thebiogrid.org. Curates CRISPRn/CRISPRa/CRISPRi screens with phenotype data; not a clinical-sgRNA database.
- **DepMap** (Broad/Sanger, depmap.org) — primary live source for genome-wide CRISPR essentiality screens; 2025 release adds 25 new screens; useful for "is this gene essential in the relevant cell type?" reasoning.
- **CRISPRBrain** (Tian et al., *Nat. Neurosci.* 2021; crisprbrain.org) — CRISPRi/a screens specifically in human iPSC-derived neurons; useful for CNS reasoning but narrow.
- **iCSDB** (Choi et al., *NAR* 2021) — integrates DepMap + ORCS for cancer cell lines.
- **No comprehensive curated database of clinical/preclinical *therapeutic* sgRNAs linked to ClinVar variants exists.** This is a real gap. The user could bootstrap one by mining the Frangoul, DeWitt, Newby, Anzalone, Liu, Bauer, Porteus, Editas, Beam, and Verve papers — perhaps 30–50 published therapeutic guides total — and that alone would be a meaningful artifact.

### 6c. LLM-agent evaluation in biomedical / genomic contexts

- **GeneTuring** (450 Q × 9 categories; the GeneGPT paper is the reference benchmark).
- **GeneHop** (multi-hop NCBI API extension, GeneGPT 2024 paper).
- **BioASQ** (10+ years of biomedical QA challenges; bioasq.org) — yes/no, factoid, list, summary tasks.
- **MedQA**, **PubMedQA**, **MMLU-Med** — clinical-knowledge QA, less relevant for design.
- **MedHallu** (arxiv 2502.14302, 2025) — medical hallucination benchmark.
- **TruthHypo** (arxiv 2505.14599, 2025) — biomedical hypothesis truthfulness.
- **FActBench** / **CiteAudit** (2025) — citation faithfulness/atomic-fact evaluation; specifically designed for scientific output.
- **Gene-editing Bench** (CRISPR-GPT 2025) — 288 test cases; the *only* CRISPR-specific agent benchmark to date.
- **General hallucination detection**: semantic entropy (Farquhar et al., *Nature* 2024;630:625), atomic-fact decomposition (FActScore; Min et al., 2023), Lynx (Ravi et al., 2024), unanimous-voting NLI+CoT.

**Recommended eval stack for the user's project**: (1) Gene-editing Bench tasks reframed for therapy design; (2) custom 50–100 ClinVar variant test set with held-out gold sgRNAs from the literature; (3) hallucination metrics — atomic-fact faithfulness against PubMed/ClinVar (FActScore-style), citation existence and grounding (CiteAudit-style), DOI/PMID resolvability check; (4) agreement with CRISPOR/crisprScore on top-3 guides; (5) human expert preference judgments (sample of 20 prompts).

---

## 7. Realistic Scope of CRISPR-Addressable Monogenic Disease

The headline numbers are widely cited but mean very different things:

- **~89% of ClinVar pathogenic variants are *in-principle correctable* by prime editing** (Anzalone et al., *Nature* 2019, supplementary discussion; reaffirmed by D. Liu in the 2019 STAT Q&A). This counts every base-to-base substitution (12), insertions ≤44 bp, deletions ≤80 bp, and combinations.
- **~30–60% by base editing**: Cabré-Romans & Cuella-Martin, *Front. Genome Ed.* 2025 (10.3389/fgeed.2025.1553590) — "CBE+ABE can theoretically correct ~95% of pathogenic *transition* mutations" but transitions are only a subset of ClinVar; combined estimate around half of all pathogenic SNVs. C→T editors can target ~46% of T>C pathogenic variants, A→G ~34% of G>A (Khvorova-area review; Rabinowitz et al., *Hum. Genet.* 2020).
- **~24% of pathogenic alleles in ClinVar are nonsense (PTC) mutations** (Liu PERT paper announcement, Broad Institute 2025) — a single PERT/suppressor-tRNA system could in principle address all of them.

These are **upper bounds**. The realistic addressable space, accounting for delivery, is much smaller. Reviews (Pacesa, Pelea & Jinek, *Cell* 2024 187:1076; Anzalone, Koblan & Liu, *Nat. Biotechnol.* 2020 38:824; Doudna, *Nat. Med.* 2023; Urnov, *Nat. Rev. Drug Discov.* and *CRISPR J.* commentaries; Musunuru, *Cell* 2024) converge on:

- **Ex-vivo HSPCs** (β-hemoglobinopathies, immunodeficiencies, X-CGD, Fanconi anemia) — most tractable; everything in current SCD/TDT trials. Delivery = electroporation. *Largest clinical share by far.*
- **Liver via LNP** (TTR amyloidosis, FH/PCSK9, ANGPTL3, AAT deficiency, HoFH, urea-cycle disorders incl. CPS1, OTC, possibly hepatocellular fragments of glycogen storage) — second-largest; in vivo base editing is the dominant modality.
- **Eye via AAV** (LCA10, retinitis pigmentosa, Stargardt) — narrow but real (Editas EDIT-101 in vivo CEP290; HuidaGene HG202 retinal Cas13).
- **CNS** — *largely intractable in 2026*. AAV9 / AAV-PHP.eB cross BBB poorly; intrathecal/intracisternal delivery has limited distribution. Huntington's, ALS-SOD1, prion-disease CRISPR programs are all preclinical.
- **Lung** — *largely intractable in 2026* despite decades of effort. CFTR F508del prime-editing efficiency (Sousa, Hemez et al., *Nat. Biomed. Eng.* 2024) is now at therapeutically meaningful in-vitro levels but in-vivo airway delivery is unsolved.
- **Muscle** — partially addressable with high-titer AAV9/AAVrh74 (DMD trials), but Pfizer's PF-06939926 failed CIFFREO Phase 3 (2024) with a patient death, dampening expectations.

**Honest synthesis for the project**: of the 200,000+ ClinVar pathogenic alleles (Liu 2025 PERT announcement), the **delivery-realistic** addressable set in 2026 is on the order of low thousands of variants — overwhelmingly genes expressed in HSPC-derived blood lineages, hepatocytes, and retina. The agent should know to *say "delivery is the bottleneck"* for CNS/lung/muscle queries. Several reviews now treat this as the central dogma of therapeutic genome editing (Flugel, Cadinanos-Garai & Abou-el-Enein, *Nat. Rev. Bioeng.* 2025;3:914; Cetin et al., *Expert Rev. Mol. Med.* 2025).

---

## 8. Sickle Cell Disease Deep-Dive

### Casgevy / exa-cel (CTX001) sgRNA — what is published

The Casgevy guide RNA targets the **+58-kb erythroid-specific enhancer of *BCL11A***, specifically a critical GATA1/TAL1 (TGN7-9WGATAR composite) binding site in the DNase-hypersensitive region "+58 DHS." It cleaves on the NGG PAM (SpCas9). The published academic identifier for this guide in Bauer-lab work is **sg1617** (Canver et al., *Nature* 2015 PMID 26375006; reaffirmed in Wu et al., *Nat. Med.* 2019;25:776 — "Highly efficient therapeutic gene editing of human hematopoietic stem cells"; Demirci et al., *Mol. Ther. Methods Clin. Dev.* 2021; Nat-Bauer-lab basket trial NCT06647979 explicitly uses an academic version of the same guide). The exact 20-nt spacer sequence is provided in the **Supplementary Appendix of Frangoul et al., *NEJM* 2021;384:252** (10.1056/NEJMoa2031054, Figure 1B legend "the sgRNA sequence is provided in the Supplementary Appendix") and in CRISPR Therapeutics regulatory filings; the FDA Casgevy package insert (2024 version on FDA.gov media/174615) describes the mechanism but does not republish the spacer. **The user should fetch the NEJM Supplementary Appendix directly to get the precise 20-mer rather than relying on aggregator sites — there is enough sequence ambiguity in secondary sources that copying can introduce errors.**

### Lyfgenia (lovo-cel) is gene therapy, NOT CRISPR — confirmed

Lyfgenia uses **BB305 lentiviral vector** to add a modified *HBB* allele encoding **βA-T87Q-globin** to autologous CD34+ HSCs. There is no Cas nuclease, no guide RNA, and no genome editing in the CRISPR sense. Sources: FDA press release Dec 8, 2023 ("FDA Approves First Gene Therapies to Treat Patients with Sickle Cell Disease"); Lyfgenia HCP product page (lyfgeniahcp.com); Kanter et al., *Am. J. Hematol.* 2023;98:11; bluebird bio investor release Dec 2023. **Misclassifying Lyfgenia as CRISPR is a common pre-2024 LLM error to test for.**

### Direct *HBB* correction strategies (academic, all preclinical or paused)

- **Cas9 + ssODN HDR (DeWitt 2016)** — *Sci. Transl. Med.* 8:360ra134. The "G10" sgRNA cuts near the SCD SNP; ssODN templates wild-type *HBB*. Achieved 25–30% HDR in HSPCs.
- **Porteus / Stanford / Graphite Bio (GPH101 / "nulabeglogene autogedtemcel")** — Cromer et al., *Nat. Med.* 2021 27:677; Park et al., *Nat. Commun.* 2021; Lattanzi et al., *Mol. Ther.* 2021. HiFi Cas9 RNP + AAV6 donor; PAM-altered to prevent recutting. **GPH101 Phase 1/2 (CEDAR trial) was paused in early 2023** after a patient developed prolonged anemia thought related to the editing process; Graphite Bio shut down. (Synthego CRISPR Sickle Cell explainer, 2023.)
- **Newby/Liu base editing to HBG-Makassar** — *Nature* 2021;595:295. ABE8e-NRCH + sgRNA targeting the SCD codon converts HBB^S (E6V, GTG) → HBB^G-Makassar (E6A, GCG). 80% conversion in patient HSPCs; durable (68%) at 16 weeks in immunodeficient mice. Hb-G-Makassar is a naturally occurring asymptomatic variant. *Caveat*: a 2025 functional follow-up (Tisdale lab et al., *Nat. Commun.* 2025;16:56578) showed HbGS red cells are **dehydrated** with intermediate sickling phenotype between HbAS and HbSS — the HbGG/HbGS clinical equivalence is not as clean as initially hoped. NIH/St. Jude in-vivo HDAd version (Li et al., *Mol. Ther.* 2024 in PMC11638829) extends this preclinically.
- **Prime editing** — Everette/Newby/Liu, *Nat. Biomed. Eng.* 2023;7:616. PE3-based correction of HBB^S → HBB^A directly (a T→A transversion that base editors cannot do). 15–41% correction in patient HSPCs; 42% expression in erythroblasts after engraftment in mice.
- **Bauer lab academic CRISPR enhancer disruption** — non-commercial counterpart of Casgevy via NCT06647979 basket trial (recruiting 2025–).

### BCL11A enhancer disruption vs. direct *HBB* correction — who's winning?

**Indirect HbF reactivation (BCL11A enhancer disruption + HBG promoter editing) is decisively winning the clinic in 2026.** All four of the SCD genetic medicines in Phase 3 / approved / advanced Phase 1-2 — Casgevy, Reni-cel, BEAM-101, and the Bauer academic basket trial — are HbF-reactivation strategies, not direct *HBB* corrections. Lyfgenia is gene addition. The reasons:

1. Indirect HbF strategies tolerate any *HBB* genotype (work for SCD and TDT), maximize commercial scope.
2. Editing efficiency at *BCL11A* enhancer or *HBG1/2* promoter exceeds 80% with simple NHEJ; HBB HDR struggled at <30%.
3. The G→V SCD mutation is a transversion (A→T in the antisense), which adenine and cytosine base editors cannot correct directly — only prime editing or HDR can. This is a structural barrier.
4. Graphite Bio's GPH101 pause demonstrated direct-correction risks (large deletions, p53 stress).

**Direct correction is not dead** — Newby ABE-Makassar and Everette prime-editing programs are live in academic and Beam/Prime preclinical pipelines, and prime editing's successful first patient (PM359 in CGD) makes the modality credible. But for **2024–2026 clinical traction, BCL11A/HBG1/2 reactivation is the dominant strategy**, and the user's pre-2024 LLM may overweight the direct-correction narrative because it matches the "fix the typo" intuition.

---

## Most-Cited Recent Reviews (5–10 papers; recommended reading list for a technically fluent reader with no biology background)

1. **Pacesa, Pelea & Jinek, "Past, present, and future of CRISPR genome editing technologies," *Cell* 187:1076–1100 (2024).** Open access. Best single mechanistic review; clear figures of the four limitations of CRISPR (specificity, targeting scope, payload, delivery).
2. **Anzalone, Koblan & Liu, "Genome editing with CRISPR–Cas nucleases, base editors, transposases and prime editors," *Nat. Biotechnol.* 38:824 (2020).** Foundational taxonomy still used in 2025.
3. **Flugel, Cadinanos-Garai & Abou-el-Enein, "A clinical roadmap for base and prime editing," *Nat. Rev. Bioeng.* 3:914 (2025).** Most up-to-date clinical-translation review.
4. **Cabré-Romans & Cuella-Martin, "CRISPR-dependent base editing as a therapeutic strategy for rare monogenic disorders," *Front. Genome Ed.* 7:1553590 (2025).** Compiles preclinical base-editing therapies with quantified ClinVar coverage.
5. **Frangoul et al., "CRISPR-Cas9 Gene Editing for Sickle Cell Disease and β-Thalassemia," *NEJM* 384:252 (2021)**, plus the 2023 long-term follow-up. The clinical SCD paper.
6. **Newby et al., "Base editing of haematopoietic stem cells rescues sickle cell disease in mice," *Nature* 595:295 (2021)** — the HbG-Makassar approach.
7. **Anzalone et al., "Search-and-replace genome editing without double-strand breaks or donor DNA," *Nature* 576:149 (2019).** Prime-editing original.
8. **Musunuru et al., "Patient-Specific In Vivo Gene Editing to Treat a Rare Genetic Disease," *NEJM* (2025) 10.1056/NEJMoa2504747.** The CPS1 baby-KJ paper — defines the bespoke-therapy frontier.
9. **Qu, Huang, et al., "CRISPR-GPT for agentic automation of gene-editing experiments," *Nat. Biomed. Eng.* (2025), 10.1038/s41551-025-01463-z.** Mandatory reading; defines the design space the user is entering.
10. **Jin, Yang, Chen & Lu, "GeneGPT: Augmenting LLMs with Domain Tools for Improved Access to Biomedical Information," *Bioinformatics* 40:btae075 (2024).** Tool-use pattern reference.
11. **Ruffolo, Nayfach et al., "Design of highly functional genome editors by modeling the universe of CRISPR-Cas sequences" (OpenCRISPR-1), *Nature* (2025).** AI-designed Cas9 reference.
12. **Haeussler et al., "Evaluation of off-target and on-target scoring algorithms and integration into CRISPOR," *Genome Biol.* 17:148 (2016)**, and Zhang et al., "Benchmarking deep learning methods for predicting CRISPR/Cas9 sgRNA on- and off-target activities," *Brief. Bioinform.* 24:bbad333 (2023). The two papers needed to understand current scoring practice.

---

## Likely outdated or contested claims to watch for (places pre-2024 LLM knowledge is wrong or stale)

- **"Casgevy is not yet approved" / "no CRISPR therapy is FDA-approved."** Wrong since Dec 8, 2023 (SCD) and Jan 16, 2024 (TDT). Off-target Warnings section was updated in Aug 2025.
- **"Lyfgenia is a CRISPR therapy."** Wrong — it is BB305 lentiviral gene addition.
- **"No prime-editing therapy has been tested in humans."** Wrong — PM359 (Prime Medicine, CGD) reported safety + efficacy data May 2025.
- **"Doench Rule Set 2 is the gold-standard sgRNA scorer."** Stale — DeepSpCas9 / DeepHF / CRISPRon outperform it on independent benchmarks since 2019; CRISPOR still uses Azimuth/Rule-Set-2 + CFD as default but no longer defends it as best-in-class.
- **"DeepCRISPR is a strong on-target predictor."** Contested — in Kim 2019 *Sci. Adv.* and multiple downstream benchmarks, DeepCRISPR underperforms even Doench 2016.
- **"BCL11A enhancer disruption vs direct HBB correction is an open clinical race."** No longer accurate — enhancer disruption / HBG promoter editing has won the SCD clinic. Direct HBB correction is preclinical-only after Graphite Bio (GPH101) paused early 2023.
- **"In vivo CRISPR is not yet viable."** Wrong — NTLA-2001/nex-z is in Phase 3 for ATTR; VERVE-102 is in Phase 1b for FH; Musunuru's KJ baby got a bespoke in-vivo base editor in 2025. The frontier has clearly moved beyond ex-vivo.
- **"~89% of pathogenic variants are correctable with prime editing"** is true *in principle* (Anzalone 2019) but routinely misquoted as "89% of genetic diseases can be treated." Liu himself has explicitly disclaimed this misreading. Use the variant-level statistic, not the disease-level one.
- **"OpenCRISPR-1 is a clinical product."** No — research-stage proof of concept only.
- **"GenomeCRISPR is the standard CRISPR-screen database."** Outdated — it has not been updated for years; use BioGRID ORCS, DepMap, or iCSDB.
- **"CFD score is obsolete."** Not yet — it is still the default in CRISPOR/crisprScore and is competitive with deep models on validated off-target datasets. Successors exist but have not displaced it operationally.
- **"DMD CRISPR therapies have shown clinical benefit."** Mixed/poor — PF-06939926 failed CIFFREO Phase 3 in 2024 (note: that is gene replacement, not gene editing), and the few CRISPR DMD trials (CRD-TMH-001, HG302) are very early.
- **"AsCas12a is rare in clinical use."** No longer — Reni-cel/EDIT-301 in NEJM 2025 makes Cas12a clinically validated.

---

## Honest assessment of project feasibility & novelty (no softening)

**Feasibility: yes, but tighter than it looks.** The technical pieces are all available (BioChatter for orchestration; CRISPOR and crisprScore for sgRNA scoring; Ensembl/UCSC + ClinVar for variant lookup; NCBI E-utils via the GeneGPT pattern). A graduate semester is sufficient to wire them together and put a chat front-end on it.

**Novelty: substantially compromised by CRISPR-GPT.** Qu et al.'s system (Nature Biomedical Engineering 2025, with a Stanford press push in Sept 2025) covers most of what the user describes: natural-language interface, multi-agent orchestration, sgRNA design with on/off-target scoring, base editing + prime editing + CRISPRa/i, delivery-method recommendation, end-to-end workflow for non-experts, and a 288-task evaluation framework. The user's described system, **as scoped, is largely a re-implementation.** Treat CRISPR-GPT as the baseline to beat or differentiate from, not an inspiration to ignore.

**To make the project genuinely novel and defensible, do at least two of the following:**

1. **Reframe from research-experiment design to therapy-design.** CRISPR-GPT is oriented to wet-lab CRISPR experiments (knockout, screen). A *therapy*-oriented agent that reasons about (a) accessible cell types and tissues, (b) edit-strategy ↔ delivery matrix, (c) regulatory off-target evidence (ONE-seq/CHANGE-seq), (d) ClinVar variant interpretation, and (e) HSPC vs. LNP vs. AAV vs. AAV-LNP trade-offs is genuinely different and is **not** what CRISPR-GPT does well.
2. **Build the first rigorous *therapeutic-design* hallucination/faithfulness benchmark.** Use the ~30–50 published therapeutic guides as gold; add 50–100 ClinVar variants with held-out expected strategies; measure FActScore-style atomic-fact faithfulness, citation-existence rate (DOI/PMID resolvability), and agreement with CRISPOR top-3. This kind of rigorous eval does *not* exist for CRISPR therapy design (Gene-editing Bench is task-completion, not faithfulness-oriented).
3. **Drop SCD as your single deep-eval case.** It is now over-trodden: four clinical programs, public sgRNA, a competitor agent already targeting it. Keep it as a *gold-standard sanity test* (the system must reproduce sg1617-style answers and cite Frangoul 2021), but choose your *novel* deep-eval case from: (a) **CFTR F508del** — Liu's 2024 prime-editing optimization makes this technically interesting and the lung-delivery problem is real; (b) **a DMD exon-skip** (e.g., exon 51) — preclinical-rich, multiple Cas variants in play, AAV constraints to reason about; (c) **TTR for ATTR** — to demonstrate in-vivo LNP reasoning (Phase 3 data exist); (d) **PCSK9 for FH** — clean, Verve has published the design choices. CFTR or DMD is likely the strongest second case.
4. **Expose modern scorers, not Rule Set 2 alone.** Make clear in the system that Doench 2016 is a baseline; default to DeepSpCas9 or CRISPRon (both available via crisprScore) and pair with CFD + a published off-target deep model.
5. **Be explicit about the delivery-and-regulatory boundary.** The agent should refuse or strongly caveat queries about CNS/lung CRISPR therapies in 2026 — that's a feature, not a bug, and it differentiates from a generic "ChatGPT for CRISPR" demo.

**Bottom line.** As scoped, this is a credible final project but it is not novel — it is "a smaller, more focused CRISPR-GPT for monogenic-disease therapy proposals." That can absolutely be a strong deliverable if the user (a) reads CRISPR-GPT carefully and explicitly carves out what it does *not* do, (b) commits to a real evaluation rubric (faithfulness + citation faithfulness + agreement with CRISPOR + small expert-rated set), (c) avoids over-relying on SCD as the demo, and (d) takes the delivery/tissue boundary seriously. If the user just builds "natural language → sgRNA + therapy proposal" and demonstrates on SCD, the most likely faculty response is "this is what CRISPR-GPT already does."