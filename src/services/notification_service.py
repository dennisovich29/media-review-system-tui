"""NotificationService — Observer for review events + subscription management.

Implements ``IReviewObserver`` so it can be attached to ``ReviewService``.
When ``on_review_created`` fires it inserts notification rows for every
subscriber of the review's genre (excluding the author).

Notifications are fetched on-demand only when the user runs the
``notifications`` command — there is no background polling.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from src.domain.enums import Genre
from src.domain.exceptions import ValidationError
from src.domain.interfaces.repositories import (
    IGenreSubscriptionRepository,
    INotificationRepository,
    IUserRepository,
)
from src.domain.interfaces.services import INotificationService, IReviewObserver
from src.services.base_service import BaseService


class NotificationService(BaseService, INotificationService, IReviewObserver):
    """Manages notifications and genre subscriptions.

    Observer pattern: registered as an observer on ``ReviewService``.
    """

    def __init__(
        self,
        notification_repo: INotificationRepository,
        genre_sub_repo: IGenreSubscriptionRepository,
        user_repo: IUserRepository,
    ) -> None:
        super().__init__()
        self._notif_repo = notification_repo
        self._genre_sub_repo = genre_sub_repo
        self._user_repo = user_repo

    # ------------------------------------------------------------------
    # IReviewObserver implementation
    # ------------------------------------------------------------------

    async def on_review_created(self, event: dict[str, Any]) -> None:
        """Handle review-created event — create notifications for genre subscribers.

        Looks up all users subscribed to ``event['media_genre']``, excludes
        the review author, and inserts a notification row for each.
        """
        genre = event["media_genre"]
        author_id = event["user_id"]

        subscribers = await self._genre_sub_repo.get_subscribers_by_genre(genre)

        # Resolve the author's username for the notification display
        reviewer_name = author_id
        user = await self._user_repo.get_by_id(author_id)
        if user:
            reviewer_name = user["username"]

        for sub in subscribers:
            if sub["user_id"] == author_id:
                continue  # Don't notify the author about their own review

            await self._notif_repo.create({
                "id": str(uuid.uuid4()),
                "user_id": sub["user_id"],
                "review_id": event.get("review_id"),
                "media_title": event["media_title"],
                "genre": genre,
                "reviewer": reviewer_name,
                "event_type": "review_created",
                "created_at": datetime.now(timezone.utc).isoformat(),
            })

        self._logger.debug(
            "Notified %d subscriber(s) for genre '%s' (author=%s).",
            max(0, len(subscribers) - 1),
            genre,
            author_id,
        )

    # ------------------------------------------------------------------
    # Query / manage notifications
    # ------------------------------------------------------------------

    async def get_notifications(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> dict[str, Any]:
        """Get unread notifications. Auto-marks displayed as read."""
        unread = await self._notif_repo.get_unread_by_user(
            user_id, page=page, page_size=page_size,
        )
        count = await self._notif_repo.count_unread(user_id)

        # Auto-mark displayed notifications as read
        if unread:
            ids = [n["id"] for n in unread]
            await self._notif_repo.mark_as_read(ids)

        return {
            "notifications": unread,
            "total_unread": count,
            "page": page,
        }

    async def subscribe(self, user_id: str, genre: str) -> dict[str, Any]:
        """Subscribe user to a genre."""
        self._validate_genre(genre)
        sub = await self._genre_sub_repo.subscribe({
            "user_id": user_id,
            "genre": genre,
        })
        self._log_action("subscribe", user_id=user_id, genre=genre)
        return sub

    async def unsubscribe(self, user_id: str, genre: str) -> bool:
        """Unsubscribe user from a genre."""
        self._validate_genre(genre)
        removed = await self._genre_sub_repo.unsubscribe(user_id, genre)
        if removed:
            self._log_action("unsubscribe", user_id=user_id, genre=genre)
        return removed

    async def get_subscriptions(self, user_id: str) -> list[dict[str, Any]]:
        """List all genre subscriptions for a user."""
        return await self._genre_sub_repo.get_by_user(user_id)

    def _validate_genre(self, genre: str) -> None:
        """Validate genre is a known value."""
        valid = {g.value for g in Genre}
        if genre not in valid:
            raise ValidationError(
                f"Unknown genre '{genre}'. Valid: {', '.join(sorted(valid))}"
            )
