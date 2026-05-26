# GPT-5.5 Operational Notes (v1)

**Status:** v1, written 2026-05-23 after the Stage 4 gold-layer extraction
batch (369 calls, $40.99 ledgered / $112.82 OpenAI-billed). Captures
empirically-observed behavior of `gpt-5.5` (snapshot
`gpt-5.5-2026-04-23`) under the workload patterns CRISPRoS uses it for:
single-shot structured-output extraction (Stage 4) and Tier 2 binary
classifier grading (Stage 7).

**Scope.** This doc is operational, not architectural. The locked decision
to use GPT-5.5 at `xhigh` for Tier 2 grading + Stage 4 extraction lives in
`resources-v1.2.md §8` and `CLAUDE.md`. The empirical patterns below are
what you need to know to actually run the model under those decisions
without surprises.

**Companion docs:** `resources-v1.2.md §8` (locked LLM choices),
`architecture-v2.md §5.11` (eval harness), `operational-notes.md` (the
OpenAI API key itself).

---

## 1. Automatic prompt caching (the load-bearing finding)

OpenAI's prompt cache is **automatic** for chat completions on GPT-5.5 — no
`cache_control` markers required, no `prompt_cache_key` field needed. But
its activation rules are more nuanced than the docs state.

**Observed behavior (probed 2026-05-23):**

| Prompt size | First call | Subsequent calls within TTL |
|---|---|---|
| < 1,024 tokens | 0% cached | 0% cached (never activates) |
| 1,024–1,151 tokens | 0% cached | **0% cached** (above threshold but below block granularity) |
| ~3,800 tokens | 0% cached | **73.8% cached** (cached = 2,816 tokens = 22 × 128 blocks) |
| ~84,900 tokens | 0% cached on cold call; **99.8% cached** once cache exists from any prior call |

**The mental model:**

1. **Activation floor: 1,024 tokens.** Prompts shorter than this never
   cache. The first ~1,024 tokens of any prompt are always treated as
   uncached "prefix overhead."
2. **Block granularity: 128 tokens.** Caching happens in 128-token chunks
   past the floor. A 1,149-token prompt has only 125 tokens past the
   floor — below one block — so 0 gets cached.
3. **TTL: ~5–10 minutes, sticky.** Cached prefixes stay live for ~5–10
   minutes and refresh on each hit. In the Stage 4 batch, 3 of 369 calls
   (positions 142, 157, 355) showed 0% cache hit — TTL misses where a gap
   between calls exceeded the window.
4. **Cold first call is unavoidable.** Every fresh cache state requires
   one uncached call to populate. There is no warm-the-cache primitive.

**Economic implication.** Cache pricing on GPT-5.5 is **$0.50/M cached vs
$5.00/M uncached** (10× cheaper). For a workload that re-uses an N-token
fixed prefix:

- Effective per-call input cost ≈ (1,024 × $5 + (N − 1,024) × $0.50) / 1M
- At N = 5k, effective rate ≈ $1.30/M (3.8× saving over uncached)
- At N = 80k, effective rate ≈ $0.56/M (8.9× saving — nearly the full
  10× discount)

**Architecture implication.** Stuffing the full 29-brief corpus (~78k
tokens) into the system prompt is the *reason* Stage 4 cost $41 instead
of $400. A small-context workload (per-call context retrieval, no shared
prefix) would not benefit from caching and should be priced at the
uncached rate.

**Verification.** Cache state is reported per-call on every response:

```python
resp = client.post(...).json()
u = resp["usage"]
prompt_tokens   = u["prompt_tokens"]
cached_tokens   = u["prompt_tokens_details"]["cached_tokens"]
hit_rate        = cached_tokens / max(prompt_tokens, 1)
```

The Stage 4 build script logs this for every call into
`gold-layer/v0.1/cost-ledger.json`. For Stage 7 grading, capture the same
fields per-grade — they're the audit trail proving cost is what we think
it is.

---

## 2. `reasoning_effort=xhigh` — DEPRECATED, retained as historical context

**Status (locked 2026-05-23):** `xhigh` is deprecated for all CRISPRoS work.
**Use `reasoning_effort=medium` for both Stage 4 extraction and Stage 7
Tier 2 grading.** The GPQA-Diamond delta between the two
(93.5 → 92.6) is small and well above both Opus 4.7 (91.4) and Kimi K2.6
(91.1); not worth the empirically-demonstrated xhigh instability
documented below. The section below is preserved as historical context
and as a warning against re-introducing xhigh without re-probing the
failure mode first.

