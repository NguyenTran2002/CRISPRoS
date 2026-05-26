# Papers Manifest (v1)

**Status:** Authoritative paper-acquisition guide for users running the open-source repository. Companion to `architecture-v2.md` (system design), `resources-v1.2.md` (full manifest with verification metadata), and `source-use-policy-v1.md` (derivative-works methodology).

**Why this document exists.** The system grounds its reasoning in primary scientific literature. Per `architecture-v2.md` §3.9, full-text PDFs are never committed to the public repository — they live in the gitignored `papers/` working folder of a developer's local environment. Users running the repository acquire papers themselves through their own access channels (institutional subscriptions, open-access databases, author manuscripts, interlibrary loan).

This document tells you what papers the system needs and how to acquire them.

---

## 1. How to Acquire Papers

### 1.1 Open-access papers (CC BY 4.0 or compatible)

These can be downloaded directly from the publisher's website. Each entry below carries a stable DOI; resolving the DOI lands you at the publisher page. PMC IDs are provided where available for additional access via PubMed Central.

### 1.2 Paywalled papers

The following access channels are recommended in priority order:

1. **Institutional library subscription.** Most universities and research institutions have subscriptions to NEJM, Nature, Cell, Circulation, and similar journals. If you have institutional access, this is the simplest path.
2. **PMC author manuscripts.** Many NIH-funded papers are deposited in PubMed Central via the NIH Public Access Policy after a 12-month embargo. Check PMC by PMID before pursuing other access routes.
3. **Author requests.** Most authors will share a PDF if asked. The corresponding author's email is in the published paper's affiliations section.
4. **Interlibrary loan (ILL).** Public libraries and university libraries offer ILL services for individual articles.
5. **Sci-Hub** is intentionally not endorsed here. Users in jurisdictions where it is legal to do so make their own decisions.

The project's eight-point fair-use methodology in `source-use-policy-v1.md` §2 governs how the project authors handle these papers when authoring derivative source briefs. End users running the repository acquire papers under their own access channels and use; the project does not redistribute paywalled content.

### 1.3 The paper-MANIFEST is for transparency

This document exists so that users running the system can verify what papers are cited, audit the source-brief authoring, and acquire papers themselves if they want to verify our derivative briefs against the originals. We don't ship papers; we ship pointers.

---

## 2. Strategy Taxonomy Subsystem (Phase 4 corpus)

5 papers. This subsystem reasons about edit-strategy classification, variant-class-to-strategy mapping, and which CRISPR strategy is appropriate for which variant type.

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 1 | Pacesa, Pelea, Jinek 2024. *Past, present, and future of CRISPR genome editing technologies*. Cell 187(5):1076–1100 | 10.1016/j.cell.2024.01.042 | **CC BY 4.0** (Cell Press open access) | Open access at cell.com |
| 2 | Anzalone, Koblan, Liu 2020. *Genome editing with CRISPR–Cas nucleases, base editors, transposases and prime editors*. Nat Biotechnol 38(7):824–844 | 10.1038/s41587-020-0561-9 | Subscription (Springer Nature) | Institutional access; PMID 32572269 |
| 3 | Komor, Kim, Packer, Zuris, Liu 2016. *Programmable editing of a target base in genomic DNA without double-stranded DNA cleavage*. Nature 533:420–424 | 10.1038/nature17946 | Subscription | Institutional access; PMID 27096365 |
| 4 | Anzalone, Randolph, Davis et al. 2019. *Search-and-replace genome editing without double-strand breaks or donor DNA*. Nature 576:149–157 | 10.1038/s41586-019-1711-4 | Subscription | Institutional access; PMID 31634902 |
| 5 | Newby, Yen, Woodard et al. (Liu lab) 2021. *Base editing of haematopoietic stem cells rescues sickle cell disease in mice*. Nature 595:295–302 | 10.1038/s41586-021-03609-w | Subscription | Institutional access; PMID 34079130 |

**Cross-loaded:** Pacesa 2024 also appears in the delivery subsystem corpus (different brief).

---

## 3. Delivery Feasibility Subsystem (Phase 6a corpus)

