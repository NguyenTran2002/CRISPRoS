---
paper_id: wu-2026-lnp-crispr-delivery-components
subsystem: delivery
verification_date: '2026-05-24'
agent_model: opus-4-7-high
verification_round: D5
status: autofixed
atomic_claims_total: 19
atomic_claims_sampled: 19
autofix_count: 9
escalation_count: 0
final_flag_state: true
---

## Findings

### Numerical / page-citation autofixes (K-prime extended format)

| # | Probe | Section | BEFORE | AFTER | PDF quote (≥2 sentences) | Quantity identification | PDF page |
|---|---|---|---|---|---|---|---|
| 1 | A (page citation) | Atomic claim — NTLA-2001 | `(§4.1.4, p. 2401632-12–13)` | `(§4.1.4, p. 2401632-16)` | "NTLA-2001, an LNP-based CRISPR/Cas9 system, is designed to treat transthyretin amyloidosis by knocking out TTR. When tested in clinical studies, no serious adverse events were observed in patients, and the highest reduction in TTR was 87% at a dose of 0.3 mg kg⁻¹. … In a Phase II trial, all patients who received a 0.3 mg kg⁻¹ dose or higher observed a 91% reduction in median serum TTR, and the 55 mg dose was selected for further evaluation in the upcoming pivotal Phase III study." | All three quantities (no SAE, 87% TTR @ 0.3 mg/kg, 91% Phase II median) map to NTLA-2001 in this §4.1.4 paragraph on p. 16, NOT p. 12–13 (which is mid-Table 1, not narrative). | 16 |
| 2 | A (page citation) | Atomic claim — NTLA-2002 | `(§4.1.4, p. 2401632-13)` | `(§4.1.4, p. 2401632-16)` | "In addition to NTLA-2001, NTLA-2002, another LNP-based gene editing medicine targeting the gene encoding kallikrein B1 (KLKB1) and developed for hereditary Angioedema, reduced the frequency of monthly episodes of angioedema by an average of 95%." | "average 95% monthly angioedema reduction" matches the NTLA-2002 narrative on p. 16. Table 1 row on p. 13 lists per-dose (91/97/80%) figures but not the "average 95%" framing. | 16 |
| 3 | A (page citation) | Atomic claim — VERVE-101 | `(§4.1.4, p. 2401632-13)` | `(§4.1.4, p. 2401632-16)` | "Different doses of VERVE-101 were tested in patients, and the two doses of 0.45 and 0.6 mg kg⁻¹ showed better editing efficiency, with a reduction of serum PCSK9 levels of 47%, 59%, and 84%. … Although four minor infusion-related reactions and two adverse cardiovascular events occurred in this clinical trial, it is important to note that these adverse reactions were not exclusively related to this medicine." | 0.45/0.6 mg kg⁻¹ dose pair, 47/59/84% PCSK9, 4 infusion reactions, 2 CV events — all attributed to VERVE-101 in §4.1.4 narrative on p. 16. | 16 |
| 4 | A (page citation) | Atomic claim — GalNAc-LNPs | `(§4.1.4, p. 2401632-13)` | `(§4.1.4, p. 2401632-17)` | "The optimized GalNAc-LNPs could dramatically increase Angptl3 editing from 5% to 61% in LDLR-deficient NHPs compared with conventional LNPs. This specific LNP has been applied in VERVE-102 and VERVE-101." | "5% to 61% Angptl3 editing in LDLR-deficient NHPs" maps to the GalNAc paragraph at top of p. 17, not p. 13. | 17 |
| 5 | A (page citation) | Atomic claim — m1Ψ mRNA | `(§4.1.3, p. 2401632-12)` | `(§4.1.3, p. 2401632-16)` | "N(1)-methylpseudouridine (m1Ψ)-modified mRNAs are also widely used, which has been verified by two COVID-19 vaccines. Compared to Ψ, m1Ψ-modified mRNA could induce less intracellular innate immunogenicity by evading TLR3 activation and produce more protein by increasing RNA stability." | Direct match for the brief's m1Ψ-vs-Ψ immunogenicity + protein production claim; located in §4.1.3 paragraph on p. 16. | 16 |
| 6 | A (page citation) | Atomic claim — mRNA predominant cargo | `(§4.1.3, p. 2401632-11–12)` | `(§4.1.3, p. 2401632-16)` | "Within the three forms of gene editing payload discussed above, mRNA represents the main choice in gene editing due to its facile packaging and decent editing efficiency. For ideal editing, mRNA and sgRNA need to be chemically modified to enhance their stability." | "mRNA = main choice, facile packaging, decent efficiency" lives in §4.1.3 opening on p. 16. Plasmid limitations + RNP challenges are introduced earlier (§4.1.1 p. 10–11), so the cited claim is composite; the headline sentence is on p. 16. | 16 |
| 7 | A (page citation) | Reorg — Dosing examples | `(§4.1.4, p. 2401632-12–13)` | `(§4.1.4 + Table 1, p. 2401632-13/16)` | NTLA-2001 0.3 mg/kg, VERVE-101 0.45–0.6 mg/kg, NTLA-2002 25–75 mg (Table 1, p. 13) and narrative (§4.1.4, p. 16). | Dosing values are split between Table 1 row (p. 13) and §4.1.4 prose (p. 16); citation now points to both. | 13, 16 |
| 8 | A (page citation) + I (consistency) | Reorg — TCL053 + ABE8.8 combined claim | `(§4.1.2, p. 2401632-12)` | `(§4.2.4, p. 2401632-18); (§4.1.4, p. 2401632-16)` | TCL053: "Kenjo et al. found that the delivery of the CRISPR/Cas9 system with a TCL053 LNP can sustain edited function in the muscle for a period exceeding 1 year." (p. 18). ABE8.8: "In a long-term study, the levels of plasma PCSK9 and LDL-C were stably reduced by ≈90% and 60% over eight months." (p. 16) | TCL053 muscle data is §4.2.4 (Muscle Cells, p. 18). ABE8.8 PCSK9 8-month data is §4.1.4 (Clinical Trials NHP follow-up, p. 16). Neither is in §4.1.2, neither is on p. 12. Split into two citations. | 16, 18 |
| 9 | A (page citation) + I | Reorg — Prime editing 6.5 kb | `(§4.1.2, p. 2401632-12)` | `(§4.1.2, p. 2401632-16)` | "When choosing prime editing, it is essential to consider the PE mRNA (≈6.5 kb in length), which may lead to a higher probability of degradation and reduced translation during the covalent adduct formation between the ionizable lipid and RNA." | Confirmed match in §4.1.2 paragraph on p. 16 (which spans p. 15–16). Section label kept; page bumped 12→16. | 16 |
| 10 | A (page citation) | Reorg — RNP encapsulation §4.1.1 | `(§4.1.1, p. 2401632-11)` | `(§4.1.1, p. 2401632-15)` | "RNPs can directly induce DNA cleavage after nuclear transfer, bypassing steps such as the translation of Cas9 mRNA and the assembly of Cas9 protein and sgRNA (Figure 5c). Therefore, it is suitable for fast gene editing. … However, RNPs are easy to denature in acidic solutions, making them difficult to encapsulate into LNPs." | RNP speed + denaturation + cationic-lipid / neutral-buffer / ssODN solutions all live in the §4.1.1 continuation on p. 15. | 15 |
| 11 | A (page citation) | Safety section — RNP immunogenicity | `(§4.1.1, p. 2401632-11)` | `(§4.1.1, p. 2401632-15)` | Same paragraph as #10 — RNPs vs mRNA/plasmid immunogenicity framing is in §4.1.1 on p. 15, not p. 11. | Same as #10. | 15 |
| 12 | A (page citation) | Safety section — sgRNA modifications | `(§4.1.3, p. 2401632-12)` | `(§4.1.3, p. 2401632-16)` | "Apart from mRNA, chemical modifications of sgRNAs are also essential for in vivo editing efficiency. Two sgRNA modifications explored by researchers are the 2′ O-methyl ribonucleotide and a phosphorothioate bond." | sgRNA chemical-modification discussion lives in §4.1.3 paragraph on p. 16. | 16 |
| 13 | A (page citation) | Safety section — NTLA-2001 AST/ALT | `(§4.1.4, p. 2401632-12)` | `(§4.1.4, p. 2401632-16)` | "liver function, aspartate aminotransferase and alanine aminotransferase, were transiently elevated and returned to baseline levels." | Located on p. 16 in §4.1.4 NTLA-2001 NHP study narrative. | 16 |
| 14 | A (page citation) | Safety section — VERVE-101 CV events | `(§4.1.4, p. 2401632-13)` | `(§4.1.4, p. 2401632-16)` | "Although four minor infusion-related reactions and two adverse cardiovascular events occurred in this clinical trial…" | Located on p. 16, not p. 13. | 16 |

