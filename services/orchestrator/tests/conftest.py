"""Pytest configuration for orchestrator service tests.

Inside the container the Dockerfile sets `WORKDIR /app/svc`, so flat-
namespace imports (`from pipeline import run_pipeline`,
`from app import app`) resolve. Host-side pytest needs the same flat
lookup; we achieve it via sys.path injection.

The same `app`-name collision pattern as `services/tools-{deterministic,ml}/`
and `services/llm-gateway/` applies: every service exposes a module named
`app` / `pipeline` / etc. Python caches by name in `sys.modules`, so once
a sibling service loads its `app` we need to evict our-name-aware modules
before any test module in *this* directory imports them. The
`pytest_collectstart` hook below does that per-collector to preserve
symmetric behavior regardless of collection order.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SVC_DIR = Path(__file__).resolve().parents[1]
_SVC_STR = str(_SVC_DIR)

_OWNED_MODULES = (
    "app",
    "pipeline",
    "response_assembly",
    "chat_agent",
    "chat_tools",
    "session_store",
)


def _ensure_sys_path_priority() -> None:
    if _SVC_STR in sys.path:
        sys.path.remove(_SVC_STR)
    sys.path.insert(0, _SVC_STR)


def _purge_owned_modules() -> None:
    for name in _OWNED_MODULES:
        sys.modules.pop(name, None)
        for cached in list(sys.modules):
            if cached.startswith(f"{name}."):
                sys.modules.pop(cached, None)


_ensure_sys_path_priority()
_purge_owned_modules()


def pytest_collectstart(collector: Any) -> None:
    """Re-prioritize sys.path before each collector under this directory."""
    if not str(getattr(collector, "fspath", "")).startswith(_SVC_STR):
        return
    _ensure_sys_path_priority()