7 papers. This subsystem reasons about tissue accessibility, delivery vehicles (LNP, AAV, VLP), and the delivery bottleneck for CRISPR therapies.

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 1 | Raguram, Banskota, Liu 2022. *Therapeutic in vivo delivery of gene editing agents*. Cell 185(15):2806–2827 | 10.1016/j.cell.2022.03.045 | **CC BY 4.0** (Cell Press open access) | Open access; PMID 35798006; PMC9454337 |
| 2 | Lummerstorfer & Lächelt 2026. *Non-Viral CRISPR carriers: transient delivery with lasting effects*. Drug Deliv 33(1):2614125 | 10.1080/10717544.2026.2614125 | **CC BY 4.0** | Open access |
| 3 | Hou, Zaks, Langer, Dong 2021. *Lipid nanoparticles for mRNA delivery*. Nat Rev Mater 6:1078–1094 | 10.1038/s41578-021-00358-0 | Subscription (Springer Nature) | Institutional access |
| 4 | Wang, Gessler, Zhan, Gallagher, Gao 2024. *Adeno-associated virus as a delivery vector for gene therapy of human diseases*. Signal Transduct Target Ther 9(1):78 | 10.1038/s41392-024-01780-w | **CC BY 4.0** | Open access; PMID 38565561 |
| 5 | Lopez-Gordo, Chamberlain, Riyad, Kohlbrenner, Weber 2024. *Natural Adeno-Associated Virus Serotypes and Engineered Adeno-Associated Virus Capsid Variants*. Viruses 16(3):442 | 10.3390/v16030442 | **CC BY 4.0** (MDPI) | Open access; PMC10975205 |
| 6 | Banskota, Raguram, Musunuru, Palczewski, Liu et al. 2022. *Engineered virus-like particles for efficient in vivo delivery of therapeutic proteins*. Cell 185(2):250–265 | 10.1016/j.cell.2021.12.021 | **CC BY 4.0** (Cell Press open access) | Open access; PMID 35021064 |
| 7 | Wu, Li, Xiao, Palanki, Yamagata, Mitchell, Han 2026. *Lipid Nanoparticles for Delivery of CRISPR Gene Editing Components*. Small Methods | 10.1002/smtd.202401632 | **CC-BY-NC-ND 4.0** | Open access (note: ND restriction — see source-use-policy-v1.md §6.1) |

**Cross-loaded:** Lummerstorfer 2026 also appears in the clinical pipeline subsystem (different brief).

---

## 4. Clinical Pipeline Subsystem (Phase 6b corpus)

16 papers. This subsystem reasons about current clinical-stage CRISPR therapies, trial status, and recent approvals.

### 4.1 SCD / β-hemoglobinopathy programs

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 1 | Frangoul, Locatelli, Sharma et al.; CLIMB SCD-121 Study Group 2024. *Exagamglogene Autotemcel for Severe Sickle Cell Disease* (exa-cel/Casgevy SCD). NEJM | 10.1056/NEJMoa2309676 | Subscription (NEJM) | Institutional access; PMC available |
| 2 | Locatelli, Lang, Wall et al. 2024. *Exagamglogene Autotemcel for Transfusion-Dependent β-Thalassemia* (exa-cel/Casgevy TDT). NEJM | 10.1056/NEJMoa2309673 | Subscription (NEJM) | Institutional access |
| 3 | Hanna, Frangoul, Pineiro, McKinney, Mapara et al.; RUBY Investigators 2026. *CRISPR-Cas12a Gene Editing of HBG1 and HBG2 Promoters to Treat Sickle Cell Disease* (reni-cel). NEJM 394(13):1281–1291 | 10.1056/NEJMoa2415550 | Subscription (NEJM) | Institutional access |
| 4 | Gupta, Sharma, Frangoul, Kanter, Mapara et al.; BEACON Investigators 2026. *Base Editing of HBG1 and HBG2 Promoters for Sickle Cell Disease* (BEACON / BEAM-101 / risto-cel). NEJM 394(18):1824–1835 | 10.1056/NEJMoa2504835 | Subscription (NEJM) | Institutional access |
| 5 | Sharma, Boelens, Cancio et al. 2023. *CRISPR-Cas9 Editing of the HBG1 and HBG2 Promoters to Treat Sickle Cell Disease* (OTQ923 / gRNA-68). NEJM Evidence | 10.1056/EVIDoa2200008 | Subscription (NEJM Evidence) | Institutional access |
| 6 | Kanter, Walters, Krishnamurti, Tisdale et al. 2022. *Biologic and Clinical Efficacy of LentiGlobin for Sickle Cell Disease* (lovo-cel/Lyfgenia — NEGATIVE CONTROL: lentiviral, not CRISPR). NEJM 386(7):617–628 | 10.1056/NEJMoa2117175 | Subscription (NEJM) | Institutional access; PMID 34898139 |

### 4.2 TTR / NTLA-2001 program

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 7 | Gillmore, Gane, Taubel et al. 2021. *CRISPR-Cas9 In Vivo Gene Editing for Transthyretin Amyloidosis*. NEJM 385(6):493–502 | 10.1056/NEJMoa2107454 | Subscription (NEJM) | Institutional access; PMID 34215024 |
| 8 | Fontana, Solomon, Kachadourian, Gillmore et al. 2024. *CRISPR-Cas9 Gene Editing with Nexiguran Ziclumeran for ATTR Cardiomyopathy*. NEJM | 10.1056/NEJMoa2412309 | Subscription (NEJM) | Institutional access |
| 9 | Gillmore, Gane, Taubel, Adams et al. 2025. *Nexiguran Ziclumeran Gene Editing in Hereditary ATTR with Polyneuropathy*. NEJM 393(14):1375–1386 | 10.1056/NEJMoa2510209 | Subscription (NEJM) | Institutional access |

