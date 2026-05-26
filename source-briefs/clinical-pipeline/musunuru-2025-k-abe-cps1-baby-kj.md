---
schema_version: v1
paper_id: musunuru-2025-k-abe-cps1-baby-kj
subsystem: clinical-pipeline
source_title: Patient-Specific In Vivo Gene Editing to Treat a Rare Genetic Disease
source_authors:
- Musunuru K
- Grandinette SA
- Wang X
- Ahrens-Nicklas RC
source_year: 2025
source_venue: NEJM
source_doi: 10.1056/NEJMoa2504747
license_tier: derivative_fair_use
extraction_date: '2026-05-22'
extraction_llm_id: moonshotai/kimi-k2.6
prompt_version: v3.1
verified_by_human: true
word_count: 1315
source_page_count: 9
source_word_count_estimate: 2700
---

## Bibliographic

Musunuru K, Grandinette SA, Wang X, Hudson TR, Briseno K, Berry AM, et al. "Patient-Specific In Vivo Gene Editing to Treat a Rare Genetic Disease." *N Engl J Med*. 2025;392:2235-2243. DOI: 10.1056/NEJMoa2504747. Published online May 15, 2025. No NCT number reported; single-patient expanded-access Investigational New Drug (IND) application to FDA. Sponsor: Children's Hospital of Philadelphia (CHOP) / University of Pennsylvania / Innovative Genomics Institute / National Institutes of Health (U01TR005355, U19NS132301, R35HL145203, U19NS132303, DP2CA281401, P01HL142494). Candidate name: kayjayguran abengcemeran (k-abe). Indication: neonatal-onset carbamoyl-phosphate synthetase 1 (CPS1) deficiency, an ultrarare inborn error of urea-cycle metabolism.

## Atomic Claims

- CPS1 deficiency incidence is 1 in 1,300,000 persons with estimated 50% mortality in early infancy; liver transplantation is standard of care but infants often experience hyperammonemic crises before reaching sufficient size for transplant (p. 2236).
- The patient was a male neonate with compound heterozygous truncating CPS1 variants: c.1003C→T (p.Gln335Ter, Q335X, paternal allele) and c.2140C→T (p.Glu714Ter, E714X, maternal allele); Q335X absent in gnomAD (p. 2237).
- Base-editing therapy developed as N-of-1 personalized medicine within 6 months of birth using lipid nanoparticle (LNP) delivery of mRNA encoding NGC-ABE8e-V106W adenine base editor plus patient-specific gRNA "kayjayguran" targeting Q335X (p. 2237).
- Preclinical: In HuH-7 cells with lentiviral Q335X cassette, NGC-ABE8e-V106W with gRNA targeting adenine at position 8 of protospacer showed most efficient and precise editing; all bystander edits at neighboring adenines were synonymous (Figs. S2-S7, p. 2237).
- Preclinical: In cynomolgus monkey toxicology study, single IV dose of 1.5 mg/kg k-abe showed no clinical signs of toxicity; transient ALT/AST elevations several times ULN; plasma lipid excipients fell >99.5% from peak by 2 weeks, supporting readministration at intervals >2 weeks (Fig. S12, Fig. S13, p. 2237).
- Preclinical: In Rosa26-Q335X mice, k-abe toxicology batch achieved up to 42% whole-liver corrective editing with expected synonymous bystander editing; editing evident at 0.1 mg/kg, supporting this as initial clinical dose (Fig. 2B, p. 2238).
- Preclinical: Clinical batch potency in Q335X-lentivirus-transduced HuH-7 cells showed EC50 ≈17 ng/ml and EC90 ≈52 ng/ml (Fig. 2C, p. 2238).
- Off-target: ONE-seq, CHANGE-seq-BE, and modified GUIDE-seq assays performed; 21 high-priority nominated off-target sites; low-level off-target editing at intronic ATP7B site in HuH-7 cells but not in three primary human hepatocyte lots; no off-target editing in primary hepatocytes (Fig. 2D, p. 2238).
- IND submitted at 6 months of age; FDA approval within 1 week (p. 2239).
- Dosing: First dose day 208 after birth (0.1 mg/kg total RNA IV); second dose day 230 (0.3 mg/kg) due to incomplete biochemical correction (p. 2240).
- Immunosuppression: Sirolimus and tacrolimus initiated days 205 and 209 after birth to prevent immune response to full-length CPS1 protein; steroid-sparing regimen chosen because corticosteroids can trigger hyperammonemia in CPS1 deficiency (p. 2240).
- Efficacy: After first dose, dietary protein intake could be increased; patient recovered from viral respiratory infection without illness-associated hyperammonemic crisis (p. 2240).
- Efficacy: After second dose, glycerol phenylbutyrate reduced from 10.1 to 5.0 ml/m²/day (half starting dose) without unacceptable adverse effects (p. 2241).
- Efficacy: Median plasma ammonia: baseline 23 μmol/L (IQR 14-48); between doses 9 μmol/L (IQR 9-19); after second dose 13 μmol/L (IQR 9-28) (Fig. 3E, p. 2241).
- Efficacy: Urinary orotic acid increased from lower-normal to high-normal or above-normal range after treatment (Fig. 3F, p. 2241).
- Safety: Transient ALT/AST elevations after second dose, recurred during viral illness; no serious adverse events; two viral infections (gastroenteritis, rhinovirus/enterovirus) with vomiting/diarrhea in 4 weeks after second dose without hyperammonemic crisis (Fig. 3D, p. 2241).
- Weight increased from 7.14 kg (9th percentile) at day 207 to 8.17 kg (26th percentile) at day 256; neurologic status stable (p. 2241).
- Liver biopsy for editing assessment deferred due to unacceptable risk to infant (p. 2241).
- Follow-up: 7 weeks after initial infusion at time of publication; longer follow-up warranted (p. 2236, p. 2241).

