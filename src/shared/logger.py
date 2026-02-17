"""Centralized logger setup — used by @log_action and all modules."""

from __future__ import annotations

import logging
import sys

_LOGGER_NAME = "media_review"


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the ``media_review`` hierarchy.

    Args:
        name: Optional child name (e.g. ``"repositories"``).
              If ``None``, returns the root ``media_review`` logger.
    """
    if name:
        return logging.getLogger(f"{_LOGGER_NAME}.{name}")
    return logging.getLogger(_LOGGER_NAME)


def configure_logging(*, level: int = logging.INFO, verbose: bool = False) -> None:
    """Configure the root ``media_review`` logger.

    Call once at application startup.

    Args:
        level: Base log level (default ``INFO``).
        verbose: If ``True``, sets level to ``DEBUG``.
    """
    effective_level = logging.DEBUG if verbose else level
    root = logging.getLogger(_LOGGER_NAME)
    root.setLevel(effective_level)

    if not root.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setLevel(effective_level)
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)-5s] %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
