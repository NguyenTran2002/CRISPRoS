"""Pytest fixtures for shared/tests/."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from shared.tests import registry_snapshot


@pytest.fixture(autouse=True)
def _isolate_registry() -> Iterator[None]:
    with registry_snapshot(clear=True):
        yield
