"""Immutable value objects — Rating and TextContent."""

from __future__ import annotations

from dataclasses import dataclass

from src.shared.constants import MAX_BODY_LENGTH, RATING_MAX, RATING_MIN


@dataclass(frozen=True, slots=True)
class Rating:
    """Immutable value object wrapping an integer rating (1–5).

    Raises ``ValueError`` on out-of-range values.
    """

    value: int

    def __post_init__(self) -> None:
        if not isinstance(self.value, int) or not (RATING_MIN <= self.value <= RATING_MAX):
            raise ValueError(
                f"Rating must be an integer between {RATING_MIN} and {RATING_MAX}."
            )

    @classmethod
    def create(cls, raw: int) -> Rating:
        """Convenience factory that validates and returns a ``Rating``."""
        return cls(value=raw)

    def __int__(self) -> int:
        return self.value


@dataclass(frozen=True, slots=True)
class TextContent:
    """Immutable value object wrapping a non-empty text string.

    Validates that the text is non-empty and does not exceed ``max_length``.
    """

    value: str
    max_length: int = MAX_BODY_LENGTH

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Text content must not be empty.")
        if len(self.value) > self.max_length:
            raise ValueError(
                f"Text content must not exceed {self.max_length} characters "
                f"(got {len(self.value)})."
            )

    @classmethod
    def create(cls, raw: str, *, max_length: int = MAX_BODY_LENGTH) -> TextContent:
        """Convenience factory that validates and returns a ``TextContent``."""
        return cls(value=raw, max_length=max_length)

    def __str__(self) -> str:
        return self.value
