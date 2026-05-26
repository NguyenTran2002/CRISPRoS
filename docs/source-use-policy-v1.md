# Source Use Policy (v1)

**Status:** Authoritative methodology document for how this project authors derivative content from copyrighted source material. Companion to `architecture.md` (system design) and `resources.md` (manifest of sources).

**This is not a license.** This document does not grant rights. It documents *our* methodology for handling copyrighted source material when authoring derivative works (source briefs, gold-layer extractions). The project's own license (governing how others may use our code and derivative content) lives separately and is deferred for v1.

---

## 1. Purpose and Scope

This project builds an open-source agentic LLM system for CRISPR therapy reasoning. The system grounds its reasoning in primary scientific literature, regulatory filings, and authoritative databases. A meaningful portion of that source material is copyrighted (paywalled journal articles, proprietary database content) and cannot be redistributed verbatim.

The system therefore operates on **derivative works we author**: source briefs that summarize and structure key claims from each source paper, and gold-layer JSON catalogs that extract specific atomic facts from authoritative sources. These derivative works are committed to the public repository; the underlying source PDFs are never redistributed.

This document specifies the methodology by which we author these derivative works. It applies uniformly to all source material regardless of publisher, license, or AI-restriction notices. We do not selectively bow to publisher policies; we apply the same fair-use principles universally.

---

## 2. The Eight-Point Fair-Use Methodology

Every source brief and gold-field extraction in this project conforms to all eight points below.

1. **Source briefs are derivative works for academic research purposes.** The project is a graduate-level applied data science final project; the system is positioned for academic, research, and educational use. Derivative works produced for these purposes are within the scope of fair use under US copyright doctrine, with parallel allowances in most jurisdictions.

2. **Each brief is substantially shorter than its source.** Typical target: under 20% of source length. A 25-page review paper produces a 3-5 page source brief. Briefs do not approach length-substitutability with the original.

3. **Briefs are transformatively reorganized around the subsystem's reasoning needs, not the source's own narrative structure.** A delivery-feasibility brief on a multi-topic paper extracts and reorganizes the delivery-relevant content around our specific reasoning questions. We do not reproduce the paper's section structure or narrative arc.

4. **Atomic factual claims are extracted liberally.** Facts (mechanisms, dates, sample sizes, sequences, gene names, dose levels, FDA approval status) are not copyrightable. Briefs extract atomic facts directly from sources and reorganize them per (3).

5. **Direct quotes are used sparingly.** Only when exact wording matters — e.g., a specific sgRNA sequence, a regulatory definition, a contested claim where paraphrase risks distortion. Quotes are short (typically a phrase or single sentence) and properly attributed.

6. **Every factual claim cites the source.** Each claim in a brief is traceable to a specific section, page, or table in the source paper. A reader of the brief can locate the underlying assertion in the original.

7. **Our analytical voice is distinguished from paraphrased content.** Editorial commentary ("this paper is the canonical source for X" or "this finding contrasts with Y") is clearly separated from extraction of source claims. The reader of a brief always knows which content is *from* the source vs. *about* the source.

8. **Source PDFs are never redistributed.** Working copies of paywalled or copyrighted PDFs reside only in the gitignored `papers/` folder of a developer's local environment, acquired via institutional access. The public repository points to source papers via DOI/URL only; users acquire papers themselves through their own access channels.

These eight principles apply uniformly. We do not vary the standard based on publisher policy, AI-restriction notices on PDFs, or license tier. The standard is sufficient for academic and research-grade open-source release.

---

## 3. License-Tier Classification

Every source in `resources.md` carries a `license_tier` field. The semantics:

- **`cc_by_redistributable`** — source is published under CC BY (or compatible terms) that permit redistribution with attribution. Examples: Pacesa 2024 *Cell*, Raguram 2022 *Cell*, Lummerstorfer 2026 *Drug Deliv*. Even for these sources, we still author source briefs (for context-budget and reading-uniformity reasons per `architecture.md` §3.6); the license tier records that we *could* redistribute the full text if needed.

