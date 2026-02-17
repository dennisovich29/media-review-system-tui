"""Unit tests for @track_performance decorator."""

from __future__ import annotations

import logging

import pytest

from src.decorators.performance import track_performance


class TestTrackPerformance:
    def test_sync_returns_result(self) -> None:
        @track_performance
        def add(a: int, b: int) -> int:
            return a + b

        assert add(2, 3) == 5

    @pytest.mark.asyncio
    async def test_async_returns_result(self) -> None:
        @track_performance
        async def add(a: int, b: int) -> int:
            return a + b

        assert await add(2, 3) == 5

    def test_logs_performance(self, caplog: pytest.LogCaptureFixture) -> None:
        @track_performance
        def add(a: int, b: int) -> int:
            return a + b

        with caplog.at_level(logging.INFO, logger="media_review"):
            add(2, 3)

        assert "PERF" in caplog.text
        assert "completed in" in caplog.text
