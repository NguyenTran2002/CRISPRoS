# Model Selection Decision — CRISPR Therapy Reasoning Agent

**Date:** May 6, 2026
**Status:** Decision finalized for first iteration
**Decision:** Kimi K2.6 for v1; Gemini 3.1 Pro or Claude Opus 4.7 as fallback if manual evaluation surfaces consistent failures

---

## Context

We are building an open-source agentic system that takes a plain-English disease or variant description and produces a grounded comparative report on candidate CRISPR edit strategies. The pipeline is largely deterministic — the LLM does not write code; it calls well-defined tools (ClinVar lookup, sequence retrieval, DeepSpCas9 / BE-Hive / DeepPrime inference, CFD off-target scoring, in-silico translation) and synthesizes the outputs.

The model is exercised most heavily on three skills:

1. **Strategy selection (step 2)** — picking the right edit modality (NHEJ KO, base edit, prime edit, etc.) for a given variant class.
2. **Tool orchestration (steps 3–8)** — populating tool arguments correctly and chaining six to ten calls per query without losing the plan or fabricating intermediate state.
3. **Comparative synthesis (step 10)** — weighing efficiency, off-target risk, protein-level effect, and delivery feasibility into a calibrated comparative report.

System evaluation is manual against a curated CRISPR therapeutic dataset. The volume is small and cost is not a primary constraint, so a single model is used end-to-end through the pipeline for simplicity.

---

## Finalists Considered

| Model           | Type                               | Role                                            |
| --------------- | ---------------------------------- | ----------------------------------------------- |
| **Kimi K2.6**   | Open-weight, 1T MoE / 32B active   | **Selected — first iteration**                  |
| Claude Opus 4.7 | Frontier, proprietary              | Fallback option                                 |
| Gemini 3.1 Pro  | Frontier, proprietary              | Fallback option                                 |
| GPT-5.5         | Frontier, proprietary              | Considered, not chosen as fallback              |
| DeepSeek V4 Pro | Open-weight, 1.6T MoE / 49B active | Ruled out — see "Why not DeepSeek V4 Pro" below |

---

## Benchmark Comparison

The comparison below uses the benchmarks identified as relevant to this specific architecture: tool orchestration, instruction following / structured argument passing, scientific reasoning floor, and calibration / hallucination resistance. LAB-Bench CloningScenarios is the closest public test for the strategy-selection skill, but no published scores exist for any of these models — that gap is filled by the private evaluation set.

| Benchmark                         | What it measures                                                        | Good / Bad reference                                                | Kimi K2.6     | Opus 4.7         | Gemini 3.1 Pro      | GPT-5.5         | DeepSeek V4 Pro |
| --------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------- | ---------------- | ------------------- | --------------- | --------------- |
| GPQA Diamond                      | Graduate-level science reasoning floor (biology, physics, chemistry)    | Good: >90% • Bad: <80% • PhD baseline: 65% • Saturated for frontier | 90.5%         | 94.2%            | 94.3%               | 93.6%           | 90.1%           |
| τ²-Bench Telecom                  | Multi-turn tool orchestration with structured argument passing          | Good: >95% • Bad: <80% • Ceiling: ~99%                              | 96%           | ~99%             | 95.4%               | 98.0%           | not published   |
| MCP-Atlas                         | Multi-step real-tool MCP orchestration                                  | Good: >70% • Bad: <60% • Frontier ceiling: ~77%                     | ~74%          | 77.3%            | 73.9%               | 68.1% (GPT-5.4) | 73.6%           |
| Toolathlon                        | Broad agentic tool-use breadth                                          | Good: >45% • Bad: <30% • Hard benchmark, low ceiling                | 50.0%         | 47.2% (Opus 4.6) | 48.8%               | not published   | not published   |
| AA Intelligence Index v4.0        | Composite of 10 evals (GPQA, τ², IFBench, etc.)                         | Good: >55 • Bad: <40 • Frontier band: 57–60                         | 54            | 57               | 57                  | 60              | 52              |
| AA-Omniscience hallucination rate | Confabulation risk (lower is better)                                    | Good: <40% • Bad: >60% • Critical for grounded reasoning            | 39%           | 36%              | low (best on Index) | not published   | **94%**         |
| AA-Omniscience Index              | Calibration: rewards correct answers, penalizes confident wrong answers | Good: >25 • Bad: <10 • Higher = knows when to hedge                 | 6             | 26               | 33                  | 20              | low             |
| LAB-Bench CloningScenarios        | Molecular cloning + CRISPR strategy reasoning                           | Good: >85% • Bad: <70% • Closest public proxy for our use case      | not published | not published    | not published       | not published   | not published   |

---

## Per-Benchmark Interpretation

**GPQA Diamond.** Floor check, not differentiator. Frontier is saturated at 94%. K2.6 at 90.5% is comfortably above the "good" threshold and well above the PhD expert baseline. The 4-point gap to frontier shows up on the hardest reasoning items, which for this pipeline mostly affects step 10 synthesis. Acceptable for v1.

**τ²-Bench Telecom.** This is the most relevant benchmark for our orchestration layer — multi-turn structured tool calls with argument passing. K2.6 at 96% is in the frontier band. Opus 4.7 leads at ~99%, but the practical difference at 96% vs 99% is on the margin for a 6–10 step pipeline. K2.6 passes this test cleanly.

