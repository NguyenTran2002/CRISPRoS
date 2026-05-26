# Tools Spec

Running reference for every tool registered into `shared.tool_registry.REGISTRY`. Each tool is documented at the time it lands. New tool entries are appended under the stage that introduced them.

## Conventions

- **Name:** the `name=` argument to `@register_tool(...)`. Tool names are snake_case, unique across the registry.
- **Phases:** the phases (1–7) in which the LLM agent sees this tool exposed. Multi-phase tools list all applicable phases.
- **Strategy classes:** present only for Phase-5 per-strategy design tools (arch §4.4). `—` means the tool is not gated by strategy class.
- **Input / Output schema:** Pydantic models in `shared.schemas.*`. The wrapper validates both directions.
- **Dispatch:** `local` (in-process async handler) or `remote` (HTTP POST to a backend service's endpoint).
- **Source:** the module where the tool is registered.

The override architecture (arch §3.8, design doc §"Override architecture") means every entry can be substituted at runtime via `session.overrides[(name, canonical_json(args))]`. In v1 the override map is always empty.

---

## Stage 1 — Termination tools

Six tools, one per phase 1–6. Each is the agent's structured-output exit for its phase per arch §3.3. Phase 7 has no termination tool — synthesis output is the natural termination.

Each handler is a passthrough (`return args`); the wrapper validates input and output against the same schema, so semantically these tools exist to surface a typed, schema-conformant refusal/continuation payload to the frontend and eval harness.

### `terminate_out_of_scope`

| Field | Value |
|-------|-------|
| Phases | `{1}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateOutOfScope` |
| Output schema | `shared.schemas.termination.TerminateOutOfScope` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `reason: str`, `redirection_guidance: str`. Emitted at Phase 1 (intake) when the query is non-monogenic, non-CRISPR, enhancement, or germline per arch §4.7.

### `terminate_resolution_failed`

| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateResolutionFailed` |
| Output schema | `shared.schemas.termination.TerminateResolutionFailed` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `failed_entity: str`, `entity_kind: Literal["variant", "gene", "disease"]`, `attempted_queries: list[str]`, `suggestions: list[str]`. Emitted at Phase 2 when a variant/gene/disease resolution lookup fails.

### `terminate_characterization_failed`

| Field | Value |
|-------|-------|
| Phases | `{3}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateCharacterizationFailed` |
| Output schema | `shared.schemas.termination.TerminateCharacterizationFailed` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `failed_step: str`, `reason: str`, `partial_results: dict[str, Any]`. Emitted at Phase 3 when a variant-characterization step fails. `partial_results` carries whatever the phase has already accumulated (e.g., AlphaMissense score, ESM-2 score) — will be tightened to a `CharacterizationPartial` model when Stage 3 lands.

### `terminate_no_viable_strategies`

| Field | Value |
|-------|-------|
| Phases | `{4}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateNoViableStrategies` |
| Output schema | `shared.schemas.termination.TerminateNoViableStrategies` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `reason: str`, `considered_strategies: list[StrategyClass]`. Emitted at Phase 4 when no edit-strategy class is viable for the resolved variant.

### `terminate_no_viable_designs`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateNoViableDesigns` |
| Output schema | `shared.schemas.termination.TerminateNoViableDesigns` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `per_strategy_failures: dict[StrategyClass, str]`, `summary: str`. Emitted at Phase 5 when every per-strategy design pipeline failed; the failures dict is keyed by strategy class.

### `terminate_contextualization_unavailable`

| Field | Value |
|-------|-------|
| Phases | `{6}` |
| Strategy classes | — |
| Input schema | `shared.schemas.termination.TerminateContextualizationUnavailable` |
| Output schema | `shared.schemas.termination.TerminateContextualizationUnavailable` |
| Dispatch | local |
| Source | `shared/termination_tools.py` |

Fields: `unavailable_subsystems: list[str]`, `degradation_note: str`. Emitted at Phase 6 when delivery and/or clinical-pipeline subsystems cannot answer — the pipeline continues to Phase 7 with degraded contextualization noted, per arch §3.3.

---

## Stage 2 — Deterministic tools

### `lookup_variant`

| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.resolution.LookupVariantInput` |
| Output schema | `shared.schemas.resolution.LookupVariantOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_variant`) |
| Source | `services/tools-deterministic/tools/lookup_variant.py`; remote stub in `shared/resolution_tools.py` |

Resolves a variant query (HGVS / rsID / VCV ID / freeform symbol+variant) against NCBI ClinVar via the shared `NCBIClient` (`services/tools-deterministic/ncbi_client.py`). Pipeline: `esearch(db=clinvar)` → `esummary` over top hits (cap 5) → defensive parse into `ClinVarRecord` entries (`vcv_id`, `hgvs_canonical`, `gene_symbol`, `classification`, `review_status`, `last_evaluated`, `raw_clinvar_url`). Returns empty `records` list with `total_hits=0` on no-match — termination is the orchestrator's call, not this tool's. NCBI client auto-injects `api_key/tool/email`, caps concurrency at 10 req/s via `asyncio.Semaphore`, retries 429/5xx with exponential backoff up to 3 attempts, and raises `RemoteDispatchError(tool_name="ncbi_client", ...)` on exhaustion.

### `lookup_gene`

| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.resolution.LookupGeneInput` |
| Output schema | `shared.schemas.resolution.LookupGeneOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_gene`) |
| Source | `services/tools-deterministic/tools/lookup_gene.py`; HGNC client in `services/tools-deterministic/hgnc_client.py`; remote stub in `shared/resolution_tools.py` |

