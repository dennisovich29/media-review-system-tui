"""Review entity — INSERT-only, includes like/dislike vote on the media."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.entities.base_entity import BaseEntity
from src.domain.enums import VoteType


@dataclass
class Review(BaseEntity):
    """A user's review of a media item.

    Reviews are INSERT-only — once written they cannot be updated or deleted.
    Each review includes a like/dislike vote on the media as part of the
    same record (not a separate action).  UNIQUE(user_id, media_id) enforced
    at the database level — one review per user per media item.

    Attributes:
        user_id: ID of the reviewing user.
        media_id: ID of the reviewed media item.
        rating: Integer rating from 1 to 5.
        vote: 'like' or 'dislike' sentiment toward the media.
        body: Review text body.
    """

    user_id: str = ""
    media_id: str = ""
    rating: int = 0
    vote: str = ""
    body: str = ""

    def __post_init__(self) -> None:
        if not self.user_id:
            raise ValueError("Review user_id is required.")
        if not self.media_id:
            raise ValueError("Review media_id is required.")
        if not isinstance(self.rating, int) or not (1 <= self.rating <= 5):
            raise ValueError("Rating must be an integer between 1 and 5.")
        if self.vote not in (VoteType.LIKE.value, VoteType.DISLIKE.value):
            raise ValueError("Vote must be 'like' or 'dislike'.")
        if not self.body or not self.body.strip():
            raise ValueError("Review body is required.")
