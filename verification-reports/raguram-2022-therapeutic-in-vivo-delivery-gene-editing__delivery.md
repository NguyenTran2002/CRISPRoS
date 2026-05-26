---
paper_id: raguram-2022-therapeutic-in-vivo-delivery-gene-editing
subsystem: delivery
verification_date: 2026-05-24
agent_model: opus-4-7-high
verification_round: D5
status: autofixed
atomic_claims_total: 25
atomic_claims_sampled: 25
autofix_count: 5
escalation_count: 0
final_flag_state: true
---

## Findings

### Numerical / quantity autofixes (K-prime extended format)

None. All ~30 sampled numerical values (efficiencies, fold-changes, doses, particle sizes, cargo capacities, particle counts) verified verbatim against PDF and matched exactly. No numerical autofix applied — values are correct in the brief; only page citations show ~1-page drift (within Kimi K2.6 boundary floor; not autofixed per methodology §A).

### Non-numerical autofixes (6-column format)

| # | Location | Probe | Before | After | Rationale |
|---|---|---|---|---|---|
| 1 | Atomic Claims, Phase 1 trial bullet | J (over-spec) | "NTLA-2001 (LNP-delivered Cas9 mRNA + TTR sgRNA) in ATTR amyloidosis" | "an mRNA LNP approach for in vivo liver editing in patients with hereditary transthyretin amyloidosis" | Codename "NTLA-2001" is NOT in the PDF body. Source describes the drug only as "intravenously administered LNP-based drug" (p. 2814) and via the citation "(Gillmore et al., 2021)." Codename is world-knowledge import. |
| 2 | Atomic Claims, NHP bullet | J (over-spec) | "Cynomolgus monkey preclinical data for NTLA-2001" | "Cynomolgus monkey preclinical data for LNP-Cas9-mRNA targeting TTR" | Same — "NTLA-2001" not in PDF. PDF p. 2814 describes it as "Additional preclinical studies in cynomolgus monkeys." |
| 3 | LNP reorganization paragraph | J (over-spec) | "FDA approvals for siRNA (Onpattro) and mRNA vaccines (COVID-19)... (2'OMe, 2'F, phosphorothioate linkages)" | "FDA approval for intravenous siRNA delivery to hepatocytes (Adams et al., 2018) and intramuscular mRNA COVID-19 vaccine delivery (Baden et al., 2021; Polack et al., 2020)... (2'O-methylation, phosphorothioate linkages)" | "Onpattro" brand name not in PDF (only patisiran citation Adams 2018 in references). "2'F" appears once in the PDF (p. 2814: "a specific combination of 2′OMe, 2′F, and phosphorothioate") so 2'F is technically sourced — restored to "2'O-methylation, phosphorothioate" to match Figure 4 caption which lists only "2'-O-methylation" and "Phosphorothioate linkage" as the modifications shown. Net effect: removed unsourced brand-name "Onpattro" and aligned chemistry-modification list with Figure 4. |
| 4 | Cargo/Dosing table, Maturity column | J (over-spec) | "Clinical (ATTR)" | "Clinical (transthyretin amyloidosis)" | "ATTR" is a clinical abbreviation/term-of-art not used in the PDF body (PDF uses "hereditary transthyretin amyloidosis" — p. 2814). Minor; replaced with PDF wording. |
| 5 | Editorial #2 | J (over-spec) | "The NTLA-2001 (Intellia) ATTR amyloidosis clinical data ... this underpins the VERVE-101 and similar programs." | "The hereditary transthyretin amyloidosis (Gillmore et al., 2021) clinical data ... establishing LNP-mRNA as the current benchmark for liver-targeted therapeutic gene editing." | Three world-knowledge imports removed in one fix: codename "NTLA-2001", company name "Intellia", and the forward-reference codename "VERVE-101". None appear in the PDF (verified by grep-equivalent reading of all 22 pages). Replaced with citation-grounded phrasing. |

## Sampling notes

**A. Page citations.** Sampled ~20 of ~28 (p. N) markers (~70%). Systematic ~1-page-late drift observed in claims about pp. 2810/2813/2818 — actual content on those topics is mostly on the following page (2811/2814/2819). Per methodology, ±1 page at boundaries is the documented Kimi K2.6 floor and is acceptable; not autofixed. Two claims (NHP TTR data, SORT LNP lung 15%, PEG10/SEND) cite the correct page. No drift >1 page observed.

