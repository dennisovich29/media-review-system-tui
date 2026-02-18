"""SQLite implementation of IUserRepository."""

from __future__ import annotations

import sqlite3
from typing import Any

from src.domain.exceptions import DuplicateEntityError
from src.domain.interfaces.repositories import IUserRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("user_repo")


class UserRepository(BaseRepository, IUserRepository):
    """Async SQLite user repository."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def create(self, user: dict[str, Any]) -> dict[str, Any]:
        """Create a new user. Raises DuplicateEntityError if username taken."""
        sql = """
            INSERT INTO users (id, username, created_at)
            VALUES (?, ?, ?)
        """
        try:
            conn = await self._get_conn()
            await conn.execute(
                sql,
                (
                    user["id"],
                    user["username"],
                    user["created_at"],
                ),
            )
            await conn.commit()
            logger.debug("User %s (%s) created.", user["id"], user["username"])
            return user
        except sqlite3.IntegrityError as exc:
            raise DuplicateEntityError(
                f"Username '{user['username']}' is already taken."
            ) from exc

    async def get_by_username(self, username: str) -> dict[str, Any] | None:
        return await self._fetch_one(
            "SELECT * FROM users WHERE username = ?", (username,)
        )

    async def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        return await self._fetch_one(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        )
