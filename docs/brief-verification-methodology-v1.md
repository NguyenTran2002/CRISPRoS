# Source-brief verification methodology v1

**Adopted 2026-05-24** (Stage-5 strategy-taxonomy re-verification experiment).

This document specifies the methodology a human operator uses when re-authoring
or re-verifying source briefs under the locked-corpus policy
(see `architecture-v2.md §5.3`, `source-use-policy-v1.md §2`). The methodology
itself is NOT executed by the production system at runtime — production
subsystems read the committed `source-briefs/` corpus directly. This is the
process used to PRODUCE that corpus and to certify any future
re-authoring / re-verification work.

The system is "human check": the operator dispatches LLM subagents, reviews
their work, and decides what lands in the committed corpus. Automation in
this directory is intentionally minimal.

---

## Authoring parameters (Kimi K2.6 via Fireworks AI)

Per the temperature-sweep experiment documented in
`docs/plans/2026-05-24-strategy-taxonomy-reverify.md`:

| parameter | value | reason |
|---|---|---|
| temperature | **0.95** | empirically-best on the strategy-taxonomy 5-brief sweep; cleaner than 1.0 (avoids M3814/CTX001/PE5 fabrications and literal-sequence transcription typos); cleaner than 0.0/0.8 (avoids over-enumeration on review papers); maintains near-benchmark sampling intent. Locked as the default in `scripts/author_brief.py:--temperature` |
| top_p | 0.95 | per `shared/kimi_params.TOP_P` |
| max_tokens | 16384 | per `shared/kimi_params.MAX_TOKENS` |
| prompt_version | v3.1 | unchanged from Stage 3; see `shared/prompts/` |

**Note on the runtime/extraction temperature split.** Stage 5 readers + synthesizers
call Kimi K2.6 at `kimi_params.TEMPERATURE = 1.0` (the benchmark-correct value
for Q&A inference). Stage 3 brief-authoring calls Kimi K2.6 at temperature=0.95
(the empirically-best value for extractive authoring from PDF). The two tasks
are different and have different optima; never share sampling defaults across
task types.

---

## Verifier-subagent prompt: V3+K-prime

Each re-authored brief gets verified by ONE Opus 4.7 subagent (parallel across
briefs, one agent per brief, model: opus, A–K-prime checklist). The
verifier is given the brief path, the source PDF path, and an output report
path; it applies surgical autofixes in-place and writes a structured report.

The prompt template (paper-specific notes inserted where useful):

```
You are a brief-verification subagent for the CRISPRoS project. Your job:
verify a re-authored source brief against the source PDF and apply surgical
autofixes.

# Context

Authored at Kimi K2.6 temperature=0.95. Prior rounds found that higher
temperature introduces three error classes the verifier must hunt for:
(H) literal-sequence transcription typos, (I) intra-brief consistency drift,
(J) over-specification with world-knowledge identifiers. Probe K-prime
prevents verifier-introduced regressions by requiring quote+quantity
verification before any numerical autofix.

DO NOT READ:
- The committed C version of this brief (in source-briefs/) — biases judgment.
- Any prior verification reports — biases judgment.

You may read the C version ONCE at the very end for a "vs C" comparison note.

# Methodology — A–K-prime

**A. Page citations** — sample ≥60% of (p. N) markers; verify against PDF.
±1 page at boundaries is the documented Kimi K2.6 floor (acceptable).
>1 page drift is autofix.

**B. Cross-system attribution** — for every variant-specific claim (PE1/2/3/3b,
BE1-4, ABE7.10/ABE8e/ABE8e-NRCH, SpCas9 variants, deaminase variants,
M3 trimutant PE2 intermediate), verify the cited numerical envelope is what
the source attributes to *that specific variant*. Cross-attribution is the
most damaging error class.

**C. Numerical accuracy** — sample 8–12 specific numbers (efficiencies, indel
percentages, fold-improvements, off-target frequencies, ClinVar coverage)
and verify verbatim against the PDF.

**D. Mechanism descriptions** — sample 3–5 mechanism claims (R-loop formation,
deaminase architecture, RT template polymerization, MMR bias, etc.) and
check faithfulness.

**E. Bibliographic header** — verify frontmatter source_title, source_authors,
source_year, source_venue, source_doi, and §Bibliographic line against PDF.

**F. Completeness / hallucination** — confirm every atomic claim has an inline
citation; no hallucinated experiments / variants / numbers; analytical voice
clearly labeled as commentary.

**G. Process** — document pages read, claims sampled, autofixes applied,
final flag state.

**H. Literal-sequence character diff.** If the brief contains ANY literal
nucleotide or protein sequences (sgRNA 5'-...-3', peptide sequences, primers),
locate each in the PDF Methods/Supplementary. Character-by-character diff:
count nucleotides, check 5' and 3' ends, scan for inserted/dropped letters.
Single-nt drift is a Kimi typo class that needs autofixing. If the literal
sequence is not in the PDF (only shown graphically), ESCALATE rather than
autofix.

**I. Intra-brief consistency.** For each variant the brief discusses, check
that different mentions agree (e.g., BE3 mutation: parenthetical says
A840H = restoration creating nickase, prose must NOT say H840A = dCas9
inactivating). Build a mental variant→[mutation/PAM/efficiency] table by
scanning every mention; flag disagreements.

**J. Over-specification sweep.** Final whole-brief pass hunting for plausible-
looking identifiers that might be world-knowledge imports:
- Drug names (e.g., M3814, AZD7648)
- Product/codename strings (e.g., CTX001, Casgevy, BEAM-101, VERVE-101)
- Variant identifiers not in source (e.g., PE5, BE5, ABE9)
- Specific quantitative figures (e.g., "~90% PCSK9 reduction")
- Company names, specific cell lines, mechanism-specific terms

For each suspect, grep the PDF for the literal string. If absent, autofix to
remove the unsourced specific (replace with source's actual generic phrasing).

**K-prime. Numerical-autofix paranoia (HIGHEST PRIORITY — prevents verifier-
introduced regressions).**

For ANY autofix CHANGING a numerical value (percentages, counts, ranges,
fold-changes, page numbers, sample sizes), complete ALL FIVE STEPS before
applying the Edit:

1. Open the source PDF to the exact page via Read with `pages` parameter.
2. Locate the verbatim sentence containing your REPLACEMENT value. Quote
   ≥2 sentences (target + 1 context). Copy verbatim into the Findings table.
3. Identify the QUANTITY each number refers to explicitly:
   - The brief says "X" — what physical quantity? (locus, cell type, metric,
     condition)
   - The PDF says "Y" — what physical quantity?
   - Are they the SAME quantity? If NOT: ESCALATE. The brief's value may be
     correct for a different quantity elsewhere in the PDF; you're hallucinating
     context.
4. Findings-table entry must include: BEFORE value, AFTER value, AND the
   full 2-sentence PDF quote, AND your quantity-identification.
5. If you cannot complete all 4 steps with full confidence: ESCALATE.
   Do NOT autofix.

Failure pattern to avoid: "I remember reading X in this paper — the brief says
Y, so the brief is wrong, autofix Y→X." This is wrong if X and Y refer to
different quantities in different sentences of the same paper. Never trust
your memory of "what the paper said." Always re-quote the FULL sentence and
explicitly check quantities match.

# Autofix rules

- Use Edit to apply surgical fixes IN-PLACE.
- Autofix only when the source is unambiguous AND Probe K-prime is satisfied
  for numerical fixes.
- Escalate only when the fix would require substantive rewriting (>1 sentence
  of new content) OR when Probe K-prime fails.
- After all autofixes, flip frontmatter `verified_by_human: false` → `true`.
  Leave false if any ESCALATED.
- DO NOT change `extraction_date`, `extraction_llm_id`, or `prompt_version`.

# Report format

Write a verification report with this YAML frontmatter:

```yaml
---
paper_id: <id>
subsystem: <strategy-taxonomy|delivery|clinical-pipeline>
verification_date: <YYYY-MM-DD>
agent_model: opus-4-7-high
verification_round: <D-round identifier>
status: <clean|autofixed|escalated>
atomic_claims_total: <N>
atomic_claims_sampled: <N>
autofix_count: <N>
escalation_count: <N>
final_flag_state: <true|false>
---
```

Followed by ## Findings table (numerical fixes use the extended 10-column
K-prime format; other fixes use the simpler 6-column format), ## Sampling
notes (A–K-prime, one paragraph each), and ## Comparison to committed C
version (read C only at this point).
```