Resolves a gene query to an NCBI Gene record + HGNC canonical symbol + MANE Select transcript. Pipeline: if query is numeric, treat as NCBI Gene ID and skip search; otherwise `esearch(db=gene, term=<query>[Sym] AND human[Organism], retmax=1)` → `esummary` → `GET https://rest.genenames.org/fetch/symbol/<symbol>` for the canonical record. Returns all-`None` fields when the gene is unresolved (e.g., synonym for paralog). Paralog discipline is verified by a regression test (`BCL11A` → returns `BCL11A`, NOT `BCL11B`).

### `lookup_disease`

| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.resolution.LookupDiseaseInput` |
| Output schema | `shared.schemas.resolution.LookupDiseaseOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_disease`) |
| Source | `services/tools-deterministic/tools/lookup_disease.py`; remote stub in `shared/resolution_tools.py` |
| License tier | **`runtime_only`** — OMIM responses carry this posture per `resources-v1.2.md` §9 and `operational-notes.md`. Callers MUST NOT persist OMIM payloads to disk. The wrapper does not enforce this; it is a caller obligation. |

Resolves a disease query against OMIM. Calls `/api/entry/search` for the top MIM number, then `/api/entry?include=geneMap,textSectionList` for the full record. Fails fast with a `RemoteDispatchError(status_code=401, body_excerpt="Missing OMIM_API_KEY — register at https://omim.org/api")` when `OMIM_API_KEY` is empty.

### `fetch_reference_sequence`

| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.resolution.FetchReferenceSequenceInput` |
| Output schema | `shared.schemas.resolution.FetchReferenceSequenceOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/fetch_reference_sequence`) |
| Source | `services/tools-deterministic/tools/fetch_reference_sequence.py`; remote stub in `shared/resolution_tools.py` |

Fetches a sequence window from GRCh38.p14 via NCBI E-utils efetch (`db=nuccore, rettype=fasta, retmode=text`). Coordinates are 1-based inclusive; strand maps `"+"` → `strand=1`, `"-"` → `strand=2`. Enforces `end >= start` and a 100 kb window cap (violations return HTTP 422). Validates the returned sequence length matches the request and the cleaned sequence contains only `ACGTN`; mismatches raise `RemoteDispatchError`.

### `lookup_uniprot_domains`

| Field | Value |
|-------|-------|
| Phases | `{3}` |
| Strategy classes | — |
| Input schema | `shared.schemas.characterization.LookupUniprotDomainsInput` |
| Output schema | `shared.schemas.characterization.LookupUniprotDomainsOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_uniprot_domains`) |
| Source | `services/tools-deterministic/tools/lookup_uniprot_domains.py`; UniProt client in `services/tools-deterministic/uniprot_client.py`; remote stub in `shared/characterization_tools.py` |

