"""Abstract base repository with shared SQLite helpers."""

from __future__ import annotations

from abc import ABC
from typing import Any

import aiosqlite

from src.domain.exceptions import RepositoryError
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("repository")


class BaseRepository(ABC):
    """Abstract base for all SQLite repository implementations.

    Provides common ``_execute``, ``_fetch_one``, ``_fetch_all`` helpers
    that wrap aiosqlite calls with consistent error handling.
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    async def _get_conn(self) -> aiosqlite.Connection:
        return await self._db.get_connection()

    async def _execute(self, sql: str, params: tuple[Any, ...] = ()) -> aiosqlite.Cursor:
        """Execute a write statement (INSERT/UPDATE/DELETE)."""
        try:
            conn = await self._get_conn()
            cursor = await conn.execute(sql, params)
            await conn.commit()
            return cursor
        except Exception as exc:
            raise RepositoryError(f"Database execute error: {exc}") from exc

    async def _fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        """Execute a query and return a single row as dict, or ``None``."""
        try:
            conn = await self._get_conn()
            cursor = await conn.execute(sql, params)
            row = await cursor.fetchone()
            if row is None:
                return None
            return dict(row)  # type: ignore[arg-type]
        except Exception as exc:
            raise RepositoryError(f"Database fetch error: {exc}") from exc

    async def _fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        """Execute a query and return all rows as list of dicts."""
        try:
            conn = await self._get_conn()
            cursor = await conn.execute(sql, params)
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]  # type: ignore[arg-type]
        except Exception as exc:
            raise RepositoryError(f"Database fetch error: {exc}") from exc

    async def _execute_returning(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        """Execute a write statement and return the affected row."""
        try:
            conn = await self._get_conn()
            cursor = await conn.execute(sql, params)
            await conn.commit()
            row = await cursor.fetchone()
            if row is None:
                return None
            return dict(row)  # type: ignore[arg-type]
        except Exception as exc:
            raise RepositoryError(f"Database execute/returning error: {exc}") from exc
