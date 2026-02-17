"""WorkerPool — wraps ThreadPoolExecutor for concurrent review processing."""

from __future__ import annotations

import asyncio
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Callable

from src.shared.config import Settings
from src.shared.logger import get_logger

logger = get_logger("worker_pool")


class WorkerPool:
    """Thread pool wrapper for dispatching blocking work from async code.

    Bridges with asyncio via ``loop.run_in_executor()``.
    """

    def __init__(self, max_workers: int | None = None) -> None:
        self._max_workers = max_workers or Settings().thread_pool_size
        self._executor: ThreadPoolExecutor | None = None
        self._futures: list[Future[Any]] = []

    def _ensure_executor(self) -> ThreadPoolExecutor:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=self._max_workers)
            logger.debug("WorkerPool started (%d workers).", self._max_workers)
        return self._executor

    def submit(self, fn: Callable[..., Any], *args: Any) -> Future[Any]:
        """Submit a callable to the thread pool.

        Args:
            fn: The callable to execute in a worker thread.
            *args: Arguments to pass to the callable.

        Returns:
            A ``Future`` tracking the work.
        """
        executor = self._ensure_executor()
        future = executor.submit(fn, *args)
        self._futures.append(future)
        return future

    async def submit_async(
        self, fn: Callable[..., Any], *args: Any
    ) -> Any:
        """Submit work via run_in_executor (async-friendly).

        Returns the result of the callable.
        """
        loop = asyncio.get_running_loop()
        executor = self._ensure_executor()
        return await loop.run_in_executor(executor, fn, *args)

    def collect_results(self) -> dict[str, Any]:
        """Gather all submitted futures and return aggregated results.

        Returns:
            Dict with ``successes`` and ``failures`` lists.
        """
        successes: list[Any] = []
        failures: list[str] = []

        for future in self._futures:
            try:
                result = future.result()
                successes.append(result)
            except Exception as exc:
                failures.append(str(exc))

        self._futures.clear()
        logger.debug(
            "WorkerPool collected: %d success, %d failed.",
            len(successes), len(failures),
        )
        return {"successes": successes, "failures": failures}

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the thread pool."""
        if self._executor is not None:
            self._executor.shutdown(wait=wait)
            self._executor = None
            self._futures.clear()
            logger.debug("WorkerPool shut down.")

    def __del__(self) -> None:
        self.shutdown(wait=False)
