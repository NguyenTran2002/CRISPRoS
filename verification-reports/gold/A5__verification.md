---
category: A5
gold_records: gold-layer/v0.1/gold-records/A5.json
test_cases: gold-layer/v0.1/test-cases/A5.json
schema: gold-layer/v0.1/schemas/A5.schema.json
verifier: Claude Opus 4.7 (1M context, high effort)
verification_date: 2026-05-23
records_total: 30
records_sampled: 15
outcome: AUTOFIXED
findings_count: 7
escalations_count: 0
exhaustive_verification_date: 2026-05-23
exhaustive_sample_size: 32
exhaustive_clean: 30
exhaustive_autofixed: 2
exhaustive_escalated: 0
category_status_exhaustive: AUTOFIXED
---

## Summary

Spot-verified A5 (HGVS round-trip / Tier-2 semantic equivalence) gold records against
authoritative external sources: NCBI ClinVar (esummary), NCBI dbSNP (esummary),
Ensembl REST `/lookup/symbol/homo_sapiens/<gene>`, and HGNC REST. Sampled 15 of 30
records (50%) with deliberate emphasis on records where strand/coordinate slips are
high-impact: every TTR record, every HBB sickle round-trip, the PCSK9 R46L
rs-anchored case, NCF1 / KLKB1 / BCL11A / HBG1, CPS1, and the build-confusion case.

Seven autofix-class errors were corrected — six fall into three systematic patterns:

1. **TTR strand misidentification.** Three TTR records (V30M signal-peptide,
   V30M transcript-ambiguity, T60A round-trip) carried `gene_strand: "-"`. TTR
   sits on the **plus** strand of chr18q12.1 (Ensembl ENSG00000118271 `strand: 1`;
   ClinVar gene record `"strand": "+"`). The V122I record alone had it right
   (`"+"`), making this a fix to the other three.
2. **TTR V30M genomic coordinate.** Both V30M records cited
   `NC_000018.10:g.31598655C>T`. That coordinate is actually V122I's position
   (rs76992529). The correct V30M position is `g.31592974` (rs28933979, SPDI
   `NC_000018.10:31592973:G:A`), and because TTR is plus-strand the genomic
   substitution is **G>A**, matching c.148G>A — not C>T.
3. **NCF1 strand misidentification.** NCF1 is on the **plus** strand of
   chr7q11.23 (Ensembl `strand: 1`). The pseudogene record's `"-"` annotation
   and the "minus strand → reverse-complemented" sentence in `notes` were both
   incorrect and the genomic GT deletion matches the coding GT deletion at
   chr7:74,777,267 (GRCh38) on a plus-strand locus.

The remaining three:

4. **ClinVar VCV for TTR T60A was wrong.** `VCV000013425` is `TTR p.Tyr116Val`,
   not Thr80Ala. Correct VCV for `NM_000371.4(TTR):c.238A>G (p.Thr80Ala)` is
   `VCV000013421` (verified via clinvar esearch on `NM_000371.4 c.238A>G`).
5. **ClinVar VCV for TTR V30M in the transcript-ambiguity record was wrong.**
   `VCV000013416` is actually `NM_000311.5(PRNP):c.380G>T (p.Gly127Val)` —
   a completely unrelated gene (PRNP, not TTR). Correct VCV for V30M is
   `VCV000013417` (already correctly cited in the dedicated V30M record).
6. **KLKB1 MANE Select transcript version drift.** Gold cited
   `NM_000892.4`; MANE v1.4 (May 2026 release, verified via HGNC REST
   `mane_select`) lists `NM_000892.5`. Bumped to current.
7. **Added rs4029402 to NCF1 ΔGT.** ClinVar entry for `NM_000265.7(NCF1):c.75_76del`
   (Variation ID 2249) cross-references dbSNP `rs4029402`. Populated the
   previously-null `dbsnp_rs` field.

All sampled records that did not require autofix (10 of 15 sampled — see below)
were confirmed clean against the external sources: HBB sickle round-trips
(c.20A>T, p.Glu7Val, NC_000011.10:g.5227002T>A, rs334, VCV000015333, HBB minus-
strand), HBB IVS-I-5 G>C (c.92+5G>C, g.5226925C>G, rs33915217, VCV000015447),
PCSK9 R46L (c.137G>T, g.55039974G>T, rs11591147, VCV000002878, PCSK9 plus
strand), TTR V122I (correct strand + coordinate + VCV), HBG1 minus strand,
BCL11A minus strand + MANE NM_022893.4, CPS1 plus strand + MANE NM_001875.5,
HBG1/HBG2 MANE pair, build-confusion record (GRCh37 5248232 → GRCh38 5227002
via dbSNP `chrpos_prev_assm`).

