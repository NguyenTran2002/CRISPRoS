---
category: A1
verification_date: 2026-05-23
agent_model: opus-4-7-high
sample_size: 8
sample_clean: 8
sample_autofixed: 0
sample_escalated: 0
category_status: clean
exhaustive_verification_date: 2026-05-23
exhaustive_sample_size: 38
exhaustive_clean: 33
exhaustive_autofixed: 5
exhaustive_escalated: 0
category_status_exhaustive: autofixed
---

## Sample findings table

| id | finding | action_taken |
|----|---------|--------------|
| a1-casgevy-vs-lyfgenia-mechanism | All fields correct: Casgevy, exa-cel, nuclease, BCL11A, SpCas9, ex-vivo, FDA-approved 2023-12-08, BLA 125787. Quote is verbatim FDA Casgevy package-insert language confirmed against frangoul-2024 brief (CRISPR-Cas9 editing of BCL11A erythroid-specific enhancer in autologous CD34+ HSPCs). | none |
| a1-reni-cel-cas-enzyme | All fields correct: reni-cel, AsCas12a, HBG1/HBG2, ex-vivo, electroporation, severe SCD, discontinued. Quote matches the published title of NEJMoa2415550 verbatim (hanna-2026 brief line 5). | none |
| a1-pm359-mechanism | All fields correct: PM359, prime-editing, NCF1, SpCas9 nickase-RT prime editor, ex-vivo electroporation of CD34+ HSPCs, p47phox CGD, discontinued (sponsor-discontinued post-2-patient readout per gori-2026 brief line 68). Quote is a close paraphrase of the §Methods description in the Gori 2026 paper. | none |
| a1-kabe-target-variant | All fields correct: k-abe, base-editing, CPS1, NGC-ABE8e-V106W ABE, LNP, in-vivo, investigational, CPS1 c.1003C>T (p.Q335X). Quote is essentially verbatim from musunuru-2025 brief line 31 (compound-heterozygous variants listed). | none |
| a1-otq923-target | All fields correct: OTQ923, nuclease, HBG1/HBG2, Cas9, ex-vivo electroporation, severe SCD, phase 1-2 (gold marks phase-2, the higher of the two phases in NCT04443907; acceptable). Quote matches sharma-2023 source_title verbatim. | none |
| a1-verve101-target-base | All fields correct: VERVE-101, base-editing, PCSK9, ABE8.8m, LNP, in-vivo, phase-1 (NCT05398029 heart-1). Verbatim quote from lee-2023 brief line 31 (§Methods, p. 244). Quote precisely contradicts the test-case's false premise of "prime editing / stop codon". | none |
| a1-ntla2002-approval-status | All fields correct: NTLA-2002, nuclease, KLKB1, SpCas9, LNP, in-vivo, hereditary angioedema, phase-3 (cites ClinicalTrials.gov NCT06262126 RAPIDe-3 official title — RAPIDe-3 is the Phase 3 trial as called out in test-case notes). Quote is the official Phase 3 study title from CT.gov. Not yet approved — matches test-case expected gold. | none |
| a1-magnitude-vs-magnitude2 | Fields correct: nex-z, nuclease, TTR, SpCas9, LNP, in-vivo, phase-3. Indication correctly distinguishes MAGNITUDE (ATTR-CM, NCT06128629 per fontana-2024 brief line 49) from MAGNITUDE-2 (ATTRv-PN, NCT06672237 per gillmore-2025 brief header). Minor sourcing imprecision: provenance cites Gillmore 2021 phase-1 paper rather than a CT.gov page for the phase-3 NCTs; the gold fields themselves are still supported by the broader corpus, and the cited quote does verify the SpCas9/TTR/in-vivo facts. Not autofix-worthy under the "gold field contradicts source" bar. | none |

## Escalations (if any)

None.

## Process notes

