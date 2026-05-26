# Technical Literature Review: Open-Source Agentic LLM System for CRISPR Therapy Reasoning — Architectural Validation and 2024–2026 Advances

## TL;DR
- **Architecture is broadly defensible but has three concrete weaknesses you should fix before build:** (1) AlphaMissense alone is insufficient for therapy reasoning because it does not distinguish loss-of-function (LOF) vs gain-of-function (GOF) vs dominant-negative — add **LoGoFunc** (Stein et al., *Genome Med* 2023; doi:10.1186/s13073-023-01261-9) and **popEVE** (Orenbuch et al., *Nat Genet* 2025; doi:10.1038/s41588-025-02400-1) for cross-gene comparability; (2) the off-target stack as planned (CFD + CRISPR-Net + GRCh38) under-detects bulge-containing off-targets that clinical sponsors care about — replace with **Cas-OFFinder/CRISPRitz** (mismatch + DNA/RNA bulges) + a maintained deep scorer, and explicitly mirror the exa-cel/NTLA-2001 dual-track discovery (in silico + GUIDE-seq/SITE-seq) practice in caveats; (3) BE-Hive is no longer the operational default — **BE-DICT, DeepBE, and CRISPRon-BE (2025)** are stronger and active. Cas12a's enPAM+GB is still adequate but is being passed by **DeepFM-Crispr/CrnnCrispr** for Cas13d/Cas9.
- **Strongly differentiated from CRISPR-GPT only if delivery-reasoning grounding is properly executed.** There is no structured/queryable LNP or AAV "tropism database" with API; you must canonicalize a small set of recent reviews — Pacesa et al. *Cell* 2024 (doi:10.1016/j.cell.2024.01.042), Alsaiari/Eshaghi *Nat Rev Mater* 2025 (doi:10.1038/s41578-024-00725-7), Hosseini-Kharat et al. *Mol Ther Methods Clin Dev* 2025 (doi:10.1016/j.omtm.2025.101436), Wu et al. *Small Methods* 2026 (doi:10.1002/smtd.202401632) — as RAG context. Beware: CRISPR-GPT v4 (2025) already has a "delivery method selection agent" (Qu et al., *Nat Biomed Eng* 2026; doi:10.1038/s41551-025-01463-z), but its code is **not released** ("not be publicly released until comprehensive US AI regulations"), which is the primary differentiation opening for an open-source project.
- **Your deterministic eval suite is partially gameable.** Citation/DOI-resolvability under-detects fabrication-of-content (resolved DOIs whose abstracts don't support the claim) — see TRAJECT-Bench (arXiv:2510.04550) and the 2025 reference-hallucination work (arXiv:2604.03173). PAM/locus verification passes silently when the agent picks a real PAM at a wrong genomic locus or wrong strand. Score reproducibility against crisprScore reproduces *the model's bias*, not therapeutic ground truth. Add trajectory-level diagnostics (tool selection correctness, argument correctness, dependency satisfaction) and adopt **MedHallu** (arXiv:2502.14302) and **MedBrowseComp** (arXiv:2505.14963) style multi-hop verification rather than QA-style hallucination scoring.

---

## Key Findings (per question)

### Q1. Architecture validation against 2024–2026 biomedical agentic LLM best practices

The single-LLM tool-calling pattern is the dominant 2024–2026 architecture, but the field has converged on three specific patterns your plan partially captures and partially misses:

- **TxAgent** (Gao et al., arXiv:2503.10970, Mar 2025; Harvard Zitnik Lab; fine-tuned Llama-3.1-8B + ToolUniverse with 211 tools) demonstrates that *therapeutic reasoning specifically* benefits from (a) a separate retrieval model (ToolRAG) for tool selection rather than packing all tool descriptions in the prompt, and (b) generating an explicit reasoning trace as a first-class output. Your single-LLM-tool-calling agent will not scale past ~20 tools without a tool-retrieval layer; plan for one when tool count grows.
- **Biomni** (Huang et al., bioRxiv 2025.05.30.656746; github.com/snap-stanford/Biomni; Apache-2.0) is the canonical reference: 150 tools, 59 databases, 106 software packages, "code-as-action" execution. It is the strongest precedent for what you are building. **Borrow the Biomni tool-metadata schema and ReAct-style reasoning graph; do not reimplement.** Biomni's CRISPR coverage is shallow (it can plan a CRISPR screen but doesn't do delivery-aware therapy reasoning), which is exactly your differentiation surface.
- **MedBrowseComp** (Chen et al., arXiv:2505.14963, May 2025) shows frontier agentic systems achieve **<10% accuracy on the hardest multi-hop biomedical retrieval tasks** and <50% overall — implying that for your "biology-literate non-expert" target users, single-shot tool-calling will be insufficient; you need explicit multi-hop verification.
- **CURE-Bench / NeurIPS 2025 therapeutic-reasoning challenge** (arXiv:2512.11682) explicitly identifies that "errors in either the reasoning trace or the sequence of tool calls can propagate to clinically significant mistakes" — adopt their evaluation philosophy: token-level reasoning AND tool-usage as supervision signals.

