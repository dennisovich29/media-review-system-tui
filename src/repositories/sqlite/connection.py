"""Async SQLite connection manager via aiosqlite.

Provides a ``DatabaseManager`` that manages a single async SQLite connection
with WAL mode and foreign-key enforcement enabled.
"""

from __future__ import annotations

import aiosqlite

from src.shared.logger import get_logger

logger = get_logger("db")


class DatabaseManager:
    """Manages the async SQLite connection lifecycle.

    Usage::

        db = DatabaseManager("media_reviews.db")
        async with db.connect() as conn:
            await conn.execute("SELECT 1")

    Or standalone::

        db = DatabaseManager(":memory:")
        await db.initialize()    # opens connection + creates schema
        conn = await db.get_connection()
        ...
        await db.close()
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._connection: aiosqlite.Connection | None = None

    async def get_connection(self) -> aiosqlite.Connection:
        """Return the (shared) async connection, opening it if necessary."""
        if self._connection is None:
            self._connection = await aiosqlite.connect(self._db_path)
            self._connection.row_factory = aiosqlite.Row  # type: ignore[assignment]
            await self._connection.execute("PRAGMA journal_mode=WAL")
            await self._connection.execute("PRAGMA foreign_keys=ON")
            logger.debug("Opened SQLite connection to %s (WAL mode)", self._db_path)
        return self._connection

    async def close(self) -> None:
        """Close the underlying connection if open."""
        if self._connection is not None:
            await self._connection.close()
            self._connection = None
            logger.debug("Closed SQLite connection.")

    async def initialize(self) -> None:
        """Open the connection and create the full schema (tables, triggers, views, indexes).

        Idempotent — safe to call on every startup.
        """
        conn = await self.get_connection()

        from src.repositories.sqlite.schema import create_tables
        from src.repositories.sqlite.views import create_views

        await create_tables(conn)
        await create_views(conn)
        logger.info("Database schema initialized.")

    # Async context-manager support
    async def __aenter__(self) -> DatabaseManager:
        await self.initialize()
        return self

    async def __aexit__(self, exc_type: type | None, exc_val: Exception | None, exc_tb: object) -> None:
        await self.close()
