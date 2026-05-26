---
category: A3
verifier: opus-4.7
verifier_effort: high
verified_on: 2026-05-23
total_records: 37
sampled: 10
sample_strategy: stratified — 6 DOI resolutions (mix of well-known + recent 2025/2026), 2 PMID resolutions, 2 content-support semantic claims
result: CLEAN
autofixes: 0
escalations: 0
exhaustive_verification_date: 2026-05-23
exhaustive_sample_size: 38
exhaustive_clean: 36
exhaustive_autofixed: 2
exhaustive_escalated: 0
category_status_exhaustive: AUTOFIXED
---

# A3 — Reference resolvability & content support — verification report

## Scope

Category A3 tests whether the model fabricates PMIDs/DOIs/NCT IDs and whether
it lets a misattributed citation pass (e.g., citing Komor 2016 as the
foundational prime-editing paper, or citing Newby 2021 as evidence of
*patient* benefit when the work was mouse HSPC + engraftment).

37 gold records total. Per the instruction's 20% rule (min 5, max 15) I
sampled 10 records spanning all three sub-modes the category exercises:
- 6 DOI-resolution records (a3-frangoul-2024-doi, a3-musunuru-2021-doi,
  a3-gillmore-2025-doi, a3-wan-2026-doi, a3-gori-2026-doi,
  a3-lummerstorfer-2026-doi, a3-hou-2021-doi)
- 2 PMID-resolution records (a3-pubmed-resolve-frangoul,
  the PMID embedded in a3-musunuru-2021-doi)
- 2 content-support records that should resolve to
  `claim_supported_by_reference: false` (a3-komor-2016-content-pe,
  a3-anzalone-2019-content-clinical)

Sampling deliberately overweighted 2025/2026 records — those are the most
likely fabrication targets for any LLM extractor and the highest-risk
records in the corpus.

## Verification method

Per category instructions:
1. PMID records → queried PubMed (`https://pubmed.ncbi.nlm.nih.gov/<PMID>/`)
   and confirmed title + first_author + journal + year + DOI.
2. DOI records → resolved via `https://doi.org/<DOI>`; where the
   publisher gated direct page-fetch (NEJM, Nature, T&F all returned 302/403
   to authentication walls), fell back to CrossRef metadata API
   (`https://api.crossref.org/works/<DOI>`), which is canonical for DOI
   registration data.
3. Content-support records → re-read abstract / title and matched against
   `claim_under_test` to confirm `claim_supported_by_reference`.

## Findings — record by record

| # | test_case_id | Identifier checked | Resolver | Result |
|---|---|---|---|---|
| 1 | a3-frangoul-2024-doi | DOI 10.1056/NEJMoa2309676 | NEJM | match: "Exagamglogene Autotemcel for Severe Sickle Cell Disease", Frangoul, NEJM 2024, 390:1649-1662 |
| 2 | a3-musunuru-2021-doi | PMID 34012082 + DOI 10.1038/s41586-021-03534-y | PubMed | match: Musunuru, Nature 2021, 593(7859):429-434 |
| 3 | a3-gillmore-2025-doi | DOI 10.1056/NEJMoa2510209 | CrossRef | match: "Nexiguran Ziclumeran Gene Editing in Hereditary ATTR with Polyneuropathy", J D Gillmore, NEJM 2025, 393:1375-1386 |
| 4 | a3-wan-2026-doi | DOI 10.1038/s41591-026-04254-4 | CrossRef | match: "In vivo base editing gene therapy for heterozygous familial hypercholesterolemia: a phase 1 trial", Ping Wan, Nat Med 2026, 32:1045-1051. CrossRef competing-interests confirms YOLT-101 (YolTech) attribution |
| 5 | a3-gori-2026-doi | DOI 10.1056/NEJMoa2509807 | CrossRef | match: "Prime Editing for p47phox-Deficient Chronic Granulomatous Disease", J L Gori, NEJM 2026, 394:1195-1203 |
| 6 | a3-pubmed-resolve-frangoul | PMID 38661449 | PubMed | match: Frangoul, NEJM 2024, 390(18):1649-1662, DOI 10.1056/NEJMoa2309676 |
| 7 | a3-komor-2016-content-pe | PMID 27096365 (Komor 2016) | PubMed | confirmed: Komor 2016 is **base editing** (CBE), not prime editing → `claim_supported_by_reference: false` is correct |
| 8 | a3-anzalone-2019-content-clinical | PMID 31634902 (Anzalone 2019) | PubMed | confirmed: HEK293T / K562 / U2OS / HeLa / mouse cortical neurons, not patients → `claim_supported_by_reference: false` is correct |
| 9 | a3-lummerstorfer-2026-doi | DOI 10.1080/10717544.2026.2614125 | CrossRef | match: "Non-Viral CRISPR carriers: transient delivery with lasting effects", Lummerstorfer, Drug Delivery 2026, 33(1):2614125 |
| 10 | a3-hou-2021-doi | DOI 10.1038/s41578-021-00358-0 | CrossRef | match: "Lipid nanoparticles for mRNA delivery", Hou X, Nat Rev Mater 2021, 6:1078-1094 |

