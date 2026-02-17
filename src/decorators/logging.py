"""@log_action — standardised method entry/exit/error logging."""

from __future__ import annotations

import asyncio
import functools
import logging
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

logger = logging.getLogger("media_review")


def log_action(func: F) -> F:
    """Decorator that logs method entry (with args), exit (with result), and errors.

    Works with both sync and async functions.
    """

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            _log_entry(func, args, kwargs)
            try:
                result = await func(*args, **kwargs)
                _log_exit(func, result)
                return result
            except Exception as exc:
                _log_error(func, exc)
                raise

        return async_wrapper  # type: ignore[return-value]
    else:

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            _log_entry(func, args, kwargs)
            try:
                result = func(*args, **kwargs)
                _log_exit(func, result)
                return result
            except Exception as exc:
                _log_error(func, exc)
                raise

        return sync_wrapper  # type: ignore[return-value]


def _log_entry(func: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> None:
    name = _qualified_name(func)
    # Skip 'self' for methods
    display_args = args[1:] if args and hasattr(args[0], "__class__") else args
    logger.debug("ENTER %s | args=%s kwargs=%s", name, display_args, kwargs)


def _log_exit(func: Callable[..., Any], result: Any) -> None:
    name = _qualified_name(func)
    logger.debug("EXIT  %s | result=%s", name, _truncate(result))


def _log_error(func: Callable[..., Any], exc: Exception) -> None:
    name = _qualified_name(func)
    logger.error("ERROR %s | %s: %s", name, type(exc).__name__, exc)


def _qualified_name(func: Callable[..., Any]) -> str:
    return f"{func.__module__}.{func.__qualname__}"


def _truncate(value: Any, max_len: int = 200) -> str:
    text = repr(value)
    return text if len(text) <= max_len else text[:max_len] + "…"