- **`derivative_fair_use`** — source is paywalled / traditional copyright, or has restrictive open-access terms (CC-BY-NC, CC-BY-ND, CC-BY-NC-ND). We do not redistribute the full text. We author derivative source briefs per the eight-point methodology in §2. Examples: NEJM clinical primaries, Nature/Nat Biotechnol research articles, Wu 2026 *Small Methods* (CC-BY-NC-ND).

- **`runtime_only`** — source is queried at runtime via an external API (e.g., OMIM, ClinicalTrials.gov). Cached responses are ephemeral per-task and never persisted to the repo as redistributable content. Atomic facts extracted from these queries may be committed to the gold-layer JSON catalog (facts are not copyrightable); full responses are not.

- **`user_session`** — v2 only. User-uploaded papers extending the system's corpus for a single session. Never persisted to the system beyond the session; never redistributed.

The classifier informs our handling at corpus build time and gold-layer construction, not the agent's runtime behavior. The agent itself does not reason about license tiers.

---

## 4. Source Brief Authoring Workflow

For each source paper in `resources.md` §1:

### 4.1 Source acquisition

Working copies of source PDFs are acquired via institutional access (UChicago library subscription) and stored in the gitignored `papers/` folder. Open-access papers are downloaded directly. Paywalled papers are accessed through the institution's licensing agreements with publishers. Inter-library loan, author requests, and PMC author manuscripts are fallbacks where institutional access is incomplete.

This acquisition is the developer's own use as an authorized institutional user. It is not redistribution.

### 4.2 Schema definition

Each subsystem has a defined source-brief schema. Briefs for the strategy taxonomy subsystem are organized around edit-strategy classification questions; delivery briefs around tissue-accessibility and delivery-vehicle questions; clinical-pipeline briefs around trial-status and approval questions. Schema is defined once per subsystem; individual briefs follow the subsystem schema.

### 4.3 LLM-assisted extraction

Source briefs are extracted using **Kimi K2.6 via Fireworks AI** (model identifier `fireworks/kimi-k2p6`), which has vision capability for processing source PDFs.

The extraction prompt instructs the model to:
- Extract atomic factual claims from the source paper
- Organize claims around the subsystem's question framing (transformative reorganization per methodology point 3)
- Provide a verbatim source quote and section/page citation for every claim
- Distinguish editorial commentary from paraphrased content
- Stay under 20% of source length
- Use direct quotes sparingly

The extraction is run with **`temperature=0.95`** (locked 2026-05-24 as `DEFAULT_AUTHOR_TEMPERATURE` in `scripts/author_brief.py`). The 0.95 value is the empirically-best authoring temperature per the strategy-taxonomy 4×5 sweep documented in `docs/plans/2026-05-23-stage-5-kimi-params-backward-fix.md` — it eliminates the literal-sequence typos, intra-brief consistency drift, and class-name over-specification that temperature=0 produced, without the over-enumeration pathology of temperature=1.0. This authoring temperature is intentionally distinct from `kimi_params.TEMPERATURE = 1.0`, which is the Stage-5 runtime/inference default. The extraction LLM identity, sampling temperature, and prompt version are pinned in brief metadata for audit; the current authoring prompt is at `PROMPT_VERSION = "v3.1"` (the v2 self-critique pass was removed in v3 after the 5-brief sweep showed it added ~25-50% token cost without reliably catching semantic errors). Pipeline-authored briefs commit with `verified_by_human: false`; the flag flips only after the human-driven V3+K-prime + F3 verification methodology in `docs/brief-verification-methodology-v1.md` passes.

### 4.4 Human spot-verification

A sample of extracted claims is manually verified against the source PDF using the embedded quotes. Where discrepancies are found, the brief is corrected. The author certifies that spot-verification was performed by setting `verified_by_human: true` in the brief metadata.

Empirically, with Kimi K2.6 as the extraction model, page citations are accurate to within ±1 page at page boundaries — when a sentence near the end of one page references a figure on the next page, the model occasionally anchors the citation to the figure's page rather than the sentence's page. Spot-verifiers should sweep adjacent pages when a cited claim is not on the printed page given. This is a model-specific limitation, not a methodology gap; future extraction-model swaps (per `resources-v1.2.md §8`) may resolve it without methodology change.

### 4.5 Snapshot

