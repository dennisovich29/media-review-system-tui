"""Unit tests for Settings singleton."""

from __future__ import annotations

import os

import pytest

from src.shared.config import Settings
from src.shared.constants import DEFAULT_DB_PATH


class TestSettings:
    def setup_method(self) -> None:
        Settings.reset()

    def teardown_method(self) -> None:
        Settings.reset()
        # Clean up env vars
        for key in ("MRS_DB_PATH", "MRS_THREAD_POOL_SIZE", "MRS_PAGE_SIZE", "MRS_POLL_INTERVAL"):
            os.environ.pop(key, None)

    def test_singleton(self) -> None:
        s1 = Settings()
        s2 = Settings()
        assert s1 is s2

    def test_default_db_path(self) -> None:
        s = Settings()
        assert s.db_path == DEFAULT_DB_PATH

    def test_env_override(self) -> None:
        os.environ["MRS_DB_PATH"] = "/tmp/test.db"
        s = Settings()
        assert s.db_path == "/tmp/test.db"

    def test_as_dict(self) -> None:
        s = Settings()
        d = s.as_dict()
        assert "db_path" in d
        assert "thread_pool_size" in d
        assert "page_size" in d
        assert "poll_interval" in d

    def test_reset_creates_new_instance(self) -> None:
        s1 = Settings()
        Settings.reset()
        s2 = Settings()
        assert s1 is not s2
