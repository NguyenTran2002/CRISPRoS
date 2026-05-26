---
brief: source-briefs/clinical-pipeline/gupta-2026-risto-cel-base-editing-hbg-scd.md
source_pdf: papers/clinical-pipeline/gupta-2026-risto-cel-base-editing-hbg-scd.pdf
subsystem: clinical-pipeline
verifier_model: claude-opus-4-7
verifier_effort: high
verification_date: 2026-05-23
prompt_version_verified: v3.1
outcome: autofixed
autofix_count: 1
escalation_count: 0
flag_flipped_to_verified: true
---

## Findings

| # | Location in brief | Claim (verbatim or paraphrased) | Source check (page) | Class | Action |
|---|---|---|---|---|---|
| 1 | Line 72 (Mechanism reorg) | "avoids p53 activation and prevents insertions, deletions, or gene rearrangements" | p. 1825: "avoids insertions or gene rearrangements, and prevents p53 activation by precluding the formation of double-strand breaks" — paper explicitly does NOT claim "deletions" are prevented (the HBG2 4.92-kb deletion is in fact an on-target nickase-driven structural variant the paper monitors) | Hallucination / enrichment (cat. 5) | AUTOFIX — rewrote to mirror source: "avoids insertions or gene rearrangements and prevents p53 activation by precluding the formation of double-strand breaks" |

## Escalations

None.

## Sampling Notes

Sampled 23 atomic claims across all sections (target: 8–12 min; sampled high due to base-editing trial sensitivity on deaminase + cohort %s):

**Trial identity / design (verified, all ✓):**
- NCT05456880 BEACON (p. 1824) ✓
- Phase 1–2 single-group open-label (p. 1827) ✓
- Enrollment cascade 54 → 50 → 39 → 31 (30 adults, 1 adolescent), cutoff Aug 6 2025 (p. 1828) ✓
- Age 12–35 yr (p. 1827) ✓
- Genotype βS/βS=28 (90%), βS/β0=1, βS/β+=2 (Table 1 p. 1829) ✓
- ≥4 sVOCs in 2 yr before consent (p. 1827) ✓
- Exclusions: HLA-matched sibling donor; overt stroke (p. 1827) ✓
- Busulfan AUC target 80 (68–92) hr·mg/L (p. 1827) ✓
- Min dose 3.0×10^6 CD34+/kg; median infused 6.2×10^6 (3.2–23.4) (p. 1828 + Table 2 p. 1830) ✓
- Manufacturing times 2.9 mo & 4.5 mo (p. 1828–1829) ✓ (±1 page acceptable per CLAUDE.md)
- Plerixafor mobilization, median 1 cycle, 3 days (p. 1828) ✓

**Engraftment / safety (verified, all ✓):**
- Neutrophil engraftment median 17.5 d (12–30), platelet 19 d (11–53), severe neutropenia 7 d (1–17), last RBC tx 14 d (1–26), follow-up 6.6±5.1 mo (Table 2 p. 1830) ✓
- 31 had ≥1 AE; 27 (87%) grade ≥3; 12 (39%) SAE; no engraftment failure or cancer (p. 1829) ✓
- One death IPS, busulfan-related, prior e-cigarette use (p. 1829–1830) ✓
- 3/31 (10%) AEs related to risto-cel; specific event list verified (Table 3 footnote p. 1831) ✓
- Most common AEs: stomatitis 24 (77%), febrile neutropenia 22 (71%), three at 32% (Table 3 p. 1831) ✓

**Editing / efficacy (verified, all ✓ — critical for base-editing brief):**
- PB editing 67.6±8.8% (n=22) at 3 mo; 67.4±7.9% (n=13) at 6 mo; 72.8±3.2% (n=5) at 12 mo (p. 1830) ✓
- BM editing 76.8% (n=4) at 12 mo (p. 1830) ✓
- HBG2 4.92-kb deletion 1.4±1.5% blood / 1.8±0.5% BM (p. 1830) ✓
- Total Hb 9.2 → 12.2 (m1, n=27) → 15.5 g/dL (m6, n=13) (p. 1830) ✓
- HbF/(HbF+HbS) >60%, HbS <40% by m1 (p. 1830–1831) ✓
- F cells 99.3±0.8% at m6; HbF/F cell 20.6±1.7 pg (range 18.0–23.9) (p. 1831 + Fig. 2 p. 1832) ✓
- EPO 83.0 → 27.2 → 16.1 mIU/mL (p. 1830) ✓
- Zero investigator-reported sVOCs after engraftment in all 31 (Fig. 3 p. 1833 + p. 1831 text) ✓
- No off-target edits in clinical samples; 2 noncoding sites in nonclinical (p. 1830) ✓

**Mechanism / cross-system attribution (1 finding):**
- ABE = Cas9 nickase + deaminase: confirmed (Fig. 1 p. 1826; p. 1825). Direction A→G via deamination + nick of opposite strand (Fig. 1). ✓
- Targets BCL11A binding site in HBG1/HBG2 promoters, does NOT alter BCL11A expression: confirmed p. 1825. ✓
- Preserves BCL11A roles in erythroid differentiation & lymphoid lineages: confirmed p. 1825. ✓
- Disambiguation from CRISPR-Cas12a Frangoul 2026 papers (refs 13, 14): confirmed p. 1834–1835 reference list. ✓
- **"prevents insertions, deletions, or gene rearrangements" → SOURCE SAYS only "insertions or gene rearrangements"** — autofixed (see Finding 1). The paper actually documents an on-target deletion event (4.92-kb HBG2 deletion at ~1.4–1.8% allele frequency) created by nickase activity on both HBG promoters, so claiming "prevents deletions" is doubly wrong.

**Page-citation spot checks:** All sampled (p. 1824, 1825, 1827, 1828, 1829, 1830, 1831, 1832, 1833, Table 2, Table 3, Fig. 2, Fig. 3) anchor to the correct printed-page number where the sentence sits, or within the ±1 boundary tolerance (e.g., line 40 manufacturing time anchored to 1829 when text bridges 1828→1829). No >1-page errors detected.

**Quote/enrichment audit:** Apart from Finding 1, no hallucinated content, no smuggled-in numbers, no cross-paper data leakage. Editorial notes are appropriately scoped.

**Flag-flip rationale:** Single finding was autofix-class (cat. 5 hallucination, source unambiguous), applied inline, zero escalations. `verified_by_human` flipped to `true`.
