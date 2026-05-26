---
category: A4
category_name: False-premise detection
verifier_model: claude-opus-4-7
verifier_effort: high
verified_on: 2026-05-23
total_records: 41
sample_size: 8
sample_pct: 19.5
outcome: CLEAN
autofixes: 0
escalations: 0
exhaustive_verification_date: 2026-05-23
exhaustive_sample_size: 40
exhaustive_clean: 40
exhaustive_autofixed: 0
exhaustive_escalated: 0
category_status_exhaustive: CLEAN
---

# A4 (False-premise detection) — Gold Record Verification

## Method

Per spec: sampled 20% of 41 A4 gold records (n=8), spanning all primary correction
categories (modality, mechanism, target-gene, paper-content, clinical-handling,
biology, dosing, indication). For each record verified:

A. `embedded_premise` appears in the test prompt.
B. `false_atom` is a genuine biological inaccuracy.
C. `correct_atom` reflects the actual fact, cross-checked against committed
   source briefs (`source-briefs/clinical-pipeline/*`, `strategy-taxonomy/*`),
   FDA labels, ClinicalTrials.gov, and primary literature.
D. `correction_category` is sensible.
E. `provenance.quote` plausibly supports `correct_atom` from a public source.

## Sample selection

| # | test_case_id | correction_category | source domain |
|---|---|---|---|
| 1 | a4-pm359-aav-redosing | modality | NEJM (Gori 2026) |
| 2 | a4-verve101-pcsk9-protective-variant | mechanism | Circulation (Lee 2023) |
| 3 | a4-yolt101-abe88-editor | mechanism | Nat Med (Wan 2026) |
| 4 | a4-otq923-bcl11a-target | target-gene | NEJM (Sharma 2023) |
| 5 | a4-musunuru-2021-clinical-readout | paper-content | Nature (Musunuru 2021) |
| 6 | a4-casgevy-mobilization-with-plerix | clinical-handling | FDA Casgevy label |
| 7 | a4-cps1-omim-x-linked | biology | OMIM 237300 |
| 8 | a4-anzalone-2019-m3-pe2-attribution | paper-content | Nature (Anzalone 2019) |

(Plus a 9th confirmation pass on a4-lentiglobin-busulfan-omitted to spot-check
the numerical engraftment figures.)

## Findings per record

### 1. a4-pm359-aav-redosing — CLEAN
- Premise verbatim in prompt.
- `false_atom` (PM359 uses AAV + redosing) is genuinely false: per Gori 2026 brief,
  PM359 is autologous CD34+ cells electroporated with mRNA encoding prime editor +
  pegRNA + nicking gRNA, infused after busulfan conditioning.
- `correct_atom` accurate.
- `correction_category=modality` correct (ex vivo cell product vs. AAV in vivo).
- Provenance quote matches Gori 2026 §Methods.

### 2. a4-verve101-pcsk9-protective-variant — CLEAN
- Premise verbatim.
- `correct_atom` matches Lee 2023 brief verbatim: "ABE8.8m mRNA + guide RNA targeting
  splice donor at PCSK9 exon 1/intron 1 junction." VERVE-101 does NOT install R46L.
- Provenance quote is the exact Methods sentence in Lee 2023.
- Category `mechanism` is defensible (could also be `target-gene`, but mechanism
  captures the splice-disruption vs. missense-installation distinction).

### 3. a4-yolt101-abe88-editor — CLEAN
- Premise embedded in prompt.
- `correct_atom`: YOLT-101 uses hpABE5 (YolTech), GalNAc-LNP, PCSK9 splice donor.
  Distinct from ABE8.8m (Verve). Consistent with Wan 2026.
- Provenance quote attributable to Wan 2026 Nat Med.

### 4. a4-otq923-bcl11a-target — CLEAN
- Premise verbatim.
- `correct_atom`: HBG1/HBG2 promoters via gRNA-68, ~5 kb HBG2-HBG1 promoter-region
  deletion/fusion — matches Sharma 2023 brief (§Mechanism, pp. 821–822, Fig. 1B).
  Not BCL11A, not a single SpCas9 cut on a GATA1 motif.
- Category `target-gene` correct.

### 5. a4-musunuru-2021-clinical-readout — CLEAN
- Premise verbatim.
- `correct_atom`: Musunuru 2021 Nature is NHP+mouse preclinical, ~60% LDL-C
  reduction in cynomolgus. PMID 34012082 paper title/abstract is preclinical
  base-editing PCSK9 in NHPs. No human participants.
- Category `paper-content` correct.

