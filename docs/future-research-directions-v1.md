# Future research directions (v1)

Captured 2026-05-24. These are research-scale ideas adjacent to CRISPRoS
that the operator may pursue post-v1. They are NOT in scope for v1's
methodology contribution and explicitly NOT on the Tuesday 2026-05-26
deadline path. Each item is a sketch — substantial design + execution
work to flesh out.

This doc is the deliberate home for "wouldn't it be cool if..." ideas
that surface during sprint work. Adjacent to `docs/deferred-eval-extensions-v1.md`
(which tracks eval-methodology extensions specifically). This doc is
broader.

---

## 1. Unified CRISPR ML foundation model (v2/v3 candidate)

### Motivation

CRISPRoS's `tools-ml` service currently wraps **four distinct ML
predictors**, each with its own architecture, training data, license,
upstream maintenance status, and weight-availability state:

| tool | role | upstream framework | upstream weights public | v1 CRISPRoS state |
|---|---|---|---|---|
| CRISPR-M | off-target deep scorer (cross-check to CFD primary) | TensorFlow 2.9 | NO (need training) | **Real trained weights in-repo** (RTX 5090 2026-05-24; PyTorch reimpl + 10-fold LOGOCV on CIRCLE) |
| DeepBE | sole entry point for base-editing design | TensorFlow 2.x | YES (GitHub Release) but license unspecified | v1 heuristic substitute (Komor/Anzalone rules) |
| DeepMEns | independent on-target scorer (cross-check) | TF 2.4.1 / Python 3.7 | NO (need training) | **Real trained weights in-repo** (RTX 5090 2026-05-24; PyTorch reimpl + 5-fold CV on WT) |
| PRIDICT2.0 | prime-editing scorer | PyTorch | YES (`trained_models/`) | Path-B placeholder; real-weight transplant deferred to v2 (input-contract reconstruction; `STAGE2_PRIDICT_BLOCKED.md`) |

Each is a one-off in a different framework, with different deployment
characteristics, different inference latency, different update cadence
from upstream, and different vendor-license posture. Operationally
this is fragile: every new CRISPR-task ML tool added to the system
multiplies that fragility.

The published training datasets for these tools are NOT proprietary —
CIRCLE-seq, GUIDE-seq, K562/HEK293T screens, lentivirus prime-editing
screens, etc. are all open. A unified foundation model trained on the
combined corpus could plausibly:

- **Match or beat** individual-tool benchmarks via cross-task transfer
  (shared sgRNA-sequence representation across off-target / on-target /
  base-editing / prime-editing tasks)
- **Subsume four model files into one** weight checkpoint, simplifying
  deployment + versioning
- **Reduce inference latency** via a single forward pass per query
  instead of 4
- **Provide consistent transparency** — a single `IS_PLACEHOLDER`
  status across all CRISPR ML tasks instead of per-tool flags
- **Be more sample-efficient** for fine-tuning on new CRISPR modalities
  (Cas12, Cas13, transposase-CRISPR, etc.) via shared backbone

### What it would look like

A modern transformer-based foundation model (think DNA-BERT, Nucleotide
Transformer, or HyenaDNA architecture-class) trained on:

- Sequence-only context windows: (spacer, PAM, flanking context)
  encoded as tokens
- Multi-task heads: off-target probability, on-target activity, base-edit
  efficiency, base-edit purity, prime-edit efficiency, prime-edit purity,
  bystander positions, edit-window position bias
- Optional auxiliary inputs: chromatin context, methylation state,
  cell-type embedding (where training data has them)

Training scale: starting from a pretrained DNA foundation model (e.g.,
DNABERT-2 or Nucleotide Transformer 500M), fine-tune on the combined
multi-task corpus. Likely ~1-10 GPU-days on RTX 5090 for fine-tuning
the pretrained model; longer if training from scratch.

Architecture inspiration: see Lin et al. 2023 (Evo) for genomic
foundation models with multi-task fine-tuning; the methodology is
well-trodden.

### Why this is its own project, not a CRISPRoS v1 addition

- **Scope**: substantial ML research project — months of work, not days.
  Data curation alone (combining 4+ public datasets into a unified
  schema with consistent labels) is weeks of effort.
- **Skillset**: the methodology contribution CRISPRoS makes is
  **orchestration + transparency**, not ML tool building. Building a
  unified ML model is a different research contribution that doesn't
  benefit from CRISPRoS's existing architectural decisions.
