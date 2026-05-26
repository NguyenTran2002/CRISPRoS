---
schema_version: v1
paper_id: wang-2024-aav-delivery-vector-gene-therapy
subsystem: delivery
source_title: Adeno-associated virus as a delivery vector for gene therapy of human
  diseases
source_authors:
- Wang JH
- Gessler DJ
- Zhan W
- Gallagher TL
- Gao G
source_year: 2024
source_venue: Signal Transduct Target Ther
source_doi: 10.1038/s41392-024-01780-w
license_tier: cc_by_redistributable
extraction_date: '2026-05-24'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 2007
source_page_count: 33
source_word_count_estimate: 9900
---

## Bibliographic

Wang J-H, Gessler DJ, Zhan W, Gallagher TL, Gao G. "Adeno-associated virus as a delivery vector for gene therapy of human diseases." Signal Transduction and Targeted Therapy. 2024;9:78. DOI: 10.1038/s41392-024-01780-w. Review article covering AAV biology, vector engineering, manufacturing, clinical applications across disease areas, and immunological challenges.

## Atomic Claims

### AAV Biology & Vector Fundamentals
- Wild-type AAV is a non-enveloped virus with a ~4.7 kb ssDNA genome flanked by 145 bp T-shaped inverted terminal repeats (ITRs) at each end; capsid assembled from VP1, VP2, VP3 in 1:1:10 ratio (§AAV BIOLOGY AND VECTOR ENGINEERING, p. 2).
- rAAV retains ITRs but eliminates all wild-type protein-coding sequences, replacing them with therapeutic transgene expression cassettes within ~4.7 kb packaging capacity (§rAAV as a delivery vector, p. 3).
- Self-complementary AAV (scAAV) mutations convert ssDNA to dsDNA, improving transduction efficiency but reducing packaging capacity to ~2.5 kb (§Engineering rAAV ITRs, p. 7).
- Wild-type AAV2 integrates into chromosome 19 at AAVS1 site in ~0.1% of in vitro infections; rAAV primarily persists as episomal circular monomers or concatemers (§AAV as a natural virus, p. 2–3).

### Tissue Tropism & Natural Serotypes
- AAV9 crosses blood-brain barrier, enabling CNS transduction; strong brain tropism despite initial isolation from human liver tissue (§Vectorology and tissue tropism, p. 3).
- AAV8 and AAV7 isolated from rhesus monkey heart and lymph nodes; demonstrate superb liver and skeletal muscle tropism respectively (§Vectorology and tissue tropism, p. 3).
- AAV2 binds heparan sulfate proteoglycan (HSPG); AAV1, AAV4, AAV5 bind sialic acid; AAV9 binds N-linked galactose (§Transduction pathways, p. 3).
- Universal host receptor KIAA0319L (AAVR) and G protein-coupled receptor 108 (GPR108) facilitate transduction of multiple serotypes (§Transduction pathways, p. 4).
- Human seroprevalence: AAV2 NAbs most prevalent; AAV1 (74.9%), AAV6 (70.1%), AAV5 (63.9%), AAV8 (60.4%), AAV9 (57.8%) in 552 human samples (§Seroprevalence, p. 2–3; Table 1, p. 3).

### Capsid Engineering & Directed Evolution
- Engineered AAV variants for enhanced CNS penetration: AAV-PHP.B (AAV9 variant) crosses BBB in C57BL/6 mice but fails to translate to NHPs; TRACER-evolved VCAP-102 achieves 20–90-fold improved brain transduction in NHPs over parental AAV9 (§Directed evolution, p. 5–6).
- DELIVER platform identified muscle-tropic capsids with common RGD motif; 7-mer peptide library in variable region VIII achieved >20-fold skeletal muscle enhancement in mice and NHPs (§Directed evolution, p. 6).
- Rational design: Y444F/Y500F/Y730F mutations in AAV2 improved CNS gene delivery; Y272F/Y444F/Y500F/Y730F/T491V achieved ~25% photoreceptor transduction via intravitreal injection (§Rational design, p. 4–5).
- Cross-species translation failure: AAV-PHP.B enhanced CNS transduction in mice but not marmosets (§Directed evolution, p. 6).
- Machine learning-designed multi-mutation AAV2 variants predict viable capsid sequences beyond natural variation (§In silico/machine learning, p. 6).