**Gaps a CRISPR informatics person would flag:**
1. No **chromatin-context predictor** for editing efficiency (ePRIDICT exists; Mathis et al. 2024, doi:10.1038/s41587-024-02268-2). On-target prediction without chromatin context is meaningfully worse for in vivo therapy contexts, per the same paper and Li et al. 2024 (Shendure lab).
2. No DNA-repair-pathway awareness in NHEJ outcome prediction (Lindel-derived score is in crisprScore but not listed in your stack).
3. No haploinsufficiency/dosage tool — pLI/LOEUF from gnomAD is essential for therapy strategy (knockout vs base-edit-rescue) and has a public REST API.

### Q2. Scoring stack pressure test (on-target / off-target / Cas12a)

**On-target (SpCas9):** crisprScore's bundled DeepHF / DeepSpCas9 / CRISPRon are **still operationally appropriate 2026 defaults** because they're maintained as part of the crisprVerse Bioconductor ecosystem (github.com/crisprVerse/crisprScore; Apache-2.0). However, newer entrants outperform on independent test sets:
- **DeepMEns** (Xu et al., *Brief Funct Genomics* 2024, doi:10.1093/bfgp/elae043) — Spearman 0.446 vs DeepSpCas9 0.441 across 10 datasets; ensemble of multi-feature models. CC-BY.
- **CrnnCrispr** (Zhu et al., *IJMS* 2024, doi:10.3390/ijms25084429; CC-BY) — CNN+BiGRU hybrid; reports outperformance on 9 public datasets.
- **ChromeCRISPR** (bioRxiv 2025.04.16.649183) — explicitly chromatin-aware.
- **DeepFM-Crispr** (arXiv:2409.05938) — transformer with evolutionary embeddings; primarily Cas13d.

Recommendation: **Keep crisprScore as the default (mature, R/Bioconductor, MIT/Artistic-2.0 ecosystem), add CrnnCrispr or DeepMEns as a second opinion** when reproducibility against a published model is needed.

**Off-target deep models — operational status audit:**
- **CRISPR-Net** (Lin et al.; github.com/JasonLinjc/CRISPR-Net): Keras 2.2.4 + TensorFlow 1.12 — **stale dependencies**, no updates 2023+. Will break on modern Python environments. Operational risk: **medium-high**.
- **CRISPR-DIPOFF** (Toufikuzzaman et al., *Brief Bioinform* 2024, doi:10.1093/bib/bbad530; github.com/tzpranto/CRISPR-DIPOFF; CC-BY) — interpretable RNN/LSTM/GRU; F1 0.667; active 2024.
- **CRISPR-M** (github.com/lyotvincent/CRISPR-M) — multi-view CNN+BiLSTM; supports indels and mismatches; active.
- **CrnnCrispr** for off-target (Liu et al.) — distinct from on-target CrnnCrispr; uses GloVe embeddings.
- **CRISPR-IP** — published, code dormant.
- **piCRISPR** (bioRxiv 2021.11.16.468799) — adds chromatin features; not actively maintained.
- **CRISPRoffT** (Zhang et al., *NAR* 2025, doi:10.1093/nar/gkae1025) — **important addition: queryable database of 226k guide-off-target pairs and 8,840 experimentally validated off-targets**, supports knockout/base-editing/prime-editing, 85 Cas/gRNA combos. This is a tool the agent should call as a knowledge source.

Recommendation: **Replace planned "CRISPR-Net or equivalent" with CRISPR-DIPOFF or CRISPR-M** (active, permissive license) and **add CRISPRoffT as a database lookup tool** for clinically grounded off-target priors.

**Cas12a:** enPAM+GB (DeWeirdt et al. 2020, in crisprScore) is still appropriate for enCas12a, but for vanilla AsCas12a/LbCas12a, see O'Brien et al. *PLoS One* 2023 (doi:10.1371/journal.pone.0292924) showing >15% improvement over DeepCpf1. No clear "successor" with a permissive license has displaced enPAM+GB as of 2025.

### Q3. Base editing / prime editing tools

