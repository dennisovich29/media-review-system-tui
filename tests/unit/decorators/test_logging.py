"""Unit tests for @log_action decorator."""

from __future__ import annotations

import logging

import pytest

from src.decorators.logging import log_action


class TestLogAction:
    def test_sync_returns_result(self) -> None:
        @log_action
        def add(a: int, b: int) -> int:
            return a + b

        assert add(2, 3) == 5

    @pytest.mark.asyncio
    async def test_async_returns_result(self) -> None:
        @log_action
        async def add(a: int, b: int) -> int:
            return a + b

        assert await add(2, 3) == 5

    def test_sync_logs_entry_exit(self, caplog: pytest.LogCaptureFixture) -> None:
        @log_action
        def greet(name: str) -> str:
            return f"Hello {name}"

        with caplog.at_level(logging.DEBUG, logger="media_review"):
            greet("World")

        messages = caplog.text
        assert "ENTER" in messages
        assert "EXIT" in messages

    def test_sync_logs_error(self, caplog: pytest.LogCaptureFixture) -> None:
        @log_action
        def fail() -> None:
            raise RuntimeError("boom")

        with caplog.at_level(logging.DEBUG, logger="media_review"):
            with pytest.raises(RuntimeError):
                fail()

        assert "ERROR" in caplog.text

    @pytest.mark.asyncio
    async def test_async_logs_error(self, caplog: pytest.LogCaptureFixture) -> None:
        @log_action
        async def fail() -> None:
            raise RuntimeError("boom")

        with caplog.at_level(logging.DEBUG, logger="media_review"):
            with pytest.raises(RuntimeError):
                await fail()

        assert "ERROR" in caplog.text
