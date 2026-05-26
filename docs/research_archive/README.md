# Research Archive (NOT AUTHORITATIVE)

> **WARNING:** The documents in this folder are NOT authoritative for current implementation decisions. They are research-call outputs from the planning phase, preserved for historical context. **For current authoritative decisions, see `docs/` root.**

## 1. Why this archive exists

Six research outputs informed the locked design of CRISPRoS:

- A scoping survey that established the project's landscape and feasibility
- Four targeted research calls that informed specific architectural and eval choices
- A model-selection decision document that locked in the production LLM

These outputs are preserved because:

1. **Citation provenance.** The locked docs synthesize these findings; the archive is where the primary citations live.
2. **Decision archaeology.** Future-you (or a future Claude Code session) may want to understand *why* a specific choice was made.
3. **Revisit material.** `deferred-eval-extensions-v1.md` §8 explicitly points to specific archive sections for items that may be revisited in v2 or later.

## 2. Per-doc summary

Each archive doc has a long original filename plus a conceptual short name used throughout the locked docs. The table in §3 maps between them.

| Conceptual name | What it covers | When to consult it |
|-----------------|----------------|-------------------|
| **Scoping survey** | Original landscape survey of CRISPR therapeutic + computational design landscape (2023-2026). Predates research calls 1-4. Contains the original case for project differentiation against CRISPR-GPT. | Recovering the project's foundational framing. Mostly superseded by `architecture-v2.md` §1-§2. |
| **Architecture validation (research call 1)** | Validation of the proposed architecture against 2024-2026 biomedical agentic LLM best practices. Recommendations for tool stack (off-target scorers, base/prime editing scorers, variant effect predictors). | Tool-stack rationale. CRISPR-DIPOFF / CRISPR-M / CRISPR-Net comparison. Variant effect predictor recommendations (LoGoFunc, popEVE). |
| **Eval case selection (research call 2)** | Locked eval cases (SCD deep, TTR/PCSK9/NCF1 secondaries, CPS1 adversarial probe). Full variant menus per case before scope-down. | Recovering original variant menus for cases where v1.2 narrowed the variant set. Specifically referenced from `deferred-eval-extensions-v1.md` §3. |
| **Failure modes (research call 3)** | Documented LLM failure modes that ground the Tier 2 adversarial categories A1-A11. Citations for each failure mode from the 2023-2026 LLM-evaluation literature. | Recovering primary citations for Tier 2 categories. Verifying that a specific Tier 2 test phrasing is grounded in the literature. |
| **Paper corpus (research call 4)** | Canonical 2024-2026 paper corpus per subsystem (strategy taxonomy, delivery feasibility, clinical pipeline). Authoritative paper recommendations with license analysis. | Recovering rationale for specific corpus paper inclusions. Note: the verification DR (resources-v1.2 §0.1) corrected several claims here — see §4 below. |
| **Model selection decision** | LLM choice rationale: Kimi K2.6 selected for v1, Gemini 3.1 Pro and Opus 4.7 as fallbacks. Benchmark comparison against GPT-5.5 and DeepSeek V4 Pro. | Understanding the LLM choice. Note: this doc is largely absorbed into `resources-v1.2.md` §8 and `architecture-v2.md` §8.5. |

## 3. Filename mapping (path resolution)

The locked docs occasionally reference research-archive docs by absolute paths under `/mnt/project/`. Those paths are stale; the actual files live here in `research_archive/` with the long original filenames.

If you encounter a stale path like `/mnt/project/X_Y_Z.md` in the locked docs, the translation rule is:

- `/mnt/project/` → `docs/research_archive/`
- Underscores between words → spaces
- Double-underscores (`__`) → `: ` (colon-space)

Concrete mapping for each archive doc:

| Conceptual name | Stale path in locked docs | Actual file in this folder |
|-----------------|---------------------------|----------------------------|
| Scoping survey | `/mnt/project/CRISPR_Therapeutic_and_Computational_Design_Landscape__2023-2026_Scoping_Survey_for_Agentic-LLM_Project.md` | `CRISPR Therapeutic and Computational Design Landscape: 2023-2026 Scoping Survey for Agentic-LLM Project.md` |
| Architecture validation | `/mnt/project/Open-Source_Agentic_LLM_for_CRISPR_Therapy_Reasoning__Architectural_Validation_and_2024-2026_Advances.md` | `Open-Source Agentic LLM for CRISPR Therapy Reasoning: Architectural Validation and 2024-2026 Advances.md` |
| Eval case selection | `/mnt/project/Eval_Case_Set_for_Open-Source_Agentic_LLM_in_CRISPR_Therapy_Reasoning__Design_Memo.md` | `Eval Case Set for Open-Source Agentic LLM in CRISPR Therapy Reasoning: Design Memo.md` |
| Failure modes | `/mnt/project/Documented_LLM_Failure_Modes_for_Building_Tier-2_Adversarial_Tests_in_CRISPR_Therapy_Reasoning_Agents.md` | `Documented LLM Failure Modes for Building Tier-2 Adversarial Tests in CRISPR Therapy Reasoning Agents.md` |
| Paper corpus | `/mnt/project/Canonical_2024-2026_Paper_Corpus_for_an_Open-Source_Agentic_CRISPR_Therapy_Reasoning_System.md` | `Canonical 2024-2026 Paper Corpus for an Open-Source Agentic CRISPR Therapy Reasoning System.md` |
| Model selection | `/mnt/project/model_selection_decision.md` | `model_selection_decision.md` |