### Payload & Cargo Engineering
- Dual-AAV split systems for oversized transgenes: DNA recombination via ITRs, trans-splicing, or split intein protein reconstitution for genes >4.7 kb (e.g., CEP290 ~7.5 kb, base editors >5 kb) (§Expanding rAAV packaging capacity, p. 7–8).
- miR-142 binding sites in 3'-UTR reduce APC transgene presentation and adaptive immunity; miR-122 binding sites retarget expression from liver/heart/skeletal muscle to CNS (§Modifying other cis-regulatory elements, p. 7).
- CpG motif depletion reduces TLR9-mediated innate immune activation; codon optimization improves expression but may introduce immunogenic CpGs (§Optimizing the transgene, p. 7–8).

### Manufacturing Platforms
- Transient transfection in HEK293 cells: three-plasmid (vector genome, Rep/Cap, Ad helper) or two-plasmid system; ~80% transfection rate, peak yield 48–72h (§Transient transfection, p. 8–9).
- Low-cis triple transfection (1–10% cis plasmid) maintains yield while reducing plasmid backbone contamination and enabling packaging of previously unpackageable transgenes (§Next-generation manufacturing, p. 10).
- Baculovirus Expression Vector System (BEVS): first rAAV product (Glybera) used Sf9 insect cells; genetic instability of baculovirus during replication remains challenge; single-baculovirus systems now developed (§Baculovirus production system, p. 9).
- TESSA (tetracycline-enabled self-silencing adenovirus): helper virus system with inducible MLP repression; achieves near-complete elimination of contaminating Ad; improved rAAV2 and rAAV6 yields over transient transfection (§TESSA system, p. 9–10).
- Stable producer cell lines: all-in-one HEK293 cells with inducible promoters for Rep/Cap, helper functions, and vector genome; 8-fold improved rAAV8-GFP yield with 30–40% full particles in perfusion bioprocessing (§Next-generation manufacturing, p. 10–11).

### Clinical Delivery Applications & Dosing
- Ocular (immune-privileged, low dose): Luxturna (AAV2-RPE65) approved 2017; subretinal delivery; ADVM-022 (AAV.7m8-aflibercept) intravitreal phase II trial for diabetic macular edema (NCT04418427) suspended due to severe adverse effects at high doses of 6.0×10¹¹ vgs/eye (§Capsid engineering, p. 6); ADVM-022 phase I OPTIC trial for nAMD reduced need for supplemental anti-VEGF in >80% of patients up to 92 weeks (§Ocular diseases, p. 13).
- CNS/localized: AADC deficiency treated via bilateral intraputaminal infusion rAAV2-AADC at total doses spanning 1.6×10¹¹ (Taiwanese 2012, four children) to 2.6×10¹² vgs (Japanese dose-escalation high cohort); transient post-infusion dyskinesia observed (§Neurological diseases, p. 13).
- CNS/systemic (i.v.): SMA—Onasemnogene abeparvovec (Zolgensma) AAV9-SMN1 at 1.1×10¹⁴ vgs/kg i.v.; >3000 patients treated; hepatotoxicity and TMA reported; prophylactic corticosteroids standard (§Neurological diseases, p. 13).
- Hemophilia B (liver): Etranacogene dezaparvovec (AAV5-Padua FIX) at 5.0×10¹¹ vgs/kg; mean FIX activity 33.7%; 4-fold lower dose than earlier trials due to engineered capsid and Padua variant (§Hematological diseases, p. 15).
- Hemophilia A (liver): Valoctocogene roxaparvovec (AAV5-FVIIISQ, B-domain deleted) at 6.0×10¹³ vgs/kg; approved 2023; FVIII expression declines over time (§Hematological diseases, p. 15–16).
- DMD (muscle): rAAV.rh74.MHCK7.micro-dystrophin (delandistrogene moxeparvovec) i.v. at 2.0×10¹⁴ vgs/kg in four-patient trial (mean age 4.8 years); FDA-approved 2023 after 41-patient phase III (NCT03769116); fatal case in non-ambulatory patient with advanced cardiac disease at 1.0×10¹⁴ vgs/kg AAV9-dCas9-VP64 (§Neuromuscular diseases, p. 16–17).
- Cardiac: rAAV1.SERCA2a intracoronary delivery at 1.4×10¹¹–3.0×10¹³ vgs; phase IIb CUPID trial failed to show survival benefit; RP-A501 (AAV9-LAMP2B) for Danon disease under evaluation (§Cardiovascular diseases, p. 17).