**Observed during the Stage 4 overnight run (03:30–04:30 CDT 2026-05-23):**
GPT-5.5 at `reasoning_effort=xhigh` on long-running structured-output
calls (response_format JSON schema, completion tokens 1–3k, reasoning
tokens 5–15k) started disconnecting **>70% of calls** with
`RemoteProtocolError: Server disconnected without sending a response` —
not 429, not 5xx, no error body. Retry-with-backoff (4s/12s/32s) did not
recover the call rate. Concurrency at the time was 6.

**Mitigation that worked:** dropped `reasoning_effort` from `xhigh` to
`medium`. The remaining 212 records extracted cleanly at medium with
~5–8 records/min throughput and no disconnects. Per-record cost was
roughly neutral (less reasoning_token output billed at medium, slightly
larger completion_token output offset the saving).

**Open questions:**

- Was the instability a permanent endpoint regression at xhigh, or a
  transient OpenAI-side incident? Not yet re-probed. If repeating Stage 4
  in the future, run a 10-call canary at xhigh under concurrency 6 first
  to detect the failure mode before committing the full batch.
- Does `xhigh` quality justify its instability risk? Phase F spot
  verification found the 157 xhigh-extracted records and the 212
  medium-extracted records comparably error-prone (4 of 10 categories
  AUTOFIXED, no consistent quality split between the xhigh and medium
  halves). For this extraction task, `medium` appears to be the
  cost/reliability sweet spot.
- Does Stage 7 grading need xhigh? Tier 2 grading is binary entailment
  with a fixed gold field — a much simpler task than extraction. Default
  to `medium` unless empirical eval-suite calibration shows otherwise.

**Locked Stage 7 default:** `reasoning_effort=medium`. No xhigh fallback.
If a grading edge case proves brittle at medium, escalate to user before
re-introducing xhigh — the disconnect issue must be re-probed at fresh
canary first.

---

## 3. API integration notes (Chat Completions path)

The Stage 4 batch uses `POST https://api.openai.com/v1/chat/completions`
(non-streaming). The production `services/llm-gateway` also supports
GPT-5.5 via the same endpoint. Quirks worth noting:

**Parameter renames.** GPT-5 family rejects the older parameter name
`max_tokens` and requires `max_completion_tokens`. The adapter handles
this; if you hand-craft a call, use the new name.

**`reasoning_effort` placement.** Top-level kwarg in the request body:

```json
{
  "model": "gpt-5.5",
  "messages": [...],
  "reasoning_effort": "medium",
  "max_completion_tokens": 2000,
  "response_format": { "type": "json_schema", "json_schema": {...} }
}
```

Valid values observed working: `"medium"`, `"high"`, `"xhigh"`. (Other
values, e.g. `"low"`, `"minimal"`, may exist but were not tested under
this workload.) The literal string `"xhigh"` is what the OpenAI API
accepts — not an abbreviation we expand.

**Structured outputs (strict mode).** Pass `response_format` with
`"strict": true`. OpenAI enforces:

- Every property must appear in `required`. Pydantic's default is to
  omit optional fields from `required`; the converter at
  `scripts/build_gold_layer.py::_to_openai_strict_schema` rewrites the
  schema to force inclusion.
- `additionalProperties: false` at every object level.
- No `default` keyword anywhere.
- Nullable fields must use `anyOf [<type>, {"type": "null"}]` — `null`
  must be one of the union members, not signaled via `nullable: true`.
- `$defs` must live at the top level of the outer schema, not nested
  inside a property.

The Stage 4 schema converter handles all five rules. If you write new
strict-mode schemas elsewhere, reuse `_to_openai_strict_schema` — don't
hand-craft.

**Streaming vs non-streaming.** The Stage 4 batch script uses
non-streaming POSTs. Streaming worked in isolation (52 llm-gateway tests
pass + 1 live canary) but was unreliable under sustained parallel load
during the xhigh-instability window. For long, high-reasoning calls,
non-streaming is more robust — you trade time-to-first-token (irrelevant
for batch) for connection stability. For Stage 7, default to streaming
in the production gateway since per-grade calls are shorter and lower-
reasoning; fall back to non-streaming if a similar disconnect pattern
re-emerges.