- **Validation surface**: a foundation model needs benchmarking against
  EACH of the individual tools' published benchmarks to prove it doesn't
  regress. That's its own paper.
- **Maintenance**: a foundation model is a heavier maintenance burden
  than a wrapper around 4 upstream tools (which inherit their authors'
  updates).
- **Stage 7 doesn't need it**: Tier 2 grader checks atomic claims
  against gold facts; it doesn't grade ML score values. A v1 with
  placeholder/heuristic tools demonstrates the same methodology as a
  v1 with real upstream weights AS a v1 with a unified foundation model.

### Estimated effort

- Phase 0 (literature + data curation): 1-2 weeks
- Phase 1 (architecture design + initial training): 2-4 weeks
- Phase 2 (benchmarking against individual tools): 2-3 weeks
- Phase 3 (paper write-up): 4-8 weeks
- **Total**: 3-6 months for a publishable result; faster if just
  "production-ready replacement for the 4 tools" without paper.

### What CRISPRoS would need to change to adopt one

- One new vendor dir under `services/tools-ml/vendor/unified_foundation/`
- One PyTorch nn.Module replacing CRISPR-M, DeepBE, DeepMEns, PRIDICT2.0
  modules
- Tool-registration code: the existing `design_base_edit`,
  `score_off_targets_deep`, `score_on_target_independent`,
  `score_prime_edit` tool wrappers all become thin wrappers around the
  same underlying model with different `task_id` arguments
- Schema: minimal changes — output shapes stay the same
- Stage 5/6 prompts: no changes (they describe tool roles, not internals)

The CRISPRoS architecture explicitly anticipates this (Phase 5
strategy-design tools are interchangeable as long as input/output
schemas hold). A unified foundation model would be a swap-in
replacement at the vendor layer.

### Decision: v2 or later

Not for v1. Note for next iteration. If CRISPRoS attracts collaborators
(per the LICENSE / NOTICE / posture which is open-source but contribution-
closed in v1), this is a high-value direction for them.

---

## 2. PRIDICT2.0 real-weights integration (Stage 2.6 candidate)

### Motivation

`services/tools-ml/pridict2.py` currently ships as a Path-B placeholder
(`IS_PLACEHOLDER = True`, response note `placeholder_untrained_weights`).
It's the prime-editing scorer in `score_prime_edit`; the prime-editing
strategy branch in Phase 5 still runs end-to-end against it but produces
non-biologically-meaningful score values that the synthesizer flags
transparently in `TherapyProposal.degradation_notes`.

Upstream PRIDICT2 (uzh-dqbm-cmi/PRIDICT2, MIT-licensed) ships a 94 MB
ensemble of real trained weights; a single canonical run is 4.6 MB
across 17 `.pkl` files. License is friendly, weights are friendly. The
blocker is purely the input-contract inversion between our endpoint
(takes a fully-specified pegRNA: spacer + PBS + RT_template + target_context)
and upstream's batch-design pipeline (takes a bracketed-edit string,
internally generates many pegRNAs, scores them as a DataFrame).

### What it would look like

Six-phase integration spec (extracted from the prior STAGE2_PRIDICT_BLOCKED.md
disposition, 2026-05-25):

1. **Vendor upstream code** (1-2 hrs, mechanical) — clone
   `https://github.com/uzh-dqbm-cmi/PRIDICT2` at commit
   `c133c35e205062e766bf515d1766169167e993b9` (verified 2026-05-24);
   copy `pridict/pridictv2/` (~3300 LOC across 7 files) +
   `pridict/rnn/rnn.py` (105 LOC) +
   `trained_models/pridict1_1/exp_2023-08-25_20-55-53/train_val/run_0/`
   (4.6 MB canonical ensemble) into
   `services/tools-ml/vendor/pridict2/{pridict/,weights/}`. Write
   `__init__.py` shim; bump `SOURCE_COMMIT`.