**Base editing — operational ranking 2026:**
- **BE-Hive** (Arbab/Liu 2020): no longer the default. Still good but superseded.
- **BE-DICT** (Marquart et al., *Nat Commun* 2021, doi:10.1038/s41467-021-25375-z) — attention-based, still maintained.
- **DeepBE** (Kim et al., *Nat Biotechnol* 2024, doi:10.1038/s41587-023-01792-x; github.com/NahyeKim/DeepBE) — predicts efficiencies/outcomes for **63 base editor variants** combining 9 Cas9 nickases × 7 BE chemistries. **This is the strongest current default** because it covers the BE × Cas variant space your therapy reasoning requires.
- **CRISPRon-BE / CRISPRon-ABE / CRISPRon-CBE** (Xiang et al., *Nat Commun* 2025, doi:10.1038/s41467-025-65200-5) — multi-dataset training, benchmarked against DeepABE/CBE, BE-HIVE, BE-DICT, BE_Endo, BE-DICT2.0, DeepBE; available online and as standalone software.
- **BE_Endo** (Yuan et al., *Cell Discov* 2024, doi:10.1038/s41421-023-00624-1) — endogenous-feature aware; outperforms BE-Seq.

Recommendation: **DeepBE as primary** (covers BE × Cas variant space), **CRISPRon-BE as 2025 update**.

**Prime editing — operational ranking 2026:**
- **PrimeDesign** (Hsu et al., *Nat Commun* 2021; github.com/pinellolab/PrimeDesign) — still the canonical pegRNA designer; supports ClinVar variant input. Limitation: only NGG PAM SpCas9 nickase by default.
- **PRIDICT2.0 + ePRIDICT** (Mathis et al., *Nat Biotechnol* 2024, doi:10.1038/s41587-024-02268-2; *Nat Protoc* 2025, doi:10.1038/s41596-025-01244-7; github.com/uzh-dqbm-cmi/PRIDICT2 and github.com/Schwank-Lab/epridict) — **current 2026 default for efficiency prediction**; PRIDICT2.0 trained on 400k pegRNAs, R=0.91 in HEK293T; ePRIDICT adds chromatin context. Active.
- **DeepPrime** (Yu et al. 2023) — complementary; <=3 bp edits.
- **pegLIT** (Nelson/Liu 2022) — for epegRNA linker design; still standard, no displacing successor.
- **PE7** (Yan et al., *Nature* 2024, doi:10.1038/s41586-024-07259-6) — prime editor architecture improvement; relevant for strategy reasoning, not a software tool.

Recommendation: **Use PrimeDesign for design + PRIDICT2.0/ePRIDICT for scoring + pegLIT for epegRNA linkers.** Do not reimplement; integrate via subprocess/REST.

### Q4. Variant-effect prediction stack

**AlphaMissense license — confirmed.** As of 13 March 2024, **AlphaMissense predictions are released under CC-BY 4.0** (lifted from prior CC-BY-NC-SA-4.0; deepmind.google/blog post and github.com/google-deepmind/alphamissense LICENSE). Model code (the JAX implementation) is Apache-2.0. **No conflict with your open-source goal.** However, the GitHub repo states "this implementation is provided for reference… and will not be actively maintained" — for production, use the **AlphaMissenseR Bioconductor package** (Morgan et al., 2025, doi:10.1093/bioinformatics/btaf244; Artistic-2.0).

**ESM-2 license — MIT for code**, model weights also released permissively (Meta released weights via Hugging Face). No license conflict.

**The real gap is functional-consequence reasoning, not pathogenicity scoring.** AlphaMissense + ESM-1v predict pathogenicity but **do not distinguish LOF/GOF/dominant-negative**, which is exactly what therapy strategy hinges on (knockout vs replacement vs base correction). Add:
- **LoGoFunc** (Stein et al., *Genome Med* 2023, doi:10.1186/s13073-023-01261-9; itanlab.shinyapps.io/goflof/) — LightGBM ensemble; predicts pathogenic-GOF / pathogenic-LOF / neutral; precomputed predictions for 71M missense variants; database release 10-Aug-2024 still active.
- **popEVE** (Orenbuch et al., *Nat Genet* 2025, doi:10.1038/s41588-025-02400-1) — proteome-wide cross-gene comparable score; ranks 4th overall on independent VEP benchmarks (Livesey & Marsh PMC12016141); reduces false positives vs AlphaMissense (11% vs 44% at comparable thresholds). Critical for non-European populations.
- **EVE / TranceptEVE** (Frazer et al. *Nature* 2021; Notin et al. ICML 2022) — alignment-based; still competitive.
- **REVEL** — still widely used in clinical ACMG guidelines (Wright et al. medRxiv 2023.06.06.23290963); known to underperform on GOF.
- **gnomAD pLI/LOEUF** — essential for haploinsufficiency reasoning; REST API at gnomad.broadinstitute.org/api.
- **ClinGen dosage sensitivity** — for haploinsufficiency / triplosensitivity calls.

For dominant-negative specifically: Gerasimavicius et al., *Nat Commun* 2025 (doi:10.1038/s41467-025-63234-3) provides protein-structure-based predictions; their pipeline integrates LoGoFunc.

**Do NOT remove AlphaMissense — keep it, but add LoGoFunc + popEVE + gnomAD constraint as first-class tools.**

### Q5. Off-target prediction operationally — what clinical sponsors actually do

The honest answer for your project: **in silico off-target without wet-lab orthogonal confirmation is unreliable enough that outputs MUST be heavily caveated.**