---

## 4. Pricing reference

| Bucket | Rate (per 1M tokens) |
|---|---|
| Input, uncached, standard tier (≤272k prompt) | $5.00 |
| Input, cached, standard tier | $0.50 |
| Output, standard tier | $30.00 |
| Input, uncached, premium tier (>272k prompt) | $10.00 |
| Output, premium tier | $60.00 |

**Reasoning tokens are billed as output tokens** at the same rate. A
medium-reasoning call producing 200 visible completion tokens may emit
2,000 reasoning tokens for a billed total of 2,200 output tokens.

**Tier boundary at 272,000 prompt tokens.** A call with 272,001
prompt tokens is billed entirely at premium rates (not just the
overage). For workloads near the boundary, deliberately trim to stay
under it.

**Cost calculation reference implementation:**
`scripts/build_gold_layer.py::_calculate_cost` — keep this as the
canonical formula; do not duplicate it elsewhere with subtle
discrepancies.

---

## 5. Cost-tracking gap (Stage 4 retrospective)

The Stage 4 ledger recorded $40.99 across 369 successful calls. The
OpenAI dashboard for the same period showed **$112.82** across **716
total requests** and 57.9M tokens.

**The gap (~$72) is real and decomposes as:**

1. **Failed-call billing during the xhigh-instability window.** OpenAI
   bills for reasoning tokens consumed before a mid-stream disconnect,
   even though the call returns no content. The ledger only records
   `cost_usd` on successful returns, so disconnected attempts are billed
   but unlogged.
2. **Retry amplification.** During the bad window, the script retried
   each failure (4s/12s/32s backoff). Both the failed attempts and the
   eventual successful retry were billed; only the success appears in
   the ledger.
3. **Small contributors:** Phase A live canary, Phase C/D schema smoke
   tests, earlier dev-loop iterations.

**Lesson for Stage 7.** The cost ledger should log **every API attempt**
including disconnects and retries, not just successful completions. A
two-column "successful_cost_usd" / "billed_cost_usd" split would have
made the gap immediately visible and would let us catch retry-storm
regressions without waiting for the OpenAI dashboard to refresh. Not yet
implemented; flagged as a Stage 7 cost-ledger requirement.

---

## 6. Extraction failure modes observed in Stage 4

Phase F spot-verification by 10 parallel Opus 4.7 agents found 16
autofix-class errors across 4 of 10 categories (369 records total). The
dominant error patterns to watch for in any future GPT-5.5 extraction
work:

