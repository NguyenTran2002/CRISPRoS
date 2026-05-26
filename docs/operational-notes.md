# Operational Notes

Account-specific operational facts for CRISPRoS: credentials provisioned, expirations to watch, where to register replacements. This is the durable record of what's wired into the system at the operations layer. License/endpoint reference data for the underlying resources lives in `resources-v1.2.md`; this doc captures only the account-specific operational data that authoritative reference doc doesn't cover.

Secrets themselves live in `.env` at repo root (gitignored). The schema is in `.env.example` (committed).

## Active credentials

### OMIM REST API

| Field | Value |
|-------|-------|
| Status | Active |
| Registered | 2026-05-12 |
| **Expires** | **2027-05-12** |
| API host | `api.omim.org` |
| API base URL | `https://api.omim.org/api` |
| API web interface | `https://api.omim.org/api/html/index.html` |
| API documentation | `https://omim.org/help/api` |
| `.env` variable | `OMIM_API_KEY` |
| Tool that consumes it | `lookup_disease` (Phase 2 resolution) |
| License posture | Non-commercial academic use; data is `runtime_only` per `resources-v1.2.md` §9 — responses are NOT persisted to the repo |
| Renewal path | Re-register at `https://omim.org/api` if not auto-renewed; one calendar year terms |

**Action item:** add a renewal reminder for **early May 2027** (4–6 weeks before expiration) so we're not racing the clock.

### NCBI E-utils

| Field | Value |
|-------|-------|
| Status | Active |
| Registered | 2026-05-12 |
| Expires | No expiration (NCBI keys are perpetual) |
| API host | `eutils.ncbi.nlm.nih.gov` |
| Register at | `https://www.ncbi.nlm.nih.gov/account/settings/` → API Key Management |
| `.env` variables | `NCBI_API_KEY`, `NCBI_TOOL=crispros`, `NCBI_EMAIL` (required by NCBI usage policy on every request as `tool=` and `email=` query params) |
| Tools that consume it | `lookup_variant` (ClinVar), `lookup_gene`, `fetch_reference_sequence` |
| Why it matters | Anonymous works at 3 req/s; with key 10 req/s — essential for any batch work (per `resources-v1.2.md` §7 entry 1) |

### Fireworks AI

| Field | Value |
|-------|-------|
| Status | Not yet provisioned (needed at Stage 3) |
| Register at | `https://fireworks.ai` |
| `.env` variable | `FIREWORKS_API_KEY` |
| Model used | `fireworks/kimi-k2p6` (Kimi K2.6 — the locked production reasoning model per `resources-v1.2.md` §8) |
| Used by | Source-brief authoring pipeline (Stage 3) and the production agent (Stage 6+) |

### Frontier model (eval grader)

| Field | Value |
|-------|-------|
| Status | Not yet provisioned (needed at Stage 7) |
| `.env` variables | `GOOGLE_API_KEY` (for Gemini 3.1 Pro) and/or `ANTHROPIC_API_KEY` (for Claude Opus 4.7) |
| Used by | Tier 2 LLM-classifier in eval harness (Stage 7) |
| Selection criterion | Empirical at eval-build time per `resources-v1.2.md` §8 — both should ideally be available so they can be A/B'd |

## Conventions

- All keys live in `.env` at repo root.
- `.env` is in `.gitignore` and must never be committed.
- `.env.example` documents the schema and is committed; it must contain blank values for secrets, never real ones.
- Code reads keys via `pydantic-settings` from `shared/config.py` (introduced in the Stage 2 punch list). Tools that require a key fail fast at first business-endpoint invocation with a clear error pointing at the variable name and the registration URL.
- The OMIM downloads list URL (containing the API key in the path) must NOT be committed or pasted into any tracked file — that URL is itself a secret.