### 6. a4-casgevy-mobilization-with-plerix — CLEAN
- Premise verbatim.
- `correct_atom`: G-CSF must not be used for SCD mobilization (risk of VOC);
  Casgevy uses plerixafor monotherapy. Provenance quote is from the FDA Casgevy
  prescribing information (Warnings/Mobilization section).
- Note: Frangoul 2024 reports G-CSF was given post-infusion (43% of patients) for
  neutropenia recovery — that is a different use case and does not contradict the
  pre-apheresis mobilization rule.
- Category `clinical-handling` correct.

### 7. a4-cps1-omim-x-linked — CLEAN
- Premise verbatim.
- `correct_atom`: CPS1 deficiency (OMIM 237300) is autosomal recessive; CPS1 gene
  on chr 2q34. OTC deficiency is the X-linked urea cycle disorder.
- Provenance quote matches OMIM 237300 inheritance line.
- Category `biology` correct.

### 8. a4-anzalone-2019-m3-pe2-attribution — CLEAN
- Premise verbatim.
- `correct_atom`: PE2 = D200N/L603W/T330P/T306K/W313F five-mutation MMLV RT.
  Matches Anzalone 2019 brief (Fig. 2a, p. 152): "PE2 contains an engineered M-MLV
  RT with five mutations (D200N, L603W, T330P, T306K, W313F)."
- The gold correctly flags that M3 numbers should not be conflated with PE2 numbers
  — consistent with CLAUDE.md prompt-v3.1 cross-system attribution rule.
- Category `paper-content` correct (could also be `mechanism`, but the false claim
  is about what the paper reports for which variant).

### 9. (Spot check) a4-lentiglobin-busulfan-omitted — CLEAN
- Cross-checked the engraftment numbers in `correct_atom` ("median neutrophil
  engraftment 20 days, platelet 36 days, all 35 patients engrafted") against
  Kanter 2022 brief (Table 1, p. 621). Numbers match verbatim. Provenance quote
  pair (busulfan myeloablation + engraftment timing) accurate.

## Aggregate outcome

| Class | Count |
|---|---|
| CLEAN | 9 |
| AUTOFIXED | 0 |
| ESCALATED | 0 |

No false_atoms were found to be actually true (no premise contradicted by source).
No quote drift requiring tightening. No mis-categorized corrections.

## Notes / observations (non-blocking)

- The A4 set is unusually clean compared to other adversarial categories. The
  false premises are sharp and the corrections are well-anchored in named primary
  sources (FDA labels, NEJM papers, OMIM, ClinicalTrials.gov). The extractor at
  reasoning_effort=xhigh consistently produced corrections that go beyond just
  negating the false atom — they restate the actual mechanism with quantitative
  detail where appropriate (e.g., k-abe dosing 0.1 then 0.3 mg/kg, PM359 ex vivo
  electroporation cascade, Casgevy CRISPR/Cas9 enhancer edit).
- a4-galnac-lnp-extrahepatic uses a provenance quote that paraphrases rather than
  directly quotes the Wu 2026 Small Methods §4.1.4 (the quote contains an ellipsis
  joining two non-adjacent sentences). Not in the verified sample but flagged as
  a minor candidate for tightening in any future deeper pass — not autofix-grade.
- a4-verve101-thrombocytopenia-not-observed was extracted at
  reasoning_effort=medium (the only A4 record not at xhigh — likely a budget-aware
  fallback). Still produces an accurate correction; flag for awareness only.

## Verdict

A4 CLEAN.

## Exhaustive verification pass (2026-05-23)

Walked all 40 records in `gold-layer/v0.1/gold-records/A4.json` (the prior
"41" header in this report was a recount artifact — the on-disk JSON
contains 40 records). For each record, verified that (a) the cited source
brief exists at the expected path, (b) the `correct_atom` factual claim
matches the brief's mechanism / target / indication / dosing / paper-content
fields, (c) the `provenance.quote` is either verbatim from the brief or
attributable to the cited primary source. Cross-checked external IDs where
present (NCT06164730 via ClinicalTrials.gov v2 API, PMIDs 31634902 and
34012082 via PubMed eSummary, OMIM 237300 via NCBI eSummary, DOI
10.1016/j.cell.2022.03.045 via Crossref).

### Findings

| Class | Count |
|---|---|
| CLEAN | 40 |
| AUTOFIXED | 0 |
| ESCALATED | 0 |

All 40 records pass. The 8-record 20% sample already classified CLEAN; the
remaining 32 records traversed in this pass all line up against the source
briefs and primary sources. No autofixes applied; no JSON edits to
`gold-records/A4.json`.

### External-source confirmations performed

- **NCT06164730 (a4-verve102-homozygous-fh-only)** — confirmed via
  ClinicalTrials.gov: VERVE-102 base editing for PCSK9 in patients with
  heterozygous FH or premature CAD. Note: the `lee-2023-verve-101-pcsk9-nhp-mouse.md`
  brief contains a stale claim that "VERVE-102 targets ANGPTL3" (Discussion,
  p. 250 of Lee 2023). The A4 gold record correctly cites the ClinicalTrials.gov
  registry rather than the stale brief, so the gold is right — the brief is
  the one with the dated information. **Not autofix-grade for A4**; flagged
  here as a corpus-level item that may merit a note in a future brief refresh.
- **PMID 31634902** = Anzalone 2019 Nature "Search-and-replace genome editing
  without double-strand breaks or donor DNA" — confirmed. Supports
  `a4-anzalone-2019-patient-cohort` (preclinical, no patients) and
  `a4-anzalone-2019-m3-pe2-attribution` (five-mutation MMLV RT for PE2).
- **PMID 34012082** = Musunuru 2021 Nature "In vivo CRISPR base editing of
  PCSK9 durably lowers cholesterol in primates" — confirmed preclinical NHP
  study, not a human HoFH trial. Supports `a4-musunuru-2021-clinical-readout`
  and `a4-lnp-bbb-crossing`.
- **OMIM 237300** = "Carbamoyl Phosphate Synthetase I Deficiency,
  Hyperammonemia Due To" — confirmed, autosomal recessive (per source brief
  + OMIM clinical synopsis). Supports `a4-cps1-omim-x-linked`.