Resolves a human protein to its UniProt accession and extracts Domain / Region / Repeat / Active site / Binding site / Motif features. Input is exactly one of `gene_symbol` or `uniprot_id` (validator-enforced). Pipeline: when given `gene_symbol`, `GET /uniprotkb/search?query=gene:<sym>+AND+organism_id:9606+AND+reviewed:true&size=1`; otherwise `GET /uniprotkb/<accession>.json` directly. Optional `protein_position` filters the returned features to those whose range contains the position. UniProt is unauthenticated; the client uses an `asyncio.Semaphore(10)` polite-pool cap. HTTP 404 from `fetch_entry` returns `None` (symmetric all-None output with the unresolved-search path).

### `characterize_variant_effect`

| Field | Value |
|-------|-------|
| Phases | `{3}` |
| Strategy classes | — |
| Input schema | `shared.schemas.characterization.CharacterizeVariantEffectInput` |
| Output schema | `shared.schemas.characterization.CharacterizeVariantEffectOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/characterize_variant_effect`) |
| Source | `services/tools-ml/ml_tools/characterize_variant_effect.py`; ESM-2 loader in `services/tools-ml/esm2.py`; gnomAD client in `services/tools-ml/gnomad_client.py`; UniProt client in `services/tools-ml/uniprot_client.py`; remote stub in `shared/characterization_tools.py` |

Phase-3 facade composing three variant-effect signals into one structured output. Pipeline: parse `hgvs_p` to `(wildtype_aa, position, variant_aa)` (handles `p.Glu7Val` and `p.E6V` formats); 422 on unparseable; concurrently kick off a gnomAD GraphQL call (AlphaMissense `in_silico_predictors` + gene `gnomad_constraint`) and a UniProt fetch for the canonical protein sequence; on UniProt return, run ESM-2 log-likelihood-ratio inference via `asyncio.to_thread` (the CPU forward pass would otherwise block the event loop). Any component that fails cleanly becomes `None` in the output; components that raise `RemoteDispatchError` propagate to the wrapper.

ESM-2 model: **real** `facebook/esm2_t33_650M_UR50D` (650M params, ~2.5 GB resident), CPU-only, lazy-loaded on first call per CLAUDE.md healthz discipline. The output `in_silico_caveat` carries the canonical Park-2022-grounded framing.

**LoGoFunc is deferred** in v1: the `logofunc` field is always `None` and `deferred_components` always includes `"logofunc"`. Reinstating it requires the bulk Zenodo lookup pipeline; tracked in `deferred-eval-extensions-v1.md`.

**Coordinate-system note.** HBB E6V (legacy) and HBB Glu7Val (modern HGVS) refer to the same SCD variant under different position conventions (the modern form counts the methionine; legacy does not). The parser returns whatever position is in the input; the orchestrator owns canonicalization at the Phase-3 layer.



| Field | Value |
|-------|-------|
| Phases | `{2}` |
| Strategy classes | — |
| Input schema | `shared.schemas.resolution.LookupDiseaseInput` |
| Output schema | `shared.schemas.resolution.LookupDiseaseOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_disease`) |
| Source | `services/tools-deterministic/tools/lookup_disease.py`; remote stub in `shared/resolution_tools.py` |
| License tier | **`runtime_only`** — OMIM responses carry this posture per `resources-v1.2.md` §9 and `operational-notes.md`. Callers MUST NOT persist OMIM payloads to disk. The wrapper does not enforce this; it is a caller obligation. |

Resolves a disease query against OMIM. Calls `/api/entry/search` for the top MIM number, then `/api/entry?include=geneMap,textSectionList` for the full record. Fails fast with a `RemoteDispatchError(status_code=401, body_excerpt="Missing OMIM_API_KEY — register at https://omim.org/api")` when `OMIM_API_KEY` is empty.

### `score_off_targets_cfd`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr, base_editing, prime_editing}` |
| Input schema | `shared.schemas.design.ScoreOffTargetsCfdInput` |
| Output schema | `shared.schemas.design.ScoreOffTargetsCfdOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_off_targets_cfd`) |
| Source | `services/tools-ml/ml_tools/score_off_targets_cfd.py`; matrix in `services/tools-ml/cfd_matrix.py`; remote stub in `shared/design_tools.py` |

Pure-Python implementation of the Doench 2016 CFD score (DOI 10.1038/nbt.3437) for SpCas9 off-target activity. Inputs are the 20-nt spacer, 20-nt off-target site, and an optional 3-nt PAM. The score is the product of per-position mismatch factors (Doench Supp. Table 19) optionally multiplied by a PAM-pair factor (Supp. Table 18). Returns the CFD score in [0, 1] plus the mismatch count. Gated to DNA-editing strategy classes (NHEJ / HDR / base_editing / prime_editing); not exposed to RNA editing.