## Trial-Status Reorganization

**Program identity and regulatory standing.** K-abe (kayjayguran abengcemeran) is a single-patient, bespoke base-editing therapy developed under an expanded-access IND—not a formal clinical trial with NCT number. The program represents an academic/NCI-funded initiative (CHOP, University of Pennsylvania, Innovative Genomics Institute, Broad Institute, MGH) rather than a commercial sponsor. FDA concurrence and CHOP IRB approval were obtained within approximately 1 week of submission at patient age 6 months (p. 2239). This is pre-commercial, pre-approval compassionate use; no regulatory approval (FDA/EMA/MHRA/PMDA) has been granted for any indication.

**Mechanism of action.** The therapy uses lipid nanoparticles to deliver mRNA encoding the adenine base editor NGC-ABE8e-V106W (an engineered ABE8e variant with V106W mutation preferring NGC PAMs) together with a patient-specific gRNA ("kayjayguran") designed to correct the paternal Q335X nonsense variant (c.1003C→T) in CPS1. The maternal E714X allele remains uncorrected. This is in vivo hepatocyte-targeted base editing, not ex vivo cell therapy (p. 2237).

**Efficacy observations in the single treated patient.** The primary biochemical goal—reduction in ammonia burden while liberalizing protein intake—was partially achieved. The patient tolerated increased dietary protein and, after the second dose, required only half the starting dose of nitrogen-scavenger medication (glycerol phenylbutyrate). Median plasma ammonia fell from 23 to 9-13 μmol/L across treatment periods. Critically, the patient survived two viral illnesses without hyperammonemic crisis, which would have been expected in untreated CPS1 deficiency. However, the authors note incomplete biochemical correction, and urinary orotic acid rose to high-normal or above-normal, suggesting persistent metabolic stress (pp. 2240-2241). No editing efficiency data from liver tissue is available.

**Safety profile.** No serious adverse events occurred through 7 weeks of follow-up. Transaminase elevations were transient and associated with both the second infusion and intercurrent viral infections. The immunosuppressive regimen (sirolimus/tacrolimus, steroid-sparing) was tolerated. The 0.1 mg/kg starting dose and 0.3 mg/kg second dose were selected based on cynomolgus monkey toxicology and mouse efficacy data; no dose-limiting toxicity was encountered (pp. 2240-2241).

**Disambiguation from other programs.** K-abe is distinct from all other clinical-stage CRISPR therapies: it is not an ex vivo autologous product (unlike exa-cel/Casgevy for SCD/β-thalassemia or NTLA-2001/nex-z for ATTR), not an AAV-delivered in vivo product (unlike VERVE-101 for PCSK9), and not a standard LNP-mRNA platform with a universal gRNA (unlike BEAM-101 for HBG1/2 or the PCSK9 base-editing programs). It is the first reported in vivo base-editing therapy customized to a single patient's unique variant. The workflow—6 months from birth to treatment—was enabled by rapid variant identification, HuH-7 cell proxy screening, mouse model generation, nonhuman primate toxicology, and GMP manufacturing (Fig. 1, p. 2236).

## Analytical Notes

Editorial: This paper reports the first in vivo administration of a patient-specific base-editing therapy for an ultrarare genetic disease, representing a proof-of-concept for "N-of-1" CRISPR therapeutics rather than a registrational clinical trial. There is no NCT number; the expanded-access IND pathway precludes standard trial metrics (enrollment, power, primary endpoint statistical testing).

Editorial: The program demonstrates the clinical-pipeline feasibility of rapid LNP-mRNA base-editor development but does not establish a replicable commercial model. The 6-month development timeline (Fig. 1) required extraordinary academic-industry coordination (Acuitas for LNP, Aldevron for mRNA, IDT for gRNA, AmplifyBio for NHP toxicology) and NIH funding; scalability to other ultrarare diseases remains unproven.

Editorial: The incomplete biochemical correction and need for second dose escalation suggest that higher or repeated dosing may be needed for durable efficacy. The authors explicitly state that liver biopsy was deferred, so no tissue-level editing efficiency is available—unlike VERVE-101 or BEAM-101 programs where liver biopsy is standard. This limits mechanistic interpretation.

Editorial: The Q335X variant corrected is on the paternal allele; the maternal E714X allele was not targeted. The patient therefore remains a compound heterozygote with one corrected allele, which may explain the partial rather than complete biochemical normalization. Whether biallelic correction would be necessary or sufficient for full phenotypic rescue is unknown.

Editorial: This case should not be conflated with approved or pivotal-trial-stage therapies. The follow-up is 7 weeks—far shorter than the 12-24 month follow-up typical for regulatory submissions. No comparison to liver transplantation outcomes (the standard of care) is possible from this single case.
