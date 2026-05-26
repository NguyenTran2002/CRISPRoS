---
brief: source-briefs/clinical-pipeline/musunuru-2025-k-abe-cps1-baby-kj.md
source_pdf: papers/clinical-pipeline/musunuru-2025-k-abe-cps1-baby-kj.pdf
subsystem: clinical-pipeline
verifier: Opus 4.7 (High effort)
verification_date: '2026-05-23'
outcome: autofixed
findings_count: 2
escalations_count: 0
flag_flipped: true
---

## Summary

Verified the k-abe CPS1 N-of-1 brief against the full 9-page NEJM PDF (Musunuru et al. 2025). Sampled 19 atomic claims plus the reorganization section's mechanism-of-action paragraph and dosing details. Two autofix-class findings: one nucleotide-substitution error (c.2140G→T → c.2140C→T) and one unsupported enrichment ("in CPS1 exon 2") that appears to have been mis-extracted from the Rosa26 mouse cassette diagram in Fig. 2A. Both fixed inline. Zero escalations. `verified_by_human` flipped to `true`.

## Findings

| # | Location | Claim type | Issue | Action | Source ref |
|---|---|---|---|---|---|
| 1 | Atomic claims, bullet 2 | Numerical / nucleotide | Brief said maternal allele variant is `c.2140G→T`; source PDF p. 2237 unambiguously reads `c.2140C→T (p.Glu714Ter)`. | Autofix: replaced `G→T` with `C→T`. | p. 2237 col. 1: "c.2140C→T (p.Glu714Ter, referred to as E714X, on the maternal allele)" |
| 2 | Trial-Status Reorganization, "Mechanism of action" paragraph | Hallucination / enrichment | Brief said the gRNA was designed to correct Q335X "in CPS1 exon 2". The source text on p. 2237 does not specify the CPS1 exon. The "Exon 2" label appears only in Fig. 2A as part of the Rosa26 *mouse* safe-harbor locus diagram (where the cassette is inserted between Rosa26 exons), not as a CPS1 exon designation. | Autofix: removed " in CPS1 exon 2". | p. 2237 col. 1 + Fig. 2A (Rosa26 locus diagram, p. 2238) |

## Escalations

None.

## Spot-verified claims (sample)

A. **Incidence + mortality + transplant context** (p. 2236) — verified. "CPS1 deficiency affects 1 in 1,300,000 persons and has an estimated mortality of 50% in early infancy."

B. **Compound heterozygous variants** (p. 2237) — verified after autofix #1. Paternal c.1003C→T (Q335X), maternal c.2140C→T (E714X). Q335X absent in gnomAD per source.

C. **gRNA position-8 adenine targeting** (p. 2237) — verified. "a gRNA with the target Q335X adenine in the eighth position of its protospacer sequence."

D. **NHP single-dose tox at 1.5 mg/kg + lipid-excipient washout >99.5% by 2 wk** (p. 2237) — verified. "A total RNA dose of 1.5 mg per kilogram of body weight... Two weeks after treatment, plasma levels of lipid excipients had fallen more than 99.5% from the peak levels."

E. **Mouse 42% whole-liver corrective editing + 0.1 mg/kg as initial clinical dose** (Fig. 2B) — verified. PDF text supporting this is on p. 2239 while the cited figure is on p. 2238; this is a ±1 page-boundary citation anchored to the figure page. Per policy, not touched.

F. **EC50 ≈17 ng/ml, EC90 ≈52 ng/ml in HuH-7 (Fig. 2C, p. 2238)** — verified directly off Fig. 2C panel labels.

G. **ONE-seq / CHANGE-seq-BE / modified GUIDE-seq; 21 nominated off-target sites; low-level off-target at intronic ATP7B in HuH-7 only, not in 3 primary hepatocyte lots** (p. 2238/2239) — verified. Cited to Fig. 2D's page (2238); supporting prose is on p. 2239. ±1 page-boundary anchor; not touched.

H. **IND submitted at 6 months, FDA-approved within 1 week** (p. 2239) — verified.

I. **Dosing: day 208 (0.1 mg/kg) → day 230 (0.3 mg/kg, +22 d)** (p. 2240–2241) — verified. 208 + 22 = 230. Reason for second dose: "incomplete biochemical correction in the patient."

J. **Sirolimus + tacrolimus on days 205 and 209; steroid-sparing because corticosteroids can trigger hyperammonemia in CPS1 deficiency** (p. 2240) — verified verbatim.

K. **Glycerol phenylbutyrate 10.1 → 5.0 ml/m²/day** (p. 2241) — verified.

L. **Ammonia median (Fig. 3E) 23 [14–48] / 9 [9–19] / 13 [9–28] μmol/L** (p. 2241) — verified verbatim including IQRs.

M. **Weight 7.14 kg (9th %ile) day 207 → 8.17 kg (26th %ile) day 256; neurologic stable** (p. 2241) — verified.

N. **Liver biopsy deferred** (p. 2241) — verified. "Liver biopsy to assess for corrective CPS1 editing was deferred because it posed an unacceptable risk to the infant."

O. **Mechanism: NGC-ABE8e-V106W = engineered ABE8e variant preferring NGC PAM** (p. 2237) — verified. Source: "an ABE with a preference for NGC protospacer-adjacent motifs, termed NGC-ABE8e-V106W."

## Sampling notes

- Sampling depth: ~19 of the 19 atomic claims read against source; reorganization paragraph cross-checked for the mechanism, dosing, and safety statements.
- N-of-1 patient case checklist (dosing escalation, ammonia levels, dietary protein tolerance, specific patient variant): all four areas spot-verified directly off the corresponding source pages.
- Page-citation accuracy: Two boundary anchors observed (claims E and G citing the figure page rather than the prose page); both within ±1 page tolerance per CLAUDE.md / source-use-policy §4.4 — not touched.
- No issues with the editorial / analytical-voice section; editorial framing (proof-of-concept N-of-1, scalability caveat, partial vs. complete correction interpretation, 7-week follow-up limitation) is clearly distinguished from extracted claims and consistent with the paper's own discussion.
- Acuitas (LNP) / Aldevron (mRNA) / IDT (gRNA) / AmplifyBio (NHP tox) industry partner list spot-checked against the Acknowledgements on p. 2242 — all four present.
- Did not verify Supplementary Appendix figures (S2–S19) directly; brief's references to them follow the cited main-text page locations, which were verified.
