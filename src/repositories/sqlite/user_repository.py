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
    """Async SQLite user repository with PID-based session management."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def create(self, user: dict[str, Any]) -> dict[str, Any]:
        """Create a new user. Raises DuplicateEntityError if username taken."""
        sql = """
            INSERT INTO users (id, username, password_hash, created_at, last_login)
            VALUES (?, ?, ?, ?, ?)
        """
        try:
            conn = await self._get_conn()
            await conn.execute(
                sql,
                (
                    user["id"],
                    user["username"],
                    user["password_hash"],
                    user["created_at"],
                    user.get("last_login"),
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

    async def update_last_login(self, user_id: str, timestamp: str) -> None:
        await self._execute(
            "UPDATE users SET last_login = ? WHERE id = ?", (timestamp, user_id)
        )

    async def create_session(self, session: dict[str, Any]) -> dict[str, Any]:
        """Create a session record (PID-based)."""
        sql = """
            INSERT INTO sessions (session_id, user_id, pid, created_at)
            VALUES (?, ?, ?, ?)
        """
        await self._execute(
            sql,
            (
                session["session_id"],
                session["user_id"],
                session["pid"],
                session["created_at"],
            ),
        )
        logger.debug("Session %s created (PID %d).", session["session_id"], session["pid"])
        return session

    async def get_session_by_pid(self, pid: int) -> dict[str, Any] | None:
        return await self._fetch_one(
            "SELECT * FROM sessions WHERE pid = ?", (pid,)
        )

    async def delete_session(self, pid: int) -> None:
        await self._execute("DELETE FROM sessions WHERE pid = ?", (pid,))
        logger.debug("Session for PID %d deleted.", pid)

    async def cleanup_stale_pids(self, active_pids: list[int]) -> int:
        """Remove sessions whose PIDs are no longer in the active_pids list."""
        if not active_pids:
            # If no active PIDs provided, delete ALL sessions
            row = await self._fetch_one("SELECT COUNT(*) AS cnt FROM sessions")
            count = row["cnt"] if row else 0
            if count > 0:
                await self._execute("DELETE FROM sessions")
                logger.info("Cleaned up %d stale sessions (no active PIDs).", count)
            return count

        all_sessions = await self._fetch_all("SELECT pid FROM sessions")
        stale_pids = [s["pid"] for s in all_sessions if s["pid"] not in active_pids]

        if not stale_pids:
            return 0

        placeholders = ",".join("?" for _ in stale_pids)
        await self._execute(
            f"DELETE FROM sessions WHERE pid IN ({placeholders})",
            tuple(stale_pids),
        )
        logger.info("Cleaned up %d stale sessions.", len(stale_pids))
        return len(stale_pids)