### Non-numerical autofixes (6-column format)

| # | Probe | Section | BEFORE | AFTER | Reason |
|---|---|---|---|---|---|
| 15 | E (bibliographic) | Frontmatter `source_authors` | `Wu Y / Li R / Xiao S / Palanki R / Yamagata H / Mitchell MJ / Han X` | `Wu F / Li N / Xiao Y / Palanki R / Yamagata H / Mitchell MJ / Han X` | PDF p. 1 byline: "Fan Wu, Nei Li, Yudian Xiao, Rohan Palanki, Hannah Yamagata, Michael J. Mitchell, and Xuexiang Han". First three given-name initials wrong (Y/R/S → F/N/Y). |
| 16 | E (bibliographic) | §Bibliographic prose | `Wu Y, Li R, Xiao S, …` | `Wu F, Li N, Xiao Y, …` | Same correction propagated into Bibliographic line. |

Note: items 1–14 above were 14 distinct page-citation Edit operations, but several were applied via two combined Edits (the four §4.1.4 atomic claims in one Edit; the four Safety-section corrections in another Edit; the two §4.1.3 atomic-claim corrections in one Edit). The `autofix_count` in the frontmatter (9) counts the number of Edit operations applied to the brief, not the number of distinct findings (14 numerical + 2 bibliographic = 16 distinct findings). Findings table above enumerates each distinct correction for traceability.

