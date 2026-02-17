"""Integration tests — all 5 SQLite repository implementations.

Uses an in-memory SQLite database with full schema.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.genre_subscription_repository import (
    GenreSubscriptionRepository,
)
from src.repositories.sqlite.media_repository import MediaRepository
from src.repositories.sqlite.notification_repository import NotificationRepository
from src.repositories.sqlite.review_repository import ReviewRepository
from src.repositories.sqlite.user_repository import UserRepository
from src.shared.seeder import seed_media


# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
async def db():
    """In-memory DatabaseManager with full schema."""
    manager = DatabaseManager(":memory:")
    await manager.initialize()
    yield manager
    await manager.close()


@pytest.fixture
async def media_repo(db):
    return MediaRepository(db)


@pytest.fixture
async def review_repo(db):
    return ReviewRepository(db)


@pytest.fixture
async def user_repo(db):
    return UserRepository(db)


@pytest.fixture
async def notif_repo(db):
    return NotificationRepository(db)


@pytest.fixture
async def genre_sub_repo(db):
    return GenreSubscriptionRepository(db)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


# ── Helpers ───────────────────────────────────────────────────────────────

async def _seed_user(user_repo: UserRepository, username: str = "alice") -> dict:
    """Create a user and return the dict."""
    user = {
        "id": _uid(),
        "username": username,
        "password_hash": "fakehash",
        "created_at": _now(),
        "last_login": None,
    }
    return await user_repo.create(user)


async def _seed_media_item(
    media_repo: MediaRepository,
    title: str = "Test Movie",
    media_type: str = "movie",
    genre: str = "Action",
) -> dict:
    """Seed a single media item."""
    item = {
        "id": _uid(),
        "title": title,
        "media_type": media_type,
        "genre": genre,
        "year": 2024,
        "director": "Test Director" if media_type == "movie" else None,
        "seasons": 3 if media_type == "web_show" else None,
        "platform": "Netflix" if media_type == "web_show" else None,
        "artist": "Test Artist" if media_type == "song" else None,
        "album": "Test Album" if media_type == "song" else None,
        "created_at": _now(),
    }
    await media_repo.seed_bulk([item])
    return item


# ══════════════════════════════════════════════════════════════════════════
# MediaRepository Tests
# ══════════════════════════════════════════════════════════════════════════


class TestMediaRepository:

    async def test_seed_bulk_and_count(self, media_repo):
        items = [
            {
                "id": _uid(), "title": f"Movie {i}", "media_type": "movie",
                "genre": "Action", "year": 2020 + i, "director": "D",
                "seasons": None, "platform": None, "artist": None, "album": None,
                "created_at": _now(),
            }
            for i in range(5)
        ]
        count = await media_repo.seed_bulk(items)
        assert count == 5
        total = await media_repo.count()
        assert total == 5

    async def test_get_by_id(self, media_repo):
        item = await _seed_media_item(media_repo, "Inception")
        result = await media_repo.get_by_id(item["id"])
        assert result is not None
        assert result["title"] == "Inception"

    async def test_get_by_id_not_found(self, media_repo):
        assert await media_repo.get_by_id("nonexistent") is None

    async def test_get_all_paginated(self, media_repo):
        for i in range(15):
            await _seed_media_item(media_repo, f"Film {i:02d}")
        page1 = await media_repo.get_all(page=1, page_size=10)
        page2 = await media_repo.get_all(page=2, page_size=10)
        assert len(page1) == 10
        assert len(page2) == 5

    async def test_get_all_filter_by_type(self, media_repo):
        await _seed_media_item(media_repo, "My Movie", "movie")
        await _seed_media_item(media_repo, "My Song", "song", "Pop")
        movies = await media_repo.get_all(media_type="movie")
        assert len(movies) == 1
        assert movies[0]["title"] == "My Movie"

    async def test_get_all_filter_by_genre(self, media_repo):
        await _seed_media_item(media_repo, "Action Movie", "movie", "Action")
        await _seed_media_item(media_repo, "Comedy Movie", "movie", "Comedy")
        action = await media_repo.get_all(genre="Action")
        assert len(action) == 1

    async def test_search_by_keyword(self, media_repo):
        await _seed_media_item(media_repo, "The Dark Knight")
        await _seed_media_item(media_repo, "Lightyear")
        results = await media_repo.search_by_keyword("Dark")
        assert len(results) == 1
        assert results[0]["title"] == "The Dark Knight"

    async def test_get_by_title_case_insensitive(self, media_repo):
        await _seed_media_item(media_repo, "Interstellar")
        result = await media_repo.get_by_title("interstellar")
        assert result is not None
        assert result["title"] == "Interstellar"

    async def test_count_with_filters(self, media_repo):
        await _seed_media_item(media_repo, "A", "movie", "Action")
        await _seed_media_item(media_repo, "B", "song", "Pop")
        assert await media_repo.count(media_type="movie") == 1
        assert await media_repo.count(genre="Pop") == 1
        assert await media_repo.count() == 2


# ══════════════════════════════════════════════════════════════════════════
# ReviewRepository Tests
# ══════════════════════════════════════════════════════════════════════════


class TestReviewRepository:

    async def test_create_and_get_by_id(self, media_repo, review_repo, user_repo):
        user = await _seed_user(user_repo)
        media = await _seed_media_item(media_repo)
        review = {
            "id": _uid(), "user_id": user["id"], "media_id": media["id"],
            "rating": 4, "vote": "like", "body": "Great movie!",
            "created_at": _now(),
        }
        result = await review_repo.create(review)
        assert "__skipped__" not in result

        fetched = await review_repo.get_by_id(review["id"])
        assert fetched is not None
        assert fetched["rating"] == 4
        assert fetched["media_title"] == "Test Movie"

    async def test_create_duplicate_returns_skip(self, media_repo, review_repo, user_repo):
        user = await _seed_user(user_repo)
        media = await _seed_media_item(media_repo)
        review = {
            "id": _uid(), "user_id": user["id"], "media_id": media["id"],
            "rating": 4, "vote": "like", "body": "First!",
            "created_at": _now(),
        }
        await review_repo.create(review)

        dup = {
            "id": _uid(), "user_id": user["id"], "media_id": media["id"],
            "rating": 5, "vote": "dislike", "body": "Again!",
            "created_at": _now(),
        }
        result = await review_repo.create(dup)
        assert result.get("__skipped__") is True

    async def test_get_all_with_filters(self, media_repo, review_repo, user_repo):
        user = await _seed_user(user_repo)
        m1 = await _seed_media_item(media_repo, "Action Film", "movie", "Action")
        m2 = await _seed_media_item(media_repo, "Funny Film", "movie", "Comedy")
        await review_repo.create({
            "id": _uid(), "user_id": user["id"], "media_id": m1["id"],
            "rating": 5, "vote": "like", "body": "Epic!",
            "created_at": _now(),
        })
        await review_repo.create({
            "id": _uid(), "user_id": user["id"], "media_id": m2["id"],
            "rating": 3, "vote": "dislike", "body": "Meh.",
            "created_at": _now(),
        })

        action = await review_repo.get_all(genre="Action")
        assert len(action) == 1

        search = await review_repo.get_all(search="Epic")
        assert len(search) == 1

    async def test_get_by_user(self, media_repo, review_repo, user_repo):
        u1 = await _seed_user(user_repo, "user1")
        u2 = await _seed_user(user_repo, "user2")
        m = await _seed_media_item(media_repo)
        await review_repo.create({
            "id": _uid(), "user_id": u1["id"], "media_id": m["id"],
            "rating": 4, "vote": "like", "body": "Nice",
            "created_at": _now(),
        })
        reviews = await review_repo.get_by_user(u1["id"])
        assert len(reviews) == 1
        assert await review_repo.get_by_user(u2["id"]) == []

    async def test_get_statistics(self, media_repo, review_repo, user_repo):
        user = await _seed_user(user_repo)
        m1 = await _seed_media_item(media_repo, "A", "movie", "Action")
        m2 = await _seed_media_item(media_repo, "B", "movie", "Comedy")
        await review_repo.create({
            "id": _uid(), "user_id": user["id"], "media_id": m1["id"],
            "rating": 4, "vote": "like", "body": "Good",
            "created_at": _now(),
        })
        await review_repo.create({
            "id": _uid(), "user_id": user["id"], "media_id": m2["id"],
            "rating": 2, "vote": "dislike", "body": "Meh",
            "created_at": _now(),
        })

        stats = await review_repo.get_statistics(user["id"])
        assert stats["total"] == 2
        assert stats["avg_rating"] == 3.0
        assert "Action" in stats["genre_distribution"]
        assert "Comedy" in stats["genre_distribution"]
        assert stats["most_active_type"] == "movie"

    async def test_count_with_filters(self, media_repo, review_repo, user_repo):
        user = await _seed_user(user_repo)
        m = await _seed_media_item(media_repo, "X", "movie", "Action")
        await review_repo.create({
            "id": _uid(), "user_id": user["id"], "media_id": m["id"],
            "rating": 3, "vote": "like", "body": "Ok",
            "created_at": _now(),
        })
        assert await review_repo.count() == 1
        assert await review_repo.count(genre="Action") == 1
        assert await review_repo.count(genre="Comedy") == 0


# ══════════════════════════════════════════════════════════════════════════
# UserRepository Tests
# ══════════════════════════════════════════════════════════════════════════


class TestUserRepository:

    async def test_create_and_get(self, user_repo):
        user = await _seed_user(user_repo, "bob")
        assert user["username"] == "bob"

        fetched = await user_repo.get_by_username("bob")
        assert fetched is not None
        assert fetched["id"] == user["id"]

        by_id = await user_repo.get_by_id(user["id"])
        assert by_id is not None
        assert by_id["username"] == "bob"

    async def test_create_duplicate_username_raises(self, user_repo):
        from src.domain.exceptions import DuplicateEntityError
        await _seed_user(user_repo, "alice")
        with pytest.raises(DuplicateEntityError):
            await _seed_user(user_repo, "alice")

    async def test_update_last_login(self, user_repo):
        user = await _seed_user(user_repo, "carol")
        ts = _now()
        await user_repo.update_last_login(user["id"], ts)
        fetched = await user_repo.get_by_id(user["id"])
        assert fetched["last_login"] == ts

    async def test_session_lifecycle(self, user_repo):
        user = await _seed_user(user_repo, "dave")
        session = {
            "session_id": _uid(),
            "user_id": user["id"],
            "pid": 12345,
            "created_at": _now(),
        }
        await user_repo.create_session(session)

        fetched = await user_repo.get_session_by_pid(12345)
        assert fetched is not None
        assert fetched["user_id"] == user["id"]

        await user_repo.delete_session(12345)
        assert await user_repo.get_session_by_pid(12345) is None

    async def test_cleanup_stale_pids(self, user_repo):
        user = await _seed_user(user_repo, "eve")
        for pid in [100, 200, 300]:
            await user_repo.create_session({
                "session_id": _uid(),
                "user_id": user["id"],
                "pid": pid,
                "created_at": _now(),
            })

        # PIDs 100 and 300 are active; 200 is stale
        removed = await user_repo.cleanup_stale_pids([100, 300])
        assert removed == 1
        assert await user_repo.get_session_by_pid(200) is None
        assert await user_repo.get_session_by_pid(100) is not None


# ══════════════════════════════════════════════════════════════════════════
# NotificationRepository Tests
# ══════════════════════════════════════════════════════════════════════════


class TestNotificationRepository:

    async def _insert_notification(self, db, user_id, n_id=None):
        """Directly insert a notification row (review_id=NULL to avoid FK)."""
        n_id = n_id or _uid()
        conn = await db.get_connection()
        await conn.execute(
            """INSERT INTO notifications
               (id, user_id, review_id, media_title, genre, reviewer, event_type, is_read, created_at)
               VALUES (?, ?, NULL, ?, ?, ?, ?, 0, ?)""",
            (n_id, user_id, "Test Movie", "Action", "someone", "review_created", _now()),
        )
        await conn.commit()
        return n_id

    async def test_get_unread_and_count(self, db, notif_repo, user_repo):
        user = await _seed_user(user_repo, "frank")
        await self._insert_notification(db, user["id"])
        await self._insert_notification(db, user["id"])

        unread = await notif_repo.get_unread_by_user(user["id"])
        assert len(unread) == 2
        assert await notif_repo.count_unread(user["id"]) == 2

    async def test_mark_as_read(self, db, notif_repo, user_repo):
        user = await _seed_user(user_repo, "grace")
        n1 = await self._insert_notification(db, user["id"])
        n2 = await self._insert_notification(db, user["id"])

        marked = await notif_repo.mark_as_read([n1])
        assert marked == 1
        assert await notif_repo.count_unread(user["id"]) == 1

    async def test_mark_empty_list(self, notif_repo):
        assert await notif_repo.mark_as_read([]) == 0


# ══════════════════════════════════════════════════════════════════════════
# GenreSubscriptionRepository Tests
# ══════════════════════════════════════════════════════════════════════════


class TestGenreSubscriptionRepository:

    async def test_subscribe_and_get_by_user(self, genre_sub_repo, user_repo):
        user = await _seed_user(user_repo, "heidi")
        sub = await genre_sub_repo.subscribe({
            "user_id": user["id"], "genre": "Action",
        })
        assert sub["genre"] == "Action"

        subs = await genre_sub_repo.get_by_user(user["id"])
        assert len(subs) == 1

    async def test_subscribe_idempotent(self, genre_sub_repo, user_repo):
        user = await _seed_user(user_repo, "ivan")
        await genre_sub_repo.subscribe({"user_id": user["id"], "genre": "Comedy"})
        await genre_sub_repo.subscribe({"user_id": user["id"], "genre": "Comedy"})
        subs = await genre_sub_repo.get_by_user(user["id"])
        assert len(subs) == 1  # no duplicate

    async def test_unsubscribe(self, genre_sub_repo, user_repo):
        user = await _seed_user(user_repo, "judy")
        await genre_sub_repo.subscribe({"user_id": user["id"], "genre": "Drama"})
        removed = await genre_sub_repo.unsubscribe(user["id"], "Drama")
        assert removed is True
        assert await genre_sub_repo.get_by_user(user["id"]) == []

    async def test_unsubscribe_nonexistent(self, genre_sub_repo, user_repo):
        user = await _seed_user(user_repo, "karen")
        removed = await genre_sub_repo.unsubscribe(user["id"], "Horror")
        assert removed is False

    async def test_get_subscribers_by_genre(self, genre_sub_repo, user_repo):
        u1 = await _seed_user(user_repo, "larry")
        u2 = await _seed_user(user_repo, "mona")
        await genre_sub_repo.subscribe({"user_id": u1["id"], "genre": "Sci-Fi"})
        await genre_sub_repo.subscribe({"user_id": u2["id"], "genre": "Sci-Fi"})

        subs = await genre_sub_repo.get_subscribers_by_genre("Sci-Fi")
        assert len(subs) == 2


# ══════════════════════════════════════════════════════════════════════════
# Faker Seeder Integration
# ══════════════════════════════════════════════════════════════════════════


class TestSeeder:

    async def test_seeder_populates_60_items(self, media_repo):
        count = await seed_media(media_repo)
        assert count == 60
        assert await media_repo.count() == 60

    async def test_seeder_idempotent(self, media_repo):
        await seed_media(media_repo)
        second = await seed_media(media_repo)
        assert second == 0  # skipped — already populated
        assert await media_repo.count() == 60