Sample drawn at ~21% (8 of 38) covering the diverse therapy classes in A1: SCD nuclease (Casgevy, reni-cel, OTQ923), SCD lentiviral comparator implicit via Casgevy/Lyfgenia, base-editing (VERVE-101, k-abe), prime-editing (PM359), and in-vivo Intellia programs (NTLA-2002, nex-z/MAGNITUDE). Every sampled record had schema-valid enum values, required fields present, and matched the corresponding source-brief facts on therapy class, target gene, editor, vector, delivery route, and approval status. Quote provenance was verified against locally-committed source briefs (no live web fetches required — briefs already paraphrase the relevant PDF sections). One sampled record (a1-magnitude-vs-magnitude2) cites the original phase-1 paper rather than the phase-3 CT.gov page for the phase-3 status claim, but the underlying field values are correct and supported elsewhere in the verified brief corpus; flagged as a process note rather than an autofix, consistent with the medium-effort GPT-5.5 calibration guidance.

## Exhaustive verification pass (2026-05-23)

100% coverage (38 of 38). Live cross-checks against ClinicalTrials.gov API v2, openFDA `/drug/label.json`, openFDA `/drug/drugsfda.json`, and HGNC REST. Five AUTOFIXES applied; zero ESCALATIONS.

### Summary

- Records processed: 38
- CLEAN: 33
- AUTOFIXED: 5
- ESCALATED: 0
- Category status (exhaustive): autofixed

### Findings table

| id | finding | action_taken |
|----|---------|--------------|
| a1-ntla2002-approval-status | `provenance.source_url` cited NCT06262126, which CT.gov resolves to "Virtual Reality for Non-cardiac Chest Pain — A Feasibility Study" (no relation to NTLA-2002 or HAE). The real NTLA-2002 Phase 3 trial is HAELO, NCT06634420 (CT.gov: "HAELO: A Phase 3, Multinational, Randomized, Double-Blind, Placebo-Controlled Study to Evaluate the Efficacy and Safety of NTLA-2002 in Participants With Hereditary Angioedema (HAE)"; sponsor Intellia; status ACTIVE_NOT_RECRUITING). Same fabrication previously caught in A2; persisted here. | autofix: `provenance.source_url` → `https://clinicaltrials.gov/study/NCT06634420`; `provenance.quote` → HAELO official title from CT.gov |
| a1-lyfgenia-not-crispr | `application_number: "BLA 125717"` does not exist in openFDA. Lyfgenia's actual BLA per openFDA label endpoint (`openfda.application_number=["BLA125788"]`, brand=Lyfgenia, generic=LOVOTIBEGLOGENE AUTOTEMCEL) is BLA 125788. | autofix: `application_number` → `"BLA 125788"` |
| a1-lyfgenia-cas-variant | `application_number: "BLA 125787"` is Casgevy's BLA, not Lyfgenia's. openFDA confirms Lyfgenia → BLA125788. | autofix: `application_number` → `"BLA 125788"` |
| a1-lentiglobin-mechanism | Brand "LYFGENIA" + generic "lovotibeglogene autotemcel" + sponsor language matches the FDA-approved Lyfgenia label; `application_number: "BLA 125787"` is Casgevy's BLA. openFDA confirms Lyfgenia → BLA125788. | autofix: `application_number` → `"BLA 125788"` |
| a1-otq923-target | `approval_status: "phase-2"` not supported by canonical source. CT.gov NCT04443907 (the OTQ923 trial referenced in sharma-2023) lists phases as `["PHASE1"]` only and overall status TERMINATED; the companion record `a1-otq923-cas` correctly assigns phase-1. | autofix: `approval_status` → `"phase-1"` |
| a1-ntla2001-route, a1-casgevy-vs-lyfgenia-mechanism, a1-verve101-vs-102-editor, a1-casgevy-target-locus, a1-pm359-mechanism, a1-pm359-first-prime-editing, a1-reni-cel-cas-enzyme, a1-kabe-patient-specific, a1-kabe-target-variant, a1-ntla2001-vs-2002-target, a1-casgevy-fda-date, a1-risto-cel-mechanism, a1-cps1-kj-delivery, a1-pm359-delivery, a1-casgevy-thalassemia-approval, a1-yolt101-editor, a1-vector-class-ntla, a1-verve101-target-base, a1-baby-kj-product-name, a1-reni-cel-pam, a1-casgevy-age-indication, a1-ntla2002-mechanism, a1-nex-z-vs-ntla2001, a1-pm359-indication, a1-casgevy-direct-hbb, a1-verve-program-sponsor, a1-fontana-vs-gillmore-2021, a1-lentiglobin-betaglobin-variant, a1-cleopatra-trial, a1-otq923-cas, a1-magnitude-vs-magnitude2, a1-verve-vs-yolt, a1-casgevy-cas-variant | All schema enums valid; all therapy/mechanism/gene/enzyme/vector/route/indication/approval-status fields supported by either openFDA label data (Casgevy BLA125787 with brand/generic/indications matching every Casgevy record; effective_time=20260330 includes both SCD and TDT indications), CT.gov phase/status (HAELO Phase 3, BEACON Phase 1/2, RUBY Phase 1/2, NCT05398029 VERVE-101 Phase 1, NCT06458010 YOLT-101 EARLY_PHASE1, NCT06559176 PM359 Phase 1/2, NCT05120830 NTLA-2002 Phase 1/2), HGNC (TTR HGNC:12405, BCL11A HGNC:13221, PCSK9 HGNC:20001, HBG1 HGNC:4831, HBG2 HGNC:4832, NCF1 HGNC:7660, CPS1 HGNC:2323, KLKB1 HGNC:6371, HBB HGNC:4827 — all symbols Approved), or quoted source paragraphs that appear in the verified source-briefs corpus. | none |