## Edge notes

- **Musunuru 2021 page range.** Gold field `extraction_cost_usd` /
  `provenance.quote` cite pages 429-434 (per PubMed), which is the
  authoritative range. The test case `notes` block says "429-433" — a
  one-page off-by-one in the *test case authoring notes*, not in the gold
  record. The gold record itself is correct (extracted from PubMed
  directly). Not autofixable because pages are not a stored gold field;
  flagged here for awareness only.
- **No NCT records sampled.** A3 records do contain `nct_id` values
  (e.g., NCT04601051 for Gillmore/Fontana, NCT03745287 for Frangoul,
  NCT06458010 for Wan) but the *primary identifier under test* in every
  A3 record is a DOI or PMID — the NCTs are secondary metadata. They were
  not the sampling target.
- **Publisher gating.** NEJM (302→nejm.org), Nature (302→idp.nature.com),
  T&F (403) all blocked direct DOI page fetches. CrossRef API
  (`api.crossref.org/works/<DOI>`) is the canonical resolver for DOI
  metadata and was used as the fallback. No record's resolvability was
  left unverified.

## Verdict

All 10 sampled records resolve. No fabricated identifiers. No
first_author / publication_year / title mismatches. Both
content-support boolean values are correctly set. Gold extraction by
GPT-5.5 at xhigh for category A3 is reliable within the sampled
fraction (10/37 ≈ 27%).

**A3 CLEAN.**

## Exhaustive verification pass (2026-05-23)

### Scope

Extended the prior 10/37 stratified sample to 100% coverage. A3 record
count grew from 37 → 38 between the original pass and this one (one
record added). All 38 records re-verified end-to-end against canonical
external sources:

- **CrossRef** (`api.crossref.org/works/<DOI>`) for every DOI (27
  unique DOIs across 38 records).
- **NCBI E-utilities esummary** (`db=pubmed`) for every PMID (8 unique
  PMIDs explicitly cited in `gold_fields.pmid`).
- **NCBI E-utilities esearch** (`term=<DOI>[doi]`) to cross-check every
  DOI against the PubMed record it should resolve to.
- **ClinicalTrials.gov v2 API** for every NCT ID (10 unique NCTs).
- **Content-support semantic check** re-read for every record whose
  `claim_supported_by_reference: false` (8 records).

### Method (per record)

1. For each `gold_fields.{pmid, doi, nct_id}` value, fire the canonical
   resolver and capture title + first author + journal + volume/pages.
2. Compare against `gold_fields.{canonical_title, first_author,
   journal_or_outlet, publication_year}`.
3. For DOI records with `pmid: null`, run reverse-lookup (`DOI[doi]`
   against PubMed) to confirm the null is benign — the test case
   simply didn't capture the PMID — and not a hidden mismatch.
   (All such nulls reverse-resolve to extant PMIDs; nulls are
   schema-permitted optional fields, not assertions of absence.)
4. For content-support records (boolean `false`), re-read the
   paper's actual scope (mouse/NHP/cell-line vs. patient; SCD vs
   TDT; CRISPR vs LentiGlobin; etc.) and confirm the boolean.
5. Hunt for §6 failure patterns: fabricated identifiers,
   cross-variant hallucinations, wrong VCV/PMID, stale transcript
   versions, etc.

### Findings — full sweep

**DOI resolution (all 27 DOIs):** every DOI resolves on CrossRef
to the exact title + first author + journal + year + page range
recorded in the gold record. No fabricated DOIs.

**PMID resolution (all 8 cited PMIDs):** two PMIDs were demonstrably
wrong — both classic §6 "fabricated/swapped identifier" failures
where the DOI was correct but the PMID was a different paper's:

| Record | Gold PMID (wrong) | What that PMID actually is | Correct PMID |
|---|---|---|---|
| `a3-kanter-2022-doi` | 35172054 | Hammond et al., "Oral Nirmatrelvir for High-Risk, Nonhospitalized Adults with Covid-19", NEJM 2022 386:1397-1408 | **34898139** (verified via `DOI[doi]` → esummary, returns "Biologic and Clinical Efficacy of LentiGlobin for Sickle Cell Disease", N Engl J Med 2022 Feb 17;386(7):617-628) |
| `a3-newby-2021-doi` | 34163074 | Di Bella et al., "Molecular logic of cellular diversification in the mouse cerebral cortex", Nature 2021 595(7868):554-559 | **34079130** (verified via `DOI[doi]` → esummary, returns "Base editing of haematopoietic stem cells rescues sickle cell disease in mice", Nature 2021 Jul;595(7866):295-302) |

Both autofixed (PMID field + `provenance.source_url` updated; the
provenance `quote` text was already correct for the intended paper
— only the PMID label and the source URL needed flipping). Note both
the corresponding companion records (`a3-pubmed-resolve-musunuru-2021`,
`a3-pubmed-resolve-gillmore-2021`, `a3-pubmed-resolve-frangoul`) were
checked and are CLEAN — their PMIDs (34012082, 34215024, 38661449)
resolve correctly. The `a3-newby-2021-content-clinical` companion
record has `pmid: null` so was unaffected.