**MCP-Atlas.** Real MCP tool chaining. K2.6 (~74%) is competitive with Gemini 3.1 Pro (73.9%) and DeepSeek V4 Pro (73.6%), behind Opus 4.7 (77.3%). Fine for v1.

**Toolathlon.** K2.6 leads this benchmark at 50.0%, ahead of Gemini 3.1 Pro (48.8%) and Opus 4.6 (47.2%). Tool use is K2.6's headline capability and where it most clearly matches or beats frontier.

**AA Intelligence Index.** Composite. K2.6 at 54 is 3–6 points behind frontier (57–60). The gap is concentrated in benchmarks that are not load-bearing for this pipeline (math, broad trivia).

**AA-Omniscience hallucination rate.** Critical for a grounded-reasoning system. K2.6 at 39% is essentially tied with Opus 4.7 (36%) and substantially better than DeepSeek V4 Pro (94%). This is the headline finding that makes K2.6 viable for this project at all.

**AA-Omniscience Index.** Calibration. This is the one place K2.6 is genuinely weaker — its score of 6 reflects narrower knowledge breadth despite the low hallucination rate. Gemini 3.1 Pro leads here at 33, which is why it is the preferred fallback if calibration failures dominate the manual eval. The mitigation is that our pipeline is tool-grounded — most factual claims come from ClinVar, the inference models, and CFD scoring rather than from the LLM's parametric memory, which substantially reduces the surface area where calibration failures matter.

**LAB-Bench CloningScenarios.** No published scores for any of these models. This is the most CRISPR-relevant public benchmark and the gap is the load-bearing reason our private evaluation set exists. The private eval is the actual decision-maker; public benchmarks are used to set the prior on which models are worth evaluating at all.

---

## Decision Rationale: Why Kimi K2.6

1. **Tool orchestration is the load-bearing capability.** The pipeline does not require the model to do code authoring or open-ended reasoning. It needs to pick the right strategy, pass correct arguments to a fixed set of tools, and synthesize structured outputs. K2.6 is at or above frontier on every benchmark that maps to these skills (τ²-Bench Telecom 96%, Toolathlon 50.0%, MCP-Atlas ~74%).

2. **Hallucination resistance is acceptable.** At 39%, K2.6 is essentially tied with Opus 4.7 (36%). For a system whose value proposition is rigorous, grounded reasoning, this is the deciding non-negotiable, and K2.6 clears it.

3. **Open weights aligns with the project goal.** The project is positioned as an open-source agentic system. Building it on a frontier closed model contradicts the framing; building it on K2.6 with an option to escalate keeps the open-source identity intact for v1 and only compromises it if technical necessity forces the move.

4. **Cost and architecture flexibility.** Even though volume is small, K2.6 weights are downloadable and self-hostable, which gives us optionality for future research extensions (fine-tuning, custom inference, reproducibility for the eval set).

5. **GPQA gap is acceptable given the architecture.** The 4-point gap to frontier on graduate-level reasoning is real but mostly affects step 10 (synthesis). The manual eval will catch this if it becomes a problem.

---

## Why Not the Other Frontier Options for Fallback

**GPT-5.5** is not the chosen fallback despite its leading composite Intelligence Index (60). Two reasons: its calibration score on AA-Omniscience Index (20) is the lowest of the frontier three, which is the dimension we most care about; and it has no clear advantage over Opus 4.7 on tool orchestration where it actually trails. The Index lead is concentrated in math and broad-knowledge tasks that don't map to this pipeline.

**DeepSeek V4 Pro** is ruled out, not deferred. Its 94% hallucination rate on AA-Omniscience is incompatible with a grounded-reasoning system. NIST CAISI also independently estimated V4 Pro lags the frontier by roughly 8 months on aggregate capability. The cost advantage does not offset the calibration risk for our use case.

---

## Fallback Plan

If manual evaluation on the private CRISPR eval set surfaces consistent failures in K2.6, we escalate based on the failure mode:

- **Calibration failures** (confidently-wrong synthesis, poorly-weighted comparative reports) → **Gemini 3.1 Pro** (33 on AA-Omniscience Index, the strongest calibration profile).
- **Tool orchestration failures** (malformed arguments, dropped tool calls, lost plan over multi-step chains) → **Claude Opus 4.7** (77.3% MCP-Atlas, ~99% τ²-Bench Telecom).
- **Strategy selection failures** (wrong edit modality for the variant class, missed alternatives) → escalate to **Opus 4.7** first; if it also fails, the issue is upstream of model choice and we revisit the prompt/tool design.

The orchestrator is built model-agnostic from day one (thin LLM interface layer rather than Kimi-specific calls) so the swap is a config change, not a refactor.

---

## Open Items

- Run the private CRISPR eval set on K2.6 as the first milestone after pipeline integration. The 20–30 case curated set is the actual decision criterion; the public benchmark numbers above set the prior, not the verdict.
- Track per-step failure modes in the manual eval so escalation, if needed, targets the right frontier model.
- Document any cases where K2.6 hallucinates a specific therapeutic claim — these are the highest-priority items for the faithfulness eval.