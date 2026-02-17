"""Unit tests for ReviewService (mocked repo)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError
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
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film"}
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
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film"}
        review_repo.create.return_value = {"__skipped__": True}

        with pytest.raises(DuplicateEntityError):
            await service.create_review("u1", "m1", 4, "like", "Again")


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
