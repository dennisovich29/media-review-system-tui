"""SQLite implementation of IGenreSubscriptionRepository."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from src.domain.interfaces.repositories import IGenreSubscriptionRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("genre_sub_repo")


class GenreSubscriptionRepository(BaseRepository, IGenreSubscriptionRepository):
    """Async SQLite genre subscription repository."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def subscribe(self, subscription: dict[str, Any]) -> dict[str, Any]:
        """Create a genre subscription. No-op if already exists (INSERT OR IGNORE)."""
        sub_id = subscription.get("id", str(uuid.uuid4()))
        user_id = subscription["user_id"]
        genre = subscription["genre"]
        created_at = subscription.get(
            "created_at", datetime.now(timezone.utc).isoformat()
        )

        sql = """
            INSERT OR IGNORE INTO genre_subscriptions (id, user_id, genre, created_at)
            VALUES (?, ?, ?, ?)
        """
        await self._execute(sql, (sub_id, user_id, genre, created_at))
        logger.debug("User %s subscribed to genre '%s'.", user_id, genre)
        return {"id": sub_id, "user_id": user_id, "genre": genre, "created_at": created_at}

    async def unsubscribe(self, user_id: str, genre: str) -> bool:
        """Remove a genre subscription. Returns True if removed, False if not found."""
        conn = await self._get_conn()
        cursor = await conn.execute(
            "DELETE FROM genre_subscriptions WHERE user_id = ? AND genre = ?",
            (user_id, genre),
        )
        await conn.commit()
        removed = cursor.rowcount > 0
        if removed:
            logger.debug("User %s unsubscribed from genre '%s'.", user_id, genre)
        return removed

    async def get_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List all genre subscriptions for a user."""
        return await self._fetch_all(
            "SELECT * FROM genre_subscriptions WHERE user_id = ? ORDER BY genre ASC",
            (user_id,),
        )

    async def get_subscribers_by_genre(self, genre: str) -> list[dict[str, Any]]:
        """List all users subscribed to a genre."""
        return await self._fetch_all(
            "SELECT * FROM genre_subscriptions WHERE genre = ?",
            (genre,),
        )