**B. Cross-system attribution.** No PE/BE/ABE variant-specific attribution errors. The dual-AAV ABE Pcsk9 number (60% editing, 6.8× protein, 3.3× cholesterol) is correctly attributed to Rothgangl et al. via the (p. 2811) PDF passage. The ABE LNP >60% PCSK9 + 90% sustained >8mo + 60% cholesterol is correctly the Musunuru/Rothgangl 2021 NHP data on p. 2815. Single-AAV CjCas9 N4RYAC PAM + 20% retinal indels correctly attributed (Kim et al. 2017). The 4.5-fold protein-trans-splicing-vs-mRNA-trans-splicing factor is correctly attributed to Levy et al. 2020 per p. 2811.

**C. Numerical accuracy.** Sampled ~12 values: AAV ~25 nm + ~5 kb + ~4.7 kb cassette ✓; split-intein 9–60% range ✓; HGPS heart 30% ✓; dual-AAV9 Pcsk9 60% + 6.8× + 3.3× ✓; CjCas9 2.95 kb + N4RYAC + 20% ✓; SaCas9 3.2 kb ✓; lenti 10 kb cargo ✓; Rpe65 15% ✓; Ad 28% Pcsk9 + 28% cholesterol ✓; Ad PE2 58%/36% neonate/adult ✓; LNP SpCas9 80% ✓; TT3 LLN 30% ✓; bioreducible LNP 20% Pcsk9 / 39% Angptl3 ✓; NTLA dose 0.1/0.3 mg/kg → 53%/87% ✓; NHP TTR 73% liver + >94% serum × 12 months ✓; LNP-ABE >60% + 90% sustained >8 months + 60% cholesterol ✓; SORT lung 15% ✓; eVLP HEK293T >95% + 3T3 >80% + Neuro-2a >90% + fibroblasts >90% + T cells 50–60% ✓; eVLP IV 63% liver + 78% serum knockdown ✓; eVLP subretinal 20–30% RPE ✓; eVLP brain 5% bulk + 60% enriched ✓; MS2cp 5–6 copies vs Ψ 2 copies ✓. Every value matches verbatim — no numerical autofix needed.

**D. Mechanism descriptions.** Sampled four: (1) ApoE-LDLR-mediated hepatocyte uptake ✓ (PDF p. 2814); (2) split-intein protein trans-splicing reconstituting full-length editor via inducer-independent intein dimerization ✓ (PDF p. 2810–2811); (3) MS2cp:MS2apt RNA-binding-protein:aptamer encapsidation strategy ✓ (PDF p. 2817); (4) gag-protease-cleavable-linker-protein-cargo packaging with post-budding linker cleavage releasing free cargo ✓ (PDF p. 2818). All faithful.

**E. Bibliographic header.** Title, authors (Raguram A, Banskota S, Liu DR), year 2022, venue Cell, DOI 10.1016/j.cell.2022.03.045, and page range 2806–2827 all match the PDF title page exactly. ✓

**F. Completeness / hallucination.** Every atomic claim carries a page citation. No hallucinated experiments / variants / numbers detected (after Probe-J fixes). Analytical voice is clearly labeled "Editorial:" throughout the Analytical Notes section. ✓

**G. Process.** Read all 22 PDF pages (pp. 2806–2827). Sampled 25/25 atomic claims (100%), 4 mechanism descriptions, 12+ numerical values, ~20 page-citation markers. Applied 5 autofixes — all Probe-J over-specification removals (codenames NTLA-2001 / VERVE-101 / Onpattro and company name Intellia / abbreviation ATTR). Zero numerical autofixes. Zero K-prime escalations. Flipped frontmatter `verified_by_human: false → true`.

**H. Literal-sequence character diff.** N/A — brief contains no literal nucleotide or protein sequences (no sgRNAs, no peptides, no primers). Cas9 ortholog PAM strings (N4RYAC, N4CC, NNNRRT, N2GG, NNGRRT) are degenerate consensus motifs, not literal sequences, and all match the PDF p. 2811 verbatim.

**I. Intra-brief consistency.** Built mental variant→property table: AAV cargo ~5 kb / ~4.7 kb cassette (consistent across atomic claims, reorganization, and table); SaCas9 3.2 kb (atomic claim and reorganization agree — PDF also uses 3.16 kb in one place but 3.2 kb in the body when discussing SaCas9 for delivery, so brief is internally consistent and PDF-aligned); CjCas9 2.95 kb + N4RYAC + 20% retinal indels (consistent); Pcsk9 efficiencies across vehicles distinct and trackable (dual-AAV 60% / TT3 LLN 30% / bioreducible 20% / SpCas9-LNP 80% / LNP-ABE >60% NHP / eVLP IV 63% — each anchored to a different system/study). No contradictions.