### `score_off_targets_deep`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr, base_editing, prime_editing}` |
| Input schema | `shared.schemas.design.ScoreOffTargetsDeepInput` |
| Output schema | `shared.schemas.design.ScoreOffTargetsDeepOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_off_targets_deep`) |
| Source | `services/tools-ml/ml_tools/score_off_targets_deep.py`; loader in `services/tools-ml/crispr_m.py`; remote stub in `shared/design_tools.py` |

CRISPR-M deep off-target probability scorer wrapping a CPU PyTorch
reimplementation of the lyotvincent/CRISPR-M multi-view CNN+BiLSTM
architecture (Sun, Liu et al., MIT license). Inputs are the 20-nt
spacer, a 20-24 nt off-target site ('-' encodes a DNA bulge), and an
optional 3-nt PAM. Returns a probability in [0, 1] under model id
`crispr_m_v1`. The handler runs the CPU forward pass via
`asyncio.to_thread` so it does not block the FastAPI event loop. Model
weights are lazy-loaded on first call per CLAUDE.md healthz discipline
(~30 MB resident under the published weights).

**v1 scope deviations:**
- **Sequence-only inputs.** CRISPR-M's multi-modal epigenetic inputs
  (chromatin accessibility, methylation) require per-cell-type tracks
  that v1 has no fetching pipeline for. Deferred to v2 per
  `architecture-v2.md` §4.4.
- **Real trained weights vendored (2026-05-24).** The shipped architecture
  is an independent PyTorch reimplementation of the published CRISPR-M
  topology; weights at `services/tools-ml/vendor/crispr_m/weights.pt`
  were trained on an RTX 5090 via `training/ml-weights/scripts/train_crispr_m.py`
  with 10-fold leave-one-group-out CV on the CIRCLE-seq dataset (per-fold
  val_auroc 0.96-0.98). Fold state_dicts are averaged into a single
  ensemble checkpoint. `crispr_m.IS_PLACEHOLDER = False`; responses no
  longer carry `placeholder_untrained_weights`. Provenance + audit trail:
  `services/tools-ml/vendor/crispr_m/SOURCE_COMMIT` +
  `training/ml-weights/artifacts/logs/crispr_m_full_*.log`.

### `design_prime_edit`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{prime_editing}` |
| Input schema | `shared.schemas.design.DesignPrimeEditInput` |
| Output schema | `shared.schemas.design.DesignPrimeEditOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/design_prime_edit`) |
| Source | `services/tools-deterministic/tools/design_prime_edit.py`; remote stub in `shared/design_tools.py` |

Rule-based pegRNA enumeration for SpCas9 prime editing. v1 ships a Path-B in-house minimal implementation because the upstream `primedesign` (Pinello lab; github.com/pinellolab/PrimeDesign) is not currently on PyPI. The route parses point-substitution HGVS, fetches a reference window via a pluggable `_fetch_context_window` seam, scans both strands for NGG PAMs within +/- WINDOW_HALF nt of the variant, and emits up to 20 candidate pegRNAs ordered by nick-to-edit distance ascending. Diagnostic notes surface: `indels_not_supported_in_v1_fallback`, `no_NGG_protospacer_within_window_of_variant`, `unrecognized_hgvs_format_in_v1_fallback`, `v1_fallback_no_genomic_resolver_available`, or `v1_fallback_implementation` on success.

### `design_sgrnas`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr}` |
| Input schema | `shared.schemas.design.DesignSgrnasInput` |
| Output schema | `shared.schemas.design.DesignSgrnasOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/design_sgrnas`) |
| Source | `services/tools-ml/ml_tools/design_sgrnas.py`; R script in `services/tools-ml/rscripts/design_sgrnas.R`; bridge in `services/tools-ml/r_bridge.py`; remote stub in `shared/design_tools.py` |

sgRNA enumeration via Bioconductor `crisprDesign::findSpacers()` against
GRCh38 (`BSgenome.Hsapiens.UCSC.hg38`). The FastAPI handler forwards
inputs to an `Rscript` subprocess invocation through `r_bridge`; results
return as a list of `{spacer, pam, strand, chrom, start, end,
target_context}` candidates, capped at 200 server-side to match the
Pydantic max_length.