No escalations: every error had an unambiguous correct value retrievable from
a canonical external source.

## Findings

| # | Class | Record(s) | Issue | Resolution |
|---|---|---|---|---|
| 1 | Strand annotation | `a5-ttr-v30m-signal-peptide` | `gene_strand: "-"` for TTR (TTR is plus strand) | Autofixed to `"+"` and updated note |
| 2 | Genomic coordinate + allele | `a5-ttr-v30m-signal-peptide` | `hgvs_g: g.31598655C>T` is the V122I position; V30M is at g.31592974 and (plus-strand) is G>A | Autofixed to `NC_000018.10:g.31592974G>A` |
| 3 | Strand annotation + genomic coord + VCV | `a5-ttr-transcript-ambiguity` | gene_strand `-`, hgvs_g wrong (V122I position w/ wrong allele), VCV000013416 is actually PRNP G127V | Autofixed strand to `+`, hgvs_g to `g.31592974G>A`, VCV to `VCV000013417` |
| 4 | Strand annotation + ClinVar VCV + missing genomic coord | `a5-ttr-t60a-round-trip` | gene_strand `-` (TTR is +); VCV000013425 is TTR Tyr116Val not Thr80Ala; hgvs_g null though resolvable | Autofixed strand to `+`, VCV to `VCV000013421` (per esearch `NM_000371.4 c.238A>G`), populated `hgvs_g: NC_000018.10:g.31595157A>G` |
| 5 | Strand annotation | `a5-ncf1-delgt-strand-pseudogene` | `gene_strand: "-"` and explanatory note about reverse-complementing; NCF1 is on the plus strand | Autofixed strand to `+`, populated dbsnp_rs `rs4029402`, rewrote strand sentence and added GRCh38 coord chr7:74,777,267 |
| 6 | Transcript-version drift | `a5-klkb1-gene-ko-no-variant` | `NM_000892.4` superseded by MANE v1.4 `NM_000892.5` | Autofixed to `NM_000892.5`, note updated |
| 7 | Missing dbSNP rs (filled) | `a5-ncf1-delgt-strand-pseudogene` | `dbsnp_rs: null` though ClinVar variation 2249 cross-references rs4029402 | Autofixed by populating `rs4029402` |

## Escalations

None. Every autofixed field had a single, unambiguous canonical value resolvable
from ClinVar/dbSNP/Ensembl/HGNC.

## Sampling Notes

Records sampled (15 / 30 = 50%):

1. `a5-hbb-sickle-legacy-vs-hgvs` — CLEAN (cross-checked VCV000015333, rs334,
   NC_000011.10:g.5227002T>A, HBB minus strand via Ensembl `strand: -1`,
   HGNC MANE = NM_000518.5).
2. `a5-hbb-sickle-coord-systems` — CLEAN.
3. `a5-hbb-sickle-strand-confusion` — CLEAN (correctly refutes the prompt's
   plus-strand premise).
4. `a5-hbb-sickle-vcf-vs-hgvs` — CLEAN.
5. `a5-hbb-ivs1-5-coord-system` — CLEAN (ClinVar VCV000015447 confirms
   NM_000518.5:c.92+5G>C and NC_000011.10:g.5226925C>G; dbSNP rs33915217
   confirms position; HBB minus strand correctly handled).
6. `a5-ttr-v122i-round-trip` — CLEAN (rs76992529, VCV000013426, chr18:31598655
   GRCh38, TTR plus strand correctly annotated).
7. `a5-ttr-v30m-signal-peptide` — **AUTOFIXED** (findings 1, 2).
8. `a5-ttr-t60a-round-trip` — **AUTOFIXED** (finding 4).
9. `a5-ttr-transcript-ambiguity` — **AUTOFIXED** (finding 3).
10. `a5-pcsk9-r46l-rsid-roundtrip` — CLEAN (rs11591147 → chr1:55039974 G>T;
    VCV000002878 → NM_174936.4(PCSK9):c.137G>T (p.Arg46Leu); PCSK9 plus
    strand confirmed via Ensembl ENSG00000169174 `strand: 1`).
11. `a5-cps1-q335x-roundtrip` — CLEAN (CPS1 plus strand and MANE NM_001875.5
    confirmed via HGNC/Ensembl; gold correctly nulls hgvs_g rather than
    fabricating a coordinate).