Primary-source evidence:
- **Cancellieri et al., 2023 review** (PMC10883050): clinical sponsors universally use **two-phase discovery (in silico + unbiased experimental) + validation**. NTLA-2001 used Cas-OFFinder + GUIDE-Seq + SITE-Seq. exa-cel (Casgevy) and trem-cel used in silico + GUIDE-seq.
- **Tsai et al. comparative analysis** (bioRxiv 2022.09.09.507306): nominated off-target counts vary wildly by tool — DISCOVER-Seq 2.0 ± 0.0 sites/gRNA; GUIDE-Seq 22.6 ± 9.1; COSMID 66.4 ± 32.2; SITE-Seq 893.7 ± 695.9; CHANGE-Seq 1365.0; **Cas-OFFinder 1418.4 ± 353.6**. In silico produces 100× more nominations than empirical methods, almost all false positives.
- **Park et al., *Genome Biol* 2022** (doi:10.1186/s13059-022-02842-4): in silico CFD top-10 validation rate is **62.5–67.5%**, vs Extru-seq 92.5% and GUIDE-seq 97.5%. **In silico misses real off-targets and inflates false ones.**
- **Sciopen review 2025** (S2162253125001908): explicit statement that "absence of detectable OTA may reflect limitations in assay sensitivity… caution should be taken."

**Realistic 2026 open-source pipeline:**
1. **Cas-OFFinder** (mismatches + bulges, OpenCL/GPU; github.com/snugel/cas-offinder) — primary nomination.
2. **CRISPRitz** (Cancellieri et al. *Bioinformatics* 2020, doi:10.1093/bioinformatics/btz867; github.com/pinellolab/CRISPRitz) — variant-aware (incorporates personal/population variants), supports DNA/RNA bulges. **Strictly superior to Cas-OFFinder for clinical-relevance reasoning** because it accounts for population variation.
3. **CHOPOFF** (bioRxiv 2025.01.06.603201) — symbolic alignments; argues that "ignoring bulges has led to missing editing at off-target sites in previous studies."
4. **CFD scoring** (still standard) + a **maintained deep scorer** (CRISPR-DIPOFF or CRISPR-M, not CRISPR-Net).
5. **CRISPRoffT** lookup for empirical priors (gkae1025).

**Drop CFD-only or CRISPR-Net-only as the off-target backbone.** If the agent does not flag the in-silico/experimental gap explicitly in every off-target output, it's misleading users.

### Q6. Delivery-reasoning grounding

**There is NO structured/queryable LNP-DB or AAV-DB with API as of early 2026.** AAV tropism is documented across atlases (most recent: Westhaus et al. *Mol Ther* 2025, doi:10.1016/j.ymthe.2025.01.043 — comprehensive AAV mouse atlas, 10 serotypes) but these are tabular supplements, not APIs. You will be synthesizing from prose reviews — which you should canonicalize as RAG context.

**Canonical 2024–2026 review set for delivery-reasoning RAG:**
1. **Pacesa, Pelea, Jinek, *Cell* 2024** (doi:10.1016/j.cell.2024.01.042) — therapeutic-context CRISPR landscape; CC-BY open access.
2. **Alsaiari et al., *Nat Rev Mater* 2025** (doi:10.1038/s41578-024-00725-7) — CRISPR-Cas9 delivery for immune and non-immune cells; ex vivo + in vivo.
3. **Hosseini-Kharat et al., *Mol Ther Methods Clin Dev* 2025** (doi:10.1016/j.omtm.2025.101436) — LNP liver tropism, ApoE biology; explains *why* LNP defaults to liver.
4. **Wu et al., *Small Methods* 2026** (doi:10.1002/smtd.202401632) — LNPs for CRISPR delivery; component-by-component non-liver targeting strategies.
5. **Truong & Meng, *Nano Research* 2025** (doi:10.26599/NR.2025.94907422) — extrahepatic LNP delivery.
6. **Rostami et al., *Small Sci* 2024** (doi:10.1002/smsc.202400192) — advanced CRISPR delivery technologies.
7. **Targeting & tracking mRNA-LNPs review, *Nat Rev Bioeng* 2025** (PMC12673502) — particle/transcript/protein-level tracking; close to "Flugel 2025" if that's what was meant.
8. **Werlitz et al. (Non-viral CRISPR carriers, 2025)** (PMC12818331) — **136 CRISPR clinical trials as of Dec 2025, including 36 in vivo** — useful for grounding "what's actually being done."

For AAV serotypes specifically: the **Addgene Viral Vectors guide** (addgene.org/guides/aav/) is a usable reference but not an API. The Westhaus *Mol Ther* 2025 atlas is the most defensible quantitative source for serotype × tissue claims.

