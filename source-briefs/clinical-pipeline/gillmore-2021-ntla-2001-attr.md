---
schema_version: v1
paper_id: gillmore-2021-ntla-2001-attr
subsystem: clinical-pipeline
source_title: CRISPR-Cas9 In Vivo Gene Editing for Transthyretin Amyloidosis
source_authors:
- Gillmore JD
- Gane E
- Taubel J
source_year: 2021
source_venue: NEJM
source_doi: 10.1056/NEJMoa2107454
license_tier: derivative_fair_use
extraction_date: '2026-05-22'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1238
source_page_count: 10
source_word_count_estimate: 3000
---

## Bibliographic

Gillmore JD, Gane E, Taubel J, et al. 2021. *The New England Journal of Medicine* 385(6):493-502. DOI: 10.1056/NEJMoa2107454. NCT04601051. Sponsor: Intellia Therapeutics and Regeneron Pharmaceuticals. Candidate: NTLA-2001 (nexiguran ziclumeran, later nex-z). Indication: hereditary transthyretin (ATTR) amyloidosis with polyneuropathy.

## Atomic Claims

- NCT identifier: NCT04601051; phase 1, open-label, single-dose, dose-escalation study; part 1 reported here with two initial dose cohorts (p. 493, p. 495)
- Enrollment: 6 patients total—3 in 0.1 mg/kg cohort and 3 in 0.3 mg/kg cohort; sites in Auckland, New Zealand (2 patients) and London, United Kingdom (4 patients) (p. 498)
- Patient demographics: age 46–64 years; 4 of 6 were men; body weight 70–90 kg; genotypes: p.T80A (3 patients), p.S97Y (2 patients), p.H110D (1 patient); all had sensory polyneuropathy without motor symptoms (polyneuropathy disability score 1) and NYHA heart failure class I; NT-proBNP 50–596 ng/L (p. 498)
- Dose levels: 0.1 mg/kg and 0.3 mg/kg total RNA; maximum recommended starting dose derived from allometric scaling with 10× safety factor from NOAEL of 3 mg/kg in cynomolgus monkeys (p. 495, p. 497)
- Pre-infusion prophylaxis: glucocorticoid and histamine receptor type 1 and type 2 blockade to mitigate potential proinflammatory effects of LNP infusion (p. 497)
- Primary pharmacodynamic outcome: serum TTR protein concentration at day 28 measured by validated ELISA (p. 497)
- Efficacy at day 28: 0.1 mg/kg cohort mean 52% reduction (range 47–56%); 0.3 mg/kg cohort mean 87% reduction (range 80–96%) (Fig. 4A-C, p. 499)
- Onset of effect: reductions observed by day 14, deepened by day 28 (p. 499)
- Safety: all infusions completed without interruption; no protocol-specified stopping events; adverse events in 3 of 6 patients, all mild (grade 1); one grade 1 infusion-related reaction; no serious adverse events (p. 498)
- D-dimer elevations: increased levels in 5 of 6 patients at 4–24 hours post-infusion, lower than NOAEL observations in nonhuman primates; returned to baseline by day 7 (p. 498)
- Coagulation parameters (aPTT, PT) remained within 1.2× upper limit of normal; fibrinogen and platelet counts remained above lower limits; liver enzymes (AST, ALT) within normal limits (p. 498, Fig. S11 referenced)
- Preclinical in vitro: NTLA-2001 EC50 0.05–0.15 nmol/L, EC90 0.17–0.67 nmol/L in primary human hepatocytes; ≥93.7% TTR editing, ≥91% TTR mRNA reduction, ≥95% TTR protein reduction (Fig. 2, p. 497)
- Preclinical in vivo mouse: durable TTR knockout, nadir by 4 weeks, sustained at 12 months; liver regeneration after two-thirds hepatectomy did not alter editing percentage (p. 498)
- Preclinical in vivo cynomolgus monkey (Cyn-LNP surrogate): 73% liver gene editing, >94% serum TTR reduction sustained 12 months at 3 or 6 mg/kg; no adverse effects at these doses (Fig. 3A-B, p. 498)
- Off-target assessment: 7 potential off-target loci identified by Cas-OFFinder, GUIDE-seq, and SITE-Seq, all in noncoding regions; no evidence of off-target editing at these sites in cell-line assays with supersaturating doses; no off-target mutagenesis in primary human hepatocytes at therapeutic concentrations (p. 497, p. 500)
- Mechanism: lipid nanoparticle (LNP) with ionizable lipid, phospholipid, PEG-lipid (PEG 2000 Da), and cholesterol; liver tropism via apoE opsonization and LDL receptor-mediated hepatocyte uptake; cargo contains human-codon-optimized mRNA for Streptococcus pyogenes Cas9 and sgRNA targeting TTR (AAAGGCUGCUGAUGACACCU, hg38 chr18:31592987-31593007) (Fig. 1, p. 496)
- Follow-up plan: evaluations planned for 24 months post-infusion; longer-term safety follow-up under separate program in development (p. 497)
- Vitamin A supplementation planned for patients due to loss of TTR physiological role in vitamin A transport (p. 500)

