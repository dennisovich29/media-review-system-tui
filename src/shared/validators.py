"""Reusable validation functions."""

from __future__ import annotations

from src.domain.enums import Genre, VoteType
from src.shared.constants import MAX_BODY_LENGTH, RATING_MAX, RATING_MIN


def validate_rating(value: int) -> int:
    """Validate and return rating (1–5). Raises ``ValueError``."""
    if not isinstance(value, int) or not (RATING_MIN <= value <= RATING_MAX):
        raise ValueError(
            f"Rating must be an integer between {RATING_MIN} and {RATING_MAX}."
        )
    return value


def validate_vote(value: str) -> str:
    """Validate and return vote string. Raises ``ValueError``."""
    if value not in (VoteType.LIKE.value, VoteType.DISLIKE.value):
        raise ValueError("Vote must be 'like' or 'dislike'.")
    return value


def validate_text(value: str, *, field_name: str = "text", max_length: int = MAX_BODY_LENGTH) -> str:
    """Validate non-empty text within length limit. Raises ``ValueError``."""
    if not value or not value.strip():
        raise ValueError(f"{field_name} must not be empty.")
    if len(value) > max_length:
        raise ValueError(
            f"{field_name} must not exceed {max_length} characters (got {len(value)})."
        )
    return value


def validate_required(value: str | None, field_name: str = "field") -> str:
    """Validate that a string value is present and non-blank."""
    if not value or not str(value).strip():
        raise ValueError(f"{field_name} is required.")
    return str(value)


def validate_genre(value: str) -> str:
    """Validate that value is a valid Genre. Raises ``ValueError``."""
    valid = {g.value for g in Genre}
    if value not in valid:
        raise ValueError(
            f"Invalid genre '{value}'. Valid genres: {', '.join(sorted(valid))}"
        )
    return value


def validate_page(page: int) -> int:
    """Validate page number ≥ 1."""
    if not isinstance(page, int) or page < 1:
        raise ValueError("Page must be a positive integer.")
    return page