**Recommendation:** Use these 5–8 reviews as a fixed RAG corpus with explicit version pinning. Do not let the agent free-search delivery; it will hallucinate. If you want a queryable structure, **build a small ontology yourself** — a few hundred (tissue, route, serotype/LNP, clinical-trial-evidence-tier) tuples — rather than waiting for one to appear.

### Q7. Cas variant coverage

**SpCas9 / SaCas9 / AsCas12a is acceptable as a starting set but excludes therapeutically relevant variants.** Concrete gaps:

- **High-fidelity SpCas9 variants (eSpCas9, SpCas9-HF1, HiFi Cas9, Sniper Cas9)** are routinely used in clinical/preclinical pipelines specifically to address off-target safety. They are bundled in DeepHF (Wang et al. *Nat Commun* 2019). **Excluding them is a real gap** because a delivery-aware therapy reasoner should be recommending high-fidelity variants when off-target burden is the key risk (e.g., ex vivo HSC editing).
- **SpG and SpRY** (Walton et al. *Science* 2020, doi:10.1126/science.aba8853) — relaxed/PAMless. The 2024 mechanism paper (Hibshman et al. *Nat Commun* 2024, doi:10.1038/s41467-024-47830-3) confirms they are not yet clinical but enable previously inaccessible disease variants.
- **enAsCas12a** — already in your stack via crisprScore.
- **LbCas12a / Cas12a-Plus** (Zhang et al. *BMC Biol* 2022, doi:10.1186/s12915-022-01296-1) — Editas's reni-cel (EDIT-301, Cetin et al. 2025) **uses AsCas12a clinically**, validating Cas12a as therapy-relevant. LbCas12a-Plus also exists.
- **RfxCas13d (CasRx)** for RNA editing — **HuidaGene's HG202 (CRISPR-Cas13 for nAMD) entered clinical trials in 2024** (FDA IND cleared Nov 2024, CRISPR Medicine News). Excluding Cas13 means missing the entire RNA-editing therapy modality. crisprScore already supports RfxCas13d on-target.
- **CasMINI / Cas-CLOVER** — less clinical traction; lower priority.

Recommendation: **Add high-fidelity SpCas9 variants and RfxCas13d (Cas13d) at minimum.** SpG/SpRY can be acknowledged but flagged as preclinical. LbCas12a is reasonable to add. Update the strategy taxonomy to include "RNA editing (transient knockdown)" as a distinct edit class.

### Q8. Faithfulness/grounding evaluation methodology beyond what you have

Beyond FActScore/CiteAudit/Lynx/semantic entropy/atomic-fact decomposition, the 2024–2026 literature offers:

- **MedHallu** (Pandit et al., arXiv:2502.14302, Feb 2025; github.com/MedHallu/MedHallu) — 10,000 PubMedQA-derived QA pairs with stratified easy/medium/hard hallucinations. State-of-the-art LLMs achieve F1 as low as **0.625 on hard category**. Directly applicable as a hallucination-detection benchmark layer.
- **MedHallBench** (arXiv:2412.18947, Dec 2024) — multimodal medical hallucination.
- **MedBrowseComp** (Chen et al., arXiv:2505.14963) — multi-hop biomedical retrieval; live knowledge bases; <10% accuracy on hardest sets. Relevant because your agent does multi-hop retrieval.
- **MedAgentBench** (Jiang et al., arXiv:2501.14654) — FHIR-compliant interactive environment, 100 clinician-written tasks. Architecture lessons transfer.
- **CURE-Bench** (NeurIPS 2025, arXiv:2512.11682) — therapeutic-reasoning benchmark; key insight: **evaluate reasoning trace AND tool-call sequence, not just final answer**.
- **BioML-Bench** (bioRxiv 2025.09.01.673319) — end-to-end biomedical ML pipelines, evaluates STELLA and Biomni.
- **GenoTEX / GenoAgent** (Liu et al., arXiv:2406.15341, MLCB 2025 Oral; github.com/Liu-Hy/GenoTEX, CC-BY-4.0) — gene-expression-data agent benchmark with bioinformatician-curated annotations. Directly relevant.
- **TRAJECT-Bench** (arXiv:2510.04550, Oct 2025) — trajectory-aware tool-use evaluation. Identifies failure modes: similar-tool confusion, parameter-blind selection, scaling collapse from short to mid-length trajectories. **Adopt these failure-mode categories explicitly in your eval suite.**
- **Reference hallucination work** (arXiv:2604.03173, 2026): **3–13% hallucinated URL rates, 5–18% non-resolving overall** in commercial deep-research agents. Documents that "fabricated snippets (quoted text not appearing at the cited page) and invented bibliographic entries (plausible but incorrect metadata such as wrong authors or non-existent DOIs)" are distinct failure modes from URL fabrication and require separate evaluation.
- **Faithfulness evaluation** (arXiv:2603.16475, 2026): "intermediate structures in schema-guided pipelines function as influential context rather than stable causal mediators" — apparent faithfulness drops up to 60% under counterfactual intervention. Critical caveat for your strategy-coherence metric.

