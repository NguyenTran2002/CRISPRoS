"""Tests for the Stage 7C `--n-runs N` multi-run flag on eval/runner.py.

The runner spawns N parallel production calls per case via asyncio.gather.
Each run is graded by Tier 2 independently; baseline + its Tier 2 stay
single-run. We mock the production adapter (so no gateway / HTTP traffic)
and the Tier 2 grader to assert the per-run plumbing works end-to-end.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from eval import runner
from eval.runner import run_eval


def _fake_production_response(prompt: str) -> SimpleNamespace:
    return SimpleNamespace(
        kind="therapy_proposal",
        wall_seconds=0.05,
        error=None,
        __iter__=lambda self: iter([
            ("kind", "therapy_proposal"),
            ("query", prompt),
            ("citations", []),
            ("reasoning_trace", []),
        ]),
    )


class _FakeProdResult(dict):
    """dict-shape result that also exposes .wall_seconds / .error / .kind."""

    def __init__(self, prompt: str, *, kind: str = "therapy_proposal") -> None:
        super().__init__({
            "kind": kind,
            "query": prompt,
            "citations": [],
            "reasoning_trace": [],
        })
        self.wall_seconds = 0.05
        self.error: str | None = None


@pytest.mark.parametrize("n_runs", [1, 3])
def test_n_runs_produces_per_case_run_records(tmp_path: Path, n_runs: int) -> None:
    """`--n-runs N` produces N production runs per case + per-run records."""
    # Tight test-set override: 1 case, no baseline, no Tier 2 (those need
    # network/grader resources; Tier 2 is exercised in test_n_runs_with_tier2).
    cases_filter = {"a-canonical-scd-hbb-e6v"}

    call_counter = {"count": 0}

    async def fake_call_production(prompt: str) -> _FakeProdResult:
        call_counter["count"] += 1
        return _FakeProdResult(prompt)

    # Point the runner ledger/outputs at tmp_path so we don't write to repo.
    with (
        patch.object(runner, "call_production", new=fake_call_production),
        patch.object(runner, "LEDGER_DIR", tmp_path / "ledger"),
        patch.object(runner, "OUTPUTS_DIR", tmp_path / "ledger" / "outputs"),
    ):
        bundle = asyncio.run(run_eval(
            cases_filter=cases_filter,
            skip_baseline=True,
            skip_tier2=True,
            isodate=f"test-nruns-{n_runs}",
            n_runs=n_runs,
        ))

    assert bundle["n_runs"] == n_runs
    assert len(bundle["records"]) == 1
    rec = bundle["records"][0]
    assert rec["n_runs"] == n_runs
    assert len(rec["production_runs"]) == n_runs
    assert call_counter["count"] == n_runs
    # All N runs should produce therapy_proposal kinds from our fake adapter.
    for i, run in enumerate(rec["production_runs"]):
        assert run["run_index"] == i
        assert run["kind"] == "therapy_proposal"
        assert run["error"] is None


def test_n_runs_validates_range(tmp_path: Path) -> None:
    """--n-runs outside [1, 5] is rejected."""
    with (
        patch.object(runner, "LEDGER_DIR", tmp_path / "ledger"),
        patch.object(runner, "OUTPUTS_DIR", tmp_path / "ledger" / "outputs"),
    ):
        with pytest.raises(SystemExit):
            asyncio.run(run_eval(
                cases_filter={"a-canonical-scd-hbb-e6v"},
                skip_baseline=True,
                skip_tier2=True,
                n_runs=0,
            ))
        with pytest.raises(SystemExit):
            asyncio.run(run_eval(
                cases_filter={"a-canonical-scd-hbb-e6v"},
                skip_baseline=True,
                skip_tier2=True,
                n_runs=10,
            ))


def test_select_best_run_prefers_therapy_proposal() -> None:
    """Best-run selection: first therapy_proposal, else first run, else None."""
    rec = runner.CaseRecord(case={"id": "x"})
    rec.production_runs = [
        runner.ProductionRun(run_index=0, payload={"kind": "internal_error"}, wall_seconds=1.0, error=None),
        runner.ProductionRun(run_index=1, payload={"kind": "therapy_proposal"}, wall_seconds=2.0, error=None),
        runner.ProductionRun(run_index=2, payload={"kind": "refusal"}, wall_seconds=3.0, error=None),
    ]
    best = rec.select_best_run()
    assert best is not None
    assert best.run_index == 1
    # No therapy_proposal → first run wins.
    rec.production_runs = [
        runner.ProductionRun(run_index=0, payload={"kind": "refusal"}, wall_seconds=1.0, error=None),
        runner.ProductionRun(run_index=1, payload={"kind": "internal_error"}, wall_seconds=2.0, error=None),
    ]
    best = rec.select_best_run()
    assert best is not None
    assert best.run_index == 0
    # Empty list → None.
    rec.production_runs = []
    assert rec.select_best_run() is None