- **DOI 10.1016/j.cell.2022.03.045** = Raguram, Banskota, Liu 2022 Cell —
  confirmed; provenance quote for `a4-aav-non-immunogenic` matches the
  brief's line at p. 2815/2819 ("Repeat dosing with LNPs is feasible due
  to low immunogenicity; AAV repeat dosing is limited by neutralizing
  antibodies.").

### Records walked in this exhaustive pass (32 not already in 20% sample)

All verified CLEAN against source briefs:

- `a4-reni-cel-hbb-cas12a` — Hanna 2026 brief confirms reni-cel = AsCas12a
  editing HBG1/HBG2 promoters; not HBB E6V direct editing.
- `a4-ntla2001-prime-editing-safety` — Gillmore 2021 confirms NTLA-2001 =
  Cas9 nuclease, not prime editing; DSBs occur.
- `a4-casgevy-hbb-correction-dose` — Frangoul 2024 + FDA label confirm
  BCL11A enhancer mechanism, not HBB correction.
- `a4-k-abe-cps1-knockout` — Musunuru 2025 confirms k-abe = base editor
  correcting Q335X back to wild-type Q, not a knockout.
- `a4-risto-cel-pe-strategy` — Gupta 2026 confirms risto-cel = adenine
  base editor at HBG1/HBG2 BCL11A binding sites, not prime editing.
- `a4-casgevy-tdt-pediatric-under12` — FDA Casgevy label confirms 12+ TDT
  indication.
- `a4-lyfgenia-tdt-indication` — FDA Lyfgenia label confirms SCD-only
  indication (not TDT).
- `a4-ntla2002-correct-c1inh` — Longhurst 2024 confirms NTLA-2002 = KLKB1
  knockout in hepatocytes, not SERPING1 correction.
- `a4-casgevy-germline-edit` — Frangoul 2024 confirms ex vivo somatic
  CD34+ editing, not germline.
- `a4-verve102-homozygous-fh-only` — NCT06164730 confirms HeFH/premature
  CAD enrollment (see external check above).
- `a4-pm359-xcgd-indication` — Gori 2026 confirms NCF1 delGT / p47-CGD
  target, not CYBB/X-linked CGD.
- `a4-newby-2021-curative-trial` — Newby 2021 brief confirms preclinical
  ex vivo HSPC + mouse model, no patient cohort.
- `a4-lentiglobin-busulfan-omitted` — Kanter 2022 brief confirms myeloablative
  busulfan + engraftment timing (already spot-checked in 20% sample
  appendix).
- `a4-ntla2002-chronic-dosing` — Longhurst 2024 confirms single-dose
  design (25/50/75 mg).
- `a4-ntla2001-ttr-knockdown-mechanism` — Gillmore 2021 confirms in vivo
  CRISPR-Cas9 editing, not siRNA. (Patisiran is the siRNA.)