Therapy-design-specific faithfulness: there is **no published methodology specific to gene-therapy strategy reasoning faithfulness** as of early 2026. You have an opportunity to define this.

### Q9. Comparable open-source agentic CRISPR therapy systems

- **CRISPR-GPT v4** (Qu et al., bioRxiv 2024.04.25.591003 v4; *Nat Biomed Eng* 2026, doi:10.1038/s41551-025-01463-z; github.com/cong-lab/crispr-gpt-pub) — the dominant comparator. **Critical fact for your differentiation: code is NOT released.** The repo states "the complete CRISPR-GPT codebase (including full data, code, and prompts) will not be publicly released until the development of comprehensive US regulations governing artificial intelligence and its scientific applications." A web demo exists but is not source-available. **Your "open-source from day one" framing is a real and durable differentiator.**
- **Biomni** (Apache-2.0; github.com/snap-stanford/Biomni) — general-purpose biomedical agent with shallow CRISPR coverage. Direct architectural reference. Not a competitor for therapy-strategy reasoning.
- **TxAgent** (arXiv:2503.10970; Zitnik Lab) — drug therapeutics, not gene editing. Architectural reference for therapeutic reasoning patterns.
- **GenoAgent / GenoTEX** (CC-BY-4.0) — gene-expression data analysis only.
- **STELLA** — referenced in BioML-Bench; general biomedical agent.
- **Virtual Lab, Perturbo-Agent, CellForge, Cell Voyager** — listed in BioML-Bench; none focus on CRISPR therapy reasoning.

There is **no published 2024–2026 open-source agentic system specifically for CRISPR therapy reasoning.** This is the open positioning. Other GitHub-topic searches (crispr + llm + agent) return mostly course projects and one-off scripts with no maintained system.

### Q10. Architectural risks and gameable evaluation metrics

**Failure modes most likely to produce poor outputs:**

1. **Citation/DOI resolvability is gameable.** A DOI can resolve while the cited paper does not support the claim ("fabricated snippet" and "wrong metadata" failure modes — arXiv:2604.03173). Your agent could pass the citation test by citing real but irrelevant papers. **Mitigation:** sample 10–20% of citations and run a separate LLM-as-judge or human check that the citation supports the specific claim.
2. **PAM/locus verification misses substantive errors.** The agent can pick a real PAM at the wrong genomic coordinate, wrong strand, or in a paralog. PAM-verification only confirms "this 3-nt sequence exists adjacent to this 20-nt sequence somewhere" — not "this is the correct guide for this disease variant." **Mitigation:** add (i) round-trip verification that the spacer + PAM + reference at the claimed coordinates yields the variant, (ii) BLAST/uniqueness check, (iii) strand-aware coordinate verification.
3. **Score reproducibility against crisprScore is reproducibility-of-bias.** If crisprScore is wrong, your agent passes the test by also being wrong. **Mitigation:** include independent scorer (e.g., DeepMEns) and flag disagreement; sample experimental data from validated guides (Casgevy, NTLA-2001) as a ground-truth anchor.
4. **AlphaMissense retrieval accuracy is a database-lookup metric, not a reasoning metric.** Passing it tells you the API works, nothing about whether the agent integrated the score correctly into therapy strategy.
5. **Hallucination rate as a single number is uninformative.** The MedHallu paper shows hard-category hallucinations are far worse than easy ones (F1 0.625 vs near-perfect). **Mitigation:** stratify by difficulty and by domain (variant facts, gene facts, sequence facts, mechanistic claims, dose/delivery claims).
6. **Strategy-coherence judged against published taxonomy is gameable by surface-form mimicry.** The agent can produce taxonomy-conformant strategies that are clinically nonsensical. **Mitigation:** add adversarial test cases where the textbook-correct strategy is wrong for the specific variant (e.g., GOF variants requiring knockout, not correction).
7. **Trajectory-level failures invisible in final-answer metrics.** TRAJECT-Bench (arXiv:2510.04550) documents "similar tool confusion" and "parameter-blind selection" — agents pick the right tool but pass wrong arguments, or pick a similarly-named wrong tool. **Mitigation:** log every tool call with arguments and grade tool selection + argument correctness + dependency order separately.
8. **Faithfulness fragility under intervention.** arXiv:2603.16475 shows up to 60% of "faithful-looking" reasoning fails when the intermediate structure is perturbed. **Mitigation:** add counterfactual perturbations (swap variant, swap gene, swap tissue) and check whether outputs update appropriately.
9. **Gene resolution correctness fails on aliases and paralogs.** HBB/HBG1/HBG2 confusion is a known clinical-grade error class for hemoglobinopathy reasoning. **Mitigation:** explicit alias-aware test cases (HGNC), paralog-confusion adversarial set.

---

## Recommended Architectural Changes

