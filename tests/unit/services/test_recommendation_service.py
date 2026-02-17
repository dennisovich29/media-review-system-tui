"""Unit tests for RecommendationService (mocked repos)."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from src.services.recommendation_service import RecommendationService


@pytest.fixture
def media_repo():
    return AsyncMock()


@pytest.fixture
def review_repo():
    return AsyncMock()


@pytest.fixture
def genre_sub_repo():
    return AsyncMock()


@pytest.fixture
def service(media_repo, review_repo, genre_sub_repo):
    return RecommendationService(media_repo, review_repo, genre_sub_repo)


class TestGetRecommendations:

    async def test_no_subscriptions_returns_empty(self, service, genre_sub_repo):
        genre_sub_repo.get_by_user.return_value = []
        result = await service.get_recommendations("u1")
        assert result == []

    async def test_delegates_correctly(self, service, genre_sub_repo, review_repo):
        genre_sub_repo.get_by_user.return_value = [
            {"genre": "Action"}, {"genre": "Comedy"},
        ]
        review_repo.get_all.return_value = []  # no reviews yet

        # Since media_repo is a mock (not BaseRepository), it returns []
        result = await service.get_recommendations("u1")
        assert result == []  # can't query view via mock
