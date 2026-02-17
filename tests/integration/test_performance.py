"""Performance validation — query latencies on a seeded dataset.

Seeds 10k reviews across 60 media items and verifies that key operations
complete within 200ms on an in-memory SQLite DB.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

import pytest

from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.media_repository import MediaRepository
from src.repositories.sqlite.review_repository import ReviewRepository
from src.repositories.sqlite.user_repository import UserRepository
from src.services.media_service import MediaService
from src.services.review_service import ReviewService
from src.shared.seeder import seed_media


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


@pytest.fixture
async def perf_db():
    """In-memory DB with 60 seeded media + 10,000 reviews."""
    db = DatabaseManager(":memory:")
    await db.initialize()

    media_repo = MediaRepository(db)
    review_repo = ReviewRepository(db)
    user_repo = UserRepository(db)

    # Seed 60 media items
    await seed_media(media_repo)

    # Get all media IDs
    all_media = await media_repo.get_all(page=1, page_size=60)
    media_ids = [m["id"] for m in all_media]
    assert len(media_ids) == 60

    # Create 200 users (each writes 50 reviews)
    users = []
    for i in range(200):
        user = await user_repo.create({
            "id": _uid(), "username": f"perfuser_{i:04d}",
            "password_hash": "h", "created_at": _now(), "last_login": None,
        })
        users.append(user)

    # Insert 10,000 reviews — each user reviews up to 50 media
    conn = await db.get_connection()
    now = _now()
    reviews_inserted = 0
    for user in users:
        for j in range(50):
            media_id = media_ids[j % len(media_ids)]
            rid = _uid()
            try:
                await conn.execute(
                    """INSERT INTO reviews
                       (id, user_id, media_id, rating, vote, body, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (rid, user["id"], media_id, (j % 5) + 1,
                     "like" if j % 3 else "dislike",
                     f"Review body {reviews_inserted}", now),
                )
                reviews_inserted += 1
            except Exception:
                pass  # Skip duplicate (user_id, media_id) combos
    await conn.commit()

    assert reviews_inserted > 5000  # Should get well over 5k unique pairs

    yield db, media_repo, review_repo

    await db.close()


class TestPerformance:
    """Verify key read operations complete within 200ms."""

    LATENCY_THRESHOLD_MS = 200.0

    async def _timed(self, coro) -> tuple[float, object]:
        """Execute coro and return (elapsed_ms, result)."""
        start = time.perf_counter()
        result = await coro
        elapsed = (time.perf_counter() - start) * 1000
        return elapsed, result

    async def test_review_list_pagination(self, perf_db):
        """review list with pagination under threshold."""
        _, _, review_repo = perf_db
        review_svc = ReviewService(review_repo, MediaRepository.__new__(MediaRepository))
        # Direct repo call for cleaner benchmark
        elapsed, reviews = await self._timed(
            review_repo.get_all(page=5, page_size=10)
        )
        assert len(reviews) == 10
        assert elapsed < self.LATENCY_THRESHOLD_MS, (
            f"review list took {elapsed:.1f}ms > {self.LATENCY_THRESHOLD_MS}ms"
        )

    async def test_review_list_search(self, perf_db):
        """review list --search under threshold."""
        _, _, review_repo = perf_db
        elapsed, reviews = await self._timed(
            review_repo.get_all(search="body 500", page=1, page_size=10)
        )
        assert elapsed < self.LATENCY_THRESHOLD_MS, (
            f"review search took {elapsed:.1f}ms > {self.LATENCY_THRESHOLD_MS}ms"
        )

    async def test_trending_uses_mv(self, perf_db):
        """trending query (hits MV) under threshold."""
        db, media_repo, _ = perf_db
        media_svc = MediaService(media_repo)
        elapsed, trending = await self._timed(media_svc.get_trending())
        assert len(trending) > 0
        assert elapsed < self.LATENCY_THRESHOLD_MS, (
            f"trending took {elapsed:.1f}ms > {self.LATENCY_THRESHOLD_MS}ms"
        )

    async def test_review_count(self, perf_db):
        """Count query under threshold."""
        _, _, review_repo = perf_db
        elapsed, count = await self._timed(review_repo.count())
        assert count > 5000
        assert elapsed < self.LATENCY_THRESHOLD_MS, (
            f"count took {elapsed:.1f}ms > {self.LATENCY_THRESHOLD_MS}ms"
        )

    async def test_review_list_filter_by_genre(self, perf_db):
        """Filtered review list under threshold."""
        _, _, review_repo = perf_db
        elapsed, reviews = await self._timed(
            review_repo.get_all(genre="Action", page=1, page_size=10)
        )
        assert elapsed < self.LATENCY_THRESHOLD_MS, (
            f"genre filter took {elapsed:.1f}ms > {self.LATENCY_THRESHOLD_MS}ms"
        )
