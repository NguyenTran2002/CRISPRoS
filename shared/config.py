"""Application settings loaded from `.env` at repo root or process environment.

Per-service config split (added 2026-05-23 to unblock Stage 6's Phase G live
test). Prior to this split, `Settings` declared OMIM/NCBI fields as required —
which meant *any* service importing `shared.http_client.get_http_client()`
(which calls `get_settings()` to pull the HTTP timeout) would crash at
validation time on a container that didn't carry those vars.

The orchestrator never makes OMIM/NCBI calls directly — it dispatches over the
compose network to `tools-deterministic`, which owns those credentials. Forcing
the orchestrator container to carry OMIM/NCBI keys just to construct an httpx
client was wrong: it conflated cross-cutting HTTP config with per-service
upstream-API credentials.

The new split:

- ``Settings`` — base class. Cross-cutting fields only (HTTP timeout, optional
  third-party API keys used by gateway / gold-layer fetchers). OMIM/NCBI fields
  are declared here as **optional** because gold-layer fetchers (server-side,
  authoring-time only) already null-check them. The orchestrator,
  tools-ml, subsystems, and llm-gateway services all use this base.

- ``ToolsDeterministicSettings`` — subclass exposed for the tools-deterministic
  service. Re-declares OMIM/NCBI fields as **required**: a deployment of
  tools-deterministic without those keys is a misconfiguration that should
  fail loudly at startup. Imported via ``get_tools_deterministic_settings()``.

The two getters maintain independent ``lru_cache`` singletons so tests can
reset either without disturbing the other.
"""

from __future__ import annotations

import functools

from pydantic import EmailStr, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # OMIM/NCBI fields — optional on the base. The tools-deterministic service
    # uses ``ToolsDeterministicSettings`` below, which re-declares them as
    # required. Gold-layer fetchers (shared/gold_layer/fetchers/*.py) already
    # null-check these before use.
    omim_api_key: SecretStr | None = None
    omim_api_base_url: HttpUrl | None = None
    ncbi_api_key: SecretStr | None = None
    ncbi_tool: str | None = None
    ncbi_email: EmailStr | None = None

    fireworks_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    openfda_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None

    # 120 sec default: characterize_variant_effect (gnomAD GraphQL + UniProt
    # + ESM-2 in parallel) was empirically ~53 sec end-to-end on a cold
    # cache during Stage 7 live runs. The original 30 sec ceiling produced
    # spurious tool_dispatch_failed events even when the upstream call
    # ultimately succeeded. 120 sec leaves 4x headroom; per-call adapters
    # can still set tighter ceilings explicitly when needed.
    http_timeout_seconds: float = 120.0


class ToolsDeterministicSettings(Settings):
    """Tools-deterministic-only settings: OMIM/NCBI keys are required.

    Imported only by ``services/tools-deterministic/*`` modules. Construction
    fails loudly if any required upstream-API credential is missing — that is
    the correct posture for a service whose entire job is to call OMIM/NCBI.
    """

    omim_api_key: SecretStr  # type: ignore[assignment]
    omim_api_base_url: HttpUrl  # type: ignore[assignment]
    ncbi_api_key: SecretStr  # type: ignore[assignment]
    ncbi_tool: str  # type: ignore[assignment]
    ncbi_email: EmailStr  # type: ignore[assignment]


@functools.lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def reset_settings_cache() -> None:
    get_settings.cache_clear()


@functools.lru_cache(maxsize=1)
def get_tools_deterministic_settings() -> ToolsDeterministicSettings:
    return ToolsDeterministicSettings()  # type: ignore[call-arg]


def reset_tools_deterministic_settings_cache() -> None:
    get_tools_deterministic_settings.cache_clear()
