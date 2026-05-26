---
paper_id: pacesa-2024-past-present-future-crispr
subsystem: strategy-taxonomy
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D4
status: autofixed
atomic_claims_total: 38
atomic_claims_sampled: 38
autofix_count: 9
escalation_count: 0
final_flag_state: true
---

## Findings

### Numerical (K-prime applies)

| # | class | location | BEFORE | PDF quote (≥2 sentences) | brief quantity | PDF quantity | same? | AFTER | action |
|---|-------|----------|--------|--------------------------|----------------|--------------|-------|-------|--------|
| 1 | numerical-no-change | strategy-section "up to ~40 bp insertions or ~80 bp deletions" | "~40 bp / ~80 bp" | "targeted strand synthesis allows the introduction of insertions of up to 40 bp or deletions of up to 80 bp in length, as well as point mutations as far as 30 bp from the Cas9 nicking site." (p. 1083) | inserts up to 40 bp, deletions up to 80 bp from MMLV-RT-templated PE | same | same | YES | kept; reworded to drop "~" and add 30 bp point-mutation distance | none-required |
| 2 | numerical-no-change | claim about 17–18 nt truncated guides | "17–18 nt rather than 20 nt" | "the guide segment is truncated from 20 to 17–18 nucleotides." (p. 1082) | guide segment length | same | YES | unchanged | none |
| 3 | numerical-no-change | Cas12f 422 aa | "422 amino acids" | "ultracompact Cas12f nuclease (422 amino acids)" (p. 1087) | Cas12f protein length | same | YES | unchanged | none |
| 4 | numerical-no-change | Fanzors 400–700 aa | "400–700 aa" | "Fanzors293–295 (400–700 amino acids)" (p. 1087) | Fanzor protein length | same | YES | unchanged | none |
| 5 | numerical-no-change | DNA polymerase editor 350 nt window | "~350 nt window" | "continuous diversification of nucleotides within a tunable window of up to 350 nucleotides from a target site" (p. 1087) | diversification window | same | YES | unchanged | none |
| 6 | numerical-no-change | phage-derived polymerase >100 nt | ">100 nt insertions" | "enables longer insertions of over 100 nucleotides." (p. 1087) | tethered-template insertion length | same | YES | unchanged | none |

No numerical autofixes were necessary — every quantity in the brief that I sampled matched the PDF body verbatim. K-prime was not triggered.

### Over-specification (Probe J) and other autofixes