The locked docs were not surgically updated to use the new paths because the translation is mechanical and one-time-documented here is sufficient. If a future doc revision makes substantive edits to a section that contains a stale path, update the path then; otherwise leave the references as-is.

## 4. Corrections — claims in archive docs that were SUPERSEDED

The verification DR pass (documented in `resources-v1.2.md` §0.1) corrected several specific claims that appear in the archive docs. **Do not cite these archive claims as primary truth without checking against the locked docs.**

| Archive claim | Correction | Authoritative source |
|---------------|------------|---------------------|
| Wan et al. *Nat Med* 2026 is the VERVE-102 Phase 1 readout | Wan 2026 is **YOLT-101** (YolTech Therapeutics, NCT06458010), NOT VERVE-102 (Verve Therapeutics, NCT06164730). Same therapeutic class (GalNAc-LNP ABE targeting PCSK9) but distinct programs from distinct sponsors. VERVE-102 still has no peer-reviewed Phase 1b paper. | `resources-v1.2.md` §1.3 entry 15a, `architecture-v2.md` §5.5 A8 |
| CRISPR-DIPOFF is CC-BY licensed | **Not verified.** The GitHub repo at `tzpranto/CRISPR-DIPOFF` has no LICENSE file. v1.2 swapped to **CRISPR-M** (`lyotvincent/CRISPR-M`, MIT-licensed) for clean license posture. | `resources-v1.2.md` §6 entry 4 |
| LAB-Bench license is "custom" | Actual license is **CC-BY-SA 4.0** per HuggingFace dataset card. ShareAlike clause means derivative eval data must be released under CC-BY-SA. | `resources-v1.2.md` §4 entry 2, `source-use-policy-v1.md` §6.2 |
| Wu 2026 *Small Methods* is "open access" | Actual license is **CC-BY-NC-ND 4.0**. The ND restriction means paraphrase-only briefs (no verbatim excerpts even short ones). | `resources-v1.2.md` §1.2 entry 7, `source-use-policy-v1.md` §6.1 |
| TTR p.Phe44Ser / F44S is a real ClinVar variant | Could not be located in ClinVar. Possible v1.0 transcription error (literature documents F84L which is leucine, not serine). v1.2 dropped F44S without replacement. | `resources-v1.2.md` §2.2, `deferred-eval-extensions-v1.md` §3.1 |
| pegLIT GitHub URL is `Liu-Lab-NIH/pegLIT` | URL does not exist. Canonical is `github.com/sshen8/peglit`. | `resources-v1.2.md` §6 |
| CRISPRoffT first author is "Zhang et al." | First author is **Wang et al.** (Grant Wang, McWilliams School of Biomedical Informatics). | `resources-v1.2.md` §6 |

In addition to specific corrections, the archive docs in some places enumerate variant lists and adversarial test cases that v1.2 cut to maintain narrow-eval scope. Those cuts are documented in `deferred-eval-extensions-v1.md`. Items in archive docs but not in `deferred-eval-extensions-v1.md` are simply not in v1 scope; do not implement them without explicit confirmation.

## 5. Reading guidance for Claude Code

**Default behavior: do not read archive docs at session start.** They are large (~150K+ tokens combined) and not authoritative. Reading them costs context window for material that's already absorbed into the locked docs.

**Read an archive doc only when:**

- A specific section of a locked doc explicitly points to an archive section (e.g., `deferred-eval-extensions-v1.md` §8 lists specific archive references)
- Verifying a citation in a locked doc against the original research call output
- Recovering full reasoning behind a deferred item that may be revisited
- The user explicitly asks for archive context

**When you do read an archive doc:**

- Check this README's §4 corrections list first — that specific claim may have been superseded
- Look for the conceptual name first (the table in §2) before opening the file with the long filename
- Cite the archive doc by its conceptual name in any output, not by its long filename
