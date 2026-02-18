"""Unit tests for ReviewService (mocked repo) — including Observer pattern."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError
from src.domain.interfaces.services import IReviewObserver
from src.services.review_service import ReviewService


@pytest.fixture
def review_repo():
    return AsyncMock()


@pytest.fixture
def media_repo():
    return AsyncMock()


@pytest.fixture
def service(review_repo, media_repo):
    return ReviewService(review_repo, media_repo)


class TestCreateReview:

    async def test_creates_review_successfully(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {
            "id": "r1", "user_id": "u1", "media_id": "m1",
            "rating": 4, "vote": "like", "body": "Great",
        }

        result = await service.create_review("u1", "m1", 4, "like", "Great")
        assert result["id"] == "r1"
        review_repo.create.assert_called_once()

    async def test_raises_not_found_if_media_missing(self, service, media_repo):
        media_repo.get_by_id.return_value = None

        with pytest.raises(EntityNotFoundError):
            await service.create_review("u1", "missing", 4, "like", "Good")

    async def test_raises_duplicate_on_skip(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {"__skipped__": True}

        with pytest.raises(DuplicateEntityError):
            await service.create_review("u1", "m1", 4, "like", "Again")


class TestObserverPattern:
    """ReviewService as Subject — notifies registered observers."""

    async def test_observer_called_on_create_review(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {
            "id": "r1", "user_id": "u1", "media_id": "m1",
            "rating": 4, "vote": "like", "body": "Great",
        }

        observer = AsyncMock(spec=IReviewObserver)
        service.register_observer(observer)

        await service.create_review("u1", "m1", 4, "like", "Great")

        observer.on_review_created.assert_called_once()
        event = observer.on_review_created.call_args[0][0]
        assert event["user_id"] == "u1"
        assert event["media_title"] == "Film"
        assert event["media_genre"] == "Action"

    async def test_multiple_observers_notified(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {
            "id": "r1", "user_id": "u1", "media_id": "m1",
            "rating": 4, "vote": "like", "body": "Great",
        }

        obs1 = AsyncMock(spec=IReviewObserver)
        obs2 = AsyncMock(spec=IReviewObserver)
        service.register_observer(obs1)
        service.register_observer(obs2)

        await service.create_review("u1", "m1", 4, "like", "Great")

        obs1.on_review_created.assert_called_once()
        obs2.on_review_created.assert_called_once()

    async def test_observer_not_called_on_duplicate(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {"__skipped__": True}

        observer = AsyncMock(spec=IReviewObserver)
        service.register_observer(observer)

        with pytest.raises(DuplicateEntityError):
            await service.create_review("u1", "m1", 4, "like", "Again")

        observer.on_review_created.assert_not_called()

    async def test_observer_error_does_not_break_flow(self, service, media_repo, review_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film", "genre": "Action"}
        review_repo.create.return_value = {
            "id": "r1", "user_id": "u1", "media_id": "m1",
            "rating": 4, "vote": "like", "body": "Great",
        }

        broken_observer = AsyncMock(spec=IReviewObserver)
        broken_observer.on_review_created.side_effect = RuntimeError("boom")
        service.register_observer(broken_observer)

        # Should NOT raise — observer errors are swallowed
        result = await service.create_review("u1", "m1", 4, "like", "Great")
        assert result["id"] == "r1"


class TestGetReviews:

    async def test_delegates_to_repo(self, service, review_repo):
        review_repo.get_all.return_value = [{"id": "r1"}]
        review_repo.count.return_value = 1

        result = await service.get_reviews(genre="Action", page=1)
        assert result["total"] == 1
        assert len(result["reviews"]) == 1


class TestGetStatistics:

    async def test_delegates_to_repo(self, service, review_repo):
        review_repo.get_statistics.return_value = {
            "total": 5, "avg_rating": 3.5, "streak": 2,
        }
        stats = await service.get_statistics("u1")
        assert stats["total"] == 5
