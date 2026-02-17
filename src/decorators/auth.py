"""@require_auth — gates write operations behind authentication.

Prints "Please sign in first" and skips execution if the user is not
authenticated.  Authentication state is determined by checking the
``session_state`` object that is expected as the first positional
argument (typically ``self`` on a CLI menu class, which carries
``self.session``).
"""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, TypeVar

from src.shared.constants import SYMBOL_WARNING

F = TypeVar("F", bound=Callable[..., Any])

AUTH_MESSAGE = f"{SYMBOL_WARNING} Please sign in first (use 'login' or 'register')"


def require_auth(func: F) -> F:
    """Decorator that checks authentication state before execution.

    The decorated function's first argument (``self``) must expose a
    ``session`` attribute.  If ``session`` is ``None`` (unauthenticated),
    the decorator prints a message and returns ``None`` without calling
    the wrapped function.

    Works with both sync and async functions.
    """

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            if not _is_authenticated(args):
                print(AUTH_MESSAGE)
                return None
            return await func(*args, **kwargs)

        return async_wrapper  # type: ignore[return-value]
    else:

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            if not _is_authenticated(args):
                print(AUTH_MESSAGE)
                return None
            return func(*args, **kwargs)

        return sync_wrapper  # type: ignore[return-value]


def _is_authenticated(args: tuple[Any, ...]) -> bool:
    """Return True if the calling context has an active session."""
    if not args:
        return False
    obj = args[0]
    session = getattr(obj, "session", None)
    return session is not None