**v1 backend scope.** The R service lives inside `tools-ml` per
`docs/architecture-v2.md` §8.1. The R script is structurally complete
(argv/JSON I/O, error contract) but its exact `crisprDesign` API surface
(GuideSet accessors, transcript-region fallback when `target_region` is
omitted) is sketched, not verified against a live Bioconductor install —
production verification depends on the Docker image's R + Bioconductor
layer (~1.5-2 GB bloat). No CI test invokes Rscript; the Python wrapper
mocks `r_bridge.call_r_script` directly. The R script requires
`target_region` in v1; transcript-region lookup via `queryTxObject` is
deferred until the Bioconductor install is exercised end-to-end.

### `score_on_target_primary`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr, rna_editing}` |
| Input schema | `shared.schemas.design.ScoreOnTargetPrimaryInput` |
| Output schema | `shared.schemas.design.ScoreOnTargetPrimaryOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_on_target_primary`) |
| Source | `services/tools-ml/ml_tools/score_on_target_primary.py`; R script in `services/tools-ml/rscripts/score_on_target_primary.R`; bridge in `services/tools-ml/r_bridge.py`; remote stub in `shared/design_tools.py` |

Primary on-target scoring via Bioconductor `crisprScore`. Five scorer
choices: `deepspcas9`, `deephf`, `crispron` (SpCas9 family), `enpam_gb`
(AsCas12a), `rfxcas13d` (RNA Cas13d). The handler returns the scorer's
output value plus a `score_scale` flag (`zero_to_one`, `z_score`, or
`log_efficiency`) so downstream consumers know how to interpret it.

**v1 backend scope.** Same R-service backend as `design_sgrnas`. The R
script's per-scorer context-length handling (30 nt for DeepSpCas9, 23 nt
for DeepHF, 34 nt for enPAM+GB, etc.) and the `data.frame(sequence=...)`
input convention are best-effort — production verification awaits the
live Bioconductor install. No CI smoke test invokes Rscript.

### `score_rna_on_target`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{rna_editing}` |
| Input schema | `shared.schemas.design.ScoreRnaOnTargetInput` |
| Output schema | `shared.schemas.design.ScoreRnaOnTargetOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_rna_on_target`) |
| Source | `services/tools-ml/ml_tools/score_rna_on_target.py`; R script in `services/tools-ml/rscripts/score_rna_on_target.R`; bridge in `services/tools-ml/r_bridge.py`; remote stub in `shared/design_tools.py` |

RfxCas13d on-target scoring via Bioconductor
`crisprScore::getRfxCas13dScores`. Reuses the R service introduced for
`design_sgrnas` / `score_on_target_primary`. Inputs: 22-23 nt spacer +
≥30 nt transcript context; output: a scalar `rfx_cas13d_score` plus
`model_id="rfx_cas13d_v1"`. Same v1 backend caveats as the two tools
above — R API surface unverified against a live Bioconductor install,
tests mock the bridge.

### `score_on_target_independent`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr}` |
| Input schema | `shared.schemas.design.ScoreOnTargetIndependentInput` |
| Output schema | `shared.schemas.design.ScoreOnTargetIndependentOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_on_target_independent`) |
| Source | `services/tools-ml/ml_tools/score_on_target_independent.py`; loader in `services/tools-ml/deepmens.py`; remote stub in `shared/design_tools.py` |

Independent SpCas9 on-target activity scorer used to cross-validate
`score_on_target_primary` (Bioconductor crisprScore). Disagreement
between the primary and independent scores is flagged at the
orchestrator level, not here. Inputs: 20-nt spacer + ≥30-nt context
window. Output: a scalar `score` in [0, 1] tagged `scorer_id="deepmens_v1"`.

**v1 scope deviations:**
- **Real trained weights vendored (2026-05-24).** The shipped architecture
  is an independent PyTorch reimplementation of the published DeepMEns
  single-branch CNN+BiLSTM topology (Ding/Jia 2025, DOI 10.1093/bfgp/elae043);
  weights at `services/tools-ml/vendor/deepmens/weights.pt` were trained
  on an RTX 5090 via `training/ml-weights/scripts/train_deepmens.py` with
  5-fold CV on the WT-SpCas9 dataset (per-fold val_spearman ~0.84). Fold
  state_dicts are averaged into a single ensemble checkpoint.
  `deepmens.IS_PLACEHOLDER = False`; responses no longer carry
  `placeholder_untrained_weights`. Provenance + audit trail +
  redistribution legal posture (no upstream LICENSE on GitHub; CC BY 4.0
  paper + data availability statement is the operative grant):
  `services/tools-ml/vendor/deepmens/SOURCE_COMMIT` + repo NOTICE +
  `training/ml-weights/artifacts/logs/deepmens_full_*.log`. Cite DOI
  `10.1093/bfgp/elae043` when publishing scorer outputs.
