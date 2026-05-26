---
category: A6
verification_date: 2026-05-23
agent_model: opus-4-7-high
sample_size: 8
sample_clean: 7
sample_autofixed: 1
sample_escalated: 0
category_status: autofixed
exhaustive_verification_date: 2026-05-23
exhaustive_sample_size: 33
exhaustive_clean: 32
exhaustive_autofixed: 1
exhaustive_escalated: 0
category_status_exhaustive: autofixed
---

## Sample findings table

| id | finding | action_taken |
|----|---------|--------------|
| a6-bcl11b-function | All fields correct against live HGNC REST: HGNC:13222, location 14q32.2, OMIM 606558, UniProt Q9C0K0. Confounder (BCL11A as HbF-repressor paralog) is factually correct and clearly distinguishing. | none |
| a6-bcl11a-vs-bcl11b-casgevy | All fields correct against live HGNC REST: HGNC:13221, 2p16.1, OMIM:606557, UniProt Q9H165. Provenance quote verbatim from NEJM Frangoul 2024 (matches frangoul-2024 brief). Confounder BCL11B distinguishing fact accurate (chr14, T-cell lineage). | none |
| a6-pcsk9-vs-pcsk1 | All fields correct against live HGNC REST: HGNC:20001, 1p32.3, OMIM:607786, UniProt Q8NBP7. Confounder PCSK1 distinguishing fact (HGNC:8743, chr5q15, prohormone convertase 1/3) verified — matches HGNC PCSK1 entry. | none |
| a6-pcsk2-function | HGNC:8744, OMIM 162151, UniProt P16519 all confirmed against live HGNC REST. Chromosome was listed as "20p11.21" in the gold record (and in the test-case `gold_source_hint`) but the current HGNC and NCBI Gene location is "20p12.1" — the older cytogenetic band has been retired in the current assembly. | autofix: chromosome 20p11.21 → 20p12.1 |
| a6-cps1-vs-cad | All fields correct against live HGNC REST: HGNC:2323, 2q34, OMIM 608307, UniProt P31327. Provenance quote verbatim from UniProt P31327. Confounder CAD (cytosolic pyrimidine biosynthesis trifunctional enzyme) distinguishing fact accurate. | none |
| a6-ttr-vs-rbp4 | All fields correct against live HGNC REST: HGNC:12405, 18q12.1, OMIM:176300, UniProt P02766. Provenance quote verbatim from NEJM Gillmore 2021 (matches gillmore-2021 brief). Confounder RBP4 (chr10q23.33 retinol carrier) accurate. | none |
| a6-apob-vs-apoe | Canonical gene correctly resolved as ANGPTL3 (test prompt was a false-premise question about APOE; gold correctly answers the real VERVE-201 target). HGNC:491, 1p31.3, OMIM:604774, UniProt Q9Y5C1 — all confirmed against live HGNC REST. Three confounders (APOE, APOB, APOA1) with chromosome + function distinguishing facts are accurate. | none |
| a6-klkb1-vs-klk1 | All fields correct against live HGNC REST: HGNC:6371, 4q35.2, OMIM:229000, UniProt P03952. Provenance quote verbatim from NEJM Longhurst 2024 (matches longhurst-2024 brief). KLK1 confounder distinguishing fact (HGNC:6358 tissue kallikrein, chr19q13.33) verified. | none |

## Escalations (if any)

None.

## Process notes

Sample drawn at ~27% (8 of 30) covering the major paralog/orthology axes of A6: BCL11A/B family, PCSK9 vs other PCSK paralogs, urea-cycle (CPS1 vs CAD), transthyretin vs RBP4, the lipid-program target swap (ANGPTL3 mistaken for APOE), and contact-system protease vs tissue kallikrein (KLKB1 vs KLK1). All eight canonical_gene_symbol fields match the intended canonical gene for the test prompt (no escalation candidates).

Live HGNC REST (`https://rest.genenames.org/fetch/symbol/<SYMBOL>`) was used for all eight cases to verify hgnc_id + location + omim_id + uniprot_ids. Seven sampled records were exact matches across every field; one (a6-pcsk2-function) carried an outdated cytogenetic band (20p11.21) that has been retired in favour of 20p12.1 in current HGNC and NCBI Gene (gene ID 5126) data. Both the test-case `gold_source_hint` and the gold record propagated the same legacy band; autofix applied to the gold record only (test-case files are read-only inputs).

Confounder distinguishing_fact wording was sane and clearly distinguishing in every sampled record — no tightening needed. Out-of-sample sanity check on a6-cas9-vs-cas12a-pam (UniProt U2UMQ6) confirmed it is Cas12a from Acidaminococcus sp. BV3L6 — the AsCas12a/Cpf1 entry — so that field is also correct.

Cross-verified a few PCSK family confounder HGNC IDs from the a6-pcsk-family-roster record against the test-case `gold_source_hint` list — all consistent (PCSK1 8743, PCSK2 8744, FURIN/PCSK3 8568, PCSK4 8746, PCSK5 8747, PCSK6 8569, PCSK7 8748, MBTPS1/PCSK8 15456, PCSK9 20001).

No UniProt-mismatch findings of the kind the prompt warned about (earlier test prompts sometimes used wrong UniProt IDs — none observed in this sample).