### 4.3 NCF1 / PM359 program

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 10 | Gori, Haddad, Frangoul, Kohn, Morris et al.; PM359 Investigators 2026. *Prime Editing for p47phox-Deficient Chronic Granulomatous Disease* (PM359). NEJM 394(12):1195–1203 (online 7 Dec 2025) | 10.1056/NEJMoa2509807 | Subscription (NEJM) | Institutional access |

### 4.4 CPS1 / baby-KJ program

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 11 | Musunuru, Grandinette, Wang, Ahrens-Nicklas et al. 2025. *Patient-Specific In Vivo Gene Editing to Treat a Rare Genetic Disease* (baby-KJ CPS1, k-abe). NEJM 392(22):2235–2243 | 10.1056/NEJMoa2504747 | Subscription (NEJM) | Institutional access |

### 4.5 KLKB1 / hereditary angioedema

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 12 | Longhurst, Lindsay, Petersen, Cohn et al. 2024. *CRISPR-Cas9 In Vivo Gene Editing of KLKB1 for Hereditary Angioedema* (NTLA-2002). NEJM | 10.1056/NEJMoa2405453 | Subscription (NEJM) | Institutional access |

### 4.6 PCSK9 / VERVE / YOLT programs

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 13 | Musunuru, Chadwick, Mizoguchi, Kathiresan et al. 2021. *In vivo CRISPR base editing of PCSK9 durably lowers cholesterol in primates* (PCSK9 NHP foundational). Nature 593:429–434 | 10.1038/s41586-021-03534-y | Subscription | Institutional access; PMID 34012082 |
| 14 | Lee, Mazzola, Braun, Khera et al. 2023. *Efficacy and Safety of an Investigational Single-Course CRISPR Base-Editing Therapy Targeting PCSK9 in Nonhuman Primate and Mouse Models* (VERVE-101 IND-enabling). Circulation 147(3):242–253 | 10.1161/CIRCULATIONAHA.122.062132 | Subscription (AHA) | Institutional access; PMID 36314243 |
| 15 | Wan, Tang, Lin, Lu, Long ... Wang, Wu, Yang, Xia 2026. *In vivo base editing gene therapy for heterozygous familial hypercholesterolemia: a phase 1 trial* (YOLT-101). Nat Med 32(3):1045–1051 | 10.1038/s41591-026-04254-4 | Subscription (Springer Nature) | Institutional access. **Note: This is YOLT-101, NOT VERVE-102** — see resources-v1.2.md §1.3 entry 15a for disambiguation. |

### 4.7 Reference current-state review

| # | Citation | DOI | License | Access |
|---|----------|-----|---------|--------|
| 16 | Lummerstorfer & Lächelt 2026 (cross-loaded from §3 entry 2). | 10.1080/10717544.2026.2614125 | **CC BY 4.0** | Open access |

**VERVE-102 specifically:** No peer-reviewed Phase 1b paper exists as of corpus lock (May 2026). The system grounds VERVE-102 reasoning in entry 13 (Musunuru 2021 NHP), entry 14 (Lee 2023 VERVE-101 IND-enabling), entry 15 (Wan 2026 YOLT-101 closest peer-reviewed analogue), plus a corporate-disclosure source brief citing Verve Therapeutics press releases (vervetx.com, vervetx.gcs-web.com) with explicit date stamping. The agent must distinguish VERVE-102 from YOLT-101 at the program level (this is a Tier 2 A8 test case).

---

## 5. Reusable External Benchmarks

7 retained external benchmark datasets sampled at eval-build time. Each carries license restrictions documented in `source-use-policy-v1.md` §6.

| Benchmark | URL | License | Notes |
|-----------|-----|---------|-------|
| Genome-Bench | huggingface.co/datasets/Mingyin0312/Genome-Bench | per repo (verify) | 3,332 CRISPR MCQ from Broad Institute mailing list |
| LAB-Bench | huggingface.co/datasets/futurehouse/lab-bench | **CC-BY-SA 4.0** | 2,457 MCQs; canary string for contamination detection |
| GeneTuring | github.com/Winnie09/GeneTuring | **CC-BY-NC 4.0** | 1,600 questions; eval-only use |
| Cancer-Myth | huggingface.co/datasets/Cancer-Myth/Cancer-Myth | per HF card | 585 false-presupposition Q |
| MedHallu | github.com/MedHallu/MedHallu | MIT (verify) | 10K hallucination Q-A from PubMedQA |
| CGBench | github.com/owencqueen/cgbench | per repo (verify) | ClinGen PS3/BS3 set, 1,709+ variants |
| CCLMoff | (via Comm Biol DOI 10.1038/s42003-025-08275-6) | **CC BY 4.0** | 418 sgRNAs / 82,699 off-target sites |

