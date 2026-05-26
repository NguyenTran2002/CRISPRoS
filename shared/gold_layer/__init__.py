"""Stage 4 gold-layer construction utilities.

The gold layer (`docs/architecture-v2.md §5.3 + §5.5`) is a versioned
catalog of structured ground-truth records paired with adversarial test
prompts. It is consumed by the Tier-2 eval grader only — production
reasoning never reads it.

Modules:
- `types`         — SourceRecord envelope returned by every fetcher
- `schemas.*`     — per-category Pydantic models for gold_fields
- `fetchers.*`    — HTTP integrations to authoritative sources
- `cost_ledger`   — incremental cost tracking with hard-stop enforcement
"""
