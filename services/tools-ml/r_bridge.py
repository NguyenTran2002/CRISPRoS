"""Subprocess-based bridge from Python to R + Bioconductor.

Stage 2 introduces a small R service inside `tools-ml` for the crisprVerse
packages (`crisprDesign`, `crisprScore`). Per the architecture lock in
`docs/architecture-v2.md` §8.1 the bridge is intentionally a *subprocess*
call, NOT `rpy2`:

  * rpy2 is fragile across R versions and Python 3.13 wheels are not
    always available.
  * Subprocess is simpler, portable, and faster to bootstrap.

Public surface
--------------
* `call_r_script(script_name, payload)` — resolves `script_name` to
  `services/tools-ml/rscripts/<script_name>.R`, invokes `Rscript` with a
  single JSON-encoded argv[1], and parses stdout as a single JSON
  object.
* `reset_r_bridge_cache()` — test helper; the bridge has no in-memory
  state today, but the symbol is exported so future caches stay
  testable without changing call sites.

Error contract
--------------
Any failure (missing script file, Rscript missing on PATH, non-zero exit
code, malformed stdout JSON) is translated into a
`shared.errors.RemoteDispatchError(tool_name="r_service", ...)`. The
endpoint URL slot carries the resolved script path; the body excerpt
carries stderr (on non-zero exit) or stdout (on JSON parse failure) so
operators can see what went wrong.

Config
------
`RSCRIPT_BIN` env var overrides the default `"Rscript"` executable name.
This is the seam tests use to point the bridge at a fake binary instead
of installing R into the sandbox.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import structlog

from shared.errors import RemoteDispatchError

_logger = structlog.get_logger(__name__)

_TOOL_NAME = "r_service"
_RSCRIPTS_DIR = Path(__file__).resolve().parent / "rscripts"


def _resolve_script(script_name: str) -> Path:
    """Resolve `<name>` to `services/tools-ml/rscripts/<name>.R`."""
    return _RSCRIPTS_DIR / f"{script_name}.R"


def call_r_script(script_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Run an R script with a JSON payload and return its JSON output.

    Synchronous subprocess call. Callers in async handlers should wrap with
    ``asyncio.to_thread`` so the R fork does not block the FastAPI event
    loop.
    """
    script_path = _resolve_script(script_name)
    if not script_path.exists():
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=None,
            body_excerpt=f"R script not found: {script_path}",
        )

    rscript_bin = os.environ.get("RSCRIPT_BIN", "Rscript")
    arg_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    _logger.debug("r_bridge_invoke", script=script_name, rscript_bin=rscript_bin)

    try:
        completed = subprocess.run(
            [rscript_bin, str(script_path), arg_json],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        # Rscript binary itself missing from PATH.
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=None,
            body_excerpt=f"Rscript binary not found: {rscript_bin}: {exc}",
        ) from exc
    except OSError as exc:  # pragma: no cover -- defensive
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=None,
            body_excerpt=f"Rscript invocation failed: {exc}",
        ) from exc

    if completed.returncode != 0:
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=completed.returncode,
            body_excerpt=completed.stderr.strip() or completed.stdout.strip(),
        )

    try:
        parsed = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=completed.returncode,
            body_excerpt=completed.stdout.strip()[:500],
        ) from exc

    if not isinstance(parsed, dict):
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=str(script_path),
            status_code=completed.returncode,
            body_excerpt=f"R script returned non-object JSON: {type(parsed).__name__}",
        )
    return parsed


def reset_r_bridge_cache() -> None:
    """Test helper; no-op today, exported so call sites stay stable."""
    return None