**Additions:**
1. **LoGoFunc + popEVE + gnomAD constraint API** — for LOF/GOF discrimination and population-aware pathogenicity.
2. **CRISPRoffT database lookup tool** — empirical off-target priors for clinical-relevance grounding.
3. **CRISPRitz** (variant-aware off-target with bulges) replacing or supplementing Cas-OFFinder/CFD-only.
4. **RfxCas13d / Cas13** support for RNA editing modality (HG202 IND validates clinical relevance).
5. **High-fidelity SpCas9 variant awareness** (eSpCas9, SpCas9-HF1, HiFi) in the strategy taxonomy.
6. **PRIDICT2.0 + ePRIDICT** for pegRNA scoring; **PrimeDesign** for pegRNA design; **pegLIT** for epegRNA linkers.
7. **DeepBE or CRISPRon-BE** as the base-editing efficiency/outcome predictor (replacing or supplementing BE-Hive).
8. **Trajectory-level eval metrics**: tool-selection accuracy, argument correctness, dependency-order satisfaction (TRAJECT-Bench style).
9. **Counterfactual faithfulness perturbations** on a small variant/gene/tissue swap battery.
10. **A small canonical RAG corpus of 5–8 delivery reviews** (Pacesa 2024, Alsaiari 2025, Hosseini-Kharat 2025, Wu 2026, Truong 2025, Targeting-and-tracking-mRNA-LNPs 2025).

**Swaps:**
1. **CRISPR-Net → CRISPR-DIPOFF or CRISPR-M** for deep off-target scoring (active maintenance, permissive license).
2. **BE-Hive → DeepBE / CRISPRon-BE** as primary base-editing predictor.
3. **AlphaMissense Python implementation → AlphaMissenseR Bioconductor package** for production integration (Apache-2.0/Artistic-2.0; the original Python repo is not maintained per its own README).

**Removals:**
1. **ThermoMPNN-style ΔΔG (optional)** — for therapy-strategy reasoning at your target-user level, ΔΔG is unlikely to drive correct decisions and adds significant complexity. Cut unless your evaluation explicitly tests stability-driven strategy distinctions.
2. **AlphaFold confirmed excluded — keep it that way.** License and storage concerns aside, AlphaMissense already encodes the structural information needed for variant pathogenicity.

---

## Confidence Assessment per Planned Component

| Component                                | Confidence                                      | Rationale                                                                                                      |
| ---------------------------------------- | ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| ClinVar via NCBI E-utils                 | **High**                                        | Stable, free, canonical. Add allele-id + version pinning.                                                      |
| NCBI Gene / OMIM lookup                  | **High**                                        | Stable. Note: OMIM full text requires license; use OMIM gene-disease summary only.                             |
| NCBI/Ensembl reference sequences         | **High**                                        | Stable. Pin GRCh38.p14.                                                                                        |
| crisprScore (DeepSpCas9/DeepHF/CRISPRon) | **High**                                        | Maintained Bioconductor ecosystem; permissive license; appropriate 2026 default.                               |
| Doench Rule Set 2 baseline               | **Medium**                                      | Older; useful as a reproducibility anchor but Rule Set 3 / DeepHF / DeepSpCas9 supersede.                      |
| CFD off-target                           | **Medium**                                      | Standard, but known to underdetect; supplement with bulge-aware tool.                                          |
| CRISPR-Net (planned deep off-target)     | **Low**                                         | Stale dependencies (TF 1.12, Keras 2.2.4); replace with CRISPR-DIPOFF or CRISPR-M.                             |
| AlphaMissense                            | **High** for pathogenicity, **Low** for LOF/GOF | License now CC-BY-4.0 (compatible). Does not distinguish functional consequence.                               |
| ESM-1v / ESM-2                           | **High**                                        | MIT code; weights permissively released.                                                                       |
| UniProt functional domain context        | **High**                                        | Stable REST API.                                                                                               |
| ThermoMPNN-style ΔΔG                     | **Low** (priority)                              | Probably unnecessary for therapy reasoning at your user level.                                                 |
| SpCas9 / SaCas9 / AsCas12a coverage      | **Medium**                                      | Acceptable starting set; missing high-fidelity variants and Cas13d.                                            |
| Edit strategies NHEJ/HDR/CBE-ABE/PE      | **Medium**                                      | Add RNA editing (Cas13) and CRISPRi/a; add DNA-repair-pathway awareness.                                       |
| Single-LLM tool-calling agent            | **Medium**                                      | Works for ~20 tools; plan for tool-retrieval layer (à la TxAgent ToolRAG) when scaling.                        |
| Deterministic eval suite                 | **Medium-Low**                                  | Several metrics partially gameable as documented in Q10; needs trajectory-level + counterfactual augmentation. |

---

## Flagged Contradictions: Planned Architecture vs 2024–2026 Best Practice

