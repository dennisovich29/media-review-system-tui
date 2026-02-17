"""End-to-End integration test — full user journey through the service layer.

Covers:
  trending (no auth) → review list search (no auth) → register → login →
  subscribe → review add → trigger notification → MV refresh →
  review list → review list --mine → filter/sort → review show →
  trending → recommend → export → import → notifications (auto-marks read) →
  logout → trending (still works)
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from typing import Any

import pytest

from src.factories.service_factory import ServiceFactory
from src.repositories.sqlite.connection import DatabaseManager


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


@pytest.fixture
async def services():
    """Fully wired service dict against in-memory DB with seeded media."""
    db = DatabaseManager(":memory:")
    await db.initialize()

    factory = ServiceFactory(db)
    svcs = factory.create_all()

    # Seed media
    count = await svcs["media"].seed_if_empty()
    assert count == 60

    yield svcs, db

    await db.close()


class TestEndToEndJourney:
    """Full user journey through all service layers."""

    async def test_complete_user_journey(self, services):
        svcs, db = services
        review_svc = svcs["review"]
        media_svc = svcs["media"]
        user_svc = svcs["user"]
        rec_svc = svcs["recommendation"]
        notif_svc = svcs["notification"]
        export_svc = svcs["export"]

        # ── 1. Trending — no auth required ─────────────────────────────
        trending = await media_svc.get_trending()
        # No reviews yet, so trending is empty
        assert isinstance(trending, list)

        # ── 2. Review list / search — no auth required ─────────────────
        search_result = await media_svc.search("dark")
        assert "items" in search_result

        reviews_page = await review_svc.get_reviews(page=1, page_size=10)
        assert reviews_page["total"] == 0

        # ── 3. Register a new user ────────────────────────────────────
        user = await user_svc.register("testuser", "SecurePass123!")
        assert user["username"] == "testuser"
        assert user_svc.is_authenticated is True
        user_id = user_svc.current_user_id

        # ── 4. Subscribe to a genre ───────────────────────────────────
        await notif_svc.subscribe(user_id, "Action")
        subs = await notif_svc.get_subscriptions(user_id)
        assert any(s["genre"] == "Action" for s in subs)

        # ── 5. Find a media item to review ────────────────────────────
        media_list = await media_svc.get_media(genre="Action", page_size=5)
        assert len(media_list["items"]) > 0
        media_item = media_list["items"][0]

        # ── 6. Create a review (also tests ReviewFactory + trigger) ───
        review = await review_svc.create_review(
            user_id=user_id,
            media_id=media_item["id"],
            rating=5,
            vote="like",
            body="Absolutely fantastic!",
        )
        assert review["rating"] == 5

        # ── 7. Verify MV was refreshed by trigger ─────────────────────
        conn = await db.get_connection()
        cursor = await conn.execute(
            "SELECT * FROM media_trending_mv WHERE media_id = ?",
            (media_item["id"],),
        )
        mv = await cursor.fetchone()
        assert mv is not None
        mv = dict(mv)
        assert mv["review_count"] == 1
        assert mv["avg_rating"] == 5.0
        assert mv["trend_score"] > 0

        # ── 8. review list → should have 1 review ─────────────────────
        result = await review_svc.get_reviews(page=1)
        assert result["total"] == 1

        # ── 9. review list --mine ──────────────────────────────────────
        mine = await review_svc.get_reviews(user_id=user_id)
        assert mine["total"] == 1

        # ── 10. Filter by genre ───────────────────────────────────────
        by_genre = await review_svc.get_reviews(genre="Action")
        assert by_genre["total"] >= 1

        # ── 11. Sort by rating desc ───────────────────────────────────
        sorted_r = await review_svc.get_reviews(sort_field="rating", sort_order="desc")
        assert len(sorted_r["reviews"]) >= 1

        # ── 12. review show ───────────────────────────────────────────
        detail = await review_svc.get_review(review["id"])
        assert detail["body"] == "Absolutely fantastic!"

        # ── 13. Trending now has data ─────────────────────────────────
        trending2 = await media_svc.get_trending()
        assert len(trending2) >= 1
        titles = [t["title"] for t in trending2]
        assert media_item["title"] in titles

        # ── 14. Recommendations ───────────────────────────────────────
        # User reviewed one Action item; the auto-subscribe trigger should
        # have subscribed them to Action, so recs may include others.
        recs = await rec_svc.get_recommendations(user_id)
        # recs is a list (may be empty if all Action media already reviewed)
        assert isinstance(recs, list)

        # ── 15. Register second user and create a second review ───────
        # This tests notification trigger: testuser is subscribed to Action,
        # so reviewer2's Action review should notify testuser.
        user_svc2 = svcs["user"]
        # We need a fresh UserService for user2, but we share the same
        # service object. We'll logout first, then register user2.
        await user_svc.logout()
        assert user_svc.is_authenticated is False

        user2 = await user_svc.register("reviewer2", "AnotherPass456!")
        user2_id = user_svc.current_user_id

        # reviewer2 reviews a different Action media
        if len(media_list["items"]) > 1:
            media2 = media_list["items"][1]
            await review_svc.create_review(
                user_id=user2_id,
                media_id=media2["id"],
                rating=4,
                vote="like",
                body="Pretty good!",
            )

            # ── 16. Check testuser has notification ───────────────────
            notifs = await notif_svc.get_notifications(user_id)
            assert notifs["total_unread"] >= 1

        # ── 17. Export reviews ────────────────────────────────────────
        with tempfile.TemporaryDirectory() as tmpdir:
            # Export as JSON
            json_path = os.path.join(tmpdir, "reviews.json")
            result = await export_svc.export_reviews(
                user_id=user2_id, fmt="json", output_path=json_path,
            )
            assert result["count"] >= 1
            with open(json_path) as f:
                data = json.load(f)
            assert isinstance(data, list)
            assert len(data) >= 1

            # Export as CSV
            csv_path = os.path.join(tmpdir, "reviews.csv")
            result_csv = await export_svc.export_reviews(
                user_id=user2_id, fmt="csv", output_path=csv_path,
            )
            assert result_csv["count"] >= 1

        # ── 18. Bulk import (create import file first) ────────────────
        with tempfile.TemporaryDirectory() as tmpdir:
            import_path = os.path.join(tmpdir, "import.json")
            # Find a media item user2 hasn't reviewed
            all_media = await media_svc.get_media(page_size=60)
            user2_reviews = await review_svc.get_reviews(user_id=user2_id, page_size=100)
            reviewed_ids = {r["media_id"] for r in user2_reviews["reviews"]}
            unrevieweds = [m for m in all_media["items"] if m["id"] not in reviewed_ids]

            if unrevieweds:
                target = unrevieweds[0]
                import_data = [
                    {
                        "media_title": target["title"],
                        "rating": 3,
                        "vote": "dislike",
                        "body": "Imported review",
                    }
                ]
                with open(import_path, "w") as f:
                    json.dump(import_data, f)

                import_result = await review_svc.bulk_import(user2_id, import_path)
                assert import_result["success"] >= 1

        # ── 19. Statistics ────────────────────────────────────────────
        stats = await review_svc.get_statistics(user2_id)
        assert stats["total"] >= 1

        # ── 20. Logout → read commands still work ─────────────────────
        await user_svc.logout()
        assert user_svc.is_authenticated is False

        trending3 = await media_svc.get_trending()
        assert len(trending3) >= 1  # Still works without auth

        reviews_all = await review_svc.get_reviews(page=1)
        assert reviews_all["total"] >= 2  # Both users' reviews

    async def test_duplicate_review_blocked(self, services):
        """Same user cannot review the same media twice."""
        from src.domain.exceptions import DuplicateEntityError

        svcs, _ = services
        user_svc = svcs["user"]
        review_svc = svcs["review"]
        media_svc = svcs["media"]

        user = await user_svc.register("duper", "StrongPass789!")
        uid = user_svc.current_user_id

        media = (await media_svc.get_media(page_size=1))["items"][0]

        await review_svc.create_review(uid, media["id"], 4, "like", "First")

        with pytest.raises(DuplicateEntityError):
            await review_svc.create_review(uid, media["id"], 5, "dislike", "Again")

        await user_svc.logout()

    async def test_auth_error_on_bad_credentials(self, services):
        """Login with wrong password raises AuthenticationError."""
        from src.domain.exceptions import AuthenticationError

        svcs, _ = services
        user_svc = svcs["user"]

        await user_svc.register("authtest", "ValidPass123!")
        await user_svc.logout()

        with pytest.raises(AuthenticationError):
            await user_svc.login("authtest", "wrongpassword")

    async def test_subscribe_invalid_genre(self, services):
        """Subscribing to invalid genre raises ValidationError."""
        from src.domain.exceptions import ValidationError

        svcs, _ = services
        user_svc = svcs["user"]
        notif_svc = svcs["notification"]

        await user_svc.register("subtest", "AnotherStrong1!")
        uid = user_svc.current_user_id

        with pytest.raises(ValidationError):
            await notif_svc.subscribe(uid, "NotAGenre")

        await user_svc.logout()
