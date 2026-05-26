"""Stage-7 closure helper: re-fire failed baseline calls + re-grade Tier 2.

Re-runs baseline (GPT-5.5 Responses API + web_search) SERIALLY for the cases
that hit `APIConnectionError` in the 2026-05-25T22-30-00Z run (concurrency=4
exceeded OpenAI's hosted-tool ceiling for this org), then re-runs Tier 2
binary entailment on each newly-recovered baseline. Updates the detailed
bundle + bundle + jsonl in-place.

Idempotent — re-running it after success is a no-op since baseline.error is
None on the recovered records.
"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from eval.adapters.baseline_gpt55_websearch import call_baseline  # noqa: E402
from eval.runner import _agent_text_for_grader  # noqa: E402
from eval.tier2.entailment import _index_gold_records, grade_case  # noqa: E402

ISODATE = "2026-05-25T22-30-00Z"
LEDGER_DIR = REPO_ROOT / "eval" / "ledger"
TEST_CASES = REPO_ROOT / "eval" / "test-cases" / "stage7.json"
GOLD_LAYER_ROOT = REPO_ROOT / "gold-layer" / "v0.1"


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def main() -> None:
    detailed_path = LEDGER_DIR / f"stage7-{ISODATE}-detailed.json"
    bundle_path = LEDGER_DIR / f"stage7-{ISODATE}-bundle.json"
    jsonl_path = LEDGER_DIR / f"stage7-{ISODATE}.jsonl"

    detailed = json.loads(detailed_path.read_text(encoding="utf-8"))
    records = detailed["records"]

    # Identify failed baselines.
    needs_retry = [r for r in records if (r.get("baseline") or {}).get("error") is not None]
    if not needs_retry:
        print("[recover] all baselines already succeeded; no work to do.")
        return

    print(f"[recover] retrying {len(needs_retry)} baseline(s) serially: "
          f"{[r['case']['id'] for r in needs_retry]}")

    tc_doc = json.loads(TEST_CASES.read_text(encoding="utf-8"))
    test_cases = {c["id"]: c for c in tc_doc["cases"]}

    for rec in needs_retry:
        cid = rec["case"]["id"]
        prompt = test_cases[cid]["prompt_text"]
        print(f"[recover] baseline: {cid} ...")
        res = await call_baseline(test_case_id=cid, prompt_text=prompt, timeout_seconds=900)
        rec["baseline"] = {
            "test_case_id": res.test_case_id,
            "prompt_text": res.prompt_text,
            "answer_text": res.answer_text,
            "citations": res.citations,
            "web_search_calls": res.web_search_calls,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "reasoning_tokens": res.reasoning_tokens,
            "cached_tokens": res.cached_tokens,
            "estimated_cost_usd": res.estimated_cost_usd,
            "wall_seconds": res.wall_seconds,
            "error": res.error,
            "attempts": res.attempts,
        }
        rec["baseline_wall_seconds"] = res.wall_seconds
        rec["baseline_error"] = res.error
        print(f"[recover]   done wall={res.wall_seconds:.1f}s err={res.error} "
              f"web_search={res.web_search_calls} citations={len(res.citations)}")
        with jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "kind": "baseline_call_retry",
                "ts": _iso(),
                "test_case_id": cid,
                "wall_seconds": res.wall_seconds,
                "error": res.error,
            }) + "\n")

    # Re-grade Tier 2 for any recovered baseline whose case has linked gold.
    gold_index = _index_gold_records()
    async with httpx.AsyncClient() as client:
        for rec in needs_retry:
            grids = rec["case"].get("gold_record_ids") or []
            if not grids:
                continue
            if rec["baseline"].get("error") is not None:
                print(f"[recover] tier2 baseline skipped (still erroring): {rec['case']['id']}")
                continue
            cid = rec["case"]["id"]
            print(f"[recover] tier2 baseline: {cid} ({len(grids)} gold records) ...")
            t2b = await grade_case(
                test_case_id=cid,
                agent_response=_agent_text_for_grader(rec["baseline"], is_baseline=True),
                gold_record_ids=grids,
                gold_index=gold_index,
                client=client,
            )
            rec["tier2_baseline"] = {
                "total": t2b.total,
                "entails": t2b.entails,
                "contradicts": t2b.contradicts,
                "not_mentioned": t2b.not_mentioned,
                "errors": t2b.errors,
                "pass_rate": t2b.pass_rate,
                "cost_usd": t2b.cost_usd,
                "category_breakdown": t2b.category_breakdown,
                "calls": [asdict(c) for c in t2b.grader_calls],
            }
            print(f"[recover]   entails={t2b.entails} contradicts={t2b.contradicts} "
                  f"not_mentioned={t2b.not_mentioned} rate={t2b.pass_rate:.3f}")
            with jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "kind": "tier2_baseline_retry",
                    "ts": _iso(),
                    "test_case_id": cid,
                    "summary": {
                        "total": t2b.total, "entails": t2b.entails,
                        "contradicts": t2b.contradicts,
                        "not_mentioned": t2b.not_mentioned,
                        "errors": t2b.errors, "pass_rate": t2b.pass_rate,
                        "cost_usd": t2b.cost_usd,
                    },
                }) + "\n")

    # Persist updated bundles.
    detailed_path.write_text(json.dumps(detailed, indent=2), encoding="utf-8")

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    # The bundle is a slim summary keyed by case id; rebuild the baseline +
    # tier2 baseline summary blocks from the detailed records.
    by_case = {r["case"]["id"]: r for r in records}
    for case_summary in bundle.get("per_case", []):
        cid = case_summary.get("id")
        rec = by_case.get(cid)
        if rec is None:
            continue
        b = rec.get("baseline") or {}
        case_summary["baseline_error"] = b.get("error")
        case_summary["baseline_wall_seconds"] = rec.get("baseline_wall_seconds")
        case_summary["baseline_web_search_calls"] = b.get("web_search_calls", 0)
        case_summary["baseline_citations_count"] = len(b.get("citations") or [])
        case_summary["baseline_estimated_cost_usd"] = b.get("estimated_cost_usd", 0.0)
        if (t2b := rec.get("tier2_baseline")):
            case_summary["tier2_baseline_summary"] = {
                k: v for k, v in t2b.items() if k != "calls"
            }
    bundle_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    print(f"[recover] updated {detailed_path.name} + {bundle_path.name} + {jsonl_path.name}")


if __name__ == "__main__":
    asyncio.run(main())