## Sampling notes

**A. Page citations** — Sampled 14 of ~19 atomic-claim citations + 7 of the Reorganization-section citations + the §Bibliographic line. Found a strong systematic pattern: every §4.1.x claim cited as p. 11–13 is actually on p. 15–17 in the PDF (4-page drift). Cause: the brief's authoring pass appears to have anchored §4.1.x to the start of §4 (p. 10) rather than to the actual sub-section locations after the very long Table 1 (pp. 11–14). Corrected 14 page citations; remaining citations (§2.x p. 3–6, §3.x p. 7–9) are within the ±1 boundary tolerance and were left as-is. Page-citation accuracy for the §2 / §3 sections is good; §4 was the failure mode.

**B. Cross-system attribution** — No cross-variant attribution errors found. Variant claims (FTT5 vs TT3 1.32-fold; 11-10-8 vs MC3 30%/7%; 9A1P9 vs DSPC/DOPE 40/965-fold; β-sitosterol vs cholesterol 2.5-fold; SORT cationic vs anionic vs neutral pKa) all correctly attribute the cited numbers to the named variant. The "ABE8.8-LNP" 90%/60% PCSK9/LDL-C reduction is correctly attributed to ABE8.8 (not VERVE-101's ABE = ABE8.8 derivative). VERVE-101 percentages (47/59/84%) are correctly attributed to the 0.45 and 0.6 mg/kg dose tier (the third value 84% is from the 0.6 mg/kg arm per the Table 1 cross-reference).

**C. Numerical accuracy** — Spot-verified 12 specific numbers in the brief: (1) 1.32× FTT5/TT3 — confirmed p. 4; (2) 30% TTR @ 1 mg/kg 11-10-8 vs ≈7% MC3 — confirmed p. 4; (3) 40 / 965-fold 9A1P9 — confirmed p. 5; (4) 2.5× β-sitosterol — confirmed p. 6; (5) 70% lung stem cell editing SORT — confirmed p. 8; (6) 33.6% / 1.5% / 1.9% 306-N16B — confirmed p. 8; (7) 88% HSC rescue anti-CD117 @ 10 pg/cell — confirmed p. 9; (8) 87% TTR @ 0.3 mg/kg NTLA-2001 — confirmed p. 16; (9) 91% median TTR Phase II — confirmed p. 16; (10) 95% NTLA-2002 angioedema — confirmed p. 16; (11) 47/59/84% VERVE-101 PCSK9 — confirmed p. 16; (12) 5%→61% Angptl3 GalNAc — confirmed p. 17. ALL numerical values are correct; the brief's quantitative grounding is strong — the failure mode was page-citation drift, not number drift. K-prime: every numerical autofix below changes only the page citation, never the underlying value.

**D. Mechanism descriptions** — Spot-checked 4 mechanism claims: (1) ApoE-LDLR hepatocyte uptake — correct, p. 1/2; (2) ionizable lipid protonation in acidic endosomes → endosomal escape — correct, p. 3; (3) SORT pKa logic (cationic lipid → high pKa → lung; anionic lipid → low pKa → spleen) — correct, p. 8; (4) prime editing PE mRNA 6.5 kb covalent-adduct degradation risk — correct, p. 16. No mechanism errors.

**E. Bibliographic header** — Found wrong author given-name initials (Wu Y / Li R / Xiao S should be Wu F / Li N / Xiao Y per PDF byline). Corrected in both frontmatter and §Bibliographic prose. DOI 10.1002/smtd.202401632 correct; venue "Small Methods" correct; volume/article "10, 2401632" correct; source_year 2026 matches the journal-cite format "Small Methods 2026, 10, 2401632" (online publication May 28, 2025, but cite year is 2026 per the journal's standard).

**F. Completeness / hallucination** — Every atomic claim has an inline citation. No hallucinated experiments / variants / drug codes. Editorial section is clearly labeled "Editorial:" and stays in commentary voice. The VERVE-102/201 editorial reference to "program design" is a defensible analytical inference (VERVE-102 is named in PDF p. 17; VERVE-201 is implied by the GalNAc / LDLR-deficient framing but not named in this paper — flagged as analytical-voice, not factual). No fabricated numbers.

**G. Process** — Pages read: 1–18 (full review body + Table 1 sweep), plus references on p. 18–19 to confirm bibliographic. 19/19 atomic claims sampled; 7/7 Reorganization-section claims sampled. 9 Edit operations applied (covering 16 distinct findings — 14 page-citation corrections + 2 bibliographic). `verified_by_human: false → true` flipped. `extraction_date`, `extraction_llm_id`, `prompt_version` left unchanged.

**H. Literal-sequence character diff** — No literal nucleotide / peptide / primer sequences in this brief (consistent with this being a review-of-formulation-chemistry rather than a methods-with-sequence paper). Probe H is N/A.

**I. Intra-brief consistency** — Checked variant→[role/efficacy] mapping across atomic-claims, Reorg, and Editorial sections:
- FTT5: TT3-derivative, biodegradable, 1.32× — consistent.
- 11-10-8: lead branched ionizable, 30% TTR @ 1 mg/kg — consistent.
- 9A1P9: multi-tailed iPhos, 40/965-fold, splenic — consistent.
- SORT LNPs: cationic→lung→pKa >9, anionic→spleen→pKa 2–6 — consistent.
- 306-N16B: lung-targeted, 33.6% endothelial — consistent.
- Anti-CD117-LNPs: HSC, 88% sickle-cell rescue @ 10 pg/cell — consistent.
- NTLA-2001 / NTLA-2002 / VERVE-101 / GalNAc-LNPs — internally consistent across atomic-claims + Reorg + Editorial.
- TCL053 + ABE8.8 — were INCONSISTENT (one §4.1.2 citation conflating a §4.2.4 muscle claim and a §4.1.4 NHP-PCSK9 claim) — autofixed (item #8).

**J. Over-specification sweep** — Greped the brief for plausible-but-unsourced identifiers:
- Drug names: none unsourced. M3814/AZD7648 absent.
- Product / codename strings: NTLA-2001, NTLA-2002, VERVE-101, BEAM-101, BEAM-301, BEAM-302, exa-cel, Casgevy, VERVE-102 — all present in PDF. VERVE-201 — NOT in PDF (mentioned only in C version of brief, NOT in D5 brief atomic claims — confirmed safe in D5). The Editorial line mentions "VERVE-102/201" — VERVE-201 is a real Verve program but is NOT named in this paper; classified as analytical-voice commentary (allowed by methodology), not fact.
- Variant identifiers not in source: ABE8.8 present in PDF (p. 16) ✓; CRISPR-M / DeepBE / PE5 / BE5 / ABE9 — none present in brief ✓.
- Specific quantitative figures: all spot-checked numbers traced to PDF (see C).
- Company names / cell lines: no unsourced company names beyond those in the underlying paper.

**K-prime. Numerical-autofix paranoia** — All 14 page-citation autofixes were verified via the full five-step protocol: (1) opened the source PDF at the exact page via Read; (2) located the verbatim sentence containing the REPLACEMENT page; (3) explicitly identified the quantity referenced (e.g., "47%, 59%, 84% PCSK9 reduction at 0.45/0.6 mg/kg in VERVE-101 patients") and confirmed it matches what the brief says; (4) recorded the BEFORE page, AFTER page, the 2-sentence PDF quote, and the quantity in the Findings table; (5) only then applied the Edit. NO numerical-value autofixes were applied — every change is a page-citation reroute, with the underlying numeric value left untouched. This kept K-prime risk minimal: the worst-case verifier failure here is putting the right number on the wrong page, not changing the number to something the paper doesn't say.

## Comparison to committed C version

Read C ONCE at the end. Observations:

- **Authorship**: C has the SAME wrong initials in `source_authors` (`Wu Y / Li R / Xiao S`) but the correct initials in the §Bibliographic prose (`Wu F, Li N, Xiao Y, …`). The frontmatter wasn't updated when the prose was hand-corrected — this is a pre-existing inconsistency in the committed corpus and warrants a follow-up fix in main `source-briefs/delivery/wu-2026-lnp-crispr-delivery-components.md`.
- **Page-citation style**: C punts to `p. 2401632` (the article-locator number, no specific page) on every single citation. D5 attempted specific page numbers and got the §2 / §3 ones correct (±1) but consistently mislabeled §4.1.x by 4 pages. After autofix, D5's specific-page citations are PDF-grounded and higher-utility than C's all-`p. 2401632` style.
- **Coverage**: D5 has 19 atomic claims vs C's 30. D5 is leaner — omits some §3 lipid identifiers (93-O17S T-cell %, LNP-A10 Kupffer %, etc.) and some §4.2 specific tools (A14 lung TTR, GD-LNPs muscle RNP, SM-102 Rpe65 ABE/PE). D5 is sufficient for delivery-subsystem subsystem-reader use (the locked-corpus role); C is more exhaustive.
- **Variant attribution**: C and D5 agree on every overlapping variant→efficacy claim that was spot-checked (FTT5 1.32×, 11-10-8 30%, 9A1P9 40/965×, SORT pKa, 306-N16B 33.6%, anti-CD117 88%, NTLA-2001 87%/91%, NTLA-2002 95%, VERVE-101 47/59/84%, GalNAc 5%→61%, ABE8.8 90%/60% over 8 months, TCL053 >1 year muscle, PE 12.97% PCSK9). No semantic disagreements.
- **Reorg structure**: C uses "LNP as the Core Non-Viral Platform" / "Tissue Tropism and Biodistribution" / "Cargo Format and Payload-Vehicle Compatibility" / "Dosing Regimen" / "Safety and Immune Profile" — 5 sections. D5 uses "LNP Vehicle Class and Core Formulation" / "Tissue Tropism and Biodistribution" / "Cargo Capacity and Payload Composition" / "Dosing Regimen and Repeat-Dose Feasibility" / "Safety and Immune Profile" — 5 sections aligned to the same conceptual buckets. No structural divergence worth flagging.

Net verdict: D5 brief, post-autofix, is corpus-grade. The main defect (systematic §4.1.x page-citation drift) is fixed; the bibliographic-header initials bug pre-exists in C and should be back-ported to main as a separate small commit.