| Pattern | Example | Why it happens |
|---|---|---|
| **Fabricated identifiers** | NCT06262126 for NTLA-2002 Phase 3 (real ID: NCT06634420 HAELO) | Model confidently emits plausible-looking IDs when the source brief doesn't carry the exact value |
| **Cross-variant hallucination** | TTR V30M genomic coordinate `g.31598655` (actually V122I's position) | Adjacent variants in the same paper get conflated |
| **Wrong ClinVar VCV** | VCV000013416 for TTR V30M (actually PRNP G127V — different gene) | Numerically-similar IDs get swapped under uncertainty |
| **Strand mis-annotation** | TTR `gene_strand: "-"` (TTR is on the plus strand) | Model defaults toward "-" or echoes a nearby mention without verifying |
| **Wrong PMID** | 3 fabricated PMIDs for Casgevy sg1617 (real: Wu 2019 PMID 30911135) | Same as fabricated NCT: confident emission of plausible IDs |
| **Stale transcript version** | NM_000892.4 for KLKB1 (current MANE: NM_000892.5) | Model anchored to corpus snapshot rather than current MANE; verify against HGNC at extract or grade time |

**Implication for Stage 7 grading prompts.** When the grading task
involves an atomic claim that names a specific identifier (NCT, PMID,
VCV, RefSeq accession with version), the gold field carries the
authoritative value but the grader call itself is *also* susceptible
to these hallucinations if asked to "reason about" the identifier
rather than just verify equality. **Keep the Tier 2 grading prompt
narrow:** present the agent's claim and the gold field, ask for a
binary entailment judgment, do not invite the grader to "verify" or
"look up" the identifier itself.

---

## 7. Quick-reference checklist for Stage 7 grading

- [ ] Reuse `services/llm-gateway` for grading. Do not duplicate adapter
      logic in the eval harness.
- [ ] Use `reasoning_effort=medium`. xhigh is deprecated; do not use it
      without re-probing the disconnect failure mode first (see §2).
- [ ] Stuff the full grading rubric + per-category instructions into the
      system prompt so it caches. Per-grade variable content (the claim
      + gold field) goes in the user message.
- [ ] Aim for system prompt ≥5k tokens to clear cache activation
      thresholds comfortably. ≥10k tokens captures most of the
      asymptotic discount.
- [ ] Log per-grade `prompt_tokens`, `cached_tokens`, `completion_tokens`,
      `reasoning_tokens`, and `cost_usd` into the eval-run ledger.
- [ ] Track **both successful and failed/retried calls** in the cost
      ledger (the Stage 4 gap was a real lesson).
- [ ] Concurrency cap at 6 for medium-reasoning workloads (empirically
      proven safe on the Stage 4 212-record medium segment). Higher
      concurrency is unprobed — canary first if you push past 6. The
      xhigh-disconnect window was at conc=6, but at xhigh, not medium;
      we did not isolate which factor dominated and are not going to,
      since xhigh is deprecated.
- [ ] Use `response_format` strict mode with `_to_openai_strict_schema`
      for any structured grading output (e.g., `{entails: bool,
      rationale: str}`).
- [ ] Treat any grader output that names a specific identifier with
      suspicion — see §6. Prefer binary or enum outputs; structure the
      prompt so the grader compares values rather than recalling them.

## 8. Web search tool (Stage 7 frontier+search baseline)

Per the user's 2026-05-24 decision, the Stage 7 frontier+search baseline
(`architecture-v2.md §5.10`) uses **GPT-5.5 @ medium with the hosted
`web_search` tool** rather than Opus 4.7 or Gemini. This consolidates
on a single OpenAI adapter and reuses the GPT-5.5 plumbing already in
the codebase. The known methodology caveat (grader and baseline both
GPT-5.5 = potential self-preference bias) is accepted and will be
documented in the Stage 7 eval report alongside the differential
metrics.

### 8.1 Required API surface — Responses API, not Chat Completions

`web_search` is a **hosted tool** that runs server-side on OpenAI's
infrastructure. It is only available via the **Responses API**
(`client.responses.create(...)`), NOT via Chat Completions
(`client.chat.completions.create(...)`).

This is the same API-surface decision we already documented in
`CLAUDE.md` for GPT-5.5 tool use: *"would require Responses API for
production GPT-5.5 tool use, hook exists at
`model_registry.py:uses_responses_api`"* (Stage 6 closeout, after
GPT-5.5 Chat Completions rejected `function tools + reasoning_effort`).
The Responses API was always the intended path for GPT-5.5 + tools;
Stage 7 baseline is where we finally need it.

### 8.2 Minimal Python call shape

```python
from openai import OpenAI

client = OpenAI()  # OPENAI_API_KEY env var
response = client.responses.create(
    model="gpt-5.5",
    reasoning={"effort": "medium"},   # locked per gpt55_params.py
    tools=[{"type": "web_search"}],   # the hosted web search tool
    input=user_query_string,          # OR a list of input items for multi-turn
    # optional: tool-side controls (see §8.5)
)
```

**Important contrasts vs. Chat Completions:**
- `reasoning` is a nested object on the Responses API
  (`reasoning={"effort": "medium"}`), not a flat `reasoning_effort=...`
  argument like Chat Completions.
- `input` replaces `messages`. For a single-turn query, pass a string.
  For multi-turn, pass a list of input items per the Responses API spec.
- No `temperature` / `top_p` — reasoning models don't expose
  sampling controls in the same way; the `reasoning.effort` knob is the
  primary control.

### 8.3 Parsing the response — answer text + citations

The `response.output` is a **list of items** (not a single message
string). Iterate and dispatch on `item.type`:

