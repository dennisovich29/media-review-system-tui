"""@validate_input — schema validation before execution."""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, TypeVar

from src.domain.exceptions import ValidationError

F = TypeVar("F", bound=Callable[..., Any])


def validate_input(**validators: Callable[[Any], Any]) -> Callable[[F], F]:
    """Decorator that validates named arguments before calling the function.

    Usage::

        @validate_input(rating=lambda v: 1 <= v <= 5, body=lambda v: bool(v.strip()))
        async def create_review(self, rating: int, body: str): ...

    Each validator callable receives the argument value and must return a
    truthy value or raise.  If a validator returns a falsy value, a
    ``ValidationError`` is raised automatically.

    Works with both sync and async functions.
    """

    def decorator(func: F) -> F:
        if asyncio.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                _run_validators(func, validators, args, kwargs)
                return await func(*args, **kwargs)

            return async_wrapper  # type: ignore[return-value]
        else:

            @functools.wraps(func)
            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                _run_validators(func, validators, args, kwargs)
                return func(*args, **kwargs)

            return sync_wrapper  # type: ignore[return-value]

    return decorator  # type: ignore[return-value]


def _run_validators(
    func: Callable[..., Any],
    validators: dict[str, Callable[[Any], Any]],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> None:
    """Run registered validators against function arguments."""
    import inspect

    sig = inspect.signature(func)
    bound = sig.bind(*args, **kwargs)
    bound.apply_defaults()

    errors: list[str] = []
    for param_name, validator_fn in validators.items():
        if param_name in bound.arguments:
            value = bound.arguments[param_name]
            try:
                result = validator_fn(value)
                if not result:
                    errors.append(f"Validation failed for '{param_name}'.")
            except Exception as exc:
                errors.append(f"Validation error for '{param_name}': {exc}")

    if errors:
        raise ValidationError(" | ".join(errors))
