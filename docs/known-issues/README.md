# Known issues

Tracked carry-forward items and historical engineering escalations.
Resolved entries are kept for audit-trail value.

| Status            | Issue                                                                                       |
| ----------------- | ------------------------------------------------------------------------------------------- |
| Open (v2)         | [`design-prime-edit-genomic-resolver.md`](design-prime-edit-genomic-resolver.md)            |
| Resolved (archive) | [`crispritz-arm64-index.md`](crispritz-arm64-index.md)                                     |

## Open

- **`design_prime_edit` genomic resolver.** `_fetch_context_window`
  in `services/tools-deterministic/tools/design_prime_edit.py` is a
  seam that currently raises; the tool returns
  `pegrnas=[]` with note `v1_fallback_no_genomic_resolver_available`.
  Designing real pegRNAs requires resolving HGVS to a genomic
  context window — work deferred to v2. See the linked file for
  scope and recommended v1 resolver shape.

## Resolved (archive)

- **CRISPRitz arm64 index.** Off-target enumeration on Apple Silicon
  was blocked by an x86_64-only index format. Resolved 2026-05-25
  by rebuilding the GRCh38 index natively on arm64 via
  `training/crispritz-index/build_on_arm64_macos.sh`. File preserved
  with the resolution preamble at the top.