### Safety, Immunogenicity & Repeat Dosing
- Pre-existing NAbs: single most detrimental burden for i.v. delivery; seropositivity 10–90% depending on serotype and geography; maternal antibodies wane by 6–9 months, then reappear (§Pre-existing immunity, p. 18).
- Complement activation at high doses (>10¹⁴ vgs/kg): TMA, thrombocytopenia, hemolytic anemia, hepatotoxicity; ~0.6% TMA rate with Zolgensma (9/1400 patients as of Jan 2022); classical pathway likely via antibody-dependent mechanism (§Complement activation, p. 19–20).
- Innate immunity: TLR2, TLR9 (CpG DNA), RIG-I/MDA5 (dsRNA from ITR promoter activity) detect AAV; IL-1R-MyD88 signaling critical for CD8+ T cell responses (§Innate immunity, p. 20).
- Adaptive immunity: CD8+ T cells kill transduced cells; anti-capsid B cells prevent re-dosing; DRG toxicity in NHP/rodent/piglet models at high i.v. doses, dose-dependent, CD8+ T cell-influx-mediated and unaffected by steroids; one hemophilia B patient at 2.0×10¹² vgs/kg AAV2-FIX displayed an anti-AAV2-capsid T cell response (no anti-transgene response) (§Adaptive immunity, p. 21).
- Immune evasion strategies: rituximab (anti-CD20) + rapamycin + steroids common regimen; IdeS/Imlifidase cleaves IgG to enable dosing in seropositive patients (5–7 day IgG-free window); AAV encapsulation in extracellular vesicles; complement-suppression panel includes C5-blocking eculizumab, C3-inhibiting peptide APL-9, and naturally occurring C1 esterase inhibitor (C1-inh) (§Pre-existing immunity / Evasion strategies, p. 19–20; §Complement suppression strategies, p. 20; Table 3, p. 22).
- Genotoxicity: rAAV integration frequency similar to wtAAV; liver hotspot in animal models; HCC risk with predisposing factors (age, liver disease); no established causation in humans; CRISPR-induced DSBs increase integration frequency (§Genotoxicity, p. 21–22).

### Route of Administration Comparison
- Intravenous: widespread transduction, reaches most organs, but transduces non-target organs, requires potentially high doses (Table 2, p. 18).
- Intra-tissue: localized delivery, decreased spread, but invasive (i.m., i.p.) (Table 2, p. 18).
- Intra-cavity: spread in preformed space, potentially uneven distribution (s.p., s.r., i.v.t.) (Table 2, p. 18).
- Intra-fluid space: utilizes fluid dynamics for vector distribution, long vector travel distance (i.c.v., c.m., i.t.) (Table 2, p. 18).

## Delivery-Vehicle Reorganization

### AAV as Gene Therapy Delivery Vehicle
The paper exclusively covers recombinant adeno-associated virus (rAAV) vectors—no other delivery vehicles (LNP, lentivirus, electroporation) are discussed. rAAV is distinguished by its non-pathogenic nature, broad tissue tropism, episomal persistence in non-dividing cells, and established regulatory approval pathway (7 FDA-approved products as of 2024). The wild-type capsid's 60-mer icosahedral structure with surface-exposed variable loops determines serotype-specific tropism, while the ~4.7 kb ssDNA genome with ITRs provides the replication and packaging signals (§AAV BIOLOGY AND VECTOR ENGINEERING, p. 2–3).

### Tissue Tropism and Biodistribution by Serotype
Natural serotypes provide a baseline tropism map that guides clinical route selection. AAV9's blood-brain barrier penetration makes it the dominant choice for CNS diseases (SMA, MLD, Batten), though this same property causes off-target liver sequestration and requires higher doses for CNS-restricted effects. Liver-tropic AAV8 and AAV3B enable hemophilia gene transfer at lower doses with intravenous delivery. AAV2 and variants derived from it (AAV2.5, AAV2.7m8) remain preferred for retinal subretinal/intravitreal delivery due to established photoreceptor tropism and clinical track record (Table 1, p. 3; §Ocular diseases, p. 11–12). Engineered variants show promise but face cross-species translation failures: AAV-PHP.B's mouse CNS enhancement disappeared in NHPs, while TRACER-evolved VCAP-102 validated in NHPs with 20–90-fold brain enhancement over AAV9 (§Directed evolution, p. 5–6).

