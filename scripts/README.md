# `scripts/` — developer CLIs

One-shot CLIs for the source-brief authoring pipeline (Stage 3). These are
developer tools, not services: they run against your local `.venv` and use
the `llm-gateway` service for any LLM calls.

## What's here

| File | Role |
| --- | --- |
| `briefs_manifest.py` | Paper metadata table (DOI, license, page count, ...) backing every authoring run. Source of truth for *which* papers exist; mirrors `docs/papers-manifest-v1.md`. |
| `author_brief.py` | The brief authoring CLI itself. |

## Authoring source briefs

### Prerequisites

1. PDFs sitting under `papers/<subsystem>/<paper-id>.pdf`. The repo's
   `.gitignore` keeps `papers/` out of git; acquire them yourself per
   `docs/papers-manifest-v1.md`.
2. `.env` at repo root containing `FIREWORKS_API_KEY=...`.
3. The `llm-gateway` service running. From repo root::

       docker compose up -d llm-gateway

   The CLI defaults to `http://localhost:8084`; override with the
   `LLM_GATEWAY_URL` env var if you've remapped ports.

### Single paper

    .venv/bin/python -m scripts.author_brief \
      --paper gori-2026-pm359-prime-editing-p47phox-cgd

This will read the PDF, base64-encode it, call the gateway with the
clinical-pipeline framing, write `source-briefs/clinical-pipeline/<paper-id>.md`,
and validate the post-write file against the schema + citation density rule.

### Single-pass authoring (v3.1)

Every brief is authored in **one Kimi K2.6 round-trip**:

- Given the source PDF + subsystem-specific extraction prompt
  (`shared/prompts/source_brief_base.py` v3.1), Kimi produces the brief
  body in one pass.
- The v2 self-critique pass (a second Kimi round-trip flagging
  attribution drift and page-citation mismatches) was **removed in v3**
  after evaluation showed it added cost without reliably catching
  semantic errors. See `CLAUDE.md` "Current stage" for the experiment
  outcome.
- The llm-gateway no longer injects synthetic `--- Page N ---` markers
  into the text block; Kimi reads printed page numbers directly off the
  rendered page images.

### Page citation accuracy

Kimi K2.6 occasionally anchors `(p. N)` citations to the page where a
referenced figure lives rather than the page where the claim sentence
lives. The error is bounded to **±1 page and only at page boundaries**
(when a sentence near the end of one page references a figure on the
next). Downstream impact is nil — production reads briefs not PDFs, and
the gold layer is constructed from primary sources directly per
`architecture-v2.md §5.3`. Spot-verifiers should sweep adjacent pages
when a cited claim is not on the printed page given. Future model
switches (Gemini, Opus per `resources-v1.2.md §8`) may resolve this; a
prompt-only fix did not succeed in v3.1.

### One subsystem

    .venv/bin/python -m scripts.author_brief --subsystem delivery

### Full corpus

    .venv/bin/python -m scripts.author_brief --all

Wall time runs ≈40–80 s per paper × 29 briefs (≈25–40 min sequential).
With `--concurrency 4` the full corpus completes in ≈10–15 min wall —
the practical ceiling is gateway-side PDF rasterization which is
single-process; concurrency=4 saturates without 429s on paid Fireworks
accounts. Higher concurrency (8+) may hit rate limits.

### Useful flags

| Flag | Effect |
| --- | --- |
| `--dry-run` | Estimate inputs without calling the gateway |
| `--no-skip-existing` | Re-author papers whose brief already exists |
| `--concurrency N` | Parallelize across N papers (default 1; safe up to 4) |
| `--max-tokens N` | Override the 8000-token output cap |
| `--validate-existing` | Walk `source-briefs/` and re-validate every committed brief without rewriting anything |

## Spot-verification workflow

Every brief authored by the pipeline carries `verified_by_human: false` in
its YAML frontmatter. The verification workflow is manual, per
`docs/source-use-policy-v1.md` §4.4:

1. Open one brief side-by-side with the source PDF in `papers/<subsystem>/`.
2. Pick a random sample (5–10 atomic claims). For each, follow the
   inline citation (page, figure, table) back into the PDF and confirm
   the claim matches.
3. If any claim doesn't trace back, fix the brief inline (or delete the
   claim) and re-extract if the issue is systematic.
4. When the spot-check passes, flip `verified_by_human: false` to `true`
   in the frontmatter and re-commit.

There is intentionally no CLI tool for this step. Reading + judgment
are the bar; an automated verifier would add ceremony without raising
quality.

## Re-authoring

`--skip-existing` is the default, so re-running `--all` is a no-op once
the corpus is populated. To force a refresh (new prompt version, prompt
fixes, model upgrade) use `--no-skip-existing`. Bump
`shared.prompts.PROMPT_VERSION` first so the new briefs are
distinguishable in audit; old briefs keep their pinned `prompt_version`
in frontmatter.

The current pinned version is **v3.1** (no critique, no synthetic page
markers; boundary-anchoring rule in the prompt). The 5 strategy-taxonomy
briefs were re-authored and spot-verified under v3.1 on 2026-05-22. The
22 delivery + clinical-pipeline briefs were regenerated under v3.1 the
same day and carry `verified_by_human: false` pending verification.

## Cost telemetry

Each brief logs its prompt tokens, completion tokens, and dollar cost.
The CLI summary at end of `--all` shows the corpus total. The full
29-brief corpus under v3.1 (single-pass) costs ≈ $1.50–2.50 total —
the v2 critique pass overhead is gone.
