"""Logging and lightweight telemetry utilities."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from smart_ats.config import Settings


def setup_logging(settings: Settings) -> None:
    """Configure root logging once per process."""
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return

    level = getattr(logging, settings.log_level, logging.INFO)
    handler = logging.StreamHandler()
    if settings.log_json:
        formatter = logging.Formatter("%(message)s")
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    handler.setFormatter(formatter)
    root_logger.setLevel(level)
    root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def emit_event(logger: logging.Logger, event: str, **fields: object) -> None:
    """Emit a structured event as JSON or key/value text."""
    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **fields,
    }
    if any(isinstance(h.formatter, logging.Formatter) and h.formatter._fmt == "%(message)s" for h in logging.getLogger().handlers):  # noqa: SLF001
        logger.info(json.dumps(payload))
    else:
        serialized = " ".join([f"{key}={value}" for key, value in payload.items()])
        logger.info(serialized)