## Trial-Status Reorganization

**Program Identity and Phase.** NTLA-2001 (nexiguran ziclumeran, later branded nex-z) is sponsored by Intellia Therapeutics with Regeneron Pharmaceuticals. This paper reports the first-in-human, phase 1, open-label, dose-escalation study (NCT04601051) with interim data from part 1 only—two dose cohorts totaling six patients treated between November 2020 and April 2021 (p. 493, p. 495). This represents the earliest clinical-stage readout for an in vivo CRISPR-Cas9 gene-editing therapeutic, as opposed to ex vivo edited cell therapies.

**Mechanism of Action.** NTLA-2001 is a liver-targeting lipid nanoparticle containing two RNA components: mRNA encoding Streptococcus pyogenes Cas9 and a single guide RNA targeting the human TTR gene. Following intravenous infusion, apoE-mediated opsonization enables hepatocyte uptake via the LDL receptor. Intracellular release leads to Cas9 translation, ribonucleoprotein formation, nuclear import, and targeted double-strand DNA break at the TTR locus. Error-prone non-homologous end joining produces frameshift indels, permanently knocking out functional TTR protein production (Fig. 1, p. 496). This is a one-time, permanent gene knockout strategy distinct from ongoing RNA silencing.

**Efficacy Observations.** At the day 28 primary pharmacodynamic timepoint—selected because preclinical data showed this as the permanent nadir—NTLA-2001 produced dose-dependent, reproducible serum TTR reductions. The 0.1 mg/kg cohort achieved mean 52% reduction (range 47–56%), while the 0.3 mg/kg cohort achieved mean 87% reduction (range 80–96%) (Fig. 4A-C, p. 499). These reductions were observed by day 14 and deepened through day 28. The effect magnitude in the higher-dose cohort approaches or exceeds that of approved RNA-targeting therapies (patisiran ~80% mean reduction with ongoing dosing), but with a single administration.

**Safety Profile.** The safety profile in these six patients was favorable: all infusions completed without interruption, no serious adverse events, and only mild (grade 1) adverse events in three patients including one infusion-related reaction. Transient D-dimer elevations occurred in five of six patients but were below nonhuman primate NOAEL levels and resolved by day 7. Coagulation and liver function remained stable (p. 498). Preclinical NOAEL in cynomolgus monkeys was 3 mg/kg, providing substantial headroom above the human doses tested (p. 495).

**Regulatory and Program Context.** At the time of this publication, NTLA-2001 was in early phase 1 with dose escalation ongoing. The program has since advanced; nexiguran ziclumeran (nex-z) later received regulatory submissions. This paper established clinical proof-of-concept for in vivo CRISPR-Cas9 gene editing in humans. Longer-term follow-up (24 months) and additional dose cohorts were planned but not reported here (p. 497, p. 501).

**Disambiguation from Siblings.** NTLA-2001 targets TTR for knockout and is distinct from other ATTR amyloidosis programs: patisiran (Onpattro, Alnylam) and vutrisiran (Amvuttra, Alnylam) are RNAi therapeutics requiring ongoing administration; inotersen (Tegsedi, Ionis/Akcea) is an antisense oligonucleotide; tafamidis (Vyndaqel/Vyndamax, Pfizer) is a TTR tetramer stabilizer. Among gene-editing approaches, NTLA-2001 is an in vivo LNP-delivered CRISPR-Cas9 system, contrasting with ex vivo approaches such as autologous CD34+ cells edited with CRISPR-Cas9 (exa-cel/Casgevy for sickle cell disease and beta-thalassemia). Within Intellia's pipeline, NTLA-2001 is the lead liver-targeted in vivo program; other NTLA-2xxx candidates target different genes.

## Analytical Notes

Editorial: This paper represents the landmark first-in-human demonstration of in vivo CRISPR-Cas9 gene editing via systemic LNP delivery, establishing clinical proof-of-concept for the entire in vivo gene-editing modality. The TTR target is particularly favorable for this approach due to liver-restricted synthesis, well-tolerated knockdown physiology, and availability of vitamin A replacement.

Editorial: The dose-dependent pharmacodynamic response (52% vs. 87% TTR reduction) with no dose-limiting toxicity at these levels supported continued dose escalation beyond 0.3 mg/kg in the ongoing study, with the goal of achieving deeper reductions that may translate into superior clinical outcomes compared to existing RNA-targeting therapies.

Editorial: The 28-day follow-up is very short for assessing durability; the preclinical mouse and nonhuman primate data showing sustained reductions at 12 months provided the rationale for expecting permanence, but human confirmation was pending at time of publication. The "permanent nadir" language refers to preclinical timing, not confirmed human durability.

Editorial: Program naming evolution—this paper uses NTLA-2001 throughout; the candidate was later named nexiguran ziclumeran and branded nex-z. The NCT04601051 identifier links directly to this early-phase study.
