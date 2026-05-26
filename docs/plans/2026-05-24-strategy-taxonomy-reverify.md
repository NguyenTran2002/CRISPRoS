# Stage-5 strategy-taxonomy re-verification — closeout

Date: 2026-05-24
Scope: temperature-sweep + verifier-prompt-iteration experiment that produced
a measurably-improved version of the 5 strategy-taxonomy briefs and
established the methodology going forward.

## What shipped

1. **5 strategy-taxonomy briefs replaced in `source-briefs/strategy-taxonomy/`**
   with the D4-round versions (Kimi K2.6 temp=0.95 + V3+K-prime verifier +
   F3 independent audit). Per-brief verification reports committed to
   `verification-reports/` alongside the F3 audit report.

2. **`scripts/author_brief.py`** default `--temperature` changed from
   `kimi_params.TEMPERATURE` (1.0) to a new `DEFAULT_AUTHOR_TEMPERATURE = 0.95`.
   Comments explain the empirical basis. Stage 5 runtime/inference still
   uses `kimi_params.TEMPERATURE = 1.0` per Kimi's benchmark intent — the
   two task types have different optima.

3. **`docs/brief-verification-methodology-v1.md`** documents the V3+K-prime
   verifier prompt verbatim + the F3 audit protocol. This is the methodology
   a human operator dispatches for any future re-author / re-verification.

## The experiment

4 author rounds (B1–B4, varying Kimi K2.6 sampling temperature) × 5 verifier
rounds (D1, D2, D21, D3, D4, evolving the verifier subagent prompt) with
2 independent F3 audits (on D2 and D4):

| round | author temp | verifier prompt | total fixes | esc | V-introduced (F3) | V-missed (F3) | clean briefs |
|---|---|---|---|---|---|---|---|
| D1 | B1=1.0 | V1 basic (A–G) | 14 | 1 | 0 | 3 | 0 |
| D2 | B2=0.9 | V2 (+H/I/J probes) | 20 | 0 | **2** | 1 | 0 |
| D21 | B2=0.9 | V2+K (numerical guardrail) | 15 | 0 | 0 | unknown | 1 |
| D3 | B3=0.8 | V2+K | 17 | 0 | 1 (caught + reverted) | unknown | 0 |
| **D4** | **B4=0.95** | **V3+K-prime (quote+quantity-id)** | **13** | **0** | **0** ✓ | **0** ✓ | **2** |

## Findings

### Author side (Kimi K2.6 temperature)

- **temp=0.0 (A)**: no fabrications, but pathological over-fragmentation on
  review papers (anzalone-2020 ballooned to 48 atomic claims as templated
  single-fact bullets). Narrow page anchoring (4 unique pages on komor-2016).
- **temp=1.0 (B1)**: full benchmark sampling. Introduces three error classes:
  (a) literal-sequence transcription typos (newby-2021 had 2 sgRNAs with
  single-nt drift), (b) intra-brief consistency drift (komor-2016 BE3 prose
  said "H840A" while parenthetical correctly said "A840H" — opposite
  mutations), (c) over-specification with world-knowledge identifiers
  (pacesa-2024 imported M3814, CTX001, PE5, "~90% PCSK9", "ABE8e" as named
  programs — none verbatim in the review).
- **temp=0.9 (B2)**: eliminates literal-sequence + intra-consistency errors;
  reduces over-specification but doesn't eliminate it.
- **temp=0.8 (B3)**: similar to 0.9 but starts re-introducing
  over-enumeration (anzalone-2020 ballooned to 59 atomic claims).
- **temp=0.95 (B4)**: empirically-best. Avoids all three temp=1.0 error
  classes; broader page coverage than any other round (mean 11 unique pages
  cited vs 8–10 for others); komor-2016 came out CLEAN (matching C nearly
  exactly: 998 vs 999 words, 15 atomic claims both); newby-2021 came out
  CLEAN. Pacesa over-specification rate is still paper-specific (~9 per
  brief regardless of temperature), but caught cleanly by Probe J.

The hallucination cliff is at temp=1.0 itself, not earlier. temp=0.95
threads the needle between benchmark-correctness and fabrication-avoidance.

### Verifier side (Opus 4.7 prompt evolution)

- **V1 (basic A–G)**: 100% precision (0 false-positive fixes), moderate recall
  (3 missed errors in D1).
- **V2 (+H/I/J probes for sequence diff / intra-consistency / over-spec
  sweep)**: catches more errors but introduced 2 wrong-direction numerical
  "fixes" in D2's newby brief (Cas-OFFinder 5→49, BCL11A 84→88) by
  confidently changing correct values without source-verification.