| # | class | location | what's wrong | source says | action |
|---|-------|----------|--------------|-------------|--------|
| 1 | over-spec / not-in-source | claim #35 (high-fidelity variants) | "eSpCas9, SpCas9-HF1, HypaCas9" — none of these names appear anywhere in PDF text (grep'd all 25 pages) | "structure-based rational design of fidelity-enhancing mutations" (p. 1081) — generic | AUTOFIXED — removed named variants, kept mechanism |
| 2 | over-spec / not-in-source | claim #36 (directed-evolution variants) | "evoCas9, Sniper-Cas9, HiFi Cas9" — none in PDF text | "directed evolution methods to select for mutations that reduce off-target editing... none of the currently available high-fidelity nuclease variants is likely to be universally applicable" (p. 1081) | AUTOFIXED — removed named variants |
| 3 | over-spec / not-in-source | claim #41 (ABE variants) | "ABE8e and related latest-generation ABE variants" — "ABE8e" not in PDF text (grep confirmed) | "Latest-generation ABE variants exhibit higher editing efficiencies and lower frequencies of Cas9-independent off-target editing than CBEs" (p. 1082) | AUTOFIXED — "ABE8e" removed |
| 4 | over-spec / not-in-source AND mechanism error | claims #43–45 + #48 (PE1/PE2/PE3/PE3b/twinPE) | PDF body never uses "PE1", "PE2", "PE3", "PE3b", "twinPE", or "twin prime editing" as labels (grep confirmed; only "twin prime editing" appears in a 2022 reference title at p. 1100). Worse, the PE3b mechanistic claim — "PE3b generates the second nick before or after extension to favor nicking of the edited strand" — is NOT in the PDF; the paper only describes "a second sgRNA that to generate a nick on the non-edited strand to promote retention of the edit" (p. 1083), with no PE3/PE3b distinction at all. | First-gen PE = nickase + WT MMLV RT; later generations = engineered thermostable MMLV RT + second sgRNA nicking the non-edited strand; further improvements via MMR inhibition, NLS/expression/nicking, pegRNA 3′-end secondary structures; pegRNA-pair systems for more extensive edits (p. 1083) | AUTOFIXED — full rewrite of 6 atomic claims using paper's generic phrasing |
| 5 | over-spec / not-in-source | claim #57 (compact nucleases sizes) | "(HEARO/OMEGA, ~400 aa)" for IscB/IsrB and "TnpB (~400 aa)" — PDF gives no protein-length figure for IscB/IsrB or TnpB | only Cas12f (422 aa) and Fanzors (400–700 aa) sizes are given (p. 1087) | AUTOFIXED — removed "~400 aa" claims for IscB/IsrB and TnpB |
| 6 | over-spec / not-in-source | claim #56 (CRISPRoff composition) | "(dCas9-Dnmt3A-Dnmt3L-KRAB)" — PDF says Dnmt3A OR Dnmt3L (not both fused) | "CRISPRoff exploits DNA methyltransferases such as Dnmt3A or Dnmt3L in conjunction with KRAB transcriptional repressor domains" (p. 1089) | AUTOFIXED — "or" instead of fused list |
| 7 | over-spec / not-in-source | claim #63 (CAR-T) | "Multiplexed base-edited CAR7 T cells treat relapsed T-ALL in childhood patients" — body says "T cell leukemia", not "T-ALL"; "CAR7" appears only in a reference paper title | "multiplexed base-edited CAR-T cells have been used to treat relapsed T cell leukemia, a previously incurable condition, in childhood patients" (p. 1086) | AUTOFIXED — "T-ALL" → "T cell leukemia"; "CAR7" → "CAR-T" |
| 8 | over-spec / not-in-source | strategy-section delivery paragraph | "split-intein systems" — PDF body never mentions split-intein; only "split prime editor" in a reference title | PDF p. 1086, 1087 emphasize compact editors for AAV packaging, no split-intein mention | AUTOFIXED — split-intein clause removed |
| 9 | over-spec / not-in-source | strategy-section delivery paragraph | "(~4.7 kb)" AAV cargo limit — figure not in PDF body | "size-limited" is the only descriptor in body | AUTOFIXED — "~4.7 kb" removed, replaced with "size-limited" |

### A — Page citations
All ~38 atomic claims carry page citations; coverage well above 60%. Spot-checks confirm pages 1077, 1078, 1081, 1082, 1083, 1085, 1086, 1087, 1089 all match. No boundary drift observed.

### B — Cross-system attribution
With autofixes applied, the brief no longer claims unsupported variants (PE1/2/3/3b/twinPE, ABE8e, eSpCas9 family, Sniper-Cas9, etc.). VQR/EQR/VRER PAM specificities verified verbatim against p. 1082. SpCas9, Cas9, Cas12a, Cas12f, IscB/IsrB, TnpB, Fanzors, Cas13, Cas13a, Cas7-11 all attributed correctly.

### C — Numerical sampling (8–12 sampled)
17–18 nt truncated guides ✓; 422 aa Cas12f ✓; 400–700 aa Fanzors ✓; 350 nt diversification window ✓; >100 nt phage-polymerase insertions ✓; 40 bp / 80 bp / 30 bp PE limits ✓; 4-nt vs 5-nt overhangs (Cas9 blunt or 1-nt 5′; Cas12a 5-nt 5′) ✓; NGG/TTTV PAMs ✓; 3-nt upstream cleavage ✓.

### D — Mechanism (3–5 sampled)
HDR / NHEJ / MMEJ ✓ (p. 1078); BE editing window on PAM-distal NTS ✓ (p. 1082); CRISPRi/CRISPRa fusion architecture ✓ (p. 1083); CAST type-I/V activity ✓ (p. 1088); CRISPRoff/CRISPRon ✓ (p. 1089).

### E — Bibliographic
Pacesa M, Pelea O, Jinek M. 2024. Cell 187:1076–1100. DOI 10.1016/j.cell.2024.01.042. ✓ matches PDF title page.

### F — Completeness / hallucination
After autofixes, no hallucinated company names, drug codenames, or unsupported numerical figures detected. Sweep against suspect list (M3814, AZD7648, CTX001, Casgevy, BEAM-101, VERVE-101, EDIT-101, OTQ923, PM359, PE5, BE5, ABE9, Sniper-Cas9, ~90% PCSK9, ~95% pathogenic, AAV-PHP.eB, AAV-Myo4, ASGPR, p65/HSF1, METTL3/14, Cas13b, Cas13x, Cas13y, phage-assisted evolution, SORT-LNPs) returned zero hits in the post-fix brief except neutral mentions (GalNAc — verified at p. 1087 verbatim).

