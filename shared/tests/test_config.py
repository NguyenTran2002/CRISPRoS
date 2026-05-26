"""Tests for shared/config.py."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from shared.config import (
    Settings,
    ToolsDeterministicSettings,
    get_settings,
    get_tools_deterministic_settings,
    reset_settings_cache,
    reset_tools_deterministic_settings_cache,
)


def _set_tools_deterministic_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OMIM_API_KEY", "omim-key")
    monkeypatch.setenv("OMIM_API_BASE_URL", "https://api.omim.org/api")
    monkeypatch.setenv("NCBI_API_KEY", "ncbi-key")
    monkeypatch.setenv("NCBI_TOOL", "crispros")
    monkeypatch.setenv("NCBI_EMAIL", "dev@example.com")


def _clear_tools_deterministic_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "OMIM_API_KEY",
        "OMIM_API_BASE_URL",
        "NCBI_API_KEY",
        "NCBI_TOOL",
        "NCBI_EMAIL",
    ):
        monkeypatch.delenv(var, raising=False)


def test_get_settings_returns_cached_singleton(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    _set_tools_deterministic_env(monkeypatch)
    reset_settings_cache()
    a = get_settings()
    b = get_settings()
    assert a is b


def test_env_var_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_tools_deterministic_env(monkeypatch)
    monkeypatch.setenv("OMIM_API_KEY", "test123")
    reset_settings_cache()
    s = get_settings()
    assert isinstance(s.omim_api_key, SecretStr)
    assert s.omim_api_key.get_secret_value() == "test123"


def test_secret_not_leaked_in_repr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_tools_deterministic_env(monkeypatch)
    monkeypatch.setenv("OMIM_API_KEY", "supersecret-omim")
    monkeypatch.setenv("NCBI_API_KEY", "supersecret-ncbi")
    reset_settings_cache()
    s = get_settings()
    text = repr(s) + str(s)
    assert "supersecret-omim" not in text
    assert "supersecret-ncbi" not in text


def test_base_settings_allows_missing_omim_ncbi_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Base Settings must construct cleanly without OMIM/NCBI vars.

    Regression guard for the Stage-6 Phase-G blocker: the orchestrator
    container imports shared.http_client (which calls get_settings()) but
    carries no OMIM/NCBI keys.
    """
    monkeypatch.chdir(tmp_path)
    _clear_tools_deterministic_env(monkeypatch)
    reset_settings_cache()
    s = get_settings()
    assert s.omim_api_key is None
    assert s.omim_api_base_url is None
    assert s.ncbi_api_key is None
    assert s.ncbi_tool is None
    assert s.ncbi_email is None
    assert s.http_timeout_seconds == 120.0


def test_tools_deterministic_settings_requires_omim_ncbi_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_tools_deterministic_env(monkeypatch)
    reset_tools_deterministic_settings_cache()
    with pytest.raises(ValidationError):
        ToolsDeterministicSettings()  # type: ignore[call-arg]


def test_tools_deterministic_settings_loads_with_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    _set_tools_deterministic_env(monkeypatch)
    reset_tools_deterministic_settings_cache()
    s = get_tools_deterministic_settings()
    assert isinstance(s, ToolsDeterministicSettings)
    assert s.omim_api_key.get_secret_value() == "omim-key"
    assert s.ncbi_tool == "crispros"


def test_optional_secrets_default_to_none(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_tools_deterministic_env(monkeypatch)
    for var in ("FIREWORKS_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    reset_settings_cache()
    s = get_settings()
    assert s.fireworks_api_key is None
    assert s.google_api_key is None
    assert s.anthropic_api_key is None
    assert s.http_timeout_seconds == 120.0
