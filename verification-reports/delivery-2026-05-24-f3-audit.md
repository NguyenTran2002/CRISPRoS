---
audit_round: F3-D5_delivery
auditor_model: opus-4-7-high
audit_date: 2026-05-24
v_round_audited: V3+K-prime on D5_delivery (Kimi K2.6 temp=0.95 re-author)
total_v3_actions: 34
escalations_audited: 1
briefs_audited: 8
---

## Headline finding

D5_delivery is a **net improvement** over the prior C-delivery corpus on 6 of 8 briefs, with strong, substantive fixes on wang-2024 (dose-exponent + ADVM-022 conflation + adaptive-immunity polarity inversion + APL-9 molecular-target fix), wu-2026 (systematic page-citation drift + author initials), raguram-2022 (brand-name removals), and pacesa-2024 (world-knowledge import removals). **However, V3 introduced two numerical wrong-fixes on banskota-2022 (systematic mL→μL regression on three unit citations) and missed the headline error on lopez-gordo-2024 (direction-of-effect inversion on Anc80L65 p3G: brief says 100-fold REDUCTION; PDF says 100-fold INCREASE).** Recommend swap D5→corpus for 6 briefs, keep C for 2 (banskota, lopez-gordo).

## Aggregate verdict table

| brief | V3 actions | KIMI ERROR (V3 correct) | V3 over-correction | V3 wrong-fix | AMBIGUOUS | MISSED errors | swap reco |
|---|---:|---:|---:|---:|---:|---:|---|
| banskota-2022 | 4 | 2 | 0 | 2 | 0 | 0 | **C better than D5** |
| hou-2021 | 3 | 3 | 0 | 0 | 0 | 0 | D5 better than C |
| lopez-gordo-2024 | 1 (+1 esc) | 0.5 | 0.5 | 0 | 0 | 1 (critical) | **C better than D5** |
| lummerstorfer-2026 | 0 (CLEAN) | n/a | n/a | n/a | n/a | 1 (minor) | D5 better than C |
| pacesa-2024 | 6 | 6 | 0 | 0 | 0 | 0 | D5 better than C |
| raguram-2022 | 5 | 4 | 1 (dropped 2'F mod) | 0 | 0 | 0 | D5 better than C |
| wang-2024 | 6 | 6 | 0 | 0 | 0 | 0 | D5 better than C |
| wu-2026 | 9 | 9 | 0 | 0 | 0 | 0 | D5 better than C |
| **TOTAL** | **34** | **30.5** | **1.5** | **2** | **0** | **2** | **6 swap / 2 keep C** |

---

## Per-brief findings

### banskota-2022 — 2 V3 wrong-fixes + 2 V3 correct

| # | V3 change | PDF quote | verdict |
|---|---|---|---|
| 1 | "<0.02 ng/mL" → "<0.02 ng/μL"; "8.7 ng/mL" → "8.7 ng/μL" | PDF p.256: "while we detected substantial amounts (8.7 ng/mL) of BE-encoding DNA in cellular lysate from HEK293T cells that were transfected with BE-encoding plasmids" | **V3 WRONG-FIX** (numerical regression — PDF clearly says ng/mL, V3 inverted units) |
| 2 | "v3.4 showing 19.2-fold more (16-fold average...)" → "v2.4 showing 1.8-fold and v3.4 showing 19.2-fold more; the authors describe v4 as an average 16-fold improvement" | PDF p.256: "v2.4, v3.4, and v4 BE-eVLPs contain 1.8-, 19.2-, and 11-fold more BE cargo protein molecules per particle, respectively" | **V3 CORRECT** (expands v2.4 fold + attributes 16-fold avg properly) |
| 3 | "Figure 3F, p. 254" → "Figure 3F, p. 256" | PDF p.256 contains the FuG-B2/Neuro-2a text | **V3 CORRECT** (page drift fix) |
| 4 | "4×10¹⁰ eVLPs/mL" → "4×10¹⁰ eVLPs/μL" | PDF p25 Methods: "BE-eVLPs were normalized to a titer of 4x10¹⁰ eVLPs/mL" | **V3 WRONG-FIX** (numerical regression — same mL→μL inversion) |

**Net**: V3 introduced 2 numerical wrong-fixes that B5 had right. The mL→μL inversion is a systematic Kimi-temp-0.95 regression that K-prime should have caught (PDF unambiguous, quote was available). The expanded fold-fold attribution and FuG-B2 page fix are wins, but the unit inversions are downstream-load-bearing for dose discussions. **Keep C-version.**

### hou-2021 — 3 V3 correct

| # | V3 change | PDF quote | verdict |
|---|---|---|---|
| 1 | RNA-LPX conflation of mRNA-4157 + FixVac → only FixVac is RNA-LPX | PDF Table: "mRNA-4157 Melanoma Personalized neoantigens **i.m.** NCT03897881"; "FixVac Melanoma NY-ESO-1, tyrosinase, MAGE-A3, TPTE **i.v.** NCT02410733". RNA-LPX described as systemic i.v. cancer vaccine = FixVac only | **V3 CORRECT** (B5 incorrectly bundled the i.m. Moderna LNP mRNA-4157 with the i.v. lipoplex RNA-LPX/FixVac platform) |
| 2 | Removed "LNP does not have strict size limit like AAV (~4.7 kb)" | PDF has 0 mentions of AAV, "4.7", or "kb" anywhere | **V3 CORRECT** (B5 imported off-paper world-knowledge AAV comparison; hou is LNP-only) |
| 3 | "HPLC removal of dsRNA" → "chromatographic purification (to remove dsRNA)" | PDF: "mRNA is purified by microbeads-based precipitation or chromatographic methods to remove...double-stranded RNA"; HPLC only in ref 183 | **V3 CORRECT** (more PDF-faithful generic term; HPLC is one chromatographic method) |

### lopez-gordo-2024 — 1 V3 action + 1 V3 escalation (preserved); CRITICAL MISS

**See dedicated section below.** V3's only autofix (HSPG/galactose residue specification) is PARTIALLY correct but has misleading slash notation (N272A/W503A reads as both-in-each-variant; PDF says N272→A produces X1.4, W503→A produces X1.5 — one mutation each). V3 ESCALATED the Anc80L65 direction-of-effect — which is correct, because the error is real and unfixable by surgical edit.

But V3 **left the inverted claim standing** in the brief body, marked verified_by_human: true. That's a process failure: an escalation should NOT flip the flag.

### lummerstorfer-2026 — 0 V3 actions (CLEAN flag); 1 minor missed error

Spot-check of 5 atomic claims:
- "136 active interventional CRISPR clinical trials...36 in vivo" ✓ (matches PDF abstract + §3)
- "October 27, 2025 80-year-old participant died after grade 4 liver transaminases" ✓ (PDF verbatim)
- "VLPs in 4 clinical trials" ✓ (PDF: 8.8% of 36 in vivo ≈ 4 trials)
- "SM-102 (1 protonatable nitrogen) at mildly acidic pH 6 delivered base editing RNPs" ✓ (Hołubowicz et al. 2024 cited; PDF verbatim)
- "C12-200 with 5 nitrogens" ✓ (PDF: "C12-200 (5 protonatable nitrogens)")

**One missed numerical discrepancy**: brief claim 3 says "LNPs are the predominant in vivo delivery method, used in 20 of 36 in vivo CRISPR trials (55.6%)". PDF says **"LNPs, 55.9%"** — the brief computed 20/36=55.555..→55.6% but PDF reports 55.9% (suggesting LNP count may actually be 20.1≈20 trials of a denominator that's slightly different, or the PDF rounded differently). Minor. Brief is otherwise clean.

### pacesa-2024 (delivery brief) — 6 V3 correct

| # | V3 change | PDF support | verdict |
|---|---|---|---|
| 1 | "Dual AAV systems...prime editing in mouse brain, liver, and heart" → "Prime editing has been successfully applied in a variety of organisms and cell types (refs 183–186)" | PDF p.1083 verbatim: "prime editing has been successfully applied in a variety of organisms and cell types.¹⁸³⁻¹⁸⁶" | **V3 CORRECT** (B5 over-specified beyond what refs 183-186 support in this sentence) |
| 2 | "SORT (Selective ORgan Targeting) nanoparticles enable tissue-specific..." → "New LNP formulations have recently been developed to enable tissue-specific targeting..." | PDF p.1089 verbatim: "new LNP formulations have recently been developed to enable tissue-specific targeting...¹⁰⁹" (ref 109 is Cheng SORT paper but pacesa doesn't name it) | **V3 CORRECT** (B5 imported "SORT" world-knowledge name) |
| 3 | "Mammalian retrovirus-like protein PEG10..." → "ancient endogenous retroelement-derived capsids" | PDF p.1089: "based on the engineering of endogenous viral particles is based on ancient viruses encoded in eukaryotic genomes...³³² could potentially permit delivery with reduced immunogenic response" — PDF does not name PEG10 | **V3 CORRECT** (PEG10 was world-knowledge import) |
| 4 | "Newer SORT nanoparticles expand tissue targeting" → "New LNP formulations have recently been developed to enable tissue-specific targeting beyond the liver" | same as #2 | **V3 CORRECT** |
| 5 | "Split-intein or dual-AAV approaches for prime editors have achieved brain, liver, and heart editing in mice" → "Prime editing has been applied across a variety of organisms and cell types (p. 1083, refs 183–186)" | same as #1 | **V3 CORRECT** |
| 6 | eVLPs/PEG10 paragraph rewrite → only eVLPs + endogenous-retroelement-derived-capsid framing | same as #3 (no PEG10 in PDF) | **V3 CORRECT** |

All 6 fixes converge on the same pattern: B5 imported specific identifiers (SORT, PEG10) and over-specified prime-editing applications that are not what the cited refs 183-186 say. Pacesa is a review and Kimi mis-paraphrased generic claims into specifics. V3 surgically reverted to PDF-faithful generic phrasing.

### raguram-2022 — 4 V3 correct + 1 minor over-correction

| # | V3 change | PDF support | verdict |
|---|---|---|---|
| 1 | "NTLA-2001 (LNP-delivered Cas9 mRNA + TTR sgRNA)" → "mRNA LNP approach for in vivo liver editing in patients with hereditary transthyretin amyloidosis" | PDF p.2814 uses only "Gillmore et al., 2021" / "mRNA LNP approach"; never "NTLA-2001" | **V3 CORRECT** (brand-name removal) |
| 2 | "Cynomolgus monkey preclinical data for NTLA-2001" → "Cynomolgus monkey preclinical data for LNP-Cas9-mRNA targeting TTR" | PDF: "preclinical studies in cynomolgus monkeys demonstrated 73% TTR disruption in the liver and...>94% reduction in serum TTR protein...sustained over 12 months (Gillmore et al., 2021)" | **V3 CORRECT** |
| 3 | "(Onpattro) and mRNA vaccines (COVID-19)" → "(Adams et al., 2018) and intramuscular mRNA COVID-19 vaccine delivery (Baden et al., 2021; Polack et al., 2020)" | PDF: "deliver therapeutic siRNAs to hepatocytes (Adams et al., 2018) and via intramuscular administration to deliver mRNA vaccines (Baden et al., 2021; Polack et al., 2020)"; Onpattro only in ref list | **V3 CORRECT** (PDF-faithful first-author refs; Onpattro brand removed) |
| 3b | "2'OMe, 2'F, and phosphorothioate" → "2'O-methylation, phosphorothioate" | PDF: "2'OMe, 2'F, and phosphorothioate linkages" | **V3 OVER-CORRECTION** (dropped 2'F — a real PDF-supported chemical modification) |
| 4 | Table cell "Clinical (ATTR)" → "Clinical (transthyretin amyloidosis)" | PDF uses "hereditary transthyretin amyloidosis" prose; ATTR is informal | **V3 CORRECT / NEUTRAL** |
| 5 | Editorial: NTLA-2001/Intellia/VERVE-101 brand names removed | none of these named in PDF body | **V3 CORRECT** (analytical voice should not import world-knowledge brand names) |
| 6 | Editorial: "dual-AAV (60% Pcsk9, persistent)" → "dual-AAV9 (60% Pcsk9 editing, persistent expression)" | PDF: "Schwank and coworkers used a dual-AAV9 strategy to deliver an ABE targeting Pcsk9 into mice and achieved 60% base editing in the bulk liver" | **V3 CORRECT** (more precise — AAV9 specifically) |

**Net**: 4 clearly correct + 1 minor PDF-faithful refinement + 1 minor loss (dropped 2'F). Substantial improvement; the 2'F drop is a small lossy edit. Swap.

### wang-2024 — 6 V3 correct (high-stakes round)

| # | V3 change | PDF quote | verdict |
|---|---|---|---|
| 1 | "KIAA031L (AAVR)...p. 3" → "KIAA0319L (AAVR)...p. 4" | PDF p.4: "the type I transmembrane protein KIAA0319L, which has been designated as the AAV receptor (AAVR)" | **V3 CORRECT** (B5 had typo missing "9" + wrong page) |
| 2 | ADVM-022 single bullet conflating phase I/II nAMD trial → two distinct trials: NCT04418427 phase II for DME suspended at 6.0×10¹¹ vgs/eye; phase I OPTIC for nAMD reduced anti-VEGF in >80% pts for 92 weeks | PDF p.13: "phase II clinical trial (NCT04418427) using ADVM-022 (AAV.7m8-aflibercept) for treating diabetic macular edema (DME) was suspended due to severe adverse effects...6.0 × 10¹¹ vector genomes (vgs)/eye". Separate: "In a phase I clinical trial (OPTIC), a single intravitreal injection of ADVM-022 reduced the need for supplemental anti-VEGF injection in over 80% of patients for up to 92 weeks" | **V3 CORRECT** (B5 conflated two distinct trials/indications) |
| 3 | "AADC...1.6–2.6×10¹² vgs" → "1.6×10¹¹ (Taiwanese 2012, four children) to 2.6×10¹² vgs (Japanese dose-escalation high cohort)" | PDF: "extended to children with AADCD in 2012 in Taiwan. Four children...received bilateral intraputaminal infusion of rAAV2.AADC at a total dose of 1.6 × 10¹¹ vgs"; later "Seven patients between 4 to 9 years of age were assigned to two dosing cohorts (8.3 × 10¹¹ and 2.6 × 10¹² vgs total dose)" | **V3 CORRECT** (B5 dose-exponent error 10¹¹→10¹² on low end) |
| 4 | "Delandistrogene moxeparvovec...1.4×10¹⁴ vgs/kg; approved 2023" → "rAAV.rh74.MHCK7.micro-dystrophin (delandistrogene moxeparvovec) i.v. at 2.0×10¹⁴ vgs/kg in four-patient trial...41-patient phase III (NCT03769116); FDA-approved 2023" | PDF: "i.v. infusion of 2.0 × 10¹⁴ vgs/kg rAAV.rh74.micro-dystrophin in four patients with a mean age of 4.8 years.³³⁴...randomized, double-blinded, placebo-controlled clinical trial (NCT03769116, delandistrogene moxeparvovec) involving 41 patients was just completed. Notably, this therapy obtained FDA approval in 2023.³¹⁹" | **V3 CORRECT** (dose 1.4→2.0×10¹⁴; trial population breakdown) |
| 5 | "DRG toxicity in NHPs at high i.v. doses, dose-dependent, T cell-mediated; transgene-specific T cells observed in hemophilia B with AAV2-FIX" → "DRG toxicity in NHP/rodent/piglet models at high i.v. doses, dose-dependent, CD8+ T cell-influx-mediated and unaffected by steroids; one hemophilia B patient at 2.0×10¹² vgs/kg AAV2-FIX displayed an anti-AAV2-capsid T cell response (no anti-transgene response)" | PDF: "NHP, rodent, and piglet models have displayed a high incidence of DRG lesions...severe DRG toxicity is associated with the influx of CD8+ T cells and is unaffected by steroids"; "One hemophilia B patient receiving 2.0 × 10¹² vgs/kg AAV2-FIX displayed no anti-transgene T cell response but demonstrated an anti-AAV2 capsid T cell response" | **V3 CORRECT — POLARITY INVERSION FIX** (B5 had inverted: PDF says NO anti-transgene response; B5 said anti-transgene response observed) |
| 6 | "C1 inhibitor APL-9 and eculizumab" → "complement-suppression panel includes C5-blocking eculizumab, C3-inhibiting peptide APL-9, and naturally occurring C1 esterase inhibitor (C1-inh)" | PDF main text: "C5-blocking monoclonal antibody eculizumab. C3-inhibiting peptide APL-9 and a naturally occurring serum protein C1 esterase inhibitor (C1-inh)" | **V3 CORRECT — MOLECULAR-TARGET FIX** (B5 mis-attributed APL-9 as C1 inhibitor; PDF main text says C3 inhibitor) |

All 6 wang-2024 fixes are substantive and correct. The polarity inversion (#5) and molecular-target (#6) are the kind of errors that would propagate downstream into therapy reasoning. Strong V3 round.

### wu-2026 — 9 V3 correct

| # | V3 change | PDF support | verdict |
|---|---|---|---|
| 1-3 | Authors: Wu Y/Li R/Xiao S → Wu F/Li N/Xiao Y (3 corrections, both in frontmatter and bibliographic line) | PDF title page: "Fan Wu, Nei Li, Yudian Xiao, Rohan Palanki..." | **V3 CORRECT** (frontmatter + bibliographic) |
| 4-9 | Six page-citation drift corrections: NTLA-2001/-2002/VERVE-101 facts moved from p.12-13 → p.16; GalNAc-Angptl3 from p.13 → p.17; mRNA cargo from p.11-12 → p.16; m1Ψ from p.12 → p.16; RNP solutions from p.11 → p.15; TCL053 from p.12 → p.18 (§4.2.4) | PDF p.16 §4.1.4 contains all NTLA-2001 (87%/91%), NTLA-2002 (95%), VERVE-101 (47%/59%/84%) facts as narrative; PDF p.17 has GalNAc-Angptl3 (5%→61% in LDLR-deficient NHPs); PDF p.18 §4.2.4 has TCL053 muscle editing >1 year (Kenjo et al.) | **V3 CORRECT** (systematic ~4-page upward drift in B5; original Kimi anchored to Table summary pages instead of narrative discussion pages) |

All 9 fixes correct. Author-name typo (which is the kind of error that breaks bibliographic discovery downstream) + 6 PDF page-citation corrections. Strong V3 round.

---

## Lopez-Gordo-2024 escalation — independent verdict

The user flagged this as critical: V2 (prior verifier in some earlier round, per user) claimed the brief contains a direction-of-effect inversion on Anc80L65 — claiming the PDF shows the p3G mutation produces a 100-fold INCREASE in liver transduction, not a 100-fold REDUCTION as the brief states. V2 recommended C-version stay.

**Independent verdict: V2 IS CORRECT. The error is real and unfixed in D5.**

The brief (both B5 and D5) states verbatim:
> "Anc80L65 with p3G mutation shows 100-fold liver reduction in mice and 11.9-fold in NHP."

The PDF (lopez-gordo-2024, PDF p.24, §"Anc80L65 and derivatives") says verbatim:

> "The authors performed a multiparametric screen, which they named AAVSeq, in mice and cynomolgus macaques and identified AA266 within Anc80 as a toggle for liver transduction (**glycine enabling a 100-fold increase in mice or an 11.9-fold increase in NHP**, compared to alanine). Interestingly, p3G (glycine in that position) demonstrated a shorter persistence in the serum and a lower tropism for skeletal muscle in NHP but a longer persistence in the serum in mice and lower vector genomes in the spleen in both species."

The PDF unambiguously says **p3G (glycine at AA266) enables a 100-fold INCREASE in liver transduction in mice and 11.9-fold INCREASE in NHP** (relative to alanine at that position). It is a liver-targeting (not liver-detargeting) mutation in Anc80.

The brief's surrounding paragraph is about hepatic DE-TARGETING strategies, so Kimi appears to have mentally flipped the directionality to fit the paragraph theme. This is a classic context-coercion hallucination.

The 100-fold REDUCTION number IS in the PDF, but it belongs to a DIFFERENT variant — AAV9-GA and AAV9-GAST, where the de-targeting residue was transferred FROM Anc80 INTO an AAV9 capsid (which then yielded "100-fold liver de-targeting in mice after IV delivery compared to AAV9"). PDF p.24 verbatim:

> "When the liver de-targeting residue was engineered into an AAV9 capsid (AAV9-GA and AAV9-GAST), it yielded 100-fold liver de-targeting in mice after IV delivery compared to AAV9"

So the 100-fold number was correctly read, but attributed to the wrong capsid (Anc80L65 vs AAV9-GA/GAST). This is a **B (cross-attribution)** + direction-of-effect inversion error.

**V3's escalation was the right call** (a surgical fix would require either deleting the Anc80L65 mention entirely or rewriting >1 sentence). However V3 then flipped `verified_by_human: true` despite the escalation, which is a process violation per the methodology — escalations should preserve `false`.

**Recommendation**: Keep C-version. The C version of lopez-gordo-2024 (in `source-briefs/delivery/`) does NOT mention Anc80L65 with the inverted directionality (only AAV.CAP-B10 with "50-fold decreased liver tropism vs PHP.eB and >100-fold vs AAV9"), so it doesn't carry this error. Alternative: re-author lopez-gordo-2024 specifically (rather than relying on D5_delivery for this brief).

**Note on V3's actual autofix** (HSPG/galactose residue specification): The change from "AAV2-8G9" (which isn't actually a PDF variant name — AAV2G9 and AAV2i8G9 are the real ones) to "AAV2 residues R484/R487/K532/R585/R588" is partially correct. PDF p.12 names exactly those 5 heparin-binding residues. But PDF says the residues are used for "peptide insertion primarily at AA587-588, whilst also disrupting HSPG engagement" — i.e., they are insertion sites, not point mutations. The phrasing "Direct mutations disrupting HSPG binding (e.g., AAV2 residues R484/R487/K532/R585/R588)" is mildly misleading. The "(N272A/W503A)" notation for AAV9-X1.4/5 is also misleading: PDF p.15 says "the mutation of N272 OR W503 to alanine to disrupt galactose binding resulted in two CNS endothelial variants (AAV9-X1.4 and AAV9-X1.5, respectively)" — i.e., each variant carries ONE alanine substitution, not both. V3's slash notation reads as both-in-each. Minor framing issue, no factual harm.

---

## Aggregate process notes

**K-prime failures in V3**: 2 banskota mL→μL inversions are K-prime violations (PDF unambiguous, quote available, brief value AND PDF value clearly referred to the same quantity — yet V3 inverted units). This is the failure pattern K-prime is designed to prevent: "I remember the brief saying X, the right value must be Y, autofix." For mL/μL the verifier likely scanned and pattern-matched on a different paper's μL convention without re-quoting.

**Process violation**: V3 lopez-gordo escalation flipped `verified_by_human: true` despite the escalation. Per methodology §"Autofix rules": "Leave false if any ESCALATED."

**Strong V3 wins**: wang-2024 polarity inversion (anti-transgene vs anti-capsid), wang-2024 molecular-target (APL-9 C1→C3), wang-2024 dose exponents, wu-2026 systematic page drift, pacesa world-knowledge removals, raguram brand-name removals. These are exactly the error classes the methodology targets.

**False negatives** (errors V3 missed): lopez-gordo-2024 Anc80L65 direction-of-effect (V3 did escalate but kept brief-as-is with verified flag flipped); lummerstorfer 55.6% vs PDF 55.9% (minor — possibly a brief-computed value).

**Net assessment**: 30.5/34 of V3 actions correct (89.7%), 2 wrong-fixes (5.9%), 1.5 over-corrections (4.4%), 2 missed errors (~6% miss rate on 34-action workload). This is broadly in line with prior V3+K-prime rounds. The temp=0.95 re-authoring delivers a corpus that is mostly cleaner than C, but the banskota mL→μL regression class shows K-prime needs reinforcement on unit-of-measure changes specifically.

## Per-brief swap recommendation

| brief | recommendation | reason |
|---|---|---|
| banskota-2022 | **C better than D5** | V3 introduced 2 numerical wrong-fixes (mL→μL inversions on 3 PDF-verbatim citations); page-fix and v2.4 fold expansion don't outweigh the unit regressions |
| hou-2021 | D5 better than C | 3 clean fixes (RNA-LPX conflation, off-paper AAV size limit, generic chromatographic vs HPLC) |
| lopez-gordo-2024 | **C better than D5** | D5 retains the headline Anc80L65 direction-of-effect inversion AND incorrectly carries verified_by_human: true after escalation; C does not carry this error |
| lummerstorfer-2026 | D5 either / D5 fine | CLEAN flag holds; one minor 55.6 vs 55.9 numerical miss is below the swap threshold |
| pacesa-2024 | D5 better than C | 6 clean world-knowledge import removals (SORT name, PEG10 name, over-specified dual-AAV prime editing applications) |
| raguram-2022 | D5 better than C | 5 substantive brand-name + bibliographic-faithfulness fixes; 1 minor 2'F drop in modification list |
| wang-2024 | D5 better than C | 6 high-stakes fixes including 2 polarity/molecular-target inversions (anti-transgene vs anti-capsid; APL-9 C1 vs C3) and 2 dose-exponent fixes |
| wu-2026 | D5 better than C | Author surname initials + 6 systematic page-citation corrections from Table-anchored to narrative-anchored |
