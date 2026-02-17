"""Unit tests for MediaService (mocked repo)."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from src.services.media_service import MediaService


@pytest.fixture
def media_repo():
    return AsyncMock()


@pytest.fixture
def service(media_repo):
    return MediaService(media_repo)


class TestGetMedia:

    async def test_returns_items_and_total(self, service, media_repo):
        media_repo.get_all.return_value = [{"id": "m1"}, {"id": "m2"}]
        media_repo.count.return_value = 2

        result = await service.get_media(page=1, page_size=10)
        assert len(result["items"]) == 2
        assert result["total"] == 2

    async def test_with_filters(self, service, media_repo):
        media_repo.get_all.return_value = [{"id": "m1"}]
        media_repo.count.return_value = 1

        result = await service.get_media(media_type="movie", genre="Action")
        media_repo.get_all.assert_called_once_with(
            media_type="movie", genre="Action", page=1, page_size=10,
        )


class TestSearch:

    async def test_search_delegates(self, service, media_repo):
        media_repo.search_by_keyword.return_value = [{"id": "m1", "title": "Dark Knight"}]

        result = await service.search("Dark")
        assert result["keyword"] == "Dark"
        assert len(result["items"]) == 1


class TestGetMediaById:

    async def test_returns_media(self, service, media_repo):
        media_repo.get_by_id.return_value = {"id": "m1", "title": "Film"}
        result = await service.get_media_by_id("m1")
        assert result["title"] == "Film"

    async def test_returns_none_if_missing(self, service, media_repo):
        media_repo.get_by_id.return_value = None
        assert await service.get_media_by_id("nope") is None