Each brief is committed with metadata: extraction date, extraction LLM identifier, source DOI, source PDF acquisition date, brief schema version, verified-by-human flag. Briefs are version-pinned alongside corpus version metadata in eval reports.

### 4.6 Output

Briefs are committed to the public repository under `source-briefs/<subsystem>/<paper-id>.md`. The committed brief is what the production system reads at runtime. Source PDFs remain in gitignored `papers/` for developer verification only.

---

## 5. Gold-Layer Extraction Workflow

The gold layer is a versioned, snapshotted JSON catalog of structured ground-truth fields used by Tier 2 evaluation. Per `architecture.md` §5.3, the workflow:

### 5.1 Source acquisition

For each Tier 2 adversarial category, manually identify and download authoritative primary sources (FDA labels, EMA EPARs, ClinicalTrials.gov NCT records, PubMed abstracts via Entrez, ClinVar VCV records, HGNC paralog tables, OMIM gene-phenotype maps, peer-reviewed paper supplementary materials).

Public-domain sources (FDA labels, ClinicalTrials.gov, PubMed) are committed-as-acquired. Copyrighted sources (paywalled paper supplementary materials) are handled per §4 — derivative extraction only.

### 5.2 Schema definition

Per Tier 2 category and per eval-case anchor, define the JSON schema of atomic fields to be tested. Each field corresponds to one binary entailment check the classifier will perform.

### 5.3 LLM-driven extraction

Gold fields are extracted via the same Kimi K2.6 pipeline as source briefs. Extraction includes verbatim quotes and source locations per field for spot-verification.

### 5.4 Spot verification

Sample of extracted fields verified against source documents. Errors corrected; verification certified in metadata.

### 5.5 Snapshot

Each gold-field record carries `snapshot_date`, `source_url`, `source_fetched_on`, `extraction_llm_id`, and `quote` fields. The gold layer is version-pinned alongside LLM model identifier and corpus version metadata in eval reports.

The gold layer is constructed once per eval refresh and reused across evaluation runs. Live web fetches at scoring time are explicitly avoided to preserve eval reproducibility.

### 5.6 Output

Gold layer committed under `gold-layer/<category>/<entity>.json`.

---

## 6. Per-Source License Caveats

Specific entries in the corpus or gold-layer source list have license complications worth flagging.

### 6.1 Wu 2026 *Small Methods* (CC-BY-NC-ND 4.0)

The ND clause technically prohibits derivative redistribution. Under the project's uniform fair-use methodology, our authoring of a derivative source brief is consistent with academic use, but for this entry specifically:

- Brief is paraphrase-only. No verbatim excerpts even short ones, beyond what minimum specificity requires.
- Brief is treated identically to paywalled `derivative_fair_use` entries despite Wu 2026's open-access status.
- If the project's open-source posture is later challenged on this entry, the safest fallback is to drop the entry and rely on `§1.2` entries 1-6 alone for LNP delivery context.
- Disclosed in `resources.md` §1.2 entry 7.

### 6.2 LAB-Bench (CC-BY-SA 4.0)

ShareAlike clause means derivative eval data we generate from LAB-Bench items must itself be released under CC-BY-SA 4.0 — *not* CC BY 4.0. For our project:

- Eval items DIRECTLY DERIVED from LAB-Bench questions are released CC-BY-SA 4.0.
- Our independently authored eval cases (TTR/SCD/PCSK9/NCF1 in `resources.md` §2) are unaffected and remain under our project's license tier.
- The eval-suite README flags which subset is CC-BY-SA-encumbered.

### 6.3 GeneTuring (CC-BY-NC 4.0)

NC clause restricts commercial use. For our academic project this is fine. For any future commercial extension:

- We cannot release a fine-tuned model commercially based on GeneTuring training data.
- Eval-only (read-only) use is fine and is our intended use.
- The eval-suite README flags this distinction.
- Sampled test items only; raw GeneTuring dataset is not redistributed in our repo.

### 6.4 OMIM (proprietary)

OMIM is free for academic use but data redistribution requires licensing. For our project:

- Runtime queries only. OMIM responses are cached ephemerally per-task, never persisted to the repo as redistributable content.
- Atomic facts extracted from OMIM (e.g., "BCL11A is OMIM 606557") are facts and may be committed to gold-layer JSON.
- Full OMIM gene-disease summaries or clinical descriptions are not committed.
- For users who want a downloadable disease-gene corpus for offline reasoning, the project will document Orphanet (CC BY 4.0) or HPO (custom-but-redistributable) as alternatives.

### 6.5 NEJM (traditional copyright with explicit "no AI training" notice on PDFs)

NEJM PDF footers assert a contract restriction on using NEJM content to train LLMs. We are not training LLMs — we are using a separately-trained LLM (Kimi K2.6) to extract facts from NEJM papers for human-supervised derivative source briefs. This is reading-with-AI-assistance, not training.

For NEJM source briefs specifically, we apply the eight-point methodology with extra care:
- Briefs are extra-clearly transformatively organized around our use case
- Citations identify specific sections (e.g., "Methods, p. 1655") rather than paraphrasing in ways that obscure source location
- Briefs are kept substantially shorter than source
- Our analytical voice is clearly distinguished from paraphrased content

Same standard we apply universally; NEJM gets no special handling that softens the methodology.

### 6.6 Springer Nature (NEJM is published by MMS but Nature, Nat Biotechnol, Nat Med, Nat Genet by Springer)

Springer Nature's Terms allow text and data mining for non-commercial research per their TDM policy. The project's source-brief methodology is consistent with this policy. For Nature-family papers we apply the eight-point methodology without additional caveats.

### 6.7 Elsevier (Cell Press)

Cell-published papers in our corpus (Pacesa 2024, Raguram 2022, Banskota 2022) are CC BY 4.0 open-access. No additional restrictions; full text is technically redistributable, though we still author derivative briefs for system uniformity.

---

## 7. Verification Cadence

Source licensing changes over time. Re-verification schedule:

- **Paywalled paper licenses: every 12 months.** Publishers have changed AI-related terms in 2024-2025 (e.g., AAAS/*Science* added explicit AI text-and-data-mining language in 2024). Annual re-check protects against silent term changes.
- **Open-source software licenses: on each major release.** AlphaMissense changed from CC-BY-NC-SA to CC-BY in March 2024 — this kind of change can happen elsewhere. Re-verify when a dependency upgrades.
- **ClinVar VCV classifications: every 6 months.** Classifications can drift from VUS to LP/P or vice versa.
- **ClinicalTrials.gov NCT records: every 6 months for active-recruitment trials.** Status fields, primary outcome reporting can change.

The verification cadence is itself a project deliverable — a brief audit document produced at each cadence interval, committed to the repo as `verifications/YYYY-MM.md`.

---

## 8. Limitations and Scope

This methodology is sufficient for:
- Academic research projects
- Educational use
- Graduate-level final projects
- Open-source release for research-grade audiences

This methodology is *not* sufficient for:
- Commercial extension of the system without separate legal review
- Contexts where the project authors are not the end users / direct beneficiaries of the academic/research use exception
- Jurisdictions where fair-use principles are weaker than in the US (some EU member states have narrower research exceptions; review per-jurisdiction if the project is hosted or distributed there)

If this project ever pivots to commercial use, every entry tagged `derivative_fair_use` or `runtime_only` in `resources.md` requires re-evaluation. Some entries (Wu 2026, GeneTuring, OMIM) become unsuitable for commercial use without negotiated licenses. The eight-point methodology itself remains applicable; the *scope* under which it justifies use changes.

---

## 9. Author Acknowledgement

This methodology is an applied judgment about how to handle a specific class of academic-research derivative work. It is not legal advice. The project author (a graduate student at UChicago) makes these choices informed by:

- US copyright doctrine on fair use (17 U.S.C. § 107)
- Standard practice in academic research-software projects
- Institutional precedent at UChicago for graduate-project derivative-works handling

This document records the choices made and the reasoning. It does not assert that these choices are legally bulletproof in all jurisdictions and against all challenges. It does assert that the choices are defensible under standard fair-use principles for the specific scope (academic research) the project occupies.

If the project's scope changes, this methodology must be re-evaluated.

---

*End of source-use-policy v1. This document is the authoritative methodology for derivative-works authoring throughout the project. Changes after lock-in must be deliberate and tracked.*
