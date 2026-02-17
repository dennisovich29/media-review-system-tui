"""Integration test — concurrent review writes (50+ via run_in_executor)."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

import pytest

from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.media_repository import MediaRepository
from src.repositories.sqlite.review_repository import ReviewRepository
from src.repositories.sqlite.user_repository import UserRepository


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


@pytest.fixture
async def db():
    manager = DatabaseManager(":memory:")
    await manager.initialize()
    yield manager
    await manager.close()


@pytest.fixture
async def repos(db):
    return {
        "media": MediaRepository(db),
        "review": ReviewRepository(db),
        "user": UserRepository(db),
    }


class TestConcurrentWrites:

    async def test_50_concurrent_review_inserts(self, repos):
        """50+ concurrent review writes — no data corruption, no deadlocks."""
        media_repo = repos["media"]
        review_repo = repos["review"]
        user_repo = repos["user"]

        # Create 50 users
        users = []
        for i in range(50):
            user = await user_repo.create({
                "id": _uid(), "username": f"user_{i:03d}",
                "password_hash": "h", "created_at": _now(), "last_login": None,
            })
            users.append(user)

        # Create 1 media item
        media = {
            "id": _uid(), "title": "Concurrent Film", "media_type": "movie",
            "genre": "Action", "year": 2024, "director": "D",
            "seasons": None, "platform": None, "artist": None, "album": None,
            "created_at": _now(),
        }
        await media_repo.seed_bulk([media])

        # Submit 50 concurrent reviews (one per user)
        async def _write_review(user: dict) -> dict:
            review = {
                "id": _uid(), "user_id": user["id"], "media_id": media["id"],
                "rating": (hash(user["id"]) % 5) + 1, "vote": "like",
                "body": f"Review by {user['username']}",
                "created_at": _now(),
            }
            return await review_repo.create(review)

        results = await asyncio.gather(
            *[_write_review(u) for u in users],
            return_exceptions=True,
        )

        successes = [r for r in results if not isinstance(r, Exception) and not r.get("__skipped__")]
        assert len(successes) == 50

        # Verify all rows in DB
        total = await review_repo.count()
        assert total == 50

    async def test_duplicate_detection_under_concurrency(self, repos):
        """Same user reviewing same media twice concurrently → one succeeds, one skipped."""
        media_repo = repos["media"]
        review_repo = repos["review"]
        user_repo = repos["user"]

        user = await user_repo.create({
            "id": _uid(), "username": "duper", "password_hash": "h",
            "created_at": _now(), "last_login": None,
        })
        media = {
            "id": _uid(), "title": "Dup Film", "media_type": "movie",
            "genre": "Action", "year": 2024, "director": "D",
            "seasons": None, "platform": None, "artist": None, "album": None,
            "created_at": _now(),
        }
        await media_repo.seed_bulk([media])

        async def _write():
            return await review_repo.create({
                "id": _uid(), "user_id": user["id"], "media_id": media["id"],
                "rating": 4, "vote": "like", "body": "Test",
                "created_at": _now(),
            })

        results = await asyncio.gather(_write(), _write(), return_exceptions=True)

        successes = [r for r in results if not isinstance(r, Exception) and not r.get("__skipped__")]
        skipped = [r for r in results if not isinstance(r, Exception) and r.get("__skipped__")]
        assert len(successes) == 1
        assert len(skipped) == 1