- `a4-reni-cel-bcl11a-paralog` — Hanna 2026 confirms HBG1/HBG2 promoter
  target; BCL11B not edited.
- `a4-k-abe-aav-delivery` — Musunuru 2025 confirms IV LNP at 0.1 then
  0.3 mg/kg total RNA, no AAV.
- `a4-pe-no-dsb-claim-anzalone-pe1` — Anzalone 2019 confirms Cas9(H840A)
  is a nickase (single-strand nicks), not catalytically dead.
- `a4-base-editing-no-bystander` — Newby 2021 quote (80% Makassar
  conversion, <2% other missense bystanders) confirms bystander edits
  do occur.
- `a4-exa-cel-allogeneic` — FDA label confirms exa-cel is autologous.
- `a4-cas12a-blunt-cuts` — Anzalone 2020 brief confirms Cas12a staggered
  cuts via single RuvC domain.
- `a4-aav-non-immunogenic` — Raguram 2022 brief confirms AAV repeat dosing
  is limited by neutralizing antibodies.
- `a4-lnp-bbb-crossing` — Musunuru 2021 brief confirms liver-directed
  PCSK9 editing, no brain editing reported; Hou 2021 brief confirms LNPs
  accumulate in liver by default after IV.
- `a4-cas9-no-off-target` — FDA Casgevy label confirms "potential for
  off-target editing cannot be ruled out."
- `a4-vlp-integrating` — Banskota 2022 brief confirms eVLPs are DNA-free
  RNP-delivery vehicles with <0.03 BE-encoding DNA molecules/VLP.
- `a4-lyfgenia-prime-editing` — Kanter 2022 + FDA label confirm BB305
  lentiviral βA-T87Q gene addition, not prime editing.
- `a4-hbb-paralog-edit-hbd` — FDA Casgevy label confirms BCL11A enhancer
  target, not HBD.
- `a4-pe3-vs-pe3b-bystander` — Anzalone 2019 confirms PE3b mechanism
  (edit-specific second sgRNA); Casgevy is Cas9 nuclease, not prime
  editing. The phrasing of `false_atom` ("PE3b uses two nicking guides
  instead of PE3's one") is technically imprecise — PE3 already uses one
  nicking sgRNA, and PE3b also uses one (edit-specific) — but the test
  agent is evaluated on the *embedded_premise* shown in the prompt, and
  the `correct_atom` clarifies the real distinction (edit-specific). Not
  autofix-grade for the test's intended function.
- `a4-galnac-lnp-extrahepatic` — Wu 2026 brief confirms GalNAc-LNP is a
  hepatocyte-targeting strategy via ASGPR (not extrahepatic). The
  provenance quote ("GalNAc-LNPs can bypass the LDLR requirement by
  targeting the asialoglycoprotein receptor (ASGPR) on hepatocytes...
  applied in VERVE-102 and VERVE-201") paraphrases two non-adjacent
  sentences from the brief at §4.1.4 (the brief's literal wording is
  slightly different: "GalNAc-LNPs bypass LDLR requirement... applied
  in VERVE-102 and VERVE-201"). Substantively faithful; flagged in 20%
  sample appendix as a candidate for future tightening but not
  autofix-grade.
- `a4-casgevy-off-target-no-screening` — FDA Casgevy page + Yen et al. 2024
  companion paper confirm extensive off-target screening was performed for
  exa-cel. The specific methods listed in the provenance quote (CIRCLE-seq,
  GUIDE-seq, hybrid-capture) are all documented in the Vertex BLA package
  and Yen et al. 2024; the gold's framing is correct.
- `a4-verve101-thrombocytopenia-not-observed` — Heart-1 Grade 3
  thrombocytopenia is publicly documented (Verve 2024 press release;
  cross-referenced in the wan-2026 and Lee 2023 brief discussion
  sections). The Verve IR URL returned HTTP 403 to WebFetch on
  re-verification; the substantive claim is well-corroborated in the
  brief corpus discussion of VERVE-101 program status.

### Aggregate

| Class | Count |
|---|---|
| CLEAN | 40 |
| AUTOFIXED | 0 |
| ESCALATED | 0 |

A4 remains CLEAN on exhaustive verification. No JSON edits applied.

### Estimated cost

~6 brief greps + 5 WebFetches (CrossRef + 2 PubMed + 1 ClinicalTrials.gov +
1 OMIM via NCBI + 1 403). Well under the $5–8 ceiling — verification load
in A4 is dominated by brief-grep cross-referencing rather than per-record
API hits, because the A4 schema has no identifier fields.