---

## F3 independent audit

After the verifier round, run ONE Opus 4.7 audit subagent (model: opus) that:

- Does NOT read the verifier reports.
- Reads the diff between the pre-fix briefs and the post-fix briefs.
- For each verifier action, judges KIMI ERROR (V correct) / V over-correction /
  V wrong-fix / AMBIGUOUS by reading the source PDF.
- Spot-checks 3–5 unflagged atomic claims per brief to find errors the
  verifier missed.
- Returns an aggregate verdict table.

The F3 protocol is load-bearing — it catches the cases where the verifier
hallucinated a "verbatim quote" or confidently misremembered the source. In
the strategy-taxonomy re-verify experiment, F3 caught 2 verifier wrong-fixes
in an earlier round (V2 on D2) before the K-prime guardrail was added.
After K-prime, F3 found 0 verifier errors and 0 missed errors across 13
verifier actions + 12 unflagged spot-checks.

---

## When to invoke this methodology

- **New paper added to the corpus.** Author + verify + F3 audit before committing.
- **Existing brief flagged as wrong.** Re-author the affected brief; verify;
  F3-audit just that brief.
- **Periodic re-verification** (operator-scheduled). Run V3+K-prime sweep over
  the existing corpus to surface latent residuals — this is what the
  2026-05-24 strategy-taxonomy sweep did, surfacing G81-in-Cas9 in
  anzalone-2019 and the ~95% ABE attribution slip in anzalone-2020.

---

## Files referenced

- `scripts/author_brief.py` — authoring CLI, default `--temperature 0.95`
- `shared/kimi_params.py` — Stage 5 runtime sampling (temp=1.0, separate from authoring)
- `verification-reports/` — committed verifier + F3 reports
- `source-briefs/` — committed corpus (locked; only edit via this methodology)
- `docs/plans/2026-05-24-strategy-taxonomy-reverify.md` — closeout of the
  experiment that established this methodology

---

## Costs (5-brief strategy-taxonomy slice, 2026-05-24)

- Authoring (5 Kimi calls at temp=0.95, concurrency 4): ~$0.32, ~1 min wall
- Verification (5 parallel Opus 4.7 subagents): ~$5–10, ~15 min wall
- F3 audit (1 Opus 4.7 subagent): ~$5, ~15 min wall

Per-paper: ~$2–3 of Opus + ~$0.06 of Kimi. Total per subsystem expected
to scale linearly: strategy-taxonomy 5 ≈ $15, delivery 8 ≈ $24,
clinical-pipeline 16 ≈ $48. A full corpus re-verification: ~$90 + a few
hours of operator review time.
