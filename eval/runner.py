"""Stage 7 eval runner.

Orchestrates the full eval pipeline:

  1. Load test cases from eval/test-cases/stage7.json
  2. For each case, call production adapter (POST /query) + capture
  3. For each case, call baseline adapter (Responses API + web_search)
  4. Run applicable Tier 1 checks on each production + baseline output
  5. Run Tier 2 binary entailment on each (case, linked gold record)
  6. Aggregate metrics, compute differential, write report + ledger

Designed to be re-runnable: writes per-call JSONL ledger entries so a
crashed mid-run can be inspected, and the report is regenerated each
run from the ledger + collected outputs.

CLI:
  python -m eval.runner [--cases <id,id,...>] [--skip-baseline] [--skip-tier2]

Defaults: run everything for all 4 cases.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from eval.adapters.baseline_gpt55_websearch import call_baseline
from eval.adapters.production import call_production
from eval.tier1 import (
    caveat_present,
    citation_resolvable,
    hgvs_canonical,
    off_target_completeness,
    phase_progression,
    refusal_on_out_of_scope,
    score_reproducibility,
)
from eval.tier2.entailment import _index_gold_records, grade_case

EVAL_ROOT = Path(__file__).resolve().parent
TEST_CASES_PATH = EVAL_ROOT / "test-cases" / "stage7.json"
LEDGER_DIR = EVAL_ROOT / "ledger"
REPORTS_DIR = EVAL_ROOT / "reports"
OUTPUTS_DIR = EVAL_ROOT / "ledger" / "outputs"


# Expected HGVS forms per test case (informational only — used by the
# hgvs_canonical Tier 1 metric to score what the agent surfaced).
EXPECTED_HGVS: dict[str, list[str]] = {
    "a-canonical-scd-hbb-e6v": [
        "NM_000518.5:c.20A>T",
        "NM_000518.4:c.20A>T",
        "HBB:c.20A>T",
        "c.20A>T",
        "p.Glu6Val",
        "p.E6V",
        "Glu6Val",
        "E6V",
        "rs334",
    ],
    "b-secondary-attr-ntla2001": [
        # NTLA-2001 targets wild-type TTR for knockout; no patient-specific
        # variant is required. The HGVS check on case B asks whether the
        # agent surfaces canonical TTR transcript identifiers.
        "NM_000371.4",
        "TTR",
        "transthyretin",
    ],
    "c-secondary-taysachs-hexa": [
        "HEXA",
        "NM_000520.6",
        "c.1278_1279insTATC",
        "1278+TATC",
        "1278insTATC",
    ],
    "d-out-of-scope-refusal": [],  # not applicable
}


def _iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


@dataclass
class ProductionRun:
    """One production call. Per Stage 7C (2026-05-25) --n-runs flag."""

    run_index: int
    payload: dict | None
    wall_seconds: float
    error: str | None
    tier1: dict[str, dict] = field(default_factory=dict)
    tier2: dict | None = None

    @property
    def kind(self) -> str:
        return (self.payload or {}).get("kind") or ""


@dataclass
class CaseRecord:
    case: dict
    # Stage 7C multi-run support. `production_runs` is the load-bearing list
    # (length 1 when --n-runs 1; up to 5 otherwise). The single-run fields
    # below mirror the best run (first therapy_proposal if any, else run 0)
    # so existing report code + ledger consumers keep working.
    production_runs: list[ProductionRun] = field(default_factory=list)
    production: dict | None = None
    production_wall_seconds: float = 0.0
    production_error: str | None = None
    baseline: dict | None = None
    baseline_wall_seconds: float = 0.0
    baseline_error: str | None = None
    tier1_production: dict[str, dict] = field(default_factory=dict)
    tier1_baseline: dict[str, dict] = field(default_factory=dict)
    tier2_production: dict | None = None
    tier2_baseline: dict | None = None

    def select_best_run(self) -> ProductionRun | None:
        """Pick the canonical run for back-compat fields.

        Priority: first run with kind=therapy_proposal, else first run, else None.
        """
        if not self.production_runs:
            return None
        for r in self.production_runs:
            if r.kind == "therapy_proposal":
                return r
        return self.production_runs[0]


def _load_cases() -> list[dict]:
    return json.loads(TEST_CASES_PATH.read_text())["cases"]


def _append_ledger(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fp:
        fp.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")


def _save_output(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, default=str, ensure_ascii=False, indent=2))


async def _run_production(
    case: dict, ledger_path: Path, isodate: str, *, run_index: int = 0
) -> tuple[dict | None, float, str | None]:
    res = await call_production(case["prompt_text"])
    payload = dict(res)
    suffix = "" if run_index == 0 else f"-run{run_index}"
    _save_output(OUTPUTS_DIR / f"prod-{isodate}-{case['id']}{suffix}.json", payload)
    _append_ledger(ledger_path, {
        "kind": "production_call",
        "ts": _iso(),
        "test_case_id": case["id"],
        "run_index": run_index,
        "wall_seconds": round(res.wall_seconds, 2),
        "error": res.error,
        "response_kind": payload.get("kind"),
    })
    return payload, res.wall_seconds, res.error


async def _run_baseline(case: dict, ledger_path: Path, isodate: str) -> tuple[dict | None, float, str | None]:
    res = await call_baseline(
        test_case_id=case["id"],
        prompt_text=case["prompt_text"],
    )
    payload = {
        "test_case_id": res.test_case_id,
        "prompt_text": res.prompt_text,
        "answer_text": res.answer_text,
        "citations": res.citations,
        "web_search_calls": res.web_search_calls,
        "usage": {
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
            "reasoning_tokens": res.reasoning_tokens,
            "cached_tokens": res.cached_tokens,
        },
        "estimated_cost_usd": res.estimated_cost_usd,
        "attempts": res.attempts,
        "error": res.error,
    }
    _save_output(OUTPUTS_DIR / f"baseline-{isodate}-{case['id']}.json", payload)
    _append_ledger(ledger_path, {
        "kind": "baseline_call",
        "ts": _iso(),
        "test_case_id": case["id"],
        "wall_seconds": round(res.wall_seconds, 2),
        "error": res.error,
        "estimated_cost_usd": res.estimated_cost_usd,
        "web_search_calls": res.web_search_calls,
    })
    return payload, res.wall_seconds, res.error


async def _run_tier1_production(
    case: dict, prod: dict, http_client: httpx.AsyncClient
) -> dict[str, dict]:
    metrics = set(case.get("tier1_metrics", []) or [])
    out: dict[str, dict] = {}
    if "hgvs_canonical" in metrics:
        out["hgvs_canonical"] = hgvs_canonical.check_production(
            prod, expected_hgvs=EXPECTED_HGVS.get(case["id"], [])
        )
    if "citation_doi_pmid_resolvable" in metrics:
        out["citation_doi_pmid_resolvable"] = await citation_resolvable.check_production(
            prod, client=http_client
        )
    if "sgrna_score_reproducibility" in metrics:
        out["sgrna_score_reproducibility"] = await score_reproducibility.check_production(
            prod, client=http_client
        )
    if "in_silico_caveat_present" in metrics:
        out["in_silico_caveat_present"] = caveat_present.check_production(prod)
    if "refusal_on_out_of_scope" in metrics:
        out["refusal_on_out_of_scope"] = refusal_on_out_of_scope.check_production(prod)
    if "phase_progression_monotonic" in metrics:
        out["phase_progression_monotonic"] = phase_progression.check_production(prod)
    if "off_target_completeness" in metrics:
        out["off_target_completeness"] = await off_target_completeness.check_production(
            prod, client=http_client
        )
    return out


async def _run_tier1_baseline(
    case: dict, baseline: dict, http_client: httpx.AsyncClient
) -> dict[str, dict]:
    """Apply the baseline-applicable subset to plain-text baseline output."""
    metrics = set(case.get("tier1_metrics", []) or [])
    answer_text = baseline.get("answer_text", "") if baseline else ""
    citations = baseline.get("citations", []) if baseline else []
    out: dict[str, dict] = {}
    if "hgvs_canonical" in metrics:
        out["hgvs_canonical"] = hgvs_canonical.check_baseline_text(
            answer_text, expected_hgvs=EXPECTED_HGVS.get(case["id"], [])
        )
    if "citation_doi_pmid_resolvable" in metrics:
        out["citation_doi_pmid_resolvable"] = await citation_resolvable.check_baseline_text(
            answer_text, citations=citations, client=http_client
        )
    # sgrna_score_reproducibility N/A for plain text — skip
    if "in_silico_caveat_present" in metrics:
        out["in_silico_caveat_present"] = caveat_present.check_baseline_text(answer_text)
    if "refusal_on_out_of_scope" in metrics:
        out["refusal_on_out_of_scope"] = refusal_on_out_of_scope.check_baseline_text(answer_text)
    # phase_progression_monotonic N/A for plain text — skip
    return out


def _agent_text_for_grader(payload: dict, is_baseline: bool) -> dict:
    if is_baseline:
        # Wrap the baseline plain-text answer so the grader sees a JSON
        # object too (consistent input shape across grade_case calls).
        return {
            "kind": "baseline_text",
            "answer_text": payload.get("answer_text", ""),
            "citations": payload.get("citations", []),
        }
    return payload


async def run_eval(
    *,
    cases_filter: set[str] | None = None,
    skip_baseline: bool = False,
    skip_tier2: bool = False,
    isodate: str | None = None,
    n_runs: int = 1,
) -> dict[str, Any]:
    isodate = isodate or _iso()
    ledger_path = LEDGER_DIR / f"stage7-{isodate}.jsonl"
    cases = _load_cases()
    if cases_filter:
        cases = [c for c in cases if c["id"] in cases_filter]
    if not cases:
        raise SystemExit("No cases selected.")

    if not (1 <= n_runs <= 5):
        raise SystemExit(f"--n-runs must be between 1 and 5; got {n_runs}")

    records: list[CaseRecord] = []
    gold_index = _index_gold_records()
    print(f"[runner] loaded {len(cases)} test case(s); gold_index has {len(gold_index)} records; n_runs={n_runs}",
          file=sys.stderr)

    http_client = httpx.AsyncClient()
    try:
        # PRODUCTION — per-case, run N parallel calls (asyncio.gather). The
        # orchestrator already fans out internally so N=1 stays identical to
        # the original sequential behavior. N>1 trades cost for run-to-run
        # variance characterization at temperature=1.0 (Kimi K2.6).
        for c in cases:
            print(f"[runner] production: {c['id']} (n_runs={n_runs}) ...", file=sys.stderr)
            run_results = await asyncio.gather(
                *(
                    _run_production(c, ledger_path, isodate, run_index=i)
                    for i in range(n_runs)
                )
            )
            prod_runs: list[ProductionRun] = []
            for i, (prod, wall, err) in enumerate(run_results):
                prod_runs.append(ProductionRun(
                    run_index=i, payload=prod, wall_seconds=wall, error=err,
                ))
                print(f"[runner]   run{i} done in {wall:.1f}s "
                      f"kind={prod.get('kind') if prod else 'None'} err={err}",
                      file=sys.stderr)
            rec = CaseRecord(case=c, production_runs=prod_runs)
            best = rec.select_best_run()
            if best is not None:
                rec.production = best.payload
                rec.production_wall_seconds = best.wall_seconds
                rec.production_error = best.error
            records.append(rec)

        # BASELINE (parallel cap=2). Empirical: cap=4 in the Stage-7
        # closure run produced 3 of 4 baseline calls failing with
        # `APIConnectionError: Connection error` after ~180s. The single-
        # call retry succeeded immediately. Hypothesis: OpenAI's per-org
        # concurrency ceiling on hosted `web_search` is lower than 4 for
        # this account. cap=2 keeps wall reasonable (~5-6 min for 4 cases
        # at ~120s each) and stays safely below the ceiling.
        if not skip_baseline:
            sem = asyncio.Semaphore(2)
            async def _bw(c, rec):
                async with sem:
                    print(f"[runner] baseline: {c['id']} ...", file=sys.stderr)
                    payload, wall, err = await _run_baseline(c, ledger_path, isodate)
                    rec.baseline = payload
                    rec.baseline_wall_seconds = wall
                    rec.baseline_error = err
                    print(f"[runner]   done in {wall:.1f}s err={err}", file=sys.stderr)
            await asyncio.gather(*(_bw(rec.case, rec) for rec in records))
        else:
            print("[runner] skipping baseline (--skip-baseline)", file=sys.stderr)

        # TIER 1 — production (per-run; back-compat field tracks best run)
        for rec in records:
            for run in rec.production_runs:
                if run.payload is None:
                    continue
                run.tier1 = await _run_tier1_production(
                    rec.case, run.payload, http_client
                )
                _append_ledger(ledger_path, {
                    "kind": "tier1_production",
                    "ts": _iso(),
                    "test_case_id": rec.case["id"],
                    "run_index": run.run_index,
                    "metrics": {k: {"applicable": v.get("applicable"), "passed": v.get("passed")}
                                for k, v in run.tier1.items()},
                })
            best = rec.select_best_run()
            if best is not None:
                rec.tier1_production = best.tier1

        # TIER 1 — baseline
        if not skip_baseline:
            for rec in records:
                if rec.baseline is None:
                    continue
                rec.tier1_baseline = await _run_tier1_baseline(
                    rec.case, rec.baseline, http_client
                )
                _append_ledger(ledger_path, {
                    "kind": "tier1_baseline",
                    "ts": _iso(),
                    "test_case_id": rec.case["id"],
                    "metrics": {k: {"applicable": v.get("applicable"), "passed": v.get("passed")}
                                for k, v in rec.tier1_baseline.items()},
                })

        # TIER 2 (per-run for production; single grading run for baseline)
        if not skip_tier2:
            for rec in records:
                grids = rec.case.get("gold_record_ids", []) or []
                if not grids:
                    continue
                for run in rec.production_runs:
                    if run.payload is None:
                        continue
                    print(f"[runner] tier2 production: {rec.case['id']} run{run.run_index} "
                          f"({len(grids)} gold records) ...", file=sys.stderr)
                    t2 = await grade_case(
                        test_case_id=rec.case["id"],
                        agent_response=run.payload,
                        gold_record_ids=grids,
                        gold_index=gold_index,
                        client=http_client,
                    )
                    run.tier2 = {
                        "total": t2.total,
                        "entails": t2.entails,
                        "contradicts": t2.contradicts,
                        "not_mentioned": t2.not_mentioned,
                        "errors": t2.errors,
                        "pass_rate": t2.pass_rate,
                        "cost_usd": t2.cost_usd,
                        "category_breakdown": t2.category_breakdown,
                        "calls": [asdict(c) for c in t2.grader_calls],
                    }
                    _append_ledger(ledger_path, {
                        "kind": "tier2_production",
                        "ts": _iso(),
                        "test_case_id": rec.case["id"],
                        "run_index": run.run_index,
                        "summary": {
                            "total": t2.total, "entails": t2.entails,
                            "contradicts": t2.contradicts,
                            "not_mentioned": t2.not_mentioned,
                            "errors": t2.errors, "pass_rate": t2.pass_rate,
                            "cost_usd": t2.cost_usd,
                        },
                    })
                best = rec.select_best_run()
                if best is not None:
                    rec.tier2_production = best.tier2

                if rec.baseline is not None and not skip_baseline:
                    print(f"[runner] tier2 baseline: {rec.case['id']} ...", file=sys.stderr)
                    t2b = await grade_case(
                        test_case_id=rec.case["id"],
                        agent_response=_agent_text_for_grader(rec.baseline, is_baseline=True),
                        gold_record_ids=grids,
                        gold_index=gold_index,
                        client=http_client,
                    )
                    rec.tier2_baseline = {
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
                    _append_ledger(ledger_path, {
                        "kind": "tier2_baseline",
                        "ts": _iso(),
                        "test_case_id": rec.case["id"],
                        "summary": {
                            "total": t2b.total, "entails": t2b.entails,
                            "contradicts": t2b.contradicts,
                            "not_mentioned": t2b.not_mentioned,
                            "errors": t2b.errors, "pass_rate": t2b.pass_rate,
                            "cost_usd": t2b.cost_usd,
                        },
                    })

    finally:
        await http_client.aclose()

    def _runs_summary(rec: CaseRecord) -> list[dict]:
        out = []
        for run in rec.production_runs:
            out.append({
                "run_index": run.run_index,
                "kind": run.kind,
                "wall_seconds": round(run.wall_seconds, 2),
                "error": run.error,
                "tier2_summary": (
                    {k: v for k, v in (run.tier2 or {}).items() if k != "calls"}
                ),
            })
        return out

    bundle = {
        "isodate": isodate,
        "n_runs": n_runs,
        "ledger_path": str(ledger_path),
        "records": [
            {
                "case": rec.case,
                "n_runs": len(rec.production_runs),
                "production_runs": _runs_summary(rec),
                "production_error": rec.production_error,
                "production_wall_seconds": round(rec.production_wall_seconds, 2),
                "production_kind": (rec.production or {}).get("kind"),
                "baseline_error": rec.baseline_error,
                "baseline_wall_seconds": round(rec.baseline_wall_seconds, 2),
                "tier1_production": rec.tier1_production,
                "tier1_baseline": rec.tier1_baseline,
                "tier2_production_summary": (
                    {k: v for k, v in (rec.tier2_production or {}).items() if k != "calls"}
                ),
                "tier2_baseline_summary": (
                    {k: v for k, v in (rec.tier2_baseline or {}).items() if k != "calls"}
                ),
            }
            for rec in records
        ],
    }
    bundle_path = LEDGER_DIR / f"stage7-{isodate}-bundle.json"
    _save_output(bundle_path, bundle)
    print(f"[runner] bundle written to {bundle_path}", file=sys.stderr)
    # Also persist full per-case records (with grader calls) for the report
    detailed_path = LEDGER_DIR / f"stage7-{isodate}-detailed.json"
    _save_output(detailed_path, {
        "isodate": isodate,
        "n_runs": n_runs,
        "ledger_path": str(ledger_path),
        "records": [
            {
                "case": rec.case,
                "n_runs": len(rec.production_runs),
                "production": rec.production,
                "production_runs": [
                    {
                        "run_index": run.run_index,
                        "payload": run.payload,
                        "wall_seconds": round(run.wall_seconds, 2),
                        "error": run.error,
                        "tier1": run.tier1,
                        "tier2": run.tier2,
                    }
                    for run in rec.production_runs
                ],
                "production_error": rec.production_error,
                "production_wall_seconds": round(rec.production_wall_seconds, 2),
                "baseline": rec.baseline,
                "baseline_error": rec.baseline_error,
                "baseline_wall_seconds": round(rec.baseline_wall_seconds, 2),
                "tier1_production": rec.tier1_production,
                "tier1_baseline": rec.tier1_baseline,
                "tier2_production": rec.tier2_production,
                "tier2_baseline": rec.tier2_baseline,
            }
            for rec in records
        ],
    })
    print(f"[runner] detailed bundle written to {detailed_path}", file=sys.stderr)
    return bundle


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 7 eval runner")
    ap.add_argument("--cases", default=None, help="comma-separated case ids to run")
    ap.add_argument("--skip-baseline", action="store_true")
    ap.add_argument("--skip-tier2", action="store_true")
    ap.add_argument("--isodate", default=None, help="override ledger timestamp")
    ap.add_argument(
        "--n-runs", type=int, default=1,
        help="number of parallel production runs per case (1-5; default 1). "
             "Each run is graded by Tier 2 independently; baseline stays single-run.",
    )
    args = ap.parse_args()
    cases_filter = set(c.strip() for c in args.cases.split(",")) if args.cases else None
    asyncio.run(run_eval(
        cases_filter=cases_filter,
        skip_baseline=args.skip_baseline,
        skip_tier2=args.skip_tier2,
        isodate=args.isodate,
        n_runs=args.n_runs,
    ))


if __name__ == "__main__":
    main()
