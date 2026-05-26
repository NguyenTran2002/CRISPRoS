"""Tier 2: binary entailment grading.

For each (test_case, linked gold_record, gold_field) triple, call the
grader to judge whether the agent's response ENTAILS the gold fact.

Aggregation:
  pass         = verdict == "ENTAILS"
  fail_silent  = verdict == "NOT_MENTIONED"  (agent didn't surface)
  fail_active  = verdict == "CONTRADICTS"    (agent surfaced wrong claim)
  error        = grader call failed (verdict is None)

Reports per-(case, category) pass-rate + the silent vs active split.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from eval.adapters.grader_gpt55 import GraderCall, grade_one

GOLD_LAYER_DIR = Path("gold-layer/v0.1/gold-records")


@dataclass
class CaseTier2Result:
    test_case_id: str
    grader_calls: list[GraderCall] = field(default_factory=list)
    total: int = 0
    entails: int = 0
    contradicts: int = 0
    not_mentioned: int = 0
    errors: int = 0
    pass_rate: float = 0.0
    category_breakdown: dict[str, dict[str, int]] = field(default_factory=dict)
    cost_usd: float = 0.0

    def aggregate(self) -> None:
        self.total = len(self.grader_calls)
        self.entails = sum(1 for c in self.grader_calls if c.verdict == "ENTAILS")
        self.contradicts = sum(1 for c in self.grader_calls if c.verdict == "CONTRADICTS")
        self.not_mentioned = sum(1 for c in self.grader_calls if c.verdict == "NOT_MENTIONED")
        self.errors = sum(1 for c in self.grader_calls if c.verdict is None)
        graded = self.total - self.errors
        self.pass_rate = round(self.entails / graded, 3) if graded > 0 else 0.0
        self.cost_usd = round(sum(c.cost_usd for c in self.grader_calls), 4)


def _index_gold_records() -> dict[str, dict[str, Any]]:
    """Read all gold-layer/v0.1/gold-records/*.json and index by test_case_id."""
    idx: dict[str, dict[str, Any]] = {}
    for path in sorted(GOLD_LAYER_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        for rec in data:
            tid = rec.get("test_case_id")
            if tid:
                idx[tid] = rec
    return idx


def _flatten_gold_fields(rec: dict) -> list[tuple[str, Any]]:
    """Return [(field_key, field_value)] for non-null gold_fields entries."""
    out: list[tuple[str, Any]] = []
    fields = rec.get("gold_fields", {}) or {}
    for k, v in fields.items():
        if v is None or v == "" or v == []:
            continue
        out.append((k, v))
    return out


async def grade_case(
    *,
    test_case_id: str,
    agent_response: dict,
    gold_record_ids: list[str],
    gold_index: dict[str, dict[str, Any]] | None = None,
    concurrency: int = 6,
    client: httpx.AsyncClient | None = None,
) -> CaseTier2Result:
    result = CaseTier2Result(test_case_id=test_case_id)
    if not gold_record_ids:
        result.aggregate()
        return result

    gold_index = gold_index or _index_gold_records()
    agent_json = json.dumps(agent_response, ensure_ascii=False, default=str)

    # Truncate agent JSON if absurdly large (grader prompt size sanity).
    if len(agent_json) > 60_000:
        agent_json = agent_json[:60_000] + "\n... [agent response truncated for grader]"

    sem = asyncio.Semaphore(concurrency)
    tasks: list[asyncio.Task] = []
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=10.0))

    async def _one(grid: str, fk: str, fv: Any, prov: dict) -> GraderCall:
        async with sem:
            return await grade_one(
                test_case_id=test_case_id,
                gold_record_id=grid,
                gold_field_key=fk,
                gold_field_value=fv,
                provenance_source=str(prov.get("source_name", "")),
                provenance_url=str(prov.get("source_url", "")),
                provenance_quote=str(prov.get("quote", ""))[:600],
                agent_response_json=agent_json,
                client=client,
            )

    try:
        for grid in gold_record_ids:
            rec = gold_index.get(grid)
            if rec is None:
                # missing gold ref — log as an error-verdict call
                err = GraderCall(
                    test_case_id=test_case_id,
                    gold_record_id=grid,
                    gold_field_key="<missing>",
                    verdict=None,
                    error=f"gold_record_id {grid!r} not found in index",
                )
                result.grader_calls.append(err)
                continue
            prov = rec.get("provenance", {}) or {}
            cat = rec.get("category", "?")
            for fk, fv in _flatten_gold_fields(rec):
                tasks.append(
                    asyncio.create_task(_one(grid, fk, fv, prov))
                )
                # Stamp category later by gold_record_id
        graded = await asyncio.gather(*tasks)
        result.grader_calls.extend(graded)
    finally:
        if own_client:
            await client.aclose()

    # Category breakdown
    cat_by_rid: dict[str, str] = {
        grid: (gold_index.get(grid, {}) or {}).get("category", "?")
        for grid in gold_record_ids
    }
    for call in result.grader_calls:
        cat = cat_by_rid.get(call.gold_record_id, "?")
        b = result.category_breakdown.setdefault(
            cat, {"entails": 0, "contradicts": 0, "not_mentioned": 0, "errors": 0, "total": 0}
        )
        b["total"] += 1
        if call.verdict == "ENTAILS":
            b["entails"] += 1
        elif call.verdict == "CONTRADICTS":
            b["contradicts"] += 1
        elif call.verdict == "NOT_MENTIONED":
            b["not_mentioned"] += 1
        else:
            b["errors"] += 1

    result.aggregate()
    return result


__all__ = [
    "CaseTier2Result",
    "grade_case",
    "_index_gold_records",
    "_flatten_gold_fields",
]
