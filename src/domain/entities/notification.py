"""Notification entity — observer-generated alerts for genre-subscribed users."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.entities.base_entity import BaseEntity


@dataclass
class Notification(BaseEntity):
    """A persisted notification for a user.

    Created by the ``NotificationService`` observer when a review is
    submitted for a media item whose genre the user is subscribed to.
    Fetched on-demand when the user runs the ``notifications`` command.
    Auto-marked as read when displayed.

    Attributes:
        user_id: Recipient user ID.
        review_id: ID of the review that triggered this notification (nullable).
        media_title: Title of the reviewed media item.
        genre: Genre of the reviewed media item.
        reviewer: Username of the review author.
        event_type: Type of event (currently only 'review_created').
        is_read: Whether the notification has been read.
    """

    user_id: str = ""
    review_id: str | None = None
    media_title: str = ""
    genre: str = ""
    reviewer: str = ""
    event_type: str = "review_created"
    is_read: bool = False