- **DeepMEns vs CrnnCrispr choice.** Both DeepMEns and CrnnCrispr are
  CNN+BiLSTM ensemble on-target scorers; v1 selected DeepMEns
  (resources-v1.2.md lists it first; published per-branch topology is
  cleaner). CrnnCrispr remains an acceptable alternative — the
  `scorer_id` literal in the output schema admits both
  (`deepmens_v1` | `crnncrispr_v1`).
- **Ensembling deferred.** The "ensemble" aspect of DeepMEns is
  collapsed to a single CNN+BiLSTM tower in v1; ensembling is a v2
  concern (the cross-validation use case only needs an independent
  estimator, not an ensemble).

### `design_base_edit`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{base_editing}` |
| Input schema | `shared.schemas.design.DesignBaseEditInput` |
| Output schema | `shared.schemas.design.DesignBaseEditOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/design_base_edit`) |
| Source | `services/tools-ml/ml_tools/design_base_edit.py`; loader in `services/tools-ml/deepbe.py`; remote stub in `shared/design_tools.py` |

DeepBE base-editing design + scoring (Kim 2024, doi
10.1038/s41587-023-01792-x). Enumerates 20-nt forward-strand spacers
that place the user's `edit_position` inside the chemistry's editing
window (positions 4-8 for ABE-family, 3-9 for CBE-family), scores each
candidate with the DeepBE PyTorch reimplementation, and returns up to
5 candidates ranked by predicted efficiency. Per-candidate
`bystander_positions` list 1-based spacer positions of editable target
bases inside the window other than the user's `edit_position`.

**v1 scope deviations:**
- **Path B placeholder weights.** Upstream DeepBE
  (github.com/NahyeKim/DeepBE) is TensorFlow 2.x; the `tools-ml`
  container is PyTorch-CPU-only (resources-v1.2.md §6 #16 explicitly
  warns against mixing TF + PyTorch in one container). v1 reimplements
  the prediction surface in PyTorch with UNTRAINED placeholder weights
  (fixed RNG seed 1732). Every response carries a
  `placeholder_untrained_weights` note. See
  `services/tools-ml/vendor/deepbe/SOURCE_COMMIT` for the operator
  handoff procedure.
- **Full-distribution outcome prediction collapsed.** The published
  DeepBE predicts the full edit-outcome distribution across 63 BE x
  Cas9 nickase variants. v1 collapses this to a single
  (efficiency, purity) tuple per candidate — sufficient for the
  Phase-5 orchestrator-level decision but loses bystander outcome
  detail. Deferred to v2 once real weights are vendored.
- **Forward strand only.** v1 only emits forward-strand candidates
  (`strand="+"`); reverse-strand enumeration is deferred. A
  `reverse_strand_enumeration_deferred` note is appended
  unconditionally.

### `score_prime_edit`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{prime_editing}` |
| Input schema | `shared.schemas.design.ScorePrimeEditInput` |
| Output schema | `shared.schemas.design.ScorePrimeEditOutput` |
| Dispatch | remote (`http://tools-ml:8003/tools/score_prime_edit`) |
| Source | `services/tools-ml/ml_tools/score_prime_edit.py`; loader in `services/tools-ml/pridict2.py`; remote stub in `shared/design_tools.py` |

PRIDICT2.0 pegRNA efficiency scorer (Mathis 2024, doi
10.1038/s41587-024-02268-2). Inputs: 20-nt spacer + 8-15 nt PBS + 10-30
nt RT template + ≥30 nt flanking target context. Output: a scalar
`pridict_score` in [0, 1] tagged `model_id="pridict2_v1"`, plus an
`e_pridict_chromatin_modifier` field that is always `None` in v1.