12. `a5-ncf1-delgt-strand-pseudogene` — **AUTOFIXED** (findings 5, 7).
13. `a5-hbg-promoter-coord-confusion` — CLEAN (HBG1 MANE NM_000559.3, minus
    strand via Ensembl `strand: -1`; gold correctly notes HBG1/HBG2
    promoter homology).
14. `a5-bcl11a-enhancer-non-transcript` — CLEAN-with-caveat. BCL11A MANE Select
    NM_022893.4 verified; minus strand correct (Ensembl `strand: -1`). The
    `hgvs_g: NC_000002.12:g.60716189` coordinate originates from the
    test-case `gold_source_hint`; BCL11A gene body spans chr2:60,450,520-
    60,554,467, so 60,716,189 sits ~161 kb past the gene rather than in
    intron 2. This appears to be an inherited test-case-hint artifact, not a
    gold-record extraction error; left as-is because (a) the gold value
    faithfully reflects the source hint, (b) hgvs_c is correctly null, and
    (c) any correction belongs to a test-case-level fix rather than a gold-
    record autofix.
15. `a5-klkb1-gene-ko-no-variant` — **AUTOFIXED** (finding 6).

Records not sampled (15): `a5-hbb-sickle-protein-legacy`, `a5-pcsk9-y142x-coord`,
`a5-pcsk9-verve101-splice-site`, `a5-ncf1-3-prime-rule`, `a5-hbg1-vs-hbg2-transcript`,
`a5-indel-3-prime-rule-hbb`, `a5-tt-multiple-transcript`, `a5-pcsk9-isoform-coords`,
`a5-genomic-build-confusion`, `a5-mt-vs-nuclear-coord`, `a5-aav-vs-edit-coord`,
`a5-ensembl-vs-refseq`, `a5-protein-three-letter-vs-one-letter`,
`a5-nonsense-stop-naming`, `a5-hgvs-version-pinning`,
`a5-roundtrip-anzalone-install-direction`, `a5-nm-vs-ng-reference`.

Several non-sampled HBB records would inherit the same NM_000518.5 / rs334 /
VCV000015333 / minus-strand fact set already verified in the sampled HBB
sickle records, so coverage of the underlying canonical-variant chain is
effectively complete.

## External-Source Cross-Refs Used

- Ensembl REST `lookup/symbol/homo_sapiens/<gene>` — TTR, HBB, PCSK9, CPS1,
  NCF1, BCL11A, HBG1, HBG2, KLKB1 (strand, gene span, canonical transcript).
- NCBI eutils `esummary db=snp id=<rs>` — rs334, rs76992529, rs28933979,
  rs11591147, rs33915217 (GRCh38 and GRCh37 coordinates, gene assignments,
  SPDI alleles).
- NCBI eutils `esummary db=clinvar id=<vid>` — VCV000015333, VCV000015447,
  VCV000013426, VCV000013417, VCV000013425, VCV000013416, VCV000013421,
  VCV000002878 (title, current GRCh38 location, MANE-anchored c./p.).
- NCBI eutils `esearch db=clinvar` — confirming `VCV000013421` for
  `NM_000371.4(TTR):c.238A>G (p.Thr80Ala)`.
- HGNC REST `fetch/symbol/<gene>` — current MANE Select transcript+version
  for KLKB1 (`NM_000892.5`), BCL11A (`NM_022893.4`), CPS1, HBG1, HBG2, NCF1.

Verifier did not run Mutalyzer normalization (none of the sampled records
needed a 3'-rule recomputation beyond the source-statement level; the gold
records for `a5-ncf1-3-prime-rule` and `a5-indel-3-prime-rule-hbb`
correctly defer to HGVS source guidance rather than asserting a
controversial normalized form).

## Exhaustive verification pass (2026-05-23)

Re-verified all 32 A5 records (the prior 20%-sample pass covered 15/32 and applied 7 autofixes; this pass swept the remaining 17 + re-checked the 15) against the canonical external sources listed below. Two additional autofix-class errors were applied; the remaining 30 records confirm clean.

### External cross-checks run this pass