### Cargo Capacity and Payload-Vehicle Compatibility
The 4.7 kb packaging limit is the central engineering constraint. Single-gene replacement fits within this envelope for most targets (RPE65, SMN1, AADC, FIX Padua). Oversized payloads require dual-AAV strategies: two vectors with split transgenes reconstituted through ITR-mediated DNA recombination, trans-splicing, or split-intein protein ligation. This adds manufacturing complexity and reduces effective dose. CRISPR base editors and prime editors (>5 kb) and full-length dystrophin (~11.4 kb cDNA) particularly challenge this limit. The scAAV design trades capacity (~2.5 kb) for faster expression kinetics via bypassed second-strand synthesis. Codon optimization, CpG depletion, miRNA-regulated detargeting, and engineered promoters all modulate payload expression and immunogenicity without altering capsid biodistribution (§Expanding rAAV packaging capacity, p. 7–8; §Engineering cis-regulatory components, p. 6–8).

### Dosing Regimen and Repeat-Dose Feasibility
rAAV gene therapy is designed as single-dose treatment due to adaptive immune responses. Neutralizing antibodies form within weeks of first exposure, preventing effective re-dosing via the same route. This creates durability pressure: transgene expression must persist for the patient's lifetime, yet episomal genomes dilate with cell division (particularly in liver) and may be lost. Clinical data show declining expression over 2–5 years in hemophilia trials. Strategies to enable re-dosing include: (1) immune suppression regimens (rituximab/rapamycin/steroids) to blunt B and T cell responses; (2) IgG-cleaving enzymes (Imlifidase/IdeS) to transiently eliminate circulating antibodies; (3) engineered capsids with escape mutations at dominant antigenic sites; (4) EV-encapsulated AAV to shield from antibody recognition. Local (ocular, intrathecal) routes show less systemic NAb induction and may permit contralateral eye re-dosing, as demonstrated with ADVM-022 in NHPs where second-eye injection 2 months later showed no exacerbated inflammation (§Pre-existing immunity, p. 18; §Evasion strategies, p. 19–20; §Adaptive immunity, p. 21–22).

### Safety Profile and Immune Liabilities at Therapeutic Doses
High-dose systemic rAAV (≥10¹⁴ vgs/kg) carries substantial risk: complement-mediated TMA, hepatotoxicity, neurotoxicity (DRG toxicity), and potential genotoxicity. The SMA experience established corticosteroid prophylaxis as standard, yet severe hepatotoxicity and TMA still occur (~0.6% with Zolgensma). DMD gene therapy fatalities—one with AAV9-dCas9-VP64 in non-ambulatory patient with cardiac involvement, another in Pfizer trial—highlight vulnerability of advanced disease states and potential cardiac-specific toxicity. Intrathecal delivery for CNS diseases reduces systemic exposure but introduces DRG toxicity risk in NHPs; human data limited but MRI changes observed. Ocular delivery remains safest due to immune privilege and dose minimization, though ADVM-022 suspension demonstrates that engineered hyper-trophic capsids can break safety margins even in privileged spaces (§Adverse effects/toxicities, p. 21–23; §Neuromuscular diseases, p. 16; §Ocular diseases, p. 12).

## Analytical Notes

Editorial: This is a comprehensive contemporary review of AAV as a delivery vehicle rather than a primary experimental paper. For delivery-feasibility reasoning, the most critical extraction is the cross-species translation failure of AAV-PHP.B (mouse CNS enhancement lost in NHPs) and the validation of TRACER/DELIVER platforms in NHPs—these establish that directed evolution can produce clinically viable capsids but requires NHP confirmation. The VCAP-102 and RGD-muscle data points should be weighted more heavily than mouse-only capsid engineering claims.

Editorial: The fatal DMD case with AAV9-dCas9-VP64 at 1.0×10¹⁴ vgs/kg and the Pfizer trial death create an important delivery-feasibility boundary: non-ambulatory patients with advanced cardiac disease may be contraindicated for high-dose systemic AAV regardless of transgene. The cytokine-mediated capillary leak hypothesis suggests innate immune activation as dose-limiting, not transgene-specific toxicity.

Editorial: The comparison between hemophilia B products is instructive for payload-vehicle optimization: etranacogene dezaparvovec achieves therapeutic FIX levels at 5.0×10¹¹ vgs/kg (4-fold lower than earlier AAV8 trials) through the combination of engineered AAV5 capsid, Padua hyperactive variant, and codon optimization. This demonstrates that integrated payload and capsid engineering can dramatically reduce dose and presumably toxicity risk.

Editorial: The TESSA manufacturing platform and synthetic all-in-one producer cell lines represent near-term advances most relevant to delivery feasibility—improved full:empty particle ratios and reduced immunogenic contaminants translate directly to improved safety margins at equivalent therapeutic doses.