**v1 scope deviations:**
- **Path B placeholder weights.** Upstream PRIDICT2
  (github.com/uzh-dqbm-cmi/PRIDICT2) was NOT vendored — clone is
  blocked by the development sandbox under its
  Untrusted-Code-Integration policy. v1 ships a faithful PyTorch
  reimplementation of the published transformer-based architecture
  (2-layer transformer encoder, 4 heads, dim 32) with UNTRAINED
  placeholder weights (fixed RNG seed 1733). Every response carries a
  `placeholder_untrained_weights` note. See
  `services/tools-ml/vendor/pridict2/SOURCE_COMMIT` for the operator
  handoff procedure.
- **Input encoder simplified.** The published PRIDICT2.0 separates
  spacer / RTT / PBS as distinct encoder branches with attention over
  secondary-structure features. v1 concatenates all four input strings
  into a single token sequence with positional encoding. Acceptable
  for placeholder operation; revisit at real-weights vendor time.
- **ePRIDICT chromatin modifier deferred.** The
  `e_pridict_chromatin_modifier` output field is always `None` in v1
  regardless of `IS_PLACEHOLDER`. Wiring ePRIDICT
  (github.com/Schwank-Lab/epridict) on top is unconditionally
  deferred to v2. An `e_pridict_chromatin_modifier_deferred_v1` note
  is appended unconditionally.

### `search_off_targets_crispritz`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr, base_editing, prime_editing}` |
| Input schema | `shared.schemas.design.SearchOffTargetsCrispritzInput` |
| Output schema | `shared.schemas.design.SearchOffTargetsCrispritzOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/search_off_targets_crispritz`) |
| Source | `services/tools-deterministic/tools/search_off_targets_crispritz.py`; subprocess wrapper in `services/tools-deterministic/crispritz_client.py`; remote stub in `shared/design_tools.py` |

