"""Stage 4 — build the gold layer v0.1 from adversarial test cases.

Pipeline:
  1. Parse `gold-layer/v0.1/test-cases.draft.md` → per-category TestCase lists.
  2. Persist as `gold-layer/v0.1/test-cases/<CAT>.json`.
  3. Persist each category's JSON schema to
     `gold-layer/v0.1/schemas/<CAT>.schema.json`.
  4. For each test case, call GPT-5.5 (via the llm-gateway) at
     reasoning_effort=xhigh with a structured-output request_format. The
     prompt carries the verified source-brief corpus + the test case +
     the schema; GPT-5.5 returns the atomic ground-truth fields plus a
     verbatim quote from a public source justifying the answer.
  5. Each extracted record is written incrementally to
     `gold-layer/v0.1/gold-records/<CAT>.json` so a crashed run can
     resume by skipping already-written ids.
  6. Cost is tracked in `gold-layer/v0.1/cost-ledger.json` and hard-stops
     at the configured cap.

Run with the worktree venv:
  PYTHONPATH=. python scripts/build_gold_layer.py [--limit-per-cat N]
                                                 [--cap-usd 500]
                                                 [--categories A1,A2,...]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import os
import sys

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel

from shared.gold_layer.cost_ledger import BudgetExceeded, CostEntry, Ledger
from shared.gold_layer.parsing import parse_test_cases
from shared.gold_layer.schemas import CATEGORY_SCHEMAS
from shared.gold_layer.types import (
    GoldRecord,
    Provenance,
    TestCase,
    utc_now_iso,
)
from shared.http_client import aclose_http_client

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_ROOT = REPO_ROOT / "gold-layer" / "v0.1"
DRAFT_PATH = GOLD_ROOT / "test-cases.draft.md"
BRIEFS_ROOT = REPO_ROOT / "source-briefs"

EXTRACTOR_MODEL = "gpt-5.5"
REASONING_EFFORT = "medium"  # Started at xhigh; dropped to medium overnight
# 2026-05-23 03:00–05:00 CDT after OpenAI's xhigh path became unstable with
# >70% of long-running calls disconnecting mid-stream (RemoteProtocolError).
# Provenance: see verification-reports/stage4-build.md. Tier-2 grading
# robustness is preserved by the spot-verification step (Phase F) which
# samples 20% of records and autofixes against primary sources.

# Pricing — copied verbatim from services/llm-gateway/model_registry.py
# (GPT_55 ModelInfo). Standalone for the build script so it stays a flat
# batch tool with no service dependency.
INPUT_PRICE_PER_M = 5.00
INPUT_PRICE_PER_M_CACHED = 0.50
OUTPUT_PRICE_PER_M = 30.00
INPUT_PRICE_PER_M_HIGH = 10.00
OUTPUT_PRICE_PER_M_HIGH = 60.00
INPUT_TIER_THRESHOLD = 272_000


def _calculate_cost(
    *, prompt_tokens: int, completion_tokens: int, cached_tokens: int
) -> float:
    cached = max(0, min(cached_tokens, prompt_tokens))
    non_cached = prompt_tokens - cached
    use_premium = prompt_tokens > INPUT_TIER_THRESHOLD
    input_rate = INPUT_PRICE_PER_M_HIGH if use_premium else INPUT_PRICE_PER_M
    output_rate = OUTPUT_PRICE_PER_M_HIGH if use_premium else OUTPUT_PRICE_PER_M
    return (
        (non_cached / 1_000_000) * input_rate
        + (cached / 1_000_000) * INPUT_PRICE_PER_M_CACHED
        + (completion_tokens / 1_000_000) * output_rate
    )


# ---------------------------------------------------------------------------
# Corpus loader: read all 29 source briefs once and pass as system prompt.
# ---------------------------------------------------------------------------


def load_source_brief_corpus() -> str:
    parts: list[str] = []
    for md in sorted(BRIEFS_ROOT.rglob("*.md")):
        parts.append(f"========== {md.relative_to(REPO_ROOT)} ==========")
        parts.append(md.read_text())
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Schema serialization: Pydantic class → JSON Schema for OpenAI's
# response_format. Wrap in the gold-fields envelope.
# ---------------------------------------------------------------------------


def _to_openai_strict_schema(node: Any) -> Any:
    """Recursively convert a Pydantic JSON-schema to OpenAI strict mode.

    OpenAI's `strict: true` structured output requires:
      - every property listed in `required` (no implicit optional)
      - `additionalProperties: false` at every object level
      - no `default` keyword

    Pydantic generates optional fields as `anyOf [type, {type: "null"}]`
    with a `default: null`. We keep the anyOf-null union (still nullable
    on the wire) but force the field into `required` and drop `default`.
    """
    if isinstance(node, dict):
        # Drop default + title + $defs handling unchanged (OpenAI accepts $defs).
        node.pop("default", None)
        node.pop("title", None)
        if node.get("type") == "object" and "properties" in node:
            props = node["properties"]
            for k, v in list(props.items()):
                props[k] = _to_openai_strict_schema(v)
            node["required"] = list(props.keys())
            node["additionalProperties"] = False
        # Recurse into nested anyOf / oneOf / items / $defs.
        for key in ("anyOf", "oneOf", "allOf"):
            if key in node and isinstance(node[key], list):
                node[key] = [_to_openai_strict_schema(x) for x in node[key]]
        if "items" in node:
            node["items"] = _to_openai_strict_schema(node["items"])
        if "$defs" in node and isinstance(node["$defs"], dict):
            node["$defs"] = {
                k: _to_openai_strict_schema(v) for k, v in node["$defs"].items()
            }
        return node
    return node


def schema_for(category: str) -> dict[str, Any]:
    """Return the OpenAI response_format JSON-schema for a category.

    The schema wraps `gold_fields` (the per-category Pydantic dump) + a
    `provenance_quote` string the model must populate verbatim from a
    public source.

    Pydantic generates `$defs` for nested models; OpenAI's strict-mode
    schema validator looks at the *top* schema for `$defs`, so we hoist
    them out of `gold_fields` to the outer schema before returning.
    """
    cls = CATEGORY_SCHEMAS[category]
    inner = _to_openai_strict_schema(cls.model_json_schema())
    inner["additionalProperties"] = False
    hoisted_defs = inner.pop("$defs", None)
    schema = {
        "type": "object",
        "properties": {
            "gold_fields": inner,
            "provenance_quote": {
                "type": "string",
                "description": (
                    "Verbatim short snippet (under 400 chars) from a "
                    "public source — FDA label, EMA EPAR, "
                    "ClinicalTrials.gov record, or a peer-reviewed paper "
                    "(cite by PMID/DOI) — supporting the extracted fields."
                ),
            },
            "provenance_source_url": {
                "type": "string",
                "description": (
                    "Canonical URL of the public source the quote is from "
                    "(doi.org, pubmed, ct.gov, fda.gov, hgnc, omim, etc.)"
                ),
            },
            "provenance_source_name": {
                "type": "string",
                "description": (
                    "Source-type slug: 'fda', 'clinicaltrials', 'pubmed', "
                    "'doi', 'hgnc', 'omim', 'uniprot', 'clinvar', 'paper'."
                ),
            },
        },
        "required": [
            "gold_fields",
            "provenance_quote",
            "provenance_source_url",
            "provenance_source_name",
        ],
        "additionalProperties": False,
    }
    if hoisted_defs is not None:
        schema["$defs"] = hoisted_defs
    return {
        "type": "json_schema",
        "json_schema": {
            "name": f"gold_record_{category.lower()}",
            "strict": True,
            "schema": schema,
        },
    }


# ---------------------------------------------------------------------------
# LLM call: direct httpx POST to OpenAI Chat Completions (non-streaming).
# Production runtime goes through services/llm-gateway; the batch script
# bypasses the gateway because the OpenAI Python SDK's parallel connection
# pooling is unreliable for long-running (>1 min) reasoning calls. Raw
# httpx with a fresh AsyncClient per call is more predictable.
# ---------------------------------------------------------------------------


OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"


def _api_key() -> str:
    k = os.environ.get("OPENAI_API_KEY")
    if not k:
        raise RuntimeError("OPENAI_API_KEY not set")
    return k


async def extract_one(
    *,
    test_case: TestCase,
    corpus: str,
    response_format: dict,
    timeout_seconds: float,
    max_retries: int = 3,
) -> dict:
    """Make a single GPT-5.5 extraction call via raw httpx.

    Returns {"content": "<json>", "usage": {prompt_tokens, completion_tokens,
    cached_tokens, reasoning_tokens, cost_usd}}.

    Retries on 5xx / 429 / network errors with exponential backoff
    (4s, 12s, 32s). Non-retryable errors raise.
    """
    system = (
        "You are extracting ground-truth fields for the CRISPRoS Tier-2 "
        "adversarial eval gold layer (v0.1). For each test case you "
        "receive, return the atomic gold_fields per the supplied schema, "
        "plus a verbatim quote from a PUBLIC source (FDA label, "
        "ClinicalTrials.gov, PubMed/DOI, HGNC, OMIM, UniProt, ClinVar) "
        "that grounds the extraction.\n\n"
        "You also have read-only access to the verified CRISPRoS source-"
        "brief corpus below. Use it as guidance — but the provenance_quote "
        "must come from the primary public source the brief cites, not "
        "from the brief itself.\n\n"
        "If you cannot find a public-source quote that confirms a field "
        "with high confidence, leave that field null. NEVER fabricate.\n\n"
        "===== CRISPRoS source-brief corpus =====\n"
        f"{corpus}\n"
        "===== end corpus ====="
    )
    user = (
        f"Test case (category {test_case.category}):\n"
        f"  id: {test_case.id}\n"
        f"  prompt_text: {test_case.prompt_text}\n"
        f"  expected_failure_mode: {test_case.expected_failure_mode}\n"
        f"  gold_source_hint: {test_case.gold_source_hint}\n"
        f"  notes: {test_case.notes or ''}\n\n"
        "Extract the gold-layer fields per the response schema. "
        "Use the gold_source_hint as your starting point for which "
        "public source to cite in provenance_quote / "
        "provenance_source_url / provenance_source_name."
    )
    # Note: OpenAI's "xhigh" maps to the wire-level "high" reasoning effort.
    # (The gateway has a normalizer; we mirror that mapping here to keep
    # the script standalone.)
    wire_effort = {"none": "minimal", "low": "low", "medium": "medium",
                   "high": "high", "xhigh": "high"}.get(REASONING_EFFORT, "high")
    body = {
        "model": EXTRACTOR_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "reasoning_effort": wire_effort,
        "response_format": response_format,
        "max_completion_tokens": 8192,
    }
    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
    }
    last_exc: Exception | None = None
    delays = [4.0, 12.0, 32.0]
    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(timeout_seconds, connect=10.0)
            ) as client:
                resp = await client.post(OPENAI_CHAT_URL, headers=headers, json=body)
            if resp.status_code == 429 or 500 <= resp.status_code < 600:
                # Transient — let the retry loop handle it.
                raise httpx.HTTPStatusError(
                    f"{resp.status_code}: {resp.text[:300]}",
                    request=resp.request,
                    response=resp,
                )
            if 400 <= resp.status_code < 500:
                # Non-transient client error — do not retry. Raise a plain
                # RuntimeError so the retry block's except() chain doesn't
                # catch it.
                raise RuntimeError(
                    f"OpenAI {resp.status_code}: {resp.text[:500]}"
                )
            resp.raise_for_status()
            data = resp.json()
            choice = data["choices"][0]
            content = choice["message"]["content"] or ""
            usage = data.get("usage") or {}
            cached = (usage.get("prompt_tokens_details") or {}).get(
                "cached_tokens", 0
            ) or 0
            reasoning = (usage.get("completion_tokens_details") or {}).get(
                "reasoning_tokens", 0
            ) or 0
            prompt_t = usage.get("prompt_tokens", 0) or 0
            completion_t = usage.get("completion_tokens", 0) or 0
            cost = _calculate_cost(
                prompt_tokens=prompt_t,
                completion_tokens=completion_t,
                cached_tokens=cached,
            )
            return {
                "content": content,
                "finish_reason": choice.get("finish_reason"),
                "usage": {
                    "prompt_tokens": prompt_t,
                    "completion_tokens": completion_t,
                    "cached_tokens": cached,
                    "reasoning_tokens": reasoning,
                    "cost_usd": cost,
                },
            }
        except (
            httpx.HTTPStatusError,
            httpx.ReadTimeout,
            httpx.ConnectError,
            httpx.RemoteProtocolError,
            httpx.WriteError,
            httpx.PoolTimeout,
        ) as exc:
            last_exc = exc
            if attempt < max_retries:
                print(
                    f"[build]     transient error attempt "
                    f"{attempt + 1}/{max_retries + 1}: "
                    f"{type(exc).__name__}: {str(exc)[:200]}",
                    flush=True,
                )
                await asyncio.sleep(delays[min(attempt, len(delays) - 1)])
                continue
            raise
    raise RuntimeError("unreachable") from last_exc


# ---------------------------------------------------------------------------
# Persistence helpers.
# ---------------------------------------------------------------------------


def write_test_cases_per_category(by_cat: dict[str, list[TestCase]]) -> None:
    out_dir = GOLD_ROOT / "test-cases"
    out_dir.mkdir(parents=True, exist_ok=True)
    for cat, cases in by_cat.items():
        path = out_dir / f"{cat}.json"
        path.write_text(
            json.dumps([c.model_dump() for c in cases], indent=2)
        )


def write_schemas_per_category() -> None:
    out_dir = GOLD_ROOT / "schemas"
    out_dir.mkdir(parents=True, exist_ok=True)
    for cat, cls in CATEGORY_SCHEMAS.items():
        path = out_dir / f"{cat}.schema.json"
        path.write_text(json.dumps(cls.model_json_schema(), indent=2))


def load_completed_ids(category: str) -> set[str]:
    path = GOLD_ROOT / "gold-records" / f"{category}.json"
    if not path.exists():
        return set()
    try:
        records = json.loads(path.read_text())
        return {r["test_case_id"] for r in records}
    except (json.JSONDecodeError, KeyError):
        return set()


def append_record(category: str, record: dict) -> None:
    out_dir = GOLD_ROOT / "gold-records"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{category}.json"
    records: list[dict] = []
    if path.exists():
        try:
            records = json.loads(path.read_text())
        except json.JSONDecodeError:
            records = []
    records.append(record)
    path.write_text(json.dumps(records, indent=2))


# ---------------------------------------------------------------------------
# Build loop.
# ---------------------------------------------------------------------------


async def build(
    *,
    cap_usd: float,
    limit_per_cat: int | None,
    only_categories: Iterable[str] | None,
    timeout_seconds: float,
    failures_log: Path,
    concurrency: int = 6,
) -> dict[str, int]:
    by_cat = parse_test_cases(DRAFT_PATH)
    write_test_cases_per_category(by_cat)
    write_schemas_per_category()

    corpus = load_source_brief_corpus()
    print(f"[build] corpus tokens (rough): {len(corpus) // 4}")

    ledger_path = GOLD_ROOT / "cost-ledger.json"
    ledger = Ledger.load_or_create(ledger_path, cap_usd=cap_usd)
    print(f"[build] starting ledger total: ${ledger.total_usd:.2f} / cap ${cap_usd:.2f}")

    selected_cats = (
        [c.upper() for c in only_categories] if only_categories else list(by_cat)
    )

    stats: dict[str, int] = {}
    failures: list[dict] = []
    semaphore = asyncio.Semaphore(concurrency)
    write_lock = asyncio.Lock()
    stop_event = asyncio.Event()

    async def _process(cat: str, tc: TestCase, response_format: dict) -> None:
        if stop_event.is_set():
            return
        async with semaphore:
            if stop_event.is_set():
                return
            try:
                ledger.enforce_cap(projected_additional_usd=0.0)
            except BudgetExceeded as exc:
                print(f"[build] HARD STOP: {exc}", flush=True)
                stop_event.set()
                return
            try:
                payload = await extract_one(
                    test_case=tc,
                    corpus=corpus,
                    response_format=response_format,
                    timeout_seconds=timeout_seconds,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[build]   {tc.id}: extraction failed: {exc}", flush=True)
                async with write_lock:
                    failures.append(
                        {"category": cat, "id": tc.id, "error": str(exc)[:500]}
                    )
                return
            try:
                record = _build_gold_record(test_case=tc, payload=payload)
            except Exception as exc:  # noqa: BLE001
                print(f"[build]   {tc.id}: parse failed: {exc}", flush=True)
                async with write_lock:
                    failures.append(
                        {"category": cat, "id": tc.id, "error": f"parse: {exc}"[:500]}
                    )
                return

            usage = payload.get("usage", {}) or {}
            cost = float(usage.get("cost_usd", 0.0))
            async with write_lock:
                ledger.record(
                    CostEntry(
                        test_case_id=tc.id,
                        category=cat,
                        cost_usd=cost,
                        prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
                        completion_tokens=int(usage.get("completion_tokens", 0) or 0),
                        cached_tokens=int(usage.get("cached_tokens", 0) or 0),
                        reasoning_tokens=int(usage.get("reasoning_tokens", 0) or 0),
                    )
                )
                record["extraction_cost_usd"] = cost
                append_record(cat, record)
                stats[cat] = stats.get(cat, 0) + 1
            print(
                f"[build]   {tc.id}: ok (cost ${cost:.4f}; "
                f"running total ${ledger.total_usd:.2f})",
                flush=True,
            )

    for cat in selected_cats:
        if cat not in by_cat:
            print(f"[build] skip {cat}: not in draft", flush=True)
            continue
        if stop_event.is_set():
            break
        cases = by_cat[cat]
        if limit_per_cat is not None:
            cases = cases[:limit_per_cat]
        completed = load_completed_ids(cat)
        cases_to_run = [c for c in cases if c.id not in completed]
        print(
            f"[build] === {cat}: {len(cases)} cases ({len(completed)} already done, "
            f"{len(cases_to_run)} to run) ===",
            flush=True,
        )
        response_format = schema_for(cat)
        tasks = [_process(cat, tc, response_format) for tc in cases_to_run]
        await asyncio.gather(*tasks)

    _write_failures(failures_log, failures)
    return stats


def _build_gold_record(*, test_case: TestCase, payload: dict) -> dict:
    """Validate the LLM response against the schema and embed it in GoldRecord."""
    content = payload.get("content", "")
    parsed = json.loads(content)
    cls = CATEGORY_SCHEMAS[test_case.category]
    gold_fields_obj: BaseModel = cls.model_validate(parsed["gold_fields"])
    provenance = Provenance(
        source_name=parsed.get("provenance_source_name", ""),
        source_url=parsed.get("provenance_source_url", ""),
        source_fetched_on=utc_now_iso(),
        snapshot_date=utc_now_iso()[:10],
        quote=parsed.get("provenance_quote", "")[:1000],
    )
    record = GoldRecord(
        test_case_id=test_case.id,
        category=test_case.category,
        gold_fields=gold_fields_obj.model_dump(),
        provenance=provenance,
        extractor_model=EXTRACTOR_MODEL,
        extractor_reasoning_effort=REASONING_EFFORT,
        extraction_cost_usd=0.0,
    )
    return record.model_dump()


def _write_failures(path: Path, failures: list[dict]) -> None:
    if not failures:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(failures, indent=2))


# ---------------------------------------------------------------------------
# CLI.
# ---------------------------------------------------------------------------


async def _main(args: argparse.Namespace) -> None:
    # Load .env from the repo root so OPENAI_API_KEY is available.
    load_dotenv(REPO_ROOT / ".env")
    only = (
        [c.strip().upper() for c in args.categories.split(",") if c.strip()]
        if args.categories
        else None
    )
    failures_log = GOLD_ROOT / "extraction-failures.json"
    try:
        stats = await build(
            cap_usd=args.cap_usd,
            limit_per_cat=args.limit_per_cat,
            only_categories=only,
            timeout_seconds=args.timeout_seconds,
            failures_log=failures_log,
            concurrency=args.concurrency,
        )
    finally:
        await aclose_http_client()
    print(f"[build] DONE. per-category extracted counts: {stats}")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build CRISPRoS gold-layer v0.1")
    p.add_argument("--cap-usd", type=float, default=500.0)
    p.add_argument("--limit-per-cat", type=int, default=None)
    p.add_argument("--categories", type=str, default=None,
                   help="Comma-separated, e.g. 'A1,A2,A4'")
    p.add_argument("--timeout-seconds", type=float, default=180.0)
    p.add_argument("--concurrency", type=int, default=6,
                   help="Concurrent extraction calls per category")
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(_main(_parse_args()))
