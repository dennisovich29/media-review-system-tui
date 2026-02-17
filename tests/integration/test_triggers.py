"""Integration tests — SQLite triggers and views.

Validates:
- trg_review_notify_subscribers
- trg_review_auto_subscribe
- trg_mv_review_insert
- vw_trending
- vw_genre_rankings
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


# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
async def db():
    manager = DatabaseManager(":memory:")
    await manager.initialize()
    yield manager
    await manager.close()


@pytest.fixture
async def repos(db):
    """Bundle of all repos for convenience."""
    return {
        "media": MediaRepository(db),
        "review": ReviewRepository(db),
        "user": UserRepository(db),
        "notif": NotificationRepository(db),
        "genre_sub": GenreSubscriptionRepository(db),
        "db": db,
    }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


async def _make_user(user_repo, name="tester"):
    return await user_repo.create({
        "id": _uid(), "username": name, "password_hash": "h",
        "created_at": _now(), "last_login": None,
    })


async def _make_media(media_repo, title="Film", genre="Action", media_type="movie"):
    item = {
        "id": _uid(), "title": title, "media_type": media_type, "genre": genre,
        "year": 2024, "director": "D", "seasons": None, "platform": None,
        "artist": None, "album": None, "created_at": _now(),
    }
    await media_repo.seed_bulk([item])
    return item


async def _make_review(review_repo, user_id, media_id, rating=4, vote="like", body="Good"):
    review = {
        "id": _uid(), "user_id": user_id, "media_id": media_id,
        "rating": rating, "vote": vote, "body": body, "created_at": _now(),
    }
    return await review_repo.create(review)


# ══════════════════════════════════════════════════════════════════════════
# Trigger: trg_review_auto_subscribe
# ══════════════════════════════════════════════════════════════════════════


class TestAutoSubscribeTrigger:

    async def test_review_auto_subscribes_author_to_genre(self, repos):
        user = await _make_user(repos["user"])
        media = await _make_media(repos["media"], "Movie A", "Drama")
        await _make_review(repos["review"], user["id"], media["id"])

        subs = await repos["genre_sub"].get_by_user(user["id"])
        genres = [s["genre"] for s in subs]
        assert "Drama" in genres

    async def test_auto_subscribe_idempotent(self, repos):
        user = await _make_user(repos["user"])
        m1 = await _make_media(repos["media"], "M1", "Action")
        m2 = await _make_media(repos["media"], "M2", "Action")
        await _make_review(repos["review"], user["id"], m1["id"])
        await _make_review(repos["review"], user["id"], m2["id"])

        subs = await repos["genre_sub"].get_by_user(user["id"])
        action_subs = [s for s in subs if s["genre"] == "Action"]
        assert len(action_subs) == 1  # INSERT OR IGNORE — no duplicate


# ══════════════════════════════════════════════════════════════════════════
# Trigger: trg_review_notify_subscribers
# ══════════════════════════════════════════════════════════════════════════


class TestNotifySubscribersTrigger:

    async def test_notification_sent_to_subscriber(self, repos):
        alice = await _make_user(repos["user"], "alice")
        bob = await _make_user(repos["user"], "bob")

        # Alice subscribes to Action
        await repos["genre_sub"].subscribe({
            "user_id": alice["id"], "genre": "Action",
        })

        # Bob posts a review on an Action movie
        media = await _make_media(repos["media"], "Action Hero", "Action")
        await _make_review(repos["review"], bob["id"], media["id"])

        # Alice should get a notification
        notifs = await repos["notif"].get_unread_by_user(alice["id"])
        assert len(notifs) >= 1
        assert notifs[0]["media_title"] == "Action Hero"
        assert notifs[0]["reviewer"] == "bob"

    async def test_author_not_notified_of_own_review(self, repos):
        alice = await _make_user(repos["user"], "alice2")

        # Alice subscribes to Comedy
        await repos["genre_sub"].subscribe({
            "user_id": alice["id"], "genre": "Comedy",
        })

        # Alice posts a review on a Comedy movie
        media = await _make_media(repos["media"], "Funny Film", "Comedy")
        await _make_review(repos["review"], alice["id"], media["id"])

        # Alice should NOT get a notification for her own review
        notifs = await repos["notif"].get_unread_by_user(alice["id"])
        own_notifs = [n for n in notifs if n["media_title"] == "Funny Film"]
        assert len(own_notifs) == 0

    async def test_multiple_subscribers_notified(self, repos):
        u1 = await _make_user(repos["user"], "s1")
        u2 = await _make_user(repos["user"], "s2")
        author = await _make_user(repos["user"], "author")

        for u in [u1, u2]:
            await repos["genre_sub"].subscribe({
                "user_id": u["id"], "genre": "Horror",
            })

        media = await _make_media(repos["media"], "Scary Movie", "Horror")
        await _make_review(repos["review"], author["id"], media["id"])

        assert await repos["notif"].count_unread(u1["id"]) >= 1
        assert await repos["notif"].count_unread(u2["id"]) >= 1
        assert await repos["notif"].count_unread(author["id"]) == 0


# ══════════════════════════════════════════════════════════════════════════
# Trigger: trg_mv_review_insert
# ══════════════════════════════════════════════════════════════════════════


class TestMaterializedViewTrigger:

    async def test_first_review_populates_mv(self, repos):
        user = await _make_user(repos["user"])
        media = await _make_media(repos["media"], "First Film", "Action")
        await _make_review(repos["review"], user["id"], media["id"], rating=5, vote="like")

        conn = await repos["db"].get_connection()
        row = await conn.execute(
            "SELECT * FROM media_trending_mv WHERE media_id = ?", (media["id"],)
        )
        mv = await row.fetchone()
        assert mv is not None
        mv = dict(mv)

        assert mv["review_count"] == 1
        assert mv["avg_rating"] == 5.0
        assert mv["total_likes"] == 1
        assert mv["total_dislikes"] == 0
        # trend_score = 1*0.3 + 5.0*0.4 + (1-0)*0.3 = 0.3 + 2.0 + 0.3 = 2.6
        assert abs(mv["trend_score"] - 2.6) < 0.01

    async def test_second_review_updates_mv(self, repos):
        u1 = await _make_user(repos["user"], "u1")
        u2 = await _make_user(repos["user"], "u2")
        media = await _make_media(repos["media"], "Pop Film", "Action")

        await _make_review(repos["review"], u1["id"], media["id"], rating=4, vote="like")
        await _make_review(repos["review"], u2["id"], media["id"], rating=2, vote="dislike")

        conn = await repos["db"].get_connection()
        row = await conn.execute(
            "SELECT * FROM media_trending_mv WHERE media_id = ?", (media["id"],)
        )
        mv = dict(await row.fetchone())

        assert mv["review_count"] == 2
        assert mv["avg_rating"] == 3.0
        assert mv["total_likes"] == 1
        assert mv["total_dislikes"] == 1
        # trend_score = 2*0.3 + 3.0*0.4 + (1-1)*0.3 = 0.6 + 1.2 + 0.0 = 1.8
        assert abs(mv["trend_score"] - 1.8) < 0.01

    async def test_trend_score_not_zero_on_first_review(self, repos):
        """Regression: first review must NOT produce trend_score=0.0."""
        user = await _make_user(repos["user"])
        media = await _make_media(repos["media"], "NonZero", "Drama")
        await _make_review(repos["review"], user["id"], media["id"], rating=3, vote="dislike")

        conn = await repos["db"].get_connection()
        row = await conn.execute(
            "SELECT trend_score FROM media_trending_mv WHERE media_id = ?", (media["id"],)
        )
        mv = dict(await row.fetchone())
        # trend_score = 1*0.3 + 3.0*0.4 + (0-1)*0.3 = 0.3 + 1.2 - 0.3 = 1.2
        assert mv["trend_score"] > 0


# ══════════════════════════════════════════════════════════════════════════
# Views: vw_trending, vw_genre_rankings
# ══════════════════════════════════════════════════════════════════════════


class TestViews:

    async def test_vw_trending_order(self, repos):
        u1 = await _make_user(repos["user"], "v1")
        u2 = await _make_user(repos["user"], "v2")
        u3 = await _make_user(repos["user"], "v3")

        low = await _make_media(repos["media"], "Low Score", "Drama")
        high = await _make_media(repos["media"], "High Score", "Action")

        # High Score: 2 reviews, avg 5, all likes → higher trend
        await _make_review(repos["review"], u1["id"], high["id"], rating=5, vote="like")
        await _make_review(repos["review"], u2["id"], high["id"], rating=5, vote="like")

        # Low Score: 1 review, rating 1, dislike → lower trend
        await _make_review(repos["review"], u3["id"], low["id"], rating=1, vote="dislike")

        conn = await repos["db"].get_connection()
        cursor = await conn.execute("SELECT * FROM vw_trending")
        rows = [dict(r) for r in await cursor.fetchall()]

        assert len(rows) == 2
        assert rows[0]["title"] == "High Score"
        assert rows[1]["title"] == "Low Score"

    async def test_vw_genre_rankings(self, repos):
        u1 = await _make_user(repos["user"], "g1")
        u2 = await _make_user(repos["user"], "g2")

        m1 = await _make_media(repos["media"], "Best Action", "Action")
        m2 = await _make_media(repos["media"], "Worst Action", "Action")

        # Best Action: higher score
        await _make_review(repos["review"], u1["id"], m1["id"], rating=5, vote="like")
        # Worst Action: lower score
        await _make_review(repos["review"], u2["id"], m2["id"], rating=1, vote="dislike")

        conn = await repos["db"].get_connection()
        cursor = await conn.execute(
            "SELECT * FROM vw_genre_rankings WHERE genre = 'Action' ORDER BY genre_rank"
        )
        rows = [dict(r) for r in await cursor.fetchall()]

        assert len(rows) == 2
        assert rows[0]["title"] == "Best Action"
        assert rows[0]["genre_rank"] == 1
        assert rows[1]["title"] == "Worst Action"
        assert rows[1]["genre_rank"] == 2
