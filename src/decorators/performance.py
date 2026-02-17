"""@track_performance — execution time measurement and logging."""

from __future__ import annotations

import asyncio
import functools
import logging
import time
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

logger = logging.getLogger("media_review")


def track_performance(func: F) -> F:
    """Decorator that measures and logs the execution time of a function.

    Works with both sync and async functions.
    """

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start
                logger.info(
                    "PERF  %s.%s completed in %.3f s",
                    func.__module__,
                    func.__qualname__,
                    elapsed,
                )

        return async_wrapper  # type: ignore[return-value]
    else:

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start
                logger.info(
                    "PERF  %s.%s completed in %.3f s",
                    func.__module__,
                    func.__qualname__,
                    elapsed,
                )

        return sync_wrapper  # type: ignore[return-value]
