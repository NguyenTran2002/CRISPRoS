"""Tests for shared/http_client.py."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from shared import http_client


def _set_required_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OMIM_API_KEY", "omim-key")
    monkeypatch.setenv("OMIM_API_BASE_URL", "https://api.omim.org/api")
    monkeypatch.setenv("NCBI_API_KEY", "ncbi-key")
    monkeypatch.setenv("NCBI_TOOL", "crispros")
    monkeypatch.setenv("NCBI_EMAIL", "dev@example.com")


@pytest.fixture(autouse=True)
def _reset_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_required_env(monkeypatch)
    from shared.config import reset_settings_cache

    reset_settings_cache()
    monkeypatch.setattr(http_client, "_client", None)


def test_get_http_client_returns_singleton() -> None:
    a = http_client.get_http_client()
    b = http_client.get_http_client()
    assert a is b
    assert isinstance(a, httpx.AsyncClient)


def test_get_http_client_uses_timeout_from_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HTTP_TIMEOUT_SECONDS", "7.5")
    from shared.config import reset_settings_cache

    reset_settings_cache()
    client = http_client.get_http_client()
    assert client.timeout.read == 7.5
    assert client.timeout.connect == 5.0


async def test_aclose_http_client_resets_singleton() -> None:
    a = http_client.get_http_client()
    await http_client.aclose_http_client()
    b = http_client.get_http_client()
    assert a is not b


async def test_aclose_http_client_is_idempotent() -> None:
    await http_client.aclose_http_client()
    await http_client.aclose_http_client()