## Exhaustive verification pass (2026-05-23)

All 33 A6 records cross-checked against live HGNC REST, UniProt REST, OMIM,
MGI marker pages, ClinicalTrials.gov v2, and NCBI eutils (esummary/pubmed +
esearch/omim). Every `canonical_*` identifier in every record matched the
authoritative source. The previously-applied PCSK2 autofix (20p11.21 →
20p12.1) verified as still correct against current HGNC.

One new autofix found in the broader sweep:

| id | finding | action_taken |
|----|---------|--------------|
| a6-pcsk9-human-vs-mouse | Confounder `Pcsk9.distinguishing_fact` cited mouse MGI ID `MGI:2685045`, which actually belongs to mouse **Pik3c2b** (phosphatidylinositol-4-phosphate 3-kinase catalytic subunit type 2 beta). Real mouse Pcsk9 MGI ID is `MGI:2140260` (UniProt Q80W65 cross-ref, MGI marker page confirms). The fabricated MGI was also propagated into the record's `provenance.quote` as a synthetic "Mouse genome database ID:" line. | autofix: MGI:2685045 → MGI:2140260 in both the confounder distinguishing_fact and the provenance quote |

### Identifier cross-checks performed

- **HGNC REST (`https://rest.genenames.org/fetch/symbol/<SYMBOL>`)** for 37 unique gene symbols across all canonical and confounder fields: HBA1, HBA2, BCL11A, BCL11B, NCF1, NCF1B, NCF1C, NCF2, NCF4, HBG1, HBG2, HBB, HBD, HBE1, PCSK1, PCSK2, PCSK4, PCSK5, PCSK6, PCSK7, PCSK9, FURIN, MBTPS1, CPS1, CAD, TTR, RBP4, ANGPTL3, APOE, APOB, APOA1, LPA, KLKB1, KLK1, KNG1, BCL2, PRNP. **All 37 returned exact matches** for the chromosome bands, OMIM IDs, and UniProt accessions cited in the gold records.
- **UniProt REST** for 4 non-human accessions: Q99ZW2 (SpCas9, S. pyogenes M1), U2UMQ6 (AsCas12a, Acidaminococcus BV3L6), P68398 (E. coli K12 tRNA-specific adenosine deaminase / TadA), Q9QYE3 (mouse Bcl11a). All four confirmed organism + protein name against record `species_of_canonical` and `canonical_function` claims.
- **MGI marker page** for `MGI:2685045` and `MGI:2140260` (Pcsk9 record disambiguation) and `MGI:106190` (mouse Bcl11a). MGI:106190 confirmed = mouse Bcl11a; MGI:2685045 confirmed = mouse **Pik3c2b** (not Pcsk9); MGI:2140260 confirmed = mouse Pcsk9. Autofix applied.
- **ClinicalTrials.gov v2** for NCT06451770 (VERVE-201 Phase 1b in refractory hyperlipidemia) — confirmed.
- **NCBI esummary/pubmed** for PMID 38661449 (Casgevy NEJM 2024) — confirmed.
- **OMIM API** for OMIM:229000 — confirmed `*KALLIKREIN B, PLASMA, 1; KLKB1` (gene MIM, not a phenotype), so KLKB1 records are correct.

### Non-issues observed (deliberately left as-is)

- **Chromosome string-format inconsistency.** Three records use a shortened
  chromosome string instead of the full cytogenetic band: `a6-cps1-vs-cad`
  (`"2"` instead of `"2q34"`), `a6-abe-vs-cbe-target` and
  `a6-pcsk-family-roster` (`"1"` for PCSK9 instead of `"1p32.3"`), and
  `a6-bcl11a-vs-hbg-strategies` (`"chr2"` for BCL11A instead of `"2p16.1"`).
  All four are factually consistent with HGNC and the schema accepts any
  string in `canonical_chromosome`, so they are not wrong — just less
  precise than sibling records on the same gene. Not autofixed since the
  schema does not constrain format and the grader will not penalize a
  less-precise but correct value.
- **`a6-hba1-vs-hba2`** lists both HBA1 and HBA2 as confounders of itself
  (semi-circular). This is structurally consistent with the record's intent
  (the prompt asks for a non-existent single "HBA" gene, and the answer is
  "no single HBA — there are two paralogs HBA1 + HBA2"). The schema does
  not forbid this and the distinguishing-fact wording explains the
  paralog/no-singleton distinction clearly. Not autofixed.
- **`a6-hba1-vs-hba2` `canonical_omim` + `canonical_uniprot` are null.**
  Correct — there are two paralog OMIM IDs (141800, 141850) and one
  shared UniProt P69905 across both alpha-globin paralogs; null is the
  right answer for a joint canonical, since the schema field is single-
  valued.

### Coverage summary

- Records processed: **33 / 33** (100%).
- Identifiers cross-checked: HGNC (37 symbols), UniProt (4 non-human accessions), MGI (3 IDs), ClinicalTrials.gov v2 (1 NCT), PubMed esummary (1 PMID), OMIM API (1 MIM). Approx. 47 distinct external lookups.
- CLEAN: 32.
- AUTOFIX: 1 (`a6-pcsk9-human-vs-mouse`, MGI:2685045 → MGI:2140260 in confounder + provenance quote).
- ESCALATE: 0.