- **V2+K (numerical-autofix guardrail)**: requires re-quoting the PDF before
  any numerical fix. Prevented V2's regressions in D21 but failed once in
  D3 when an agent fabricated a "verbatim" quote that didn't exist
  ("68 ± 1.8% indels at BCL11A" — actual PDF text says "84 ± 1.8% indels at
  BCL11A"; the 68% number IS in the paper but refers to a different
  quantity — "68% editing in bone-marrow-repopulating HSCs"). I caught
  and reverted that manually.
- **V3+K-prime (quote ≥2 sentences + explicit quantity-identification + same?
  judgment)**: closes the residual failure mode. F3 audit confirmed all 13
  V3+K-prime fixes correct, 0 missed errors in 12 unflagged spot-checks.

### F3 independent audit

Load-bearing — without F3 we wouldn't know whether D4's clean surface numbers
masked verifier-introduced errors. F3 on D2 found the 2 V2 wrong-fixes
that surface-numbers didn't reveal. F3 on D4 found 0 — confirming D4's
quality is real.

## D4 vs C residuals

| paper | C residual (surfaced by D2/D4 verifiers' "vs C" notes) | D4 status |
|---|---|---|
| anzalone-2019 | G81-in-Cas9 hallucination (F3-D2 confirmed PDF p. 153 puts G81 in sgRNA scaffold, not Cas9) | FIXED |
| anzalone-2020 | "~95% pathogenic transitions" attribution slightly loose vs source | FIXED |
| pacesa-2024 | PE3 vs PE3b PAM-distal-nick distinction overstated (source doesn't enumerate it) | FIXED |

D4 strictly dominates C on known errors: D4 fixes everything C has wrong AND
has 0 audited residuals of its own. D4 also broader: mean 11 unique pages
cited vs C's 8; mean 38 citations vs C's 30; mean 28 atomic claims vs C's
23.

C has minor content choices D4 doesn't replicate (e.g., komor-2016 captures
the "9–11 nt ssDNA exposure" R-loop figure as a separate atomic claim
where D4 folds it into the BE1 mechanism claim). Style differences, not
substantive losses.

## Cost

- Authoring: 4 Kimi rounds × 5 briefs × ~$0.06 = ~$1.20
- Verification: 4 verifier rounds × 5 subagents = ~$30–40 of Opus
- F3 audits: 2 rounds × 1 subagent = ~$10
- **Total: ~$45 of LLM inference + ~6 hours of orchestrator + operator time**

A meaningful exercise that produced both an improved corpus slice AND a
reusable methodology.

## What's deferred

- **Same methodology applied to delivery (8 briefs) and clinical-pipeline
  (16 briefs)** — those use different content types (clinical trial numerics,
  regulatory dates, dosing) and may surface different failure modes. Not
  blocking Stage 7. Operator decision; budget ~$72 + 3–4 hours.
- **Adding `author_temperature` to brief frontmatter** as an explicit
  provenance field — schema change, low priority.
- **Re-authoring the corpus when papers are revised** (e.g., journal
  errata, supplementary updates) — the methodology handles this; just
  re-run for the affected papers.

## Files changed

- `source-briefs/strategy-taxonomy/anzalone-2019-prime-editing-search-and-replace.md` (D4 swap)
- `source-briefs/strategy-taxonomy/anzalone-2020-genome-editing-toolbox.md` (D4 swap)
- `source-briefs/strategy-taxonomy/komor-2016-programmable-base-editing.md` (D4 swap)
- `source-briefs/strategy-taxonomy/newby-2021-base-editing-hsc-sickle-cell-mice.md` (D4 swap)
- `source-briefs/strategy-taxonomy/pacesa-2024-past-present-future-crispr.md` (D4 swap)
- `verification-reports/anzalone-2019-prime-editing-search-and-replace__strategy-taxonomy.md` (new)
- `verification-reports/anzalone-2020-genome-editing-toolbox__strategy-taxonomy.md` (new)
- `verification-reports/komor-2016-programmable-base-editing__strategy-taxonomy.md` (new)
- `verification-reports/newby-2021-base-editing-hsc-sickle-cell-mice__strategy-taxonomy.md` (new)
- `verification-reports/pacesa-2024-past-present-future-crispr__strategy-taxonomy.md` (new)
- `verification-reports/strategy-taxonomy-2026-05-24-f3-audit.md` (new)
- `scripts/author_brief.py` (default temperature → 0.95)
- `docs/brief-verification-methodology-v1.md` (new)
- `docs/plans/2026-05-24-strategy-taxonomy-reverify.md` (this file)
- `CLAUDE.md` (Current stage section + Derivative-works methodology cross-ref)
