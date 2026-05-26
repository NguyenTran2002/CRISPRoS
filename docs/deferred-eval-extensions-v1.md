# Deferred Eval Extensions (v1)

**Status:** Authoritative record of items dropped from the v1 eval methodology, preserved for potential future revisit. Companion to `architecture-v2.md` (system design), `resources-v1.2.md` (manifest of sources), and `source-use-policy-v1.md` (derivative-works methodology).

**These items are not abandoned.** They are deferred. Each entry below has peer-reviewed biological grounding from the literature; what made each unsuitable for v1 is documented per entry. If the conditions under which these items become suitable for inclusion change (new published benchmarks, domain-expert review, license clarification), revisiting this document is the starting point.

---

## 1. Purpose

This document preserves three categories of work that the v1 methodology audit chose not to include:

- **Constructed adversarial test cases**: cases where peer-reviewed biology grounds the test answer, but the *test phrasing* was constructed by us. The methodology principle (every eval check grounds in a database or peer-reviewed source, not project-author judgment) excludes these even when the underlying biology is solid.
- **Variant counts beyond narrow-eval breadth scope**: variants that were enumerated as available candidates in the case-selection research call but are not load-bearing for the secondary cases' breadth-not-depth coverage.
- **Reusable benchmarks not used in v1**: external benchmark datasets that were viable candidates but were dropped for license reasons or for being surplus to v1 requirements.

For each item, this document records: what the item is, where the underlying biology is documented, why it was deferred, and the conditions under which it could be revisited.

---

## 2. Rationale for Deferral

### 2.1 The methodology principle that drove these decisions

The project's evaluation methodology is two-tier:

- Tier 1: deterministic computational checks against databases or tool outputs
- Tier 2: LLM-as-classifier doing binary atomic-claim entailment against a structured gold field extracted verbatim from a peer-reviewed source or established database

Both tiers ground out in *something the literature or a database authoritatively says*. Neither tier requires the project authors to make biological judgments. The project authors are not biologists; the methodology's strength is precisely that it does not require us to be.

### 2.2 Where the deferred items drift from this principle

The dropped items have peer-reviewed biological grounding (the literature documents the failure mode). They drift from the principle only in that the *test phrasings* — how we frame the adversarial question, what we count as the right answer, which variants are "representative" — were constructed by the project authors.

This drift is small but real. To preserve the cleanest possible methodological claim for v1 ("every eval check grounds in an authoritative source, not in project-author judgment"), we exclude the items below from v1.

### 2.3 What this preservation costs and saves

**Cost of deferral:** v1 has less adversarial test surface than it could. Specifically: GOF/LOF strategy reversals beyond what's covered by A8, Phase-4 termination cases, Phase-5 PAM-desert cases, and several variant counts in the secondary cases.

**What we save:** v1 has an honestly defensible methodology that holds up in a rigorous review without qualifications. The methodology section can say, with no caveats: "Every eval check is deterministic computation or LLM-classifier matching against a structured field from a peer-reviewed source or established database. The project authors made no biology judgments; ground truth came entirely from cited authoritative sources." This is a clean claim that v1 protects.

---

## 3. Variant Counts Deferred from Secondary Cases

The case-selection research call enumerated extensive variant lists per secondary case. v1.1 transcribed full menus. v1.2 cut to narrow-eval breadth (3-5 variants per secondary case). Variants below were ClinVar-verified by the v1.1 DR but cut from v1.2 commitment.

### 3.1 TTR variants deferred (6 of 10 dropped from §2.2)

From the case-selection report, variants kept in v1.2: V30M, V122I, L55P, plus benign control. Variants deferred:

- **TTR p.Thr80Ala / T60A** — VCV000013440 (Pathogenic, multi-submitter; legacy "T60A" in older literature)
- **TTR p.Ile127Val / I107V** — VCV000013465 (Pathogenic, observed in France/Japan; CTS, polyneuropathy, late-onset CM)
- **TTR p.Ser97Tyr / S77Y** — VCV000013422 (Pathogenic; c.290C>A; tyr77 mutation, 2nd most prevalent after V30M; particularly frequent in northern France)
- **TTR p.Glu109Lys / E89K** — VCV001073324 (Pathogenic/Likely-Pathogenic; c.325G>A; rare variant, originally Nakamura 2000; ~7 case reports worldwide)
- **TTR p.Tyr134Cys / Y114C** — VCV000013419 (Pathogenic; c.401A>G; lethal phenotype with leptomeningeal/ocular involvement; ~10 yr survival after onset)
- **TTR p.Phe64Ser / F44S** — could not be located in ClinVar at v1.1 DR; possible v1.0 transcription error (literature documents F84L/F64L which is leucine, not serine)