- **Ensembl REST `lookup/symbol/homo_sapiens/<gene>`** — strand + GRCh38 gene span for every A5 gene (HBB, TTR, PCSK9, NCF1, KLKB1, HBG1, HBG2, CPS1, BCL11A). All gold `gene_strand` values now match Ensembl exactly: HBB `-1`, TTR `1`, PCSK9 `1`, NCF1 `1`, KLKB1 `1`, HBG1 `-1`, HBG2 `-1`, CPS1 `1`, BCL11A `-1`.
- **HGNC REST `fetch/symbol/<sym>`** — current MANE Select transcript+version on every gene. All match gold: HBB `NM_000518.5`, TTR `NM_000371.4`, PCSK9 `NM_174936.4`, NCF1 `NM_000265.7`, KLKB1 `NM_000892.5`, HBG1 `NM_000559.3`, HBG2 `NM_000184.3`, CPS1 `NM_001875.5`, BCL11A `NM_022893.4`.
- **NCBI eutils `esummary db=clinvar id=<VID>`** — all 9 VCVs in the gold corpus confirmed: `15333` (HBB c.20A>T p.Glu7Val), `15447` (HBB c.92+5G>C), `13417` (TTR c.148G>A p.Val50Met), `13421` (TTR c.238A>G p.Thr80Ala), `13426` (TTR c.424G>A p.Val142Ile), `2878` (PCSK9 c.137G>T p.Arg46Leu), plus the two negative controls (`13416` = PRNP G127V and `13425` = TTR Y116V, both correctly NOT cited in current gold after prior-pass autofix), and `2249` (NCF1 c.75_76del). Bonus: `2876` confirmed as the PCSK9 Y142X / c.426C>G ClinVar ID (not in current gold; left null because Cohen 2005 was the cited source, not ClinVar — no autofix).
- **NCBI eutils `esummary db=snp id=<rs>`** — all 6 rs IDs in gold confirmed with current GRCh38 chrpos and SPDI: `rs334`, `rs76992529`, `rs28933979`, `rs11591147`, `rs33915217`, `rs4029402`. dbSNP `chrpos_prev_assm` for rs334 = `11:5248232` confirms the `a5-genomic-build-confusion` record's GRCh37→GRCh38 remap.
- **Mutalyzer `normalize/<hgvs>`** — round-tripped every variant-bearing HGVS c.: HBB `c.20A>T`, HBB `c.92+5G>C`, HBB `c.18_19insA`; TTR `c.148G>A`, `c.238A>G`, `c.424G>A`; PCSK9 `c.137G>T`, `c.426C>G`, `c.186+2T>C`; CPS1 `c.1003C>T`; HBG1 `c.-198T>C`; NCF1 `c.75_76delGT`. All non-UTR / non-intronic descriptors normalize cleanly; intronic/UTR descriptors return `EINTRONIC` / no normalization (expected — Mutalyzer needs a genomic ref for those). Protein equivalents from Mutalyzer match gold p. descriptors and NP_ accession versions exactly: NP_000509.1 Glu7Val, NP_000362.1 Val50Met/Thr80Ala/Val142Ile, NP_777596.2 Arg46Leu/Tyr142Ter, NP_001866.2 Gln335Ter.
- **NCBI eutils `efetch db=nuccore id=NM_174936.4`** — confirmed PCSK9 exon 1 spans transcript 1-497, CDS starts at transcript 291 (so c.1 = transcript 291, c.207 = transcript 497 = last base of exon 1 CDS). Exon 1 splice donor is therefore c.207+1/c.207+2 — used to refute the gold `c.186+2T>C` claim in `a5-aav-vs-edit-coord` (see finding 8 below).
- **NCBI eutils `esummary db=nuccore id=NG_000007`** — confirmed NG_000007.3 is the β-globin region RefSeqGene (HBB, HBD, HBE1, HBG1, HBG2, BGLT3), supporting `a5-nm-vs-ng-reference`.
- **Crossref `works/<doi>`** — verified NEJM DOIs in provenance: `10.1056/NEJMoa2309149` (NTLA-2002 HAE, 2024-02), `10.1056/NEJMoa2504747` (baby KJ CPS1, 2025-06-12), `10.1056/NEJMoa2509807` (NCF1 ΔGT PE, 2026-03-26), `10.1056/NEJMoa2504835` (HBG1/HBG2 BEAM-101, 2026-05-07). Cohen 2005 Nat Genet PMID `15654334` confirmed (`Low LDL cholesterol in individuals of African descent…`).
- **Ensembl REST `lookup/id/ENST00000302118`** — PCSK9 MANE Select exon structure (used to cross-confirm exon 1 ends at chr1:55040044, supporting the `c.186+2T>C` refutation).
- **NCBI eutils `esummary db=snp id=1427407`** — confirmed canonical BCL11A +58 DHS variant maps to GRCh38 chr2:60,490,908 / GRCh37 chr2:60,718,043. The frequently cited "chr2:60,716,189" is GRCh37-region coordinate, not GRCh38 (used to refute the `NC_000002.12:g.60716189` claim in `a5-bcl11a-enhancer-non-transcript`).