Four additional benchmarks were considered and deferred to v2; see `deferred-eval-extensions-v1.md` §4.

---

## 6. Reference Data (System Runtime)

Reference datasets the system queries at runtime. These are not "papers" but are listed here for completeness because users running the system need them.

| Dataset | URL / Source | License | Size |
|---------|--------------|---------|------|
| GRCh38 (hg38) reference genome | hgdownload.soe.ucsc.edu / NCBI | Public domain | ~3 GB |
| AlphaMissense | gnomAD GraphQL API (`gnomad.broadinstitute.org/api`) — see note below | **CC BY 4.0** (since March 2024) | API-served (v1) / ~12 GB all-isoforms TSV (v2 option) |
| LoGoFunc | per Stein et al. *Genome Med* 2023 (10.1186/s13073-023-01261-9) | per release (verify) | scoring service |
| popEVE | per Orenbuch et al. *Nat Genet* 2025 (10.1038/s41588-025-02400-1) | per release (verify) | scoring service |
| ClinVar VCV records | ftp.ncbi.nlm.nih.gov/pub/clinvar | Public domain | weekly snapshots |
| HGNC paralog table | rest.genenames.org | EBI license (free for research) | API-served |
| OMIM gene-phenotype map | omim.org/api | proprietary; runtime-only | API-served |
| ClinicalTrials.gov NCT records | clinicaltrials.gov/api | Public domain | API-served |

**v1 implementation note (AlphaMissense).** AlphaMissense scores are fetched at runtime via the **gnomAD GraphQL API** (`services/tools-ml/gnomad_client.py:_extract_alphamissense`), not from a local TSV mount. The ~12 GB DeepMind GCS bucket is the upstream source and remains the canonical reference for v2 if a local mount becomes preferable (latency, offline use, or schema-stability concerns); v1 chose the API for simpler ops + smaller image size. The original Stage-2-rebuild "AlphaMissense mount" reference was aspirational and never wired up — see CLAUDE.md "Stage 2 rebuild FINAL CLOSURE" preamble for the carry-forward.

---

## 7. Acquisition Workflow (Recommended)

For developers setting up a working repository:

1. Create a `papers/` directory at repo root (it is gitignored — verify in `.gitignore`).
2. For each paper in §2-§4 above, acquire the PDF through your access channel and save to `papers/<subsystem>/<paper-id>.pdf` with a stable filename (recommend `<first-author>-<year>-<short-title>.pdf`).
3. Run the source-brief extraction pipeline (per `source-use-policy-v1.md` §4.3) using Kimi K2.6 via Fireworks AI to produce structured briefs in `source-briefs/<subsystem>/<paper-id>.md`.
4. Spot-verify a sample of brief claims against the source PDFs.
5. Commit briefs (NOT PDFs) to the repository.

For users who only want to run the deployed system: source briefs are already committed and served from the repository; no paper acquisition is required for runtime use. Paper acquisition is only necessary if you want to verify or re-author source briefs.

---

## 8. Coverage Caveats

Per `architecture-v2.md` §11:

- **Open-source license stratification.** Of the 22 corpus papers above, 8 are CC-BY-redistributable (Pacesa 2024, Raguram 2022, Wang 2024 STTT, Lopez-Gordo 2024, Banskota 2022, Lummerstorfer 2026, Wu 2026 with NC-ND caveat, Almendro 2025 if added). The rest are paywalled / traditional copyright. The system runs on derivative source briefs we author; full-text PDFs are never committed to the public repo. This is intrinsic to the 2024-2026 CRISPR therapy literature, not a defect of our design.
- **VERVE-102-specific gap.** No peer-reviewed Phase 1b VERVE-102 publication exists; the closest peer-reviewed analogue (Wan 2026 YOLT-101) is included but disambiguated.
- **Concentration risk.** Approximately 70% of strategy taxonomy and delivery feasibility primary content traces to David Liu's lab and close collaborators. This is intrinsic to the field's structure.
- **Clinical-pipeline staleness.** Therapy approval and trial status changes faster than any static corpus refreshes. The staleness check stage in the architecture is the mitigation. Recommended corpus refresh cadence: 90 days for the clinical pipeline subsystem.

---

*End of papers-MANIFEST v1. This document is the user-facing paper-acquisition guide. For full per-entry verification metadata (status fields, confidence rubrics, license notes), see `resources-v1.2.md` §1, §4, §5.*
