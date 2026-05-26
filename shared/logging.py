"""Structured logging configuration.

Services call `configure_logging()` once at startup. The shared schema is JSON
with ISO timestamp and the structlog contextvars merged in. Log level defaults
to INFO; pass `level=logging.DEBUG` to see `tool_lookup` / `tool_dispatch_*`
events from `shared.tool_wrapper`.
"""

from __future__ import annotations

import logging

import structlog


def configure_logging(level: int = logging.INFO) -> None:
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(level),
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        cache_logger_on_first_use=True,
    )
