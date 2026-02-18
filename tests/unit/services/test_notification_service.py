"""Unit tests for NotificationService (mocked repos) — Observer pattern."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from src.domain.exceptions import ValidationError
from src.services.notification_service import NotificationService


@pytest.fixture
def notif_repo():
    return AsyncMock()


@pytest.fixture
def genre_sub_repo():
    return AsyncMock()


@pytest.fixture
def user_repo():
    return AsyncMock()


@pytest.fixture
def service(notif_repo, genre_sub_repo, user_repo):
    return NotificationService(notif_repo, genre_sub_repo, user_repo)


class TestGetNotifications:

    async def test_returns_and_marks_read(self, service, notif_repo):
        notif_repo.get_unread_by_user.return_value = [
            {"id": "n1", "media_title": "Film"},
            {"id": "n2", "media_title": "Show"},
        ]
        notif_repo.count_unread.return_value = 2

        result = await service.get_notifications("u1")
        assert len(result["notifications"]) == 2
        notif_repo.mark_as_read.assert_called_once_with(["n1", "n2"])

    async def test_empty_notifications(self, service, notif_repo):
        notif_repo.get_unread_by_user.return_value = []
        notif_repo.count_unread.return_value = 0

        result = await service.get_notifications("u1")
        assert result["total_unread"] == 0
        notif_repo.mark_as_read.assert_not_called()


class TestSubscribe:

    async def test_subscribe_valid_genre(self, service, genre_sub_repo):
        genre_sub_repo.subscribe.return_value = {
            "id": "s1", "user_id": "u1", "genre": "Action",
        }
        result = await service.subscribe("u1", "Action")
        assert result["genre"] == "Action"

    async def test_subscribe_invalid_genre(self, service):
        with pytest.raises(ValidationError, match="Unknown genre"):
            await service.subscribe("u1", "InvalidGenre")


class TestUnsubscribe:

    async def test_unsubscribe_success(self, service, genre_sub_repo):
        genre_sub_repo.unsubscribe.return_value = True
        assert await service.unsubscribe("u1", "Action") is True

    async def test_unsubscribe_invalid_genre(self, service):
        with pytest.raises(ValidationError):
            await service.unsubscribe("u1", "FakeGenre")


class TestGetSubscriptions:

    async def test_returns_list(self, service, genre_sub_repo):
        genre_sub_repo.get_by_user.return_value = [
            {"genre": "Action"}, {"genre": "Comedy"},
        ]
        subs = await service.get_subscriptions("u1")
        assert len(subs) == 2


class TestOnReviewCreated:
    """Observer pattern: on_review_created creates notifications."""

    async def test_notifies_subscribers_excluding_author(
        self, service, genre_sub_repo, user_repo, notif_repo,
    ):
        genre_sub_repo.get_subscribers_by_genre.return_value = [
            {"user_id": "alice"},
            {"user_id": "bob"},  # bob is the author
        ]
        user_repo.get_by_id.return_value = {"username": "bob"}

        await service.on_review_created({
            "review_id": "r1",
            "user_id": "bob",
            "media_id": "m1",
            "media_title": "Action Hero",
            "media_genre": "Action",
            "reviewer": "bob",
        })

        # Only alice should be notified, not bob (the author)
        notif_repo.create.assert_called_once()
        call_args = notif_repo.create.call_args[0][0]
        assert call_args["user_id"] == "alice"
        assert call_args["media_title"] == "Action Hero"
        assert call_args["reviewer"] == "bob"

    async def test_no_notification_if_no_subscribers(
        self, service, genre_sub_repo, user_repo, notif_repo,
    ):
        genre_sub_repo.get_subscribers_by_genre.return_value = []
        user_repo.get_by_id.return_value = {"username": "bob"}

        await service.on_review_created({
            "review_id": "r1",
            "user_id": "bob",
            "media_id": "m1",
            "media_title": "Film",
            "media_genre": "Drama",
            "reviewer": "bob",
        })

        notif_repo.create.assert_not_called()