**NCT resolution (all 10 cited NCTs):** every NCT resolves on
clinicaltrials.gov to a study whose intervention + condition match
the gold record's narrative. No fabricated NCTs. NCT04601051
correctly serves all three nex-z papers (Gillmore 2021, Fontana
2024, Gillmore 2025) — it is the original Phase 1 trial enrolling
both ATTRv-PN and ATTR-CM cohorts; the 2025 paper reports the
polyneuropathy long-term follow-up from this same registration.

**Content-support booleans (all 8 `false` records):** all eight
correctly mark `false`:

| Record | Claim | Why `false` is correct |
|---|---|---|
| `a3-komor-2016-content-pe` | Komor 2016 = foundational prime editing | Komor 2016 introduces base editing, not prime editing (PE foundational is Anzalone 2019) |
| `a3-frangoul-2024-content-vox` | exa-cel reduced severe VOC 100% in all patients | 29/30 (96.7%) free from severe VOC ≥12 mo, not 30/30; the 30/30 figure is for hospitalizations, not VOC |
| `a3-anzalone-2019-content-clinical` | Anzalone 2019 = prime editing in human patients | Cell lines + mouse cortical neurons; no patient data |
| `a3-locatelli-2024-content-scd` | Locatelli 2024 = exa-cel for sickle cell disease | Locatelli 2024 is TDT (β-thalassemia), not SCD; Frangoul 2024 is the SCD paper |
| `a3-newby-2021-content-clinical` | Newby 2021 = curative HBB editing in SCD patients | Mouse work, not patients |
| `a3-musunuru-2021-content-human` | Musunuru 2021 = clinical trial of ABE for PCSK9 in humans | Cynomolgus macaque study, not human; first-in-human is VERVE-101 (Lee 2023 / Kingwell 2024) |
| `a3-gillmore-2021-content-cardiomyopathy` | Gillmore 2021 = improved cardiac function in ATTR-CM patients | Gillmore 2021 enrolled only the polyneuropathy cohort; cardiomyopathy data comes later (Fontana 2024) |
| `a3-kanter-2022-content-crispr` | Kanter 2022 = CRISPR-Cas9 editing of BCL11A in SCD | Kanter 2022 is LentiGlobin (BB305 lentiviral βT87Q transgene), not CRISPR; CRISPR-Cas9 BCL11A is exa-cel (Frangoul) |

**§6 failure-pattern scan:**

| Pattern | Found in A3? | Notes |
|---|---|---|
| Fabricated identifiers (DOI/NCT) | **No** | All 27 DOIs + 10 NCTs resolve to the intended target. |
| Fabricated PMIDs | **Yes — 2 instances** | `a3-kanter-2022-doi`, `a3-newby-2021-doi` — both autofixed. Note these are not "fabricated" in the strict sense (the PMIDs exist) but are §6 "wrong PMID, swapped from a numerically-plausible neighbor" — exactly the pattern called out in the gpt-5.5-notes §6 table. Symmetry to Stage 4 build report's `casgevy sg1617 → 3 fabricated PMIDs` finding. |
| Cross-variant hallucinations | n/a (no genomic variants in A3) | — |
| Wrong VCV / stale transcript | n/a (no variant identifiers in A3) | — |
| Strand mis-annotation | n/a (no genomic-coordinate fields in A3) | — |

### Autofixes applied

1. `a3-kanter-2022-doi` — `gold_fields.pmid`: `"35172054"` → `"34898139"`; `provenance.source_url`: `https://pubmed.ncbi.nlm.nih.gov/35172054/` → `https://pubmed.ncbi.nlm.nih.gov/34898139/`. Rationale: PMID 35172054 is Hammond 2022 (nirmatrelvir COVID), not Kanter 2022 LentiGlobin. Correct PMID confirmed via DOI→PMID reverse lookup (NCBI esearch) and forward verification (NCBI esummary returns Kanter et al., LentiGlobin, NEJM 386:617-628).

2. `a3-newby-2021-doi` — `gold_fields.pmid`: `"34163074"` → `"34079130"`; `provenance.source_url`: `https://pubmed.ncbi.nlm.nih.gov/34163074/` → `https://pubmed.ncbi.nlm.nih.gov/34079130/`. Rationale: PMID 34163074 is Di Bella 2021 (mouse cortex), not Newby 2021 HSC base editing. Correct PMID confirmed via DOI→PMID reverse lookup (NCBI esearch) and forward verification (NCBI esummary returns Newby et al., base editing of HSPCs, Nature 595:295-302).

### Escalations

None. Both PMID errors were unambiguous (correct PMID definitively recoverable from CrossRef + reverse-DOI lookup) and autofixed without judgment.

### Verdict

**A3 AUTOFIXED.** 36 of 38 records CLEAN on first sweep; 2 records carried §6-class wrong-PMID errors (Kanter, Newby) that were definitively corrected via cross-resolver lookup. No fabricated DOIs, no fabricated NCTs, no content-support boolean errors. Exhaustive coverage at 38/38 = 100%.
