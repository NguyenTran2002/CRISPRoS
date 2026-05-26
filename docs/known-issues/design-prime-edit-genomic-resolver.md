# STAGE 7B SESSION A — Item 3 BLOCKED

Session A halted on Item 3 ("`design_prime_edit` R-script + Python
wrapper fix") because the resume's claimed file paths do not exist and
the actual implementation lives inside a HANDS-OFF zone.

## What the resume said

> Item 3 — `design_prime_edit` R-script + Python wrapper fix
> ... Inspect `services/tools-ml/rscripts/design_prime_edit.R` and
> `services/tools-ml/ml_tools/design_prime_edit.py` for analogous bugs.

## What's actually in the tree

- `services/tools-ml/rscripts/design_prime_edit.R` — **does not exist**
  (`services/tools-ml/rscripts/` only contains `design_sgrnas.R`,
  `score_on_target_primary.R`, `score_rna_on_target.R`).
- `services/tools-ml/ml_tools/design_prime_edit.py` — **does not exist**
  (no file matches that path; `ml_tools/` carries `design_sgrnas.py`,
  `design_base_edit.py`, scorers, etc.).
- The actual `design_prime_edit` implementation lives at
  `services/tools-deterministic/tools/design_prime_edit.py`. The tool's
  endpoint URL in `shared/design_tools.py:210` confirms it is routed to
  `tools-deterministic`, not `tools-ml`.

The resume was authored under the (mistaken) assumption that
`design_prime_edit` paralleled `design_sgrnas` in tools-ml. It does not.

## What's broken

The tool always returns `pegrnas=[]` with
`note="v1_fallback_no_genomic_resolver_available"`:

`services/tools-deterministic/tools/design_prime_edit.py:112-119`

```python
def _fetch_context_window(
    hgvs: _ParsedHgvs, gene_symbol: str
) -> _ContextWindow:  # pragma: no cover - seam, default raises
    """Module-level fetch seam. v1 default raises; tests monkeypatch."""
    raise _GenomicResolverUnavailable(
        "v1 fallback PrimeDesign has no genomic resolver; "
        "monkeypatch _fetch_context_window in tests or supply a resolver."
    )
```

The route's behaviour:

`services/tools-deterministic/tools/design_prime_edit.py:133-136`

```python
try:
    window = _fetch_context_window(parsed, payload.gene_symbol)
except _GenomicResolverUnavailable:
    return _empty(payload, note="v1_fallback_no_genomic_resolver_available")
```

To make `design_prime_edit` produce real pegRNAs, the `_fetch_context_window`
seam must be implemented (resolve HGVS → genomic context window). This
necessarily touches `services/tools-deterministic/tools/design_prime_edit.py`.

## What HANDS-OFF says

The resume's hands-off list (Session A RESUME, lines 198-225) explicitly
names:

> - `services/tools-deterministic/` (any file)

with the directive:

> Any fix that requires touching them is a HARD ESCALATION → write
> `STAGE7B_BLOCKED.md` at repo root, do NOT silent-patch.

## What I tried within scope

1. Re-read the resume's CAN-TOUCH list — only `services/tools-ml/rscripts/`,
   `services/tools-ml/ml_tools/`, schemas, and prompts are touchable.
2. Searched for any tools-ml-side `design_prime_edit` symbol — there is
   none. `services/tools-ml/pridict2.py` exists but it is the
   `score_prime_edit` (efficiency scorer) backend, not a designer.
3. Considered indirect fixes (e.g., adding a `target_region` field to
   `DesignPrimeEditInput` in `shared/schemas/design.py`). That schema
   itself is touchable, but the handler in tools-deterministic must read
   the new field — touching the handler is HANDS-OFF.

There is no in-scope path that turns `design_prime_edit` from an empty
fallback into a real designer.

## Impact on smoke verification

Smoke verification (case A — HBB E6V) is **NOT BLOCKED** by this item.
Case A's viable strategies are HDR + base_editing (and possibly NHEJ),
none of which use `design_prime_edit`. The smoke test will still proceed
and should reach `production.kind == "therapy_proposal"` once Item 1 +
Item 2 land. See `session-prompts/SESSION_A_CHECKPOINT.txt` for the
smoke result.

The strategy-class-coverage paper goal ("all 4 strategy classes working")
that motivated including Item 3 in scope (per the 2026-05-25 mid-morning
locked-decision #2) cannot be met without operator action below.

## Operator action to unblock

Pick one:

**(A)** Authorize a carve-out: Session B (or a follow-up) edits
`services/tools-deterministic/tools/design_prime_edit.py` to implement
`_fetch_context_window` against the existing `fetch_reference_sequence`
deterministic tool. Estimated effort: 2-6 hrs. This is the
fastest path to "all 4 strategy classes working" for the v1 paper.

**(B)** Defer Item 3 to v2. The `STAGE7B_BLOCKED.md` becomes the
deferred-work note. Paper framing focuses on the 3 strategy classes
that work end-to-end + the methodology story already locked in for v1.

**(C)** Rewrite the resume's Item 3 scope to clarify which file is
intended, then dispatch a fresh Session A subset to handle it.

Recommendation: **(A)** if the deadline allows. The fix is small —
the `_fetch_context_window` seam was designed for exactly this
extension. A reasonable v1 resolver: take the variant's transcript
(HGVS prefix), call `fetch_reference_sequence` for a window covering
±40bp around the variant position, return as `_ContextWindow`. Tests
can stay as-is (they monkeypatch the seam).

— Session A
