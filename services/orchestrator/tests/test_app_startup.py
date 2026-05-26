"""Tests for orchestrator service startup behaviors."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_fresh_process_import_registers_termination_tools() -> None:
    """A fresh Python process importing the orchestrator app must side-effect
    the six termination tools into REGISTRY.

    Runs in a subprocess so it cannot inherit registry state from this test
    session.
    """
    # Run from the orchestrator service directory so flat-namespace imports
    # match the container layout (Dockerfile sets WORKDIR /app/svc and
    # copies services/orchestrator → /app/svc).
    svc_dir = Path(__file__).resolve().parents[1]
    script = (
        "import app  # noqa: F401\n"
        "from shared.tool_registry import REGISTRY\n"
        'print(",".join(sorted(REGISTRY)))\n'
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=svc_dir,
        capture_output=True,
        text=True,
        check=True,
    )
    names = set(result.stdout.strip().split(","))
    expected = {
        "terminate_out_of_scope",
        "terminate_resolution_failed",
        "terminate_characterization_failed",
        "terminate_no_viable_strategies",
        "terminate_no_viable_designs",
        "terminate_contextualization_unavailable",
    }
    missing = expected - names
    assert not missing, f"Missing termination tools in fresh process: {missing}"
