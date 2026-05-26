"""Test helpers for the shared package."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from shared.tool_registry import REGISTRY


@contextmanager
def registry_snapshot(*, clear: bool = False) -> Iterator[None]:
    """Snapshot REGISTRY for the duration of a test, then restore.

    With `clear=True`, REGISTRY starts empty; the test must register any
    tools it needs. With `clear=False`, REGISTRY retains whatever was loaded
    at module import time (e.g., the termination tools).
    """
    snapshot = dict(REGISTRY)
    if clear:
        REGISTRY.clear()
    try:
        yield
    finally:
        REGISTRY.clear()
        REGISTRY.update(snapshot)
