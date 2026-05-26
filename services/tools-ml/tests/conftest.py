"""Pytest configuration for tools-ml service tests.

The service directory contains a dash (`tools-ml`) and is therefore not
importable as a Python package. Inside the running container the Dockerfile
sets `WORKDIR /app/svc` so `from ml_tools.characterize_variant_effect import
router` resolves. Host-side pytest needs the same flat-namespace lookup;
we achieve it via sys.path injection.

Host-only collision with `services/tools-deterministic/`: both services
expose `app.py` and other flat-namespace modules. Python caches by name in
`sys.modules`, so once the sibling service loads its `app` we need to evict
ours-aware names before any test module in *this* directory imports them.
The `pytest_collectstart` hook below does that per collector under this
conftest, ensuring symmetric behavior regardless of which service pytest
visits first. In containers this is a non-issue: only one service is on
the image.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SVC_DIR = Path(__file__).resolve().parents[1]
_SVC_STR = str(_SVC_DIR)

# Module names this service re-owns under its own flat namespace.
_OWNED_MODULES = (
    "app",
    "ml_tools",
    "uniprot_client",
    "gnomad_client",
    "esm2",
    "cfd_matrix",
    "crispr_m",
    "deepmens",
    "deepbe",
    "pridict2",
    "r_bridge",
    "ml_tools.score_on_target_independent",
    "ml_tools.design_base_edit",
    "ml_tools.score_prime_edit",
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


# Run once at conftest import for the collection phase.
_ensure_sys_path_priority()
_purge_owned_modules()


def pytest_collectstart(collector: Any) -> None:
    """Re-prioritize sys.path / re-purge cached modules per collector under SVC_DIR."""
    if not str(getattr(collector, "fspath", "")).startswith(_SVC_STR):
        return
    _ensure_sys_path_priority()
    _purge_owned_modules()
