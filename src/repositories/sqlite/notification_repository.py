"""SQLite implementation of INotificationRepository."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from src.domain.interfaces.repositories import INotificationRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("notification_repo")


class NotificationRepository(BaseRepository, INotificationRepository):
    """Async SQLite notification repository."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def create(self, notification: dict[str, Any]) -> dict[str, Any]:
        """Insert a new notification row."""
        notif_id = notification.get("id", str(uuid.uuid4()))
        created_at = notification.get(
            "created_at", datetime.now(timezone.utc).isoformat()
        )
        sql = """
            INSERT INTO notifications
                (id, user_id, review_id, media_title, genre, reviewer, event_type, is_read, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        """
        await self._execute(sql, (
            notif_id,
            notification["user_id"],
            notification.get("review_id"),
            notification["media_title"],
            notification["genre"],
            notification["reviewer"],
            notification.get("event_type", "review_created"),
            created_at,
        ))
        logger.debug("Created notification %s for user %s.", notif_id, notification["user_id"])
        return {**notification, "id": notif_id, "is_read": False, "created_at": created_at}

    async def get_unread_by_user(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """Get unread notifications for a user, ordered newest-first."""
        offset = (page - 1) * page_size
        sql = """
            SELECT * FROM notifications
            WHERE user_id = ? AND is_read = 0
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        return await self._fetch_all(sql, (user_id, page_size, offset))

    async def mark_as_read(self, notification_ids: list[str]) -> int:
        """Mark notifications as read. Returns count updated."""
        if not notification_ids:
            return 0

        placeholders = ",".join("?" for _ in notification_ids)
        conn = await self._get_conn()
        cursor = await conn.execute(
            f"UPDATE notifications SET is_read = 1 WHERE id IN ({placeholders})",
            tuple(notification_ids),
        )
        await conn.commit()
        count = cursor.rowcount
        logger.debug("Marked %d notifications as read.", count)
        return count

    async def count_unread(self, user_id: str) -> int:
        """Count unread notifications for a user."""
        row = await self._fetch_one(
            "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
        )
        return row["cnt"] if row else 0