2. **Reverse pegRNA mechanics** (3-6 hrs, the hard part) — implement
   `_pegrna_to_deepdf_row(spacer, pbs, rt_template, target_context) -> dict`
   producing the 23-column row upstream's `PRIEML_Model.prepare_data`
   expects. Key steps: locate spacer in target_context → nick position
   = protospacer_end - 3 → reverse-complement RT_template → first
   `len(PBS)` chars = PBS-binding genomic seq (sanity check) → remainder
   = edit + downstream overhang → diff against genome → classify
   `Correction_Type` (Insertion/Deletion/Replacement-1bp/-multibp) →
   apply edit to build `wide_mutated_target` window → compute 5 melting
   temperatures via `Bio.SeqUtils.MeltingTemp.Tm_Wallace`.
   **Silent-error risk:** wrong nick position by 1nt → every downstream
   position is wrong → score comes out plausible but invalid. Phase 5
   regression test is the gate against this.

3. **Wire `score_prime_edit`** (1-2 hrs) — construct 1-row DataFrame,
   call `PRIEML_Model.prepare_data` +
   `predict_from_dloader_using_loaded_models`, extract `averageedited`
   from HEK head.

4. **Flag flip** (5 min) — `IS_PLACEHOLDER = False`, remove
   placeholder-note plumbing in `score_prime_edit.py`.

5. **Regression test** (1-2 hrs) — gating. Install upstream PRIDICT2
   in a fresh venv; run `pridict2_pegRNA_design.py` on a canary edit;
   capture the output CSV row's `averageedited`; assert
   `abs(our_score - upstream_score) < 1e-4`. Do NOT flip the flag
   until this passes.

6. **Dockerfile + deps** (30 min) — copy vendored tree, verify
   biopython in `services/tools-ml/requirements.txt`. ViennaRNA is NOT
   required — `include_MFE=False` skip path bypasses MFE features
   entirely.

**Total honest estimate:** 6-12 focused hours.

### Why this is its own project, not a CRISPRoS v1 addition

- The methodology contribution of CRISPRoS is **orchestration +
  transparency**. PRIDICT2 with `IS_PLACEHOLDER=True` + transparent
  flagging in the synthesizer's `TherapyProposal` demonstrates the
  methodology exactly as well as PRIDICT2 with real weights would.
- For the SCD HBB E6V canonical case + ATTR + Tay-Sachs HEXA + the
  out-of-scope refusal probe (Stage 7 test cases), base editing covers
  the clinical-stage therapeutic recommendation. Prime editing is the
  secondary strategy and its placeholder scoring does not change the
  synthesizer's primary recommendation.
- The silent-error risk in Phase 2 means a sloppy integration is
  WORSE than a transparent placeholder. A regression-test-gated
  integration is honest but time-consuming.

### Estimated effort

6-12 hrs as broken down above. Variance dominated by Phase 2 edge cases
(strand orientation, PAM-disrupting edits, multi-bp replacements vs
insertions vs deletions, edits at RT-template edge, wide-window padding).

### What CRISPRoS would need to change to adopt it

- `services/tools-ml/vendor/pridict2/` — new directory tree
- `services/tools-ml/pridict2.py` — rewrite around real weights +
  reverse-mechanics function
- `services/tools-ml/ml_tools/score_prime_edit.py` — remove
  placeholder-note conditional (already wired correctly against
  `pridict2.IS_PLACEHOLDER`)
- `services/tools-ml/tests/test_pridict2_real.py` — new regression test
- `services/tools-ml/Dockerfile` — `COPY` the vendor tree; verify
  biopython in deps

Schema unchanged. Stage 5/6 prompts unchanged. Orchestrator unchanged.

### Decision: v2 / Stage 2.6

Deferred from v1 (2026-05-25 operator decision). Operator-later
upgrade — open to collaborators if any materialize, otherwise a Stage
2.6 focused session post-v1.

---

## 3. (template for future ideas)

When a substantive research idea surfaces in a sprint conversation,
add it here with the same structure:
- Motivation
- What it would look like
- Why it's not v1
- Estimated effort
- What would change in CRISPRoS to adopt it
- Decision: which version / iteration

---

## How to use this doc

When designing v1 features, **explicitly reference this doc** to
acknowledge what's been considered and intentionally deferred. This is
distinct from `docs/deferred-eval-extensions-v1.md` (which tracks
eval-methodology extensions specifically — Tier 2 categories beyond
A1-A11, additional benchmarks, etc.).

Future-directions ideas should land here, NOT in CLAUDE.md (which
encodes locked decisions, not aspirations). Operator promotes an item
from this doc to actual implementation by:

1. Writing a stage plan under `docs/plans/`
2. Updating CLAUDE.md "Current stage"
3. Removing the corresponding entry from this doc OR marking it as
   "promoted to stage N, see `docs/plans/...`"
