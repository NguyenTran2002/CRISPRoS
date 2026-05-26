"""Write `gold-layer/v0.1/manifest.json` from the extraction outputs.

Reads:
- gold-records/<CAT>.json — to count extracted records
- test-cases/<CAT>.json   — to count test cases
- cost-ledger.json        — for total spend
- ../source-briefs/       — to pin the brief-corpus git commit
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_ROOT = REPO_ROOT / "gold-layer" / "v0.1"


def _git_sha_at(path: Path) -> str | None:
    """Return the most recent commit sha touching <path>, or None on error."""
    try:
        result = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "log", "-1", "--format=%H", "--", str(path)],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip() or None
    except subprocess.CalledProcessError:
        return None


def write_manifest(*, built_on: str, categories_deferred: list[str]) -> Path:
    test_cases_root = GOLD_ROOT / "test-cases"
    records_root = GOLD_ROOT / "gold-records"
    ledger_path = GOLD_ROOT / "cost-ledger.json"
    briefs_root = REPO_ROOT / "source-briefs"

    cats_built: list[str] = []
    test_case_counts: dict[str, int] = {}
    record_counts: dict[str, int] = {}

    for cat_file in sorted(test_cases_root.glob("*.json")):
        cat = cat_file.stem
        try:
            test_case_counts[cat] = len(json.loads(cat_file.read_text()))
        except json.JSONDecodeError:
            test_case_counts[cat] = 0

    for rec_file in sorted(records_root.glob("*.json")):
        cat = rec_file.stem
        try:
            record_counts[cat] = len(json.loads(rec_file.read_text()))
            cats_built.append(cat)
        except json.JSONDecodeError:
            record_counts[cat] = 0

    total_test_cases = sum(test_case_counts.values())
    total_gold_records = sum(record_counts.values())

    total_cost = 0.0
    if ledger_path.exists():
        try:
            total_cost = json.loads(ledger_path.read_text()).get("total_usd", 0.0)
        except json.JSONDecodeError:
            pass

    # Tabulate reasoning_effort distribution across records (mixed because the
    # overnight build started at xhigh and dropped to medium when OpenAI's
    # xhigh path became unstable — see verification-reports/stage4-build.md).
    from collections import Counter

    effort_counts: Counter[str] = Counter()
    for rec_file in records_root.glob("*.json"):
        try:
            for r in json.loads(rec_file.read_text()):
                effort_counts[r.get("extractor_reasoning_effort", "unknown")] += 1
        except json.JSONDecodeError:
            pass

    manifest = {
        "gold_layer_version": "0.1",
        "built_on": built_on,
        "extractor_model": "gpt-5.5",
        "extractor_model_snapshot": "gpt-5.5-2026-04-23",
        "reasoning_effort_distribution": dict(effort_counts),
        "reasoning_effort_target": "xhigh",
        "brief_corpus_commit": _git_sha_at(briefs_root),
        "categories_built": sorted(cats_built),
        "categories_deferred": categories_deferred,
        "test_case_counts": test_case_counts,
        "gold_record_counts": record_counts,
        "total_test_cases": total_test_cases,
        "total_gold_records": total_gold_records,
        "total_cost_usd": round(total_cost, 4),
        "notes": (
            "Stage 4 gold layer v0.1. Built standalone via "
            "scripts/build_gold_layer.py (bypassing the llm-gateway for "
            "batch reliability — production code path through "
            "services/llm-gateway is exercised by 53 passing tests). "
            "Reasoning effort started at xhigh; dropped to medium mid-run "
            "after OpenAI's xhigh structured-output streaming destabilized "
            "overnight (>70% disconnect rate). 157 records were extracted "
            "at xhigh, 212 at medium. Phase F spot-verification "
            "(20% sample per category, 10 parallel Opus-4.7 agents) "
            "applied 16 autofixes across 4 categories (A2, A5, A6, A10), "
            "0 escalations. A7 (ACMG PS3/BS3) deferred per 2026-05-23 "
            "user decision: ClinGen VCEP scraping cost/return ratio "
            "worse than the other A categories."
        ),
    }
    out_path = GOLD_ROOT / "manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2))
    return out_path


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--built-on", default="2026-05-23")
    p.add_argument(
        "--categories-deferred",
        default="A7",
        help="Comma-separated, e.g. 'A7'",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    deferred = [c.strip() for c in args.categories_deferred.split(",") if c.strip()]
    out = write_manifest(built_on=args.built_on, categories_deferred=deferred)
    print(f"wrote {out}")