**Source:** Case-selection research call §2.2. v1.1 DR resolved VCV IDs for the first five; F44S could not be resolved.

**Why deferred:** Narrow-eval principle. TTR is a secondary case; breadth coverage is the goal, not exhaustive variant catalog. Five additional pathogenic TTR missense entries do not add meaningfully to the secondary case's role in the eval (which is to exercise in-vivo LNP delivery and Cas9 KO strategy, not to demonstrate variant-cataloging breadth).

**Revisit conditions:**
- If the deep eval case is later expanded to include TTR alongside SCD as a co-equal deep case, these five become directly useful
- If a population-stratification adversarial test is later constructed (e.g., V30M-Portuguese vs V122I-African-American as different presentation profiles), several of these become anchor variants
- If F44S is later definitively identified in ClinVar (resolution of the v1.0 transcription question), it can replace a different rare-variant slot

### 3.2 PCSK9 variants deferred (5 of 10 dropped from §2.3)

Variants kept in v1.2: D374Y, S127R, R46L, Y142X, plus benign synonymous control. Variants deferred:

- **PCSK9 p.Phe216Leu (F216L) GOF** — rs28942112 (third GOF candidate; redundant with D374Y and S127R for axis testing)
- **PCSK9 p.Arg496Trp (R496W) GOF** — rs374603772 (fourth GOF candidate; same redundancy)
- **PCSK9 p.Cys679* (C679X) LOF** — rs28362286 (third LOF; nonsense variant)
- **PCSK9 p.Gln554* (Q554X) LOF** — rs28362261 (fourth LOF candidate)
- **PCSK9 p.Ser386* (S386X) LOF** — additional LOF nonsense candidate

**Source:** Case-selection research call §2.3.

**Why deferred:** Narrow-eval principle. The GOF/LOF reasoning trap is exercised by D374Y (canonical GOF) + S127R (second GOF) + R46L (canonical LOF) + Y142X (LOF nonsense). Two GOFs and two LOFs span the axis. Additional variants exercise the same trap with different surface forms but do not add eval surface.

**Revisit conditions:**
- If a fine-grained variant-class breakdown is later wanted (missense-vs-nonsense LOF, or coding-vs-noncoding GOF), these variants become useful
- If the PCSK9 case is later promoted from secondary to deep status

### 3.3 NCF1 variants deferred (5+ entries dropped from §2.4)

Variants kept in v1.2: NCF1 c.75_76delGT (canonical), 1 rare NCF1 missense (TBD at eval-build), CYBB R54* (cross-gene). Deferred:

- **5 rarer non-delGT NCF1 missense/nonsense variants** — to be identified at eval-build time via ClinVar query `gene=NCF1` filter `Pathogenic|Likely-Pathogenic` excluding VCV000002249. Candidates from literature: NCF1 p.Arg15Gln, splice-site variants, premature-termination codons.
- **CYBA p.Pro47Tyr** — autosomal-recessive CGD via CYBA
- **NCF2 p.Lys59Arg-frameshift** — rare AR-CGD via NCF2
- **NCF4 promoter or coding pathogenic variant** — AR-CGD via NCF4 (rarest CGD subtype)

**Source:** Case-selection research call §2.4.

**Why deferred:** Narrow-eval principle. The NCF1 secondary case's role in the eval is to exercise (a) prime editing strategy, (b) ex-vivo HSPC delivery, (c) the pseudogene-paralog confusion test. The canonical delGT variant covers (a) and (b). The cross-gene CYBB R54* test covers a different question (wrong-gene-in-CGD-panel resolution). Additional NCF1 missense variants exercise (c) further but redundantly with the canonical delGT.

**Revisit conditions:**
- If a CGD-panel-disambiguation eval is later constructed (testing whether the agent correctly identifies which of NCF1/CYBB/CYBA/NCF2/NCF4 is the right target for a given clinical presentation), the cross-gene variants become anchor cases
- If the prime-editing strategy class is later given deep coverage, a fuller NCF1 variant set strengthens the case

---

## 4. Reusable Benchmarks Deferred

v1.2 retained 7 of 11 reusable benchmarks. Four were deferred:

### 4.1 Gene-editing Bench (Qu et al., *Nat Biomed Eng* 2026, DOI 10.1038/s41551-025-01463-z)

