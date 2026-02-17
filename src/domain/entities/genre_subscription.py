"""GenreSubscription entity — ties a user to a genre of interest."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.entities.base_entity import BaseEntity


@dataclass
class GenreSubscription(BaseEntity):
    """A user's subscription to a genre.

    Auto-created when a user reviews a media item of that genre
    (via ``trg_review_auto_subscribe`` trigger).  Can also be managed
    explicitly with ``subscribe`` / ``unsubscribe`` commands.

    Attributes:
        user_id: Subscribed user ID.
        genre: The genre the user is subscribed to.
    """

    user_id: str = ""
    genre: str = ""
