"""Unit tests for WorkerPool."""

from __future__ import annotations

import asyncio

import pytest

from src.threading.worker_pool import WorkerPool


class TestWorkerPool:

    def test_submit_and_collect(self):
        pool = WorkerPool(max_workers=2)
        pool.submit(lambda: 42)
        pool.submit(lambda: "hello")

        results = pool.collect_results()
        assert len(results["successes"]) == 2
        assert 42 in results["successes"]
        assert "hello" in results["successes"]
        assert results["failures"] == []
        pool.shutdown()

    def test_collect_with_failure(self):
        pool = WorkerPool(max_workers=1)
        pool.submit(lambda: 1 / 0)

        results = pool.collect_results()
        assert len(results["failures"]) == 1
        assert results["successes"] == []
        pool.shutdown()

    async def test_submit_async(self):
        pool = WorkerPool(max_workers=2)
        result = await pool.submit_async(lambda: 99)
        assert result == 99
        pool.shutdown()

    def test_shutdown_idempotent(self):
        pool = WorkerPool(max_workers=1)
        pool.shutdown()
        pool.shutdown()  # should not raise