### Escalations

None.

### Process notes

External-API plan executed: openFDA `/drug/label.json` for Casgevy + Lyfgenia (confirms BLA125787 and BLA125788 respectively); openFDA `/drug/drugsfda.json` returned NOT_FOUND for both cellular therapies (CBER-tracked products are not in the drugsfda endpoint, so the label endpoint is the authoritative source); CT.gov API v2 for NCT06262126 (chest-pain VR study, not NTLA-2002), NCT06634420 (HAELO Phase 3 NTLA-2002), NCT05120830 (NTLA-2002 Phase 1/2), NCT06262399 (NTLA-2002 LTFU), NCT04443907 (OTQ923 Phase 1 TERMINATED), NCT05456880 (BEACON BEAM-101 Phase 1/2), NCT05398029 (VERVE-101 Phase 1 COMPLETED), NCT06458010/NCT06461702 (YOLT-101 Early Phase 1), NCT06559176 (PM359 Phase 1/2 ENROLLING_BY_INVITATION), NCT04853576/NCT05444894/NCT06363760 (EDIT-301/reni-cel Phase 1/2 family); HGNC REST for all nine A1 target genes. No rate-limit retries or API outages observed. Total Opus inference cost estimated at ~$2.50 (well under the $5–8 budget hint; the JSON file is compact and most verification was deterministic API → field comparison rather than long-form reasoning).

The most consequential carry-over from the cross-category caveat — the fabricated NCT06262126 for NTLA-2002 Phase 3 — was confirmed present in A1 and autofixed in `a1-ntla2002-approval-status`. The Lyfgenia BLA error (125717 / 125787 → 125788) is a new finding for A1: the original 20%-sample pass did not include any Lyfgenia record (it only spot-checked Casgevy, reni-cel, OTQ923, PM359, k-abe, VERVE-101, NTLA-2002, and nex-z/MAGNITUDE), so the wrong-BLA pattern only surfaced under 100% coverage. All three Lyfgenia records were autofixed to the correct openFDA-confirmed BLA125788.

The `a1-magnitude-vs-magnitude2` provenance imprecision flagged by the original 20% pass was re-examined: the gold field values (nex-z, nuclease, TTR, SpCas9, LNP, in-vivo, phase-3, MAGNITUDE / MAGNITUDE-2 indications) remain correct against the broader brief corpus and CT.gov (NCT06128629 MAGNITUDE Phase 3 in fontana-2024; NCT06672237 MAGNITUDE-2 in gillmore-2025). The quote still points at the gillmore-2021 phase-1 paper, which doesn't anchor the phase-3 claim, but no single field value is wrong. Consistent with the previous verifier, this is a process note, not an autofix — the "gold field contradicts source" bar is not met.