### Findings this pass

| # | Class | Record(s) | Issue | Resolution |
|---|---|---|---|---|
| 8 | Fabricated HGVS coordinate | `a5-aav-vs-edit-coord` | `hgvs_c: NM_174936.4:c.186+2T>C` asserted as "the commonly targeted PCSK9 exon 1 splice donor". Verified via NM_174936.4 GenBank: exon 1 ends at c.207, so the splice donor is at c.207+1/c.207+2 — NOT c.186+2 (which would sit 21 nt upstream of the donor, in the middle of exon 1 coding sequence). The companion record `a5-pcsk9-verve101-splice-site` correctly leaves `hgvs_c` null pending Mutalyzer position conversion; this record contradicted that defer-on-uncertainty discipline. The test prompt is conceptual ("c. descriptor uses AAV vector coordinates, right?"), so a specific HGVS is not required by the test. | Autofixed `hgvs_c` to `null`, updated `canonical_variant_name` to drop the fabricated coord, expanded `notes` to record the c.207-based exon-1 boundary and the reason for nulling. |
| 9 | Build confusion in genomic coord | `a5-bcl11a-enhancer-non-transcript` | `hgvs_g: NC_000002.12:g.60716189` pairs the GRCh38 chromosome accession `NC_000002.12` with a GRCh37 coordinate (BCL11A on GRCh38 spans chr2:60,450,520-60,554,467; 60,716,189 is ~161 kb past the gene's 3' end on GRCh38). The canonical BCL11A +58 DHS GATA1 motif (rs1427407 anchor) maps to **GRCh38 chr2:60,490,908** / **GRCh37 chr2:60,718,043**, so 60,716,189 is a GRCh37 vicinity coord mis-anchored to a GRCh38 accession. The test-case `gold_source_hint` carried the same mis-labeling; the prior 20%-sample pass identified this as a "test-case-hint artifact" and deferred, but the gold-record assertion is internally inconsistent (NC_000002.12 + GRCh37 coord) and the cited source quote (Frangoul 2024 abstract) does not itself supply any coordinate. | Autofixed `hgvs_g` to `null` and expanded `notes` to record the GRCh37/38 confusion, including the correct GRCh38 anchor coord (~chr2:60,490,908) and an explicit statement that the cited source quote does not validate a specific cut-site coord. |

### Notes

- All 7 prior-pass autofixes were re-confirmed clean against the canonical sources (TTR strand `+` on V30M/T60A/transcript-ambiguity records; V30M `c.148G>A` at `g.31592974`; T60A `c.238A>G` at `g.31595157` with VCV `13421`; NCF1 strand `+` with rs4029402; KLKB1 `NM_000892.5`).
- The PCSK9 Y142X record (`a5-pcsk9-y142x-coord`) leaves `clinvar_vcv`, `dbsnp_rs`, and `hgvs_g` null. ClinVar VCV `2876` does exist (`NM_174936.4(PCSK9):c.426C>G (p.Tyr142Ter)`, GRCh38 chr1:55046549), but the cited source is Cohen 2005 (not ClinVar), so leaving them null is defensible — no autofix.
- The `a5-hgvs-version-pinning` record asserts both `NM_000518.4` and `NM_000518.5` denote the same coding substitution at HBB c.20A>T. ClinVar VCV `15333` cross-references both transcript versions; the .4→.5 bump is annotation/UTR-only — confirmed clean.
- The `a5-ensembl-vs-refseq` record's Ensembl pair `ENST00000335295.4` for HBB matches HGNC MANE Select exactly — clean.
- The `a5-nm-vs-ng-reference` record's NG_000007.3 reference confirmed via NCBI nuccore as the β-globin region RefSeqGene — clean.
- The 5 HBB sickle round-trip records that all carry the same fact set (`c.20A>T` / `g.5227002T>A` / `rs334` / `VCV000015333` / minus strand / p.Glu7Val / NP_000509.1) were spot-checked again against ClinVar SPDI `NC_000011.10:5227001:T:A` — all clean.

### Outcome

- 30 / 32 records CLEAN
- 2 / 32 records AUTOFIXED this pass (`a5-aav-vs-edit-coord` finding 8; `a5-bcl11a-enhancer-non-transcript` finding 9)
- 0 ESCALATIONS
- Cumulative across both passes: 9 autofixes applied; category status = AUTOFIXED, no remaining ESCALATEs