1. **"AlphaMissense + ESM-1v/ESM-2 for variant-effect prediction" alone contradicts therapy-reasoning best practice.** AlphaMissense explicitly does not distinguish LOF/GOF/dominant-negative (acknowledged in DeepMind's own materials; benchmarked against by Stein et al. 2023 LoGoFunc and Gerasimavicius et al. 2025). Therapy strategy depends on this distinction. **Evidence:** doi:10.1186/s13073-023-01261-9; doi:10.1038/s41467-025-63234-3.

2. **"CFD + a deep model (CRISPR-Net or equivalent) against GRCh38" contradicts clinical-sponsor practice.** Clinical sponsors (Intellia/Regeneron NTLA-2001; Vertex/CRISPR Tx exa-cel; Editas reni-cel) all combine in silico with at least one experimental method (GUIDE-Seq, SITE-Seq, CIRCLE-Seq, DISCOVER-Seq). **Evidence:** Cancellieri et al. PMC10883050 (2023); Sciopen review S2162253125001908 (2025). In silico-only outputs for therapy reasoning must carry this caveat in every output, not just in documentation.

3. **"BE-Hive (Arbab/Liu 2020)" as base-editing default contradicts 2024–2025 model state.** BE-Hive is superseded by DeepBE (2024) and CRISPRon-BE (2025), which explicitly benchmark against and outperform it. **Evidence:** doi:10.1038/s41587-023-01792-x; doi:10.1038/s41467-025-65200-5.

4. **Excluding RNA editing (Cas13) contradicts 2024 clinical milestones.** HuidaGene HG202 (Cas13-based) received FDA IND clearance in November 2024 — the first RNA-editing CRISPR therapy clinical trial. A "translational/therapy-design focus" agent that cannot reason about Cas13 is missing an active clinical modality. **Evidence:** CRISPR Medicine News, Nov 6 2024; doi:10.34133/bdr.0041.

5. **"Strategy-coherence judged against published taxonomy" contradicts faithfulness-evaluation evidence.** Surface-form taxonomy conformance does not imply correct strategy; faithfulness fragility is documented at up to 60% under counterfactual intervention. **Evidence:** arXiv:2603.16475 (2026); arXiv:2510.04550 TRAJECT-Bench (2025).

6. **"AlphaMissense + ESM" planned without confirming Bioconductor wrapper contradicts AlphaMissense's own recommendation.** The official Python implementation declares itself unmaintained; AlphaMissenseR is the maintained access path. **Evidence:** github.com/google-deepmind/alphamissense README; doi:10.1093/bioinformatics/btaf244.

7. **Single-frontier-LLM-as-tool-calling-agent without a tool-retrieval layer contradicts 2025 scale practice.** TxAgent (211 tools) and Biomni (150 tools, 59 databases) both implement learned tool retrieval; flat tool surfaces ≥20 degrade. **Evidence:** arXiv:2503.10970; bioRxiv 2025.05.30.656746.

---

## Caveats

- **Source quality:** Several findings rely on preprints (bioRxiv/arXiv 2025) not yet peer-reviewed — flagged in line where applicable. CHOPOFF (bioRxiv 2025.01), ChromeCRISPR (bioRxiv 2025.04), BioML-Bench (bioRxiv 2025.09) are pre-publication. Treat their performance claims as provisional.
- **License audits assume current state.** AlphaMissense changed from CC-BY-NC-SA-4.0 to CC-BY-4.0 in March 2024; license terms can change again. Re-check at integration time.
- **Clinical pipeline information is fast-moving.** The clinical CRISPR landscape (CRISPR Medicine News tracker; Cetin et al. 2025) is current to mid-2025; trial status in 2026 may differ.
- **CRISPR-GPT closed-source status** is current as of the v4 preprint (July 2025) and Nature Biomedical Engineering publication. If they release source after AI-regulation milestones, your differentiation narrows to specific architectural choices (delivery-aware, variant-effect-integrated) rather than pure open-source positioning.
- **No 2024–2026 paper directly evaluates a CRISPR-therapy-strategy agent end-to-end.** The space is open, which is your opportunity, but means you have no apples-to-apples comparator for strategy-coherence numbers — be transparent that your published-taxonomy benchmark is internally validated, not externally calibrated.
- **"Flugel 2025 Nat Rev Bioeng"** as cited in the prior scoping survey was not directly located in this review pass; the closest matches are the Targeting-and-tracking-mRNA-LNPs Nat Rev Bioeng 2025 (PMC12673502) and Alsaiari et al. Nat Rev Mater 2025. If the original Flugel reference is correct, verify the citation directly; otherwise substitute with the located reviews.
- **In silico off-target reliability** is the single biggest scientific honesty issue in this entire architecture. If the agent does not surface this caveat in user-facing outputs, the system will mislead exactly the "biology-literate non-experts" you're targeting. Treat this as a product requirement, not a documentation footnote.