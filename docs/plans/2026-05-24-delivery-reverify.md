# Stage-5 delivery re-verification — closeout

Date: 2026-05-24
Scope: extending the V3+K-prime + F3 methodology (established by the
strategy-taxonomy reverify; see `docs/plans/2026-05-24-strategy-taxonomy-reverify.md`
and `docs/brief-verification-methodology-v1.md`) to the 8 delivery briefs.

## What shipped

6 of 8 delivery briefs swapped from C → D5 in `source-briefs/delivery/`:

- `hou-2021-lipid-nanoparticles-mrna-delivery.md` (D5; 3 V3 fixes)
- `lummerstorfer-2026-non-viral-crispr-carriers.md` (D5; CLEAN per V3, sub-threshold 55.6 vs 55.9 typo per F3 left alone)
- `pacesa-2024-past-present-future-crispr.md` (D5 delivery version; 6 V3 over-spec removals)
- `raguram-2022-therapeutic-in-vivo-delivery-gene-editing.md` (D5; 5 V3 brand-name removals)
- `wang-2024-aav-delivery-vector-gene-therapy.md` (D5; 6 V3 fixes including substantive ones)
- `wu-2026-lnp-crispr-delivery-components.md` (D5; systematic page-citation correction)

Per-brief verification reports under `verification-reports/`, F3 audit at
`verification-reports/delivery-2026-05-24-f3-audit.md`.

## 2 briefs retained at C (explicit F3 decision)

| paper | reason |
|---|---|
| **banskota-2022-engineered-vlps-in-vivo-delivery** | V3 verifier flipped 2 ng/mL ↔ ng/μL units the WRONG direction (8.7 ng/mL and 4×10¹⁰ eVLPs/mL). F3 caught the regression. C version may have its own residual mL/μL slip (separate operator-decision to manually patch — out of scope for this experiment). |
| **lopez-gordo-2024-aav-serotypes-capsid-variants-tropism** | D5 brief has direction-of-effect inversion on Anc80L65: claims "100-fold liver REDUCTION"; PDF p. 24 unambiguously says 100-fold INCREASE in liver transduction (mice) / 11.9-fold INCREASE (NHP). V3 verifier honestly escalated this; F3 confirmed C is cleaner; flag stays false in scratch. |

These two cases are instructive: V3+K-prime is high-recall but not perfect.
The mL/μL inversions are an exact-direction error class the K-prime quote+
quantity-identify protocol didn't catch (the verifier saw a unit, "fixed"
it without re-quoting the source paragraph carefully). The lopez-gordo
direction-of-effect error was caught by V3 itself (correct escalation)
but Kimi at temp=0.95 still produced the inversion in the first place
— this suggests certain semantic-direction errors are temperature-
independent and need an additional probe focused on
direction-of-effect statements.

## F3 audit aggregate

| metric | value |
|---|---|
| Total V3 actions audited | 34 + 1 escalation |
| KIMI ERROR (V3 correct) | 30.5 |
| V3 over-correction | 1.5 |
| KIMI ERROR but V3 wrong-fix | 2 (both on banskota mL/μL) |
| AMBIGUOUS | 0 |
| V3 missed errors found by F3 | 2 (lopez-gordo Anc80L65 inversion — already escalated; lummerstorfer sub-threshold typo) |

Net precision: ~92% of V3+K-prime actions correct; lower than the D4
strategy-taxonomy round (100%) but still well above V2-baseline (90% with
2 introduced errors). Different error classes on delivery papers
(dose exponents, polarity inversions, AAV variant-specific tropism, lipid
formulation names) appear to challenge the verifier differently than the
strategy-taxonomy variant-list / efficiency-attribution patterns.

## Highlights of V3+K-prime catches

- **wang-2024**: adaptive-immunity polarity inversion (PDF says "no
  anti-transgene response"; brief said "transgene-specific"); AADC dose
  exponent error (1.6×10¹² → 1.6×10¹¹ lower bound); ADVM-022 trial
  conflation (DME phase II misattributed to nAMD); APL-9 target
  misattribution (C1 → C3). These are the kind of clinical-trial-numeric
  errors only V3+K-prime catches.
- **wu-2026**: systematic 4-page citation drift across all §4.1.x atomic
  claims (real locations p. 15–17, brief had p. 11–13) plus wrong
  bibliographic-author initials. Numerical values themselves correct;
  attribution-page mapping was off.
- **raguram-2022**: 5 brand-name removals (NTLA-2001 ×3, Onpattro,
  Intellia/VERVE-101) where brief lifted world-knowledge from outside
  the review's body text.
- **pacesa-2024-delivery**: 6 over-specs lifted from reference-list
  titles rather than body text (SORT, PEG10, "dual AAV in mouse
  brain/liver/heart", "split-intein"). Different over-spec set than the
  strategy-taxonomy version of the same paper had.

## Cost

- Authoring (8 briefs at temp=0.95, concurrency 4): $0.59 / ~1 min wall
- Verification (8 parallel V3+K-prime Opus subagents): ~$10–12 / ~12 min wall
- F3 audit (1 Opus subagent over 8 briefs): ~$13 / ~13 min wall
- **Total: ~$24 of LLM inference for the delivery round**

## Open items (operator decision)

1. **Clinical-pipeline reverify** (16 briefs) — same methodology, expected
   cost ~$48 + 2 hours. Clinical-pipeline papers tend to be primary
   clinical trial reports (Frangoul 2024 / Gillmore 2021 / Locatelli 2024
   / etc.) with dense numerical content (patient counts, dose levels,
   AE rates, hemoglobin trajectories) — expect K-prime to be invoked
   heavily. wang-2024-style polarity-inversion risks are real.

2. **Manual patch on banskota-2022 and lopez-gordo-2024 C versions** —
   the V3 round surfaced potential residuals in C (banskota mL/μL slip
   pattern, possibly other issues) but V3 itself couldn't safely apply
   the fixes. Direct human verification with the PDF is the cleanest
   path. Both briefs are <2000 words; ~15 min each.

3. **Methodology refinement (V4 prompt)** — the 2 V3 mL/μL inversions
   on banskota suggest adding a "unit-direction" sub-probe: when fixing
   a unit, verifier must quote the PDF table caption or sentence where
   the unit appears AND state explicitly which unit is correct,
   preventing the off-by-one-axis inversion. Defer until clinical-pipeline
   round reveals whether this is a systemic issue or banskota-specific.