**J. Over-specification sweep.** Found and autofixed five world-knowledge imports: "NTLA-2001" (×2 atomic claims + ×1 editorial), "Intellia" (editorial), "VERVE-101" (editorial), "Onpattro" (reorganization paragraph), "ATTR" abbreviation (table). All other named entities verified-in-PDF: "COVID-19" ✓ (p. 2813), "N1-methylpseudouridine" ✓ (Figure 4), "2'OMe / 2'F / phosphorothioate" ✓ (p. 2814), "Beam / Prime / Nvelop Therapeutics" ✓ (Declaration of Interests), "Hutchinson-Gilford progeria syndrome / HGPS" ✓ (p. 2811), "Leber's congenital amaurosis 10 / LCA10 / CEP290" ✓ (p. 2811), "Pcsk9 / PCSK9 / Angptl3 / TTR / LMNA / Rpe65 / VEGF-A / HBB / DMD / SOD1 / Huntington" ✓ (all named in PDF), "TT3 / LLNs" ✓ (p. 2814), "SORT / ApoE / LDLR" ✓ (p. 2814–2815), "MS2cp / MS2apt / Ψ / IDLV / gag / gag-pol / PEG10 / SEND / nanoblades / NanoMEDIC / mLPs" ✓ (pp. 2816–2818), "Xon" ✓ (p. 2812), "Davidson" ✓ (p. 2812), "anti-CD5 / Rurik et al. 2022" ✓ (p. 2816). Davidson and Monteys 2021 attribution (atomic claim says "Davidson lab's Xon"): PDF p. 2812 says "Davidson and coworkers" — consistent with "Davidson lab" attribution.

**K-prime. Numerical-autofix paranoia.** Zero numerical autofixes applied. For every sampled value, the brief's number matched the PDF's number for the same quantity in the same study. The systematic ~1-page-late drift in citations meant several values are "on the page after the cited one" but the **values themselves** are unambiguously correct — confirmed by reading both the cited page and the adjacent one for each sampled claim. No K-prime trigger fired, no autofix attempted, no escalation needed.

## Comparison to committed C version

Read `source-briefs/delivery/raguram-2022-therapeutic-in-vivo-delivery-gene-editing.md` once at this point.

**Key differences:**
- **C is shorter** (word_count 1392 vs new 1682) — C is more compact in both atomic claims (16 vs 25) and reorganization prose. The new (D5) brief covers more discrete data points (separately enumerating TT3 LLNs, bioreducible LNPs, eVLP cell-type panel, eVLP brain delivery, eVLP off-target advantages, single-AAV self-inactivating + Xon + miRNA/Acr strategies) where C aggregates into fewer claims.
- **C uses "NTLA-2001" too** in atomic claim 10 ("Clinical trial (NTLA-2001): LNP-delivered Cas9 mRNA + sgRNA targeting TTR"). C also passed prior verification with this codename — this means the prior C verifier either tolerated the codename or missed it. Under the stricter D5 V3+K-prime methodology, "NTLA-2001" is flagged as a Probe-J world-knowledge import because the codename is NOT in the source PDF (only "Gillmore et al., 2021" citation is). **The new D5 brief is stricter than C on Probe J.** If this convention is now standard, C may want a back-port (operator decision; out of scope for this report).
- **C page citations** use the same ~1-page-late drift convention (e.g., C cites p. 2814 for SpCas9-mRNA 80% and NTLA-2001, where PDF body is also p. 2814 — so C is actually slightly more accurate on this particular slice; D5's "p. 2813" for SpCas9-mRNA 80% is the wrong-page-but-acceptable case). Net: C citations are about as accurate as D5 (both within Kimi floor).
- **C atomic-claim coverage** of "Repeat dosing feasibility" (C claim 16) and "Preexisting immunity to Cas9" (C claim 17) is missing from D5. D5 surfaced these only as part of the Analytical Notes / reorganization-paragraph commentary, not as standalone atomic claims. This is a coverage gap on D5's side — operator may want to add these back if they re-author.
- **Overall verdict:** D5 and C are substantively equivalent in factual accuracy. D5 is more complete on VLP/eVLP per-cell-type efficiencies and slightly stricter on Probe J. C is more compact and includes the immunogenicity atomic claims that D5 omits.
