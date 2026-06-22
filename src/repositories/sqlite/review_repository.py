"""SQLite implementation of IReviewRepository — INSERT-only."""

from __future__ import annotations

import sqlite3
from typing import Any

from src.domain.exceptions import DuplicateEntityError
from src.domain.interfaces.repositories import IReviewRepository
from src.repositories.base_repository import BaseRepository
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.logger import get_logger

logger = get_logger("review_repo")

# Sentinel returned instead of raising on duplicate — for bulk-import compatibility
DUPLICATE_SKIP = "__DUPLICATE_SKIP__"


class ReviewRepository(BaseRepository, IReviewRepository):
    """Async SQLite review repository.

    INSERT-only — no update or delete methods.
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        super().__init__(db_manager)

    async def create(self, review: dict[str, Any]) -> dict[str, Any]:
        """Insert a new review.

        Returns the review dict on success, or a dict with
        ``{"__skipped__": True}`` if the user already reviewed that media.
        """
        sql = """
            INSERT INTO reviews (id, user_id, media_id, media_type, rating, body, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            conn = await self._get_conn()
            await conn.execute(
                sql,
                (
                    review["id"],
                    review["user_id"],
                    review["media_id"],
                    review["media_type"],
                    review["rating"],
                    review["body"],
                    review["created_at"],
                ),
            )
            await conn.commit()
            logger.debug("Review %s created.", review["id"])
            return review
        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint" in str(exc):
                return {"__skipped__": True, "reason": "duplicate", "media_id": review["media_id"]}
            raise DuplicateEntityError(f"Review insert failed: {exc}") from exc

    async def get_by_id(self, review_id: str) -> dict[str, Any] | None:
        """Retrieve a single review with joined media title."""
        sql = """
            SELECT r.*, m.title AS media_title, m.media_type, m.genre AS media_genre,
                   u.username AS reviewer
            FROM reviews r
            JOIN media_all m ON m.id = r.media_id
            JOIN users u ON u.id = r.user_id
            WHERE r.id = ?
        """
        return await self._fetch_one(sql, (review_id,))

    async def get_all(
        self,
        *,
        genre: str | None = None,
        sort_field: str | None = None,
        sort_order: str | None = None,
        search: str | None = None,
        user_id: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> list[dict[str, Any]]:
        """List reviews with optional filtering, sorting, search, pagination."""
        clauses: list[str] = []
        params: list[Any] = []

        if genre:
            clauses.append("m.genre = ?")
            params.append(genre)
        if user_id:
            clauses.append("r.user_id = ?")
            params.append(user_id)
        if search:
            clauses.append("(m.title LIKE ? OR r.body LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        # Sort
        order_col = "r.created_at"
        if sort_field == "rating":
            order_col = "r.rating"
        direction = "DESC"
        if sort_order == "asc":
            direction = "ASC"

        offset = (page - 1) * page_size
        sql = f"""
            SELECT r.*, m.title AS media_title, m.media_type, m.genre AS media_genre,
                   u.username AS reviewer
            FROM reviews r
            JOIN media_all m ON m.id = r.media_id
            JOIN users u ON u.id = r.user_id
            {where}
            ORDER BY {order_col} {direction}
            LIMIT ? OFFSET ?
        """
        params.extend([page_size, offset])
        return await self._fetch_all(sql, tuple(params))

    async def get_by_user(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """List reviews by a specific user."""
        offset = (page - 1) * page_size
        sql = """
            SELECT r.*, m.title AS media_title, m.media_type, m.genre AS media_genre
            FROM reviews r
            JOIN media_all m ON m.id = r.media_id
            WHERE r.user_id = ?
            ORDER BY r.created_at DESC
            LIMIT ? OFFSET ?
        """
        return await self._fetch_all(sql, (user_id, page_size, offset))

    async def get_statistics(self, user_id: str) -> dict[str, Any]:
        """Return review statistics for a user.

        Includes: total, avg_rating, genre_distribution, most_active_type, streak.
        Streak = consecutive calendar days (UTC) with ≥1 review, counted backward from today.
        """
        # Basic stats
        basic = await self._fetch_one(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(AVG(rating), 0) AS avg_rating
            FROM reviews WHERE user_id = ?
            """,
            (user_id,),
        )

        # Genre distribution
        genres = await self._fetch_all(
            """
            SELECT m.genre, COUNT(*) AS count
            FROM reviews r JOIN media_all m ON m.id = r.media_id
            WHERE r.user_id = ?
            GROUP BY m.genre ORDER BY count DESC
            """,
            (user_id,),
        )

        # Most active media type
        active_type = await self._fetch_one(
            """
            SELECT m.media_type, COUNT(*) AS count
            FROM reviews r JOIN media_all m ON m.id = r.media_id
            WHERE r.user_id = ?
            GROUP BY m.media_type ORDER BY count DESC LIMIT 1
            """,
            (user_id,),
        )

        # Streak: consecutive days with ≥1 review, backward from today
        streak = await self._compute_streak(user_id)

        return {
            "total": basic["total"] if basic else 0,
            "avg_rating": round(basic["avg_rating"], 2) if basic else 0.0,
            "genre_distribution": {g["genre"]: g["count"] for g in genres},
            "most_active_type": active_type["media_type"] if active_type else None,
            "streak": streak,
        }

    async def _compute_streak(self, user_id: str) -> int:
        """Compute the review streak using SQL LAG window function."""
        rows = await self._fetch_all(
            """
            WITH daily AS (
                SELECT DISTINCT DATE(created_at) AS review_date
                FROM reviews
                WHERE user_id = ?
                ORDER BY review_date DESC
            ),
            gaps AS (
                SELECT
                    review_date,
                    LAG(review_date) OVER (ORDER BY review_date DESC) AS prev_date,
                    JULIANDAY(LAG(review_date) OVER (ORDER BY review_date DESC)) - JULIANDAY(review_date) AS gap
                FROM daily
            )
            SELECT review_date, gap FROM gaps
            """,
            (user_id,),
        )
        if not rows:
            return 0

        # Check if the most recent review is today or yesterday
        first_row = rows[0]
        from datetime import date, timedelta

        try:
            most_recent = date.fromisoformat(first_row["review_date"])
        except (ValueError, TypeError):
            return 0

        today = date.today()
        if most_recent < today - timedelta(days=1):
            return 0  # streak broken

        streak = 1
        for row in rows:
            gap = row["gap"]
            if gap is None:
                continue  # first row
            if gap == 1.0:
                streak += 1
            else:
                break
        return streak

    async def count(
        self,
        *,
        genre: str | None = None,
        search: str | None = None,
        user_id: str | None = None,
    ) -> int:
        """Return total review count matching the filter."""
        clauses: list[str] = []
        params: list[Any] = []

        if genre:
            clauses.append("m.genre = ?")
            params.append(genre)
        if user_id:
            clauses.append("r.user_id = ?")
            params.append(user_id)
        if search:
            clauses.append("(m.title LIKE ? OR r.body LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT COUNT(*) AS cnt
            FROM reviews r
            JOIN media_all m ON m.id = r.media_id
            {where}
        """
        row = await self._fetch_one(sql, tuple(params))
        return row["cnt"] if row else 0
