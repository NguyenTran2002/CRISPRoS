"""Pytest configuration for llm-gateway service tests.

Same sys.path-glue pattern as services/tools-deterministic/tests/conftest.py:
the service directory contains a dash so it is not importable as a Python
package. Inside the container WORKDIR is /app/svc and flat-namespace imports
resolve naturally; host-side pytest needs the same prioritization.

Host-only module-name collisions matter here too — services/tools-ml,
services/tools-deterministic, and services/llm-gateway all expose modules
named `app`, `config`, `client`, etc. We evict ours before each collector
hits a sibling service.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SVC_DIR = Path(__file__).resolve().parents[1]
_SVC_STR = str(_SVC_DIR)

_OWNED_MODULES = (
    "app",
    "routes",
    "service",
    "client",
    "config",
    "model_registry",
    "multimodal",
    "pdf_service",
    "file_extraction",
    "schemas",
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
    """Re-prioritize sys.path before each collector under this directory.

    We DO NOT re-purge modules here. Within one service, all test files load
    the same module instances; purging mid-collection breaks `mock.patch`
    because patched names no longer match the references already bound in
    sibling test files. The conftest-import-time purge above is enough to
    handle the cross-service collision (tools-deterministic + tools-ml + us
    all expose `app`, `client`, `config`, etc).
    """
    if not str(getattr(collector, "fspath", "")).startswith(_SVC_STR):
        return
    _ensure_sys_path_priority()
