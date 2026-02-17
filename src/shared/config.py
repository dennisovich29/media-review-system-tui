"""Centralized application configuration — Settings singleton.

Supports environment-variable overrides with ``MRS_`` prefix.
"""

from __future__ import annotations

import os
import threading
from typing import Any

from src.shared.constants import (
    DEFAULT_DB_PATH,
    DEFAULT_PAGE_SIZE,
    DEFAULT_POLL_INTERVAL_SECONDS,
    DEFAULT_THREAD_POOL_SIZE,
)


class Settings:
    """Application-wide settings (singleton).

    Reads defaults from ``constants.py`` and allows environment-variable
    overrides via the ``MRS_`` prefix:

    - ``MRS_DB_PATH`` → ``db_path``
    - ``MRS_THREAD_POOL_SIZE`` → ``thread_pool_size``
    - ``MRS_PAGE_SIZE`` → ``page_size``
    - ``MRS_POLL_INTERVAL`` → ``poll_interval``
    """

    _instance: Settings | None = None
    _lock = threading.Lock()

    def __new__(cls) -> Settings:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._init_defaults()
                    cls._instance = instance
        return cls._instance

    def _init_defaults(self) -> None:
        self.db_path: str = os.environ.get("MRS_DB_PATH", DEFAULT_DB_PATH)
        self.thread_pool_size: int = int(
            os.environ.get("MRS_THREAD_POOL_SIZE", str(DEFAULT_THREAD_POOL_SIZE))
        )
        self.page_size: int = int(
            os.environ.get("MRS_PAGE_SIZE", str(DEFAULT_PAGE_SIZE))
        )
        self.poll_interval: float = float(
            os.environ.get("MRS_POLL_INTERVAL", str(DEFAULT_POLL_INTERVAL_SECONDS))
        )

    def as_dict(self) -> dict[str, Any]:
        """Return settings as a plain dictionary."""
        return {
            "db_path": self.db_path,
            "thread_pool_size": self.thread_pool_size,
            "page_size": self.page_size,
            "poll_interval": self.poll_interval,
        }

    @classmethod
    def reset(cls) -> None:
        """Reset singleton (for testing)."""
        with cls._lock:
            cls._instance = None
