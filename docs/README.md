# Documentation

This folder contains all design and decision documents for CRISPRoS.

## Structure

```
docs/
├── README.md                          ← this file
├── architecture-v2.md                 ← AUTHORITATIVE: system design
├── IMPLEMENTATION_PLAN-v1.md          ← AUTHORITATIVE: phase-level plan
├── resources-v1.2.md                  ← AUTHORITATIVE: dependencies manifest
├── source-use-policy-v1.md            ← AUTHORITATIVE: derivative-works methodology
├── deferred-eval-extensions-v1.md     ← AUTHORITATIVE: items dropped from v1 with revisit conditions
├── papers-manifest-v1.md              ← AUTHORITATIVE: paper-acquisition guide
└── research_archive/                  ← NOT authoritative — historical context
    └── (six research-call outputs from the planning phase)
```

**Authority distinction.** Files at `docs/` root are authoritative for current implementation decisions. Files in `docs/research_archive/` are historical context — research-call outputs that informed the locked design but were superseded, refined, or in some cases corrected by the locked docs at root. See `research_archive/README.md` for the full corrections list.

If files at root and files in `research_archive/` ever appear to disagree, **root wins**. Disagreement is a signal that the locked docs supersede an earlier finding, not that the archive is wrong.

## What to read

For a new contributor or a Claude Code session loading project context, read the authoritative docs in this order:

1. **`architecture-v2.md`** — what the system is and how its pieces fit together
2. **`IMPLEMENTATION_PLAN-v1.md`** — what gets built in what order
3. **`resources-v1.2.md`** — every external dependency (papers, datasets, tools, APIs, LLMs) with versions and licenses
4. **`source-use-policy-v1.md`** — methodology for authoring derivative source briefs from copyrighted papers
5. **`deferred-eval-extensions-v1.md`** — what's NOT in v1 scope (so you don't accidentally build it)
6. **`papers-manifest-v1.md`** — user-facing paper-acquisition guide

The first three are read front-to-back. The last three are reference documents — consult by section as needed.

## "If you're trying to figure out X, look in Y"

| Question | Answer doc |
|----------|-----------|
| What is the system architecture? | `architecture-v2.md` |
| What gets built when? | `IMPLEMENTATION_PLAN-v1.md` |
| What papers/datasets/tools does the system depend on? | `resources-v1.2.md` |
| What LLM does production use? Why? | `resources-v1.2.md` §8 + `architecture-v2.md` §8.5 |
| How are source briefs authored? | `source-use-policy-v1.md` §4 |
| How is the gold layer constructed? | `architecture-v2.md` §5.3 + `source-use-policy-v1.md` §5 |
| What's deliberately NOT in v1 scope? | `deferred-eval-extensions-v1.md` |
| How do I (or a user) acquire the source papers? | `papers-manifest-v1.md` |
| Why this license? Why no PRs? | `/CONTRIBUTING.md` (repo root) |
| Why was decision X made? | `research_archive/` — see archive README |

## When to consult the research archive

The six docs in `research_archive/` are research-call outputs from the planning phase. They are NOT authoritative for current decisions, but they're useful for:

- **Decision archaeology** — understanding why a particular design choice was made
- **Citation chasing** — recovering the primary sources behind a claim in the locked docs
- **Revisit material** — `deferred-eval-extensions-v1.md` §8 specifically points to archive sections for items that may be revisited later

See `research_archive/README.md` before reading any archive doc. The archive contains specific claims that were later corrected; the README enumerates them so you don't accidentally cite a stale claim as truth.

## Conventions

- File names carry version suffixes (`architecture-v2.md`, `resources-v1.2.md`, etc.). Each doc declares its version in its header.
- The locked docs cross-reference each other by bare filename (e.g., "see `resources-v1.2.md` §8"). All authoritative docs live at `docs/` root, so bare references resolve correctly within this folder.
- Stale path references to `/mnt/project/...` in the locked docs are a planning-phase artifact; archive docs are now in `docs/research_archive/`. See `research_archive/README.md` §3 for path-resolution guidance.