```python
def extract_answer_and_citations(response):
    answer_parts = []
    citations = []
    search_calls = []

    for item in response.output:
        if item.type == "web_search_call":
            # The model invoked web_search. Has `status` and (often
            # opaque to us) the queries it actually issued. Useful for
            # the cost ledger and for the "did it search?" signal.
            search_calls.append({
                "status": item.status,
                "id": getattr(item, "id", None),
            })
        elif item.type == "message":
            # The assistant's actual text answer. content is a list
            # because the message can interleave text + annotations.
            for content_part in item.content:
                if getattr(content_part, "type", None) == "output_text":
                    answer_parts.append(content_part.text)
                    # Citations are annotations on the text part
                    for ann in getattr(content_part, "annotations", []) or []:
                        if getattr(ann, "type", None) == "url_citation":
                            citations.append({
                                "url": ann.url,
                                "title": ann.title,
                                "start_index": getattr(ann, "start_index", None),
                                "end_index": getattr(ann, "end_index", None),
                            })

    return "".join(answer_parts), citations, search_calls
```

Convenience shortcut: `response.output_text` concatenates the message
text parts for you. Useful for quick prints but lossy on annotations —
use the loop above when you need citation URLs.

### 8.4 Reasoning effort + web_search compatibility

Confirmed working on Responses API: `reasoning.effort="medium"` +
`tools=[{"type":"web_search"}]` is supported. This is **different from
the Chat Completions + function-tools rejection** documented in the
Stage 6 closeout. Responses API was specifically designed for the
reasoning-models-plus-tools combination.

The one documented restriction: `web_search` does NOT support
`reasoning.effort="none"` or `"minimal"`. Our locked value is
`"medium"` so this is irrelevant.

**Performance gotcha** (from OpenAI community reports, 2026):
combining `reasoning.effort="medium"` with `web_search` can in rare
cases stall the call for 40+ minutes (vs typical 1–2 min wall) when
the model decides to issue many internal sub-searches. Practical
implications:

- Set a long `timeout` on the httpx/OpenAI client — at least 15
  minutes per call to absorb the worst case; 30 minutes as a generous
  cap.
- Plan for retry-on-timeout with exponential backoff (consistent with
  the Stage 4 `_TRANSIENT_CODES` retry pattern).
- The eval run should issue baseline calls in parallel
  (`asyncio.gather`) to absorb the long-tail latency. Concurrency cap
  at 4 (paralleling the Stage-4-medium safe concurrency on extraction
  with web_search added as a wildcard).

### 8.5 Optional tool-side controls

Per OpenAI's Responses API spec for `web_search`:

```python
tools=[{
    "type": "web_search",
    # Optional: restrict to specific domains
    "filters": {
        "allowed_domains": ["pubmed.ncbi.nlm.nih.gov", "clinicaltrials.gov", "fda.gov"],
    },
    # Optional: search context size — "low" | "medium" | "high"
    "search_context_size": "medium",  # default
    # Optional (newer): cap reasoning-time research depth
    "return_token_budget": 16384,
}]
```

**For the Stage 7 baseline DO NOT set `allowed_domains`.** The whole
point of the comparison is *"why is CRISPRoS better than ChatGPT with
web search?"* — restricting search to PubMed/CT.gov/FDA is what the
*production system* does (via the deferred Stage 9 staleness check,
restricted to those domains per architecture §10). The baseline must
search the **open web** to be a fair "what could a frontier+search
user get without our pipeline" comparison.

`search_context_size="medium"` is the default; bumping to `"high"` is
worth canarying if baseline answers come back thin.

### 8.6 Pricing — budget like it's $0.20 per call

GPT-5.5 base token pricing (developers.openai.com/api/docs/models/gpt-5.5):

| field | rate |
|---|---|
| Input | $5.00 / 1M tokens |
| Cached input | $0.50 / 1M tokens |
| Output | $30.00 / 1M tokens |
| Prompts > 272K tokens | 2× input, 1.5× output for the full session |

**Web search tool charges itself separately** in two parts (OpenAI
hasn't published GPT-5+ tier pricing distinctly from the gpt-4o-mini
documented rates; the community reports suggest GPT-5+ is at least at
parity, possibly higher):

1. **Per-call tool fee.** Documented at `$0.03/call` on gpt-4o-mini
   (= `$30 / 1k calls`). Community reports suggest the *real* cost is
   2–3× the documented rate because each visible web_search invocation
   can fan out into multiple internal sub-searches that bill
   separately but don't appear individually in the dashboard.
   **Plan for ~$0.10/call as a conservative central estimate.**

2. **Search-content token block.** Each web_search call retrieves
   content (snippets, pages, etc.) that gets pulled into the model
   context as input tokens. OpenAI bills a fixed-size block of
   approximately **8,000 input tokens per call**, regardless of actual
   content size returned. At GPT-5.5's $5/M input rate, that's
   `$0.04/call` just for the search-content tokens — separate from
   your prompt's own tokens and separate from the tool-call fee.

