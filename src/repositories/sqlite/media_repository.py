"""SQLite implementation of IMediaRepository — queries the media_all view."""

from __future__ import annotations

from typing import Any

from src.domain.interfaces.repositories import IMediaRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("media_repo")


class MediaRepository(BaseRepository, IMediaRepository):
    """Async SQLite media repository — 3 tables, 1 union view."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def seed_bulk(
        self,
        movies: list[dict[str, Any]],
        shows: list[dict[str, Any]],
        music: list[dict[str, Any]],
    ) -> int:
        """Insert seed data into the three separate tables."""
        conn = await self._get_conn()

        if movies:
            await conn.executemany(
                "INSERT OR IGNORE INTO movies (id, title, genre, year, director, created_at) VALUES (?,?,?,?,?,?)",
                [(m["id"], m["title"], m["genre"], m.get("year"), m.get("director"), m["created_at"]) for m in movies],
            )
        if shows:
            await conn.executemany(
                "INSERT OR IGNORE INTO shows (id, title, genre, seasons, platform, created_at) VALUES (?,?,?,?,?,?)",
                [(s["id"], s["title"], s["genre"], s.get("seasons"), s.get("platform"), s["created_at"]) for s in shows],
            )
        if music:
            await conn.executemany(
                "INSERT OR IGNORE INTO music (id, title, genre, artist, album, created_at) VALUES (?,?,?,?,?,?)",
                [(m["id"], m["title"], m["genre"], m.get("artist"), m.get("album"), m["created_at"]) for m in music],
            )

        await conn.commit()
        total = len(movies) + len(shows) + len(music)
        logger.info("Seeded %d media items.", total)
        return total

    async def get_by_id(self, media_id: str) -> dict[str, Any] | None:
        """Retrieve a single media item by ID (from the union view)."""
        return await self._fetch_one("SELECT * FROM media_all WHERE id = ?", (media_id,))

    async def get_all(
        self,
        *,
        media_type: str | None = None,
        genre: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> list[dict[str, Any]]:
        """List media with optional type/genre filtering and pagination."""
        clauses: list[str] = []
        params: list[Any] = []

        if media_type:
            clauses.append("media_type = ?")
            params.append(media_type)
        if genre:
            clauses.append("genre = ?")
            params.append(genre)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        offset = (page - 1) * page_size
        sql = f"SELECT * FROM media_all {where} ORDER BY title ASC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])
        return await self._fetch_all(sql, tuple(params))

    async def search_by_keyword(
        self, keyword: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """Search media by keyword in title (case-insensitive LIKE)."""
        offset = (page - 1) * page_size
        sql = "SELECT * FROM media_all WHERE title LIKE ? ORDER BY title ASC LIMIT ? OFFSET ?"
        return await self._fetch_all(sql, (f"%{keyword}%", page_size, offset))

    async def get_by_title(self, title: str) -> dict[str, Any] | None:
        """Retrieve a single media item by exact title (case-insensitive)."""
        return await self._fetch_one(
            "SELECT * FROM media_all WHERE LOWER(title) = LOWER(?)", (title,)
        )

    async def count(
        self, *, media_type: str | None = None, genre: str | None = None
    ) -> int:
        """Return total count of media matching the filter."""
        clauses: list[str] = []
        params: list[Any] = []

        if media_type:
            clauses.append("media_type = ?")
            params.append(media_type)
        if genre:
            clauses.append("genre = ?")
            params.append(genre)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        row = await self._fetch_one(f"SELECT COUNT(*) AS cnt FROM media_all {where}", tuple(params))
        return row["cnt"] if row else 0
