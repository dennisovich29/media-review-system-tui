"""NotificationService — notifications and genre subscriptions."""

from __future__ import annotations

from typing import Any

from src.domain.enums import Genre
from src.domain.exceptions import ValidationError
from src.domain.interfaces.repositories import (
    IGenreSubscriptionRepository,
    INotificationRepository,
)
from src.domain.interfaces.services import INotificationService
from src.services.base_service import BaseService


class NotificationService(BaseService, INotificationService):
    """Manages notifications and genre subscriptions."""

    def __init__(
        self,
        notification_repo: INotificationRepository,
        genre_sub_repo: IGenreSubscriptionRepository,
    ) -> None:
        super().__init__()
        self._notif_repo = notification_repo
        self._genre_sub_repo = genre_sub_repo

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