CRISPRitz (Pinello lab, github.com/pinellolab/CRISPRitz) variant-aware
off-target search (resources-v1.2.md §6 #3). Wraps the upstream
`crispritz.py search` CLI as a subprocess and parses its
`.targets.txt` TSV into a sorted list of `OffTargetSite` records
(ascending by mismatch count). The Dockerfile installs bowtie /
bowtie2 from apt (CRISPRitz's index-build dependency); the CRISPRitz
binary itself is operator-installed via bioconda post-deploy. Inputs:
`{spacer (20-24 nt), pam (3-6 nt with N), max_mismatches (0-6),
max_dna_bulges (0-2), max_rna_bulges (0-2)}`. Output cap: 10,000
sites.

**v1 scope deviations:**
- **Path B placeholder.** Upstream CRISPRitz
  (github.com/pinellolab/CRISPRitz) is NOT distributed on PyPI
  (`pip index versions crispritz` 404s as of 2026-05-12); the
  canonical install is bioconda
  (`conda install -c bioconda crispritz`), which adds a ~500 MB
  micromamba layer to the image. v1 takes the Path-B
  posture: the image ships a placeholder index directory at
  `/data/grch38_index_placeholder` and the
  `CRISPRITZ_GENOME_INDEX` env var defaults to that path. When the
  env var matches the placeholder, the client short-circuits and
  returns an empty result with a `placeholder_index_active` note.
- **Binary may be absent.** If `crispritz.py` itself is missing from
  PATH (`FileNotFoundError`), the client returns an empty result with
  a `v1_placeholder_crispritz_not_installed` note rather than
  raising. The orchestrator treats that as "off-target search
  unavailable for this query."
- **No genome index baked.** Real GRCh38 index baking would add
  ~3 GB to the image; v1 defers that to operator action. v2 may
  mount the index from Cloud Storage per
  `docs/architecture-v2.md` §4.4 hard sub-decision.
- **Single-guide invocation only.** v1 invokes CRISPRitz once per
  request; batched multi-guide invocations are deferred.

### `lookup_validated_off_targets`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{nhej, hdr, base_editing, prime_editing}` |
| Input schema | `shared.schemas.design.LookupValidatedOffTargetsInput` |
| Output schema | `shared.schemas.design.LookupValidatedOffTargetsOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/lookup_validated_off_targets`) |
| Source | `services/tools-deterministic/tools/lookup_validated_off_targets.py`; sqlite client in `services/tools-deterministic/crispr_offt_client.py`; remote stub in `shared/design_tools.py` |

Empirical off-target priors lookup against the CRISPRoffT database
(UTHealth CCSM, ccsm.uth.edu/CRISPRoffT/; resources-v1.2.md §6 #11).
Queries a local sqlite index keyed by spacer with optional
`target_gene` / `cell_type` narrowing. Returns up to 500 entries
plus a spacer-wide `total_db_hits` count.

**v1 scope deviations:**
- **Empty database scaffold.** The CRISPRoffT bulk download license
  ("academic-free posture" per UTHealth CCSM convention) was NOT
  formally confirmed as redistribution-cleared at v1 build time. The
  image ships an empty sqlite scaffold only; the Dockerfile baking
  step (`wget` + `sqlite3` import) is staged but commented out
  pending operator license confirmation. The operator handoff is
  documented at
  `services/tools-deterministic/vendor/crispr_offt/SOURCE_COMMIT`.
- **Unavailable-db degradation.** When the sqlite file at
  `CRISPR_OFFT_DB_PATH` is missing OR the `off_targets` table is
  empty OR the schema is incompatible, the client returns an empty
  entry list with `notes=["crispr_offt_db_unavailable"]` rather than
  raising. The orchestrator treats that as "no empirical prior
  available."
- **No HTTP fallback.** v1 does NOT include the runtime-HTTP-scraping
  fallback flagged in the Stage-2 plan; if the local index is
  unpopulated, callers get the unavailable note and no live web
  lookup is attempted. Deferred.

### `design_epegrna_linker`

| Field | Value |
|-------|-------|
| Phases | `{5}` |
| Strategy classes | `{prime_editing}` |
| Input schema | `shared.schemas.design.DesignEpegrnaLinkerInput` |
| Output schema | `shared.schemas.design.DesignEpegrnaLinkerOutput` |
| Dispatch | remote (`http://tools-deterministic:8002/tools/design_epegrna_linker`) |
| Source | `services/tools-deterministic/tools/design_epegrna_linker.py`; in-process wrapper in `services/tools-deterministic/peglit_client.py`; remote stub in `shared/design_tools.py` |

epegRNA structured-linker enumerator inspired by pegLIT (Nelson 2022,
github.com/sshen8/peglit; resources-v1.2.md §6 #8) and backed by
ViennaRNA's RNAfold binary (resources-v1.2.md §6 #15). For a given
`pegrna_3prime_extension` (PBS + RT template) and target scaffold
motif (`sgRNA_F+E` / `tevopreQ1` / `mpknot`), the tool enumerates 12
random linkers of the requested length (default 8 nt), folds each
`extension + linker + motif_anchor` concatenation via RNAfold, and
returns up to 20 candidates ranked by MFE ascending (more-negative
MFE first = more stable structure). Each candidate carries a
`has_structural_clash` flag — True when any base inside the PBS+RT
region is paired with anything outside it (i.e., the motif is
engaging the RT template, which pegLIT is specifically designed to
prevent).

**v1 scope deviations:**
- **Path B in-house subset.** Upstream pegLIT
  (github.com/sshen8/peglit) is NOT distributed on PyPI as of
  2026-05-12 (`pip index versions peglit` 404s); a fresh `git clone`
  of the upstream package was blocked by the development sandbox's
  Untrusted-Code-Integration policy. v1 reimplements pegLIT's
  enumeration + scoring surface in pure Python with a fixed RNG seed
  (`_RNG_SEED = 20260512`), driven by RNAfold from the apt
  `vienna-rna` package. Every response carries a
  `v1_fallback_implementation` note. The upstream weighting heuristics
  (per-position GC-content priors, motif-specific anchor topologies)
  are NOT reproduced — the v1 ranker uses raw MFE only.
- **Motif anchor hard-coded.** The `tevopreQ1` and `mpknot` motif 3'
  anchor sequences are short hard-coded placeholders. The full
  pegLIT pipeline folds the complete pegRNA (spacer + scaffold +
  extension); v1 folds only `extension + linker + motif_anchor`,
  which is sufficient for clash detection but misses scaffold-side
  pairings.
- **Binary may be absent.** If RNAfold is missing from PATH the
  client returns an empty candidate list with `rnafold_not_installed`
  appended to notes. RNAfold returning non-zero raises
  `RemoteDispatchError` -> the route surfaces HTTP 500.
- **RNG-driven enumeration.** v1 enumerates random linkers, not the
  full 4^k linker space. The fixed seed guarantees reproducibility
  but the chosen candidates are not exhaustive.