3. **Your normal model input/output tokens** for the query + answer.
   For a typical Stage-7 baseline query (~500 token prompt + ~2000
   token answer with reasoning), that's roughly
   `(500 × $5/M) + (2000 × $30/M) ≈ $0.063` per call before
   web_search costs.

**Combined per-call budget estimate (conservative central):**

```
$0.10 (tool fee, including invisible sub-searches)
$0.04 (search-content token block, 8k tokens at GPT-5.5 input rate)
$0.06 (your own prompt + answer tokens for a typical query)
$0.20 per baseline call, ballpark
```

For Stage 7's definition of done (SCD deep case + 3 secondary cases =
4 baseline calls), that's `4 × $0.20 = $0.80`. Round up to **$2 budget
for the baseline portion** to absorb retries / longer answers /
sub-search fan-out.

If the baseline ends up being run across the full 369-record gold
layer for adversarial Tier 2 categories, that's
`369 × $0.20 = ~$74`. Larger but still within the Stage-7 ~$3 baseline
estimate we previously gave (which was wrong — I had not yet researched
the web_search billing).

### 8.7 Cost-ledger discipline (same as §7)

Every web_search call goes in the eval ledger. Capture:

- `prompt_tokens`, `cached_tokens`, `completion_tokens`,
  `reasoning_tokens` from `response.usage` (same shape as Chat
  Completions usage).
- The `web_search_call` items in `response.output` (count them — that's
  the *visible* invocation count; real billed count may be higher per
  §8.6.1).
- The `citations` list (URLs + titles) from the parsed annotations.
- Wall time per call.
- Failed/retried calls go in the ledger too (per the Stage 4 lesson).

Cost computation needs explicit `web_search_tool_cost_usd` and
`web_search_content_token_cost_usd` columns in addition to the normal
`prompt_cost_usd` / `completion_cost_usd`, otherwise the ledger
underreports baseline cost.

### 8.8 Stage 7 baseline checklist

- [ ] Build the adapter at `eval/baseline_gpt55_websearch.py` using
      Responses API (`client.responses.create(...)`).
- [ ] Use `reasoning={"effort": "medium"}` (NOT
      `reasoning_effort="medium"` — that's the Chat Completions shape).
- [ ] `tools=[{"type": "web_search"}]` — no `allowed_domains` (open
      web, per §8.5).
- [ ] httpx timeout = 900 seconds per call (15 min); 1800 (30 min) as
      operator override.
- [ ] Retry on timeout with exponential backoff (1, 2, 4 minute
      delays); cap at 3 attempts per case.
- [ ] Parse `response.output` for `web_search_call` (count) +
      `message.content[*].annotations` (citation URLs/titles) +
      `message.content[*].text` (answer).
- [ ] Parallelize across cases with `asyncio.gather`, concurrency cap
      at **4** (long-tail latency tolerance).
- [ ] Cost ledger: track tool calls + content-token blocks separately
      from prompt/completion tokens.
- [ ] Eval report explicitly notes the grader/baseline self-preference
      caveat (both GPT-5.5) and the differential-metric framing.

## Sources for §8

- OpenAI Responses API web_search guide: https://platform.openai.com/docs/guides/tools-web-search
- OpenAI Responses API cookbook: https://developers.openai.com/cookbook/examples/responses_api/responses_example
- GPT-5.5 model spec: https://developers.openai.com/api/docs/models/gpt-5.5
- Pricing: https://openai.com/api/pricing/
- Community: web_search billing breakdown — https://community.openai.com/t/heads-up-web-search-tool-billing-can-be-higher-than-you-expect-here-s-why/1236954
- Community: GPT-5 Responses API + web_search 40-minute stall report — https://community.openai.com/t/gpt-5-responses-api-40-min-with-web-search-enabled/1364303
- Community: reasoning_effort with new gpt-5-search-api — https://community.openai.com/t/setting-reasoning-effort-with-the-new-gpt-5-search-api-chatcompletions-model/1362548
- Community: web search availability without reasoning — https://community.openai.com/t/api-ui-discrepancy-web-search-is-unavailable-for-gpt-5-without-reasoning-models-via-api/1358590