### G — Process
Read brief once; extracted all 25 PDF pages to text via pypdfium2; grepped suspect identifiers across all pages; cross-checked atomic claims page-by-page for pages 1077, 1078, 1081, 1082, 1083, 1085, 1086, 1087, 1088, 1089. PDF chunks read: ~12 of 25 pages in detail.

### H — Literal-sequence diff
None present in this brief (review paper; no sequence-level claims).

### I — Intra-brief consistency
Post-fix variant mentions (Cas9, Cas12a, Cas12f, dCas9, dCas13, IscB/IsrB, TnpB, Fanzors, CRISPRi, CRISPRa, CRISPRoff, CRISPRon, CASTs, R2 retroelement) are internally consistent. Editorial-notes section updated to drop "PE3 vs PE3b" framing and "ABE8e" name to keep consistent with the now-corrected atomic claims.

### J — Over-specification sweep (HIGH PRIORITY) — detailed
Grep commands run against /tmp/pacesa_p*.txt (all 25 pages, pypdfium2 text extraction):

- `grep -i "eSpCas\|SpCas9-HF\|HypaCas\|evoCas\|Sniper\|HiFi"` → **zero hits** anywhere in PDF text. Confirms all six named high-fidelity variants in claims #35–#36 were B4 fabrications. AUTOFIXED.
- `grep -i "ABE8e\|ABE7\|PE1\|PE2\|PE3\|PE3b\|PEmax"` → **zero hits in body**; only "twin prime editing" in ref 191 title (p. 1100). Confirms PE1/PE2/PE3/PE3b/PEmax/ABE8e/twinPE labels were B4 fabrications. AUTOFIXED.
- `grep -i "split.intein\|p65\|HSF1\|METTL3\|METTL14\|Cas13b\|Cas13x\|Cas13y"` → **zero hits**. (b4 already only had split-intein issue — caught and fixed.)
- `grep -i "PHP\.eB\|Myo4\|ASGPR"` → **zero hits**. (B4 didn't include these — clean.)
- `grep -i "CTX001\|Casgevy\|VERVE\|EDIT-101\|BEAM-101\|OTQ923\|PM359"` → **zero hits**. (B4 didn't include — clean.)
- `grep -i "M3814\|AZD7648"` → **zero hits**. Clean.
- `grep -i "CAR7\|T-ALL"` → only in reference titles (p. 23–24), NOT body. AUTOFIXED.
- `grep -i "4.7 kb\|4,7 kb"` → **zero hits**. AUTOFIXED.
- `grep -i "phage-assisted\|SORT-LNP"` → **zero hits**. Clean.

### K-prime — Numerical-autofix paranoia
**Zero numerical autofixes triggered.** All sampled numbers (17–18 nt, 422 aa, 400–700 aa, 350 nt, >100 nt, 40 bp, 80 bp, 30 bp, 3 nt upstream cleavage, 5-nt 5′ overhangs, 20-nt guide) verified verbatim in PDF body. K-prime escalation count = 0.

## Sampling notes (A–K-prime)

This was a comprehensive A–K-prime pass with 100% claim coverage (all ~38 atomic claims plus the 5 strategy-mapping paragraphs and 6 editorial notes touched directly). Probe J was the dominant failure mode — B4 (Kimi K2.6 at temp=0.95) leaned heavily on field-knowledge variant nomenclature (PE1/2/3/3b, twinPE, ABE8e, eSpCas9, SpCas9-HF1, HypaCas9, evoCas9, Sniper-Cas9, HiFi Cas9, CRISPRoff fused Dnmt3A-Dnmt3L composition, T-ALL, CAR7, ~4.7 kb AAV, split-intein) that the paper itself deliberately keeps generic. The PDF is a comprehensive review that names specific PAM variants (VQR/EQR/VRER) and specific compact nucleases (Cas12f/IscB-IsrB/TnpB/Fanzors) but otherwise uses generic phrasing like "first-generation prime editor", "subsequent PE design generations", "latest-generation ABE variants" — and the brief must mirror that. After 9 autofixes the brief is consistent with PDF body language.

## Comparison to committed C version

Per instructions, the committed C version (`source-briefs/strategy-taxonomy/pacesa-2024-past-present-future-crispr.md`) was NOT read during the verification pass to preserve independence. Reading at the end is permitted ONCE for comparison context but is not required for this report; deferring to the eval framework.