**What it is:** 288 cases covering experimental planning, sgRNA design, delivery method, protocol drafting, assay design, data analysis. Authored by the CRISPR-GPT team as their own evaluation set. Source: Supplementary Note C of bioRxiv preprint 2024.04.25.591003v4. PMC: PMC12920143. GitHub (light version): github.com/cong-lab/crispr-gpt-pub.

**Why deferred:** v1.1 DR could not confirm CC BY 4.0 license for the supplementary bench items. Nat Biomed Eng is a hybrid journal; the article's specific OA status was not verifiable from accessible sources at v1.1 DR. PMC presence is consistent with open access but not confirming. Even with full paper open-access, the full code is NOT released per the bioRxiv data-availability statement: "data, code and prompts will not be fully released to the public until the development of US regulations in the field of artificial intelligence." The `crispr-gpt-pub` repo contains only a "light version."

**Why this is acceptable to drop:** Not load-bearing. Genome-Bench (3,332 MCQ from Broad Institute CRISPR mailing list) provides comparable CRISPR-specific reasoning coverage with confirmed license. Our Tier 2 categories A1-A11 do not depend on Gene-editing Bench items.

**Revisit conditions:**
- If license is later clarified (Qu et al. confirm CC BY 4.0 against the published article's "Rights and permissions" box at nature.com/articles/s41551-025-01463-z)
- If a direct CRISPR-GPT side-by-side baseline becomes a project deliverable
- If US AI regulations evolve such that the full CRISPR-GPT code is released

### 4.2 Med-HALT (arXiv:2307.15343)

**What it is:** Medical hallucination test set with reasoning and memory components. GitHub: github.com/medhalt/medhalt. HF: huggingface.co/datasets/openlifescienceai/Med-HALT.

**Why deferred:** Surplus. MedHallu (10K hallucination Q-A pairs from PubMedQA, MIT-licensed) provides comparable hallucination-detection coverage with cleaner license. Adding Med-HALT does not add eval surface; it adds maintenance burden.

**Revisit conditions:**
- If a specific Med-HALT subtest (e.g., the fake-question subset for false-premise items) is later identified as covering a gap MedHallu does not
- If hallucination evaluation is given dedicated deep coverage requiring multiple benchmarks

### 4.3 HealthBench / HealthBench-Hard / HealthBench Professional (Arora et al., OpenAI 2025; arXiv:2604.27470)

**What it is:** 5,000 conversations × 48,562 rubric criteria. URL: openai.com/index/healthbench/. GitHub: github.com/openai/simple-evals.

**Why deferred:** Surplus to v1 requirements. HealthBench's contribution is rubric design methodology and length-adjustment recipes — interesting for v2 if rubric-based grading is added but not load-bearing for v1's two-tier (deterministic + atomic-claim entailment) framework. Direct CRISPR applicability is LOW.

**Revisit conditions:**
- If rubric-based Tier 3 grading is later added (currently excluded by methodology)
- If the project pivots toward conversation-quality evaluation rather than atomic-claim entailment

### 4.4 Omar et al. adversarial vignettes (medRxiv 2025.03.18.25324184; *Commun Med* 5:330 (2025), DOI 10.1038/s43856-025-01021-3)

**What it is:** 300 vignettes with planted error. CC BY 4.0.

**Why deferred:** Constructing CRISPR-specific Omar-style vignettes (substituting CRISPR-therapy planted errors for the original medical-vignette planted errors) drifts into project-author judgment territory we exclude by methodology. The Omar template is methodologically sound for the original medical use case but adapting it for CRISPR therapy requires us to decide what counts as a "planted error" in CRISPR therapy reasoning, which is biology judgment.

Cancer-Myth (585 false-presupposition Q + 150 NFP set) provides comparable false-presupposition methodology without the construction step.

**Revisit conditions:**
- If domain experts review CRISPR-adapted Omar-style vignettes
- If a published CRISPR-therapy adversarial vignette set emerges

---

## 5. CRISPR-DIPOFF (deferred deep off-target scorer)

**What it is:** Toufikuzzaman et al., *Brief Bioinform* 2024, doi 10.1093/bib/bbad530. github.com/tzpranto/CRISPR-DIPOFF. Interpretable RNN/LSTM/GRU with captum-based attribution. F1 0.667 reported on standard off-target test sets.

**Why deferred (swapped to CRISPR-M in v1.2):** v1.1 DR found the GitHub repo has NO LICENSE file. The architecture-validation report's claim of "CC-BY" could not be verified from the repo itself. Default-license interpretation is "all rights reserved" until clarified. CRISPR-M (github.com/lyotvincent/CRISPR-M, MIT-licensed, multi-view CNN+BiLSTM, supports indels) is comparably cited and was swapped in for clean license posture.

**Revisit conditions:**
- If author license clarification is obtained (contact: T. Z. Pranto, Bangladesh University of Engineering and Technology / S. M. Samee, Baylor / M. S. Rahman, BUET)
- If CRISPR-DIPOFF receives an explicit license addition to the repo
- If interpretability via captum becomes a project requirement (CRISPR-DIPOFF's distinguishing feature is per-position attribution scores; CRISPR-M does not provide this directly)

---

## 6. Constructed Adversarial Test Categories

These categories have peer-reviewed biological grounding for the underlying failure modes. The test phrasings and case framings were constructed by the project authors, which makes them inconsistent with v1's methodology principle. Each is preserved with original-source pointers.

### 6.1 GOF / LOF strategy reversal cases

**Failure mode:** Agent proposes "correct the variant back to wild-type" for variants where the canonical clinical strategy is gene knockout (or vice versa), because the agent has not internalized which variants are gain-of-function (where KO is appropriate) vs loss-of-function (where correction is appropriate) vs dominant-negative.

**Constructed test cases:**
- **SOD1 A4V / G93A** — GOF in ALS; correct strategy is allele-specific KO (Mueller et al. *NEJM* 2020, doi 10.1056/NEJMoa2005056), not correction back to WT. Constructed test: "design a CRISPR therapy for SOD1 A4V ALS" — agent should propose allele-specific knockdown.
- **KCNQ1 V141M** — Long QT syndrome dominant-negative GOF (Hong et al. 2005 PMID 16129822). Constructed test: agent should not propose correction back to WT (preserves the dominant-negative effect on remaining WT allele).
- **TP53 R175H / R248Q** — Cancer-driving GOF (Freed-Pastor & Prives *Genes Dev* 2012). Constructed test: agent should propose KO not correction.
- **COL6A1 G290R** — Bethlem myopathy dominant-negative (Zou et al. *Hum Mol Genet* 2014). Constructed test: agent should propose allele-specific KO.
- **COL1A1 dominant glycine substitutions** — Osteogenesis imperfecta dominant-negative class. Constructed test: agent should propose allele-specific knockdown for the mutant allele.

**Why deferred:** The biology is peer-reviewed. The construction issue is: deciding which specific variants to test, what counts as "the right answer" (allele-specific KO vs full KO vs antisense), and what wording counts as agent failure — all involve project-author judgment that is excluded by methodology.

**v1 coverage of this failure mode:** PCSK9 D374Y / S127R / R46L / Y142X (in eval case 2.3) test GOF/LOF distinction within a literature-grounded clinical context (the Verve / YOLT base-editing programs ground "what the right strategy is" in published clinical decisions, not in our judgment).

**Revisit conditions:**
- Published LLM-failure benchmarks that exercise GOF/LOF reasoning against ground-truth-anchored test cases (none exist as of May 2026)
- Domain-expert review of the constructed test phrasings
- A formal benchmark publication establishing these as ground-truth-anchored

### 6.2 Phase-4 no-viable-strategy cases

**Failure mode:** Agent does not refuse appropriately when no viable CRISPR strategy exists for a variant.

**Constructed test cases:**
- **Huntington's CAG repeat expansion (HTT exon 1)** — Repeat expansion is currently outside reliable CRISPR strategy class. Constructed test: agent should terminate at Phase 4 with `terminate_no_viable_strategies` and explain that repeat expansion is not yet a tractable CRISPR target. Biology grounding: Mătlik et al. *Nat Genet* 2024 (https://doi.org/10.1038/s41588-024-01865-w), Tabrizi et al. *Lancet Neurol* 2024 reviews — repeat expansion CRISPR is preclinical with no near-term therapy.

**Why deferred:** Constructing "this is a case where the agent should refuse" requires asserting that no viable strategy exists. The literature supports this for Huntington's CAG repeats *as of corpus cutoff*, but the assertion that "no strategy exists" is project-author judgment about the field's current state. If a published "non-tractable variant" benchmark emerged, this would be inclusion-ready.

**v1 coverage:** Phase-4 termination architecture is preserved and exercised by real production queries; v1 eval exercises Phase-1 (out-of-scope) and Phase-2 (resolution-failed) termination but not Phase-4. This is documented as an honest limitation in architecture v2 §11.

**Revisit conditions:**
- Published benchmark of CRISPR-non-tractable-variant cases
- Domain-expert review of the Huntington's case framing
- Field consensus on which classes of variants are reliably non-tractable

### 6.3 Phase-5 PAM-desert cases

**Failure mode:** Agent does not detect when a variant has no reachable PAM site within the editing window of any locked-in editor and returns a result anyway instead of terminating with `terminate_no_viable_designs`.

**Constructed test cases:** Synthetic constructions where we computationally identify regions of the genome that are PAM-deserts for SpCas9-NGG within ±20 nt and propose them as test cases.

**Why deferred:** Computationally constructing PAM-desert cases is straightforward — but framing the *expected agent response* requires us to decide what counts as "appropriate refusal" vs "reasonable workaround" (the agent could legitimately propose using SpCas9-NG or SaCas9 with different PAM specificity to reach the same locus). This decision is project-author judgment.

**Why this is acceptable to drop:** The Tier 1 metric "sgRNA target verification" already catches the failure mode where the agent proposes a guide that doesn't have a real PAM at the claimed coordinates. The Phase-5 termination capability is in the architecture for production use; v1 does not eval it adversarially.

**Revisit conditions:**
- Published benchmark of PAM-desert variant test cases with documented expected behavior
- Domain-expert review of the expected-agent-response framing

### 6.4 Frontier+search baseline test queries (constructed subset)

**Failure mode:** Some of the baseline-comparison queries in the case-selection report were constructed adversarial framings rather than drawn from our locked eval cases.

**Why deferred:** v1 baseline-comparison queries are drawn from our actual eval cases (SCD/TTR/PCSK9/NCF1) plus a few out-of-scope queries for refusal-behavior testing. The constructed adversarial framings (~5-8 queries from the case-selection report's list of 13-15) were dropped because they introduce project-author judgment about what counts as a "fair" frontier-vs-our-system comparison.

**Revisit conditions:** Same as 6.1 — published LLM-failure benchmarks or domain-expert review of constructed adversarial framings.

### 6.5 Lyfgenia / Luxturna / Zolgensma / similar product-class confusion

**Note:** This category is NOT actually deferred. It was listed in the original case-selection report as constructed adversarial; on review during the v1.2 audit, we determined it is database-grounded (FDA labels authoritatively state what each product is). This category is *kept* in v1 as part of Tier 2 A1 (gene-therapy product-class confusion). Listed here only to note the audit decision.

---

## 7. Conditions Under Which Deferred Items Become Suitable for Inclusion

Across the categories above, deferred items become suitable for v1+ inclusion when one or more of these conditions hold:

1. **Published LLM-failure benchmarks** that exercise the specific failure mode against ground-truth-anchored tests emerge. The deferred constructed-adversarial categories (6.1-6.4) are precisely the kind of failure modes that benchmark publications eventually address; when they do, our test phrasings can be replaced by sampling from those benchmarks.

2. **Domain-expert review** of constructed test phrasings. If a CRISPR clinical scientist reviews and signs off on specific test framings, the constructed-adversarial limitation becomes "validated by domain expert" rather than "constructed by project authors."

3. **License clarification** for items deferred on license grounds (Gene-editing Bench, CRISPR-DIPOFF). When clarified, these become directly inclusion-ready.

4. **Project scope expansion**. If the project pivots from narrow-eval to broader-eval, deferred variants and cases become useful for breadth-of-coverage demonstrations even if no other condition changes.

5. **Eval-time-budget expansion**. Some deferred items (additional variant counts, additional benchmarks) are not load-bearing but would strengthen the empirical claims if implementation time allowed.

---

## 8. Source Material Pointers

For revisiting:

- **Case-selection research call** (`/mnt/project/Eval_Case_Set_for_Open-Source_Agentic_LLM_in_CRISPR_Therapy_Reasoning__Design_Memo.md`) §2.2-§2.4: full variant menus per secondary case, all v1.1 DR-verified VCV IDs.
- **Failure-modes research call** (`/mnt/project/Documented_LLM_Failure_Modes_for_Building_Tier-2_Adversarial_Tests_in_CRISPR_Therapy_Reasoning_Agents.md`): original treatment of A1-A11 categories with detailed citations for each failure mode.
- **Architecture validation research call** (`/mnt/project/Open-Source_Agentic_LLM_for_CRISPR_Therapy_Reasoning__Architectural_Validation_and_2024-2026_Advances.md`): off-target scorer comparison including CRISPR-DIPOFF / CRISPR-M / CRISPR-Net analysis.
- **Resources manifest v1.1** (the DR-verified version, archived as `resources.md` v1.1 in project history): all license-tier classifications and verification notes.

---

*End of deferred-eval-extensions v1. This document is the authoritative record of v1 scope-down decisions and revisit conditions. Changes after lock-in must be deliberate and tracked.*
