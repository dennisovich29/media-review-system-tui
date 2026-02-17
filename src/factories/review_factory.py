"""ReviewFactory — creates validated Review entities."""

from __future__ import annotations

from src.domain.entities.review import Review
from src.domain.enums import VoteType
from src.domain.exceptions import ValidationError
from src.shared.constants import MAX_BODY_LENGTH, RATING_MAX, RATING_MIN


class ReviewFactory:
    """Factory for creating ``Review`` entities with up-front validation."""

    @staticmethod
    def create(
        user_id: str,
        media_id: str,
        rating: int,
        vote: str,
        body: str,
    ) -> Review:
        """Create a validated ``Review`` entity.

        Args:
            user_id: Reviewer's user ID.
            media_id: ID of the media being reviewed.
            rating: Integer rating, 1–5.
            vote: ``"like"`` or ``"dislike"``.
            body: Review body text (non-empty, max ``MAX_BODY_LENGTH``).

        Returns:
            A new ``Review`` instance.

        Raises:
            ValidationError: On any invalid input.
        """
        errors: list[str] = []

        if not user_id:
            errors.append("user_id is required.")
        if not media_id:
            errors.append("media_id is required.")
        if not isinstance(rating, int) or not (RATING_MIN <= rating <= RATING_MAX):
            errors.append(
                f"rating must be an integer between {RATING_MIN} and {RATING_MAX}."
            )
        if vote not in (VoteType.LIKE.value, VoteType.DISLIKE.value):
            errors.append("vote must be 'like' or 'dislike'.")
        if not body or not body.strip():
            errors.append("body is required.")
        elif len(body) > MAX_BODY_LENGTH:
            errors.append(
                f"body must not exceed {MAX_BODY_LENGTH} characters."
            )

        if errors:
            raise ValidationError(" | ".join(errors))

        return Review(
            user_id=user_id,
            media_id=media_id,
            rating=rating,
            vote=vote,
            body=body,
        )
