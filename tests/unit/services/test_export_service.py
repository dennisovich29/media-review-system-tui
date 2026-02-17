"""Unit tests for ExportService (mocked repo)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from src.domain.exceptions import ValidationError
from src.services.export_service import ExportService


@pytest.fixture
def review_repo():
    return AsyncMock()


@pytest.fixture
def service(review_repo):
    return ExportService(review_repo)


class TestExportReviews:

    async def test_export_json(self, service, review_repo, tmp_path):
        review_repo.get_by_user.return_value = [
            {"id": "r1", "rating": 4, "media_title": "Film"},
        ]
        output = tmp_path / "out.json"
        result = await service.export_reviews("u1", "json", str(output))

        assert result["count"] == 1
        assert result["format"] == "json"
        data = json.loads(output.read_text())
        assert len(data) == 1

    async def test_export_csv(self, service, review_repo, tmp_path):
        review_repo.get_by_user.return_value = [
            {"id": "r1", "rating": 4, "media_title": "Film"},
        ]
        output = tmp_path / "out.csv"
        result = await service.export_reviews("u1", "csv", str(output))

        assert result["count"] == 1
        assert result["format"] == "csv"
        lines = output.read_text().strip().split("\n")
        assert len(lines) == 2  # header + 1 row

    async def test_export_empty(self, service, review_repo, tmp_path):
        review_repo.get_by_user.return_value = []
        output = tmp_path / "empty.json"
        result = await service.export_reviews("u1", "json", str(output))
        assert result["count"] == 0
        assert "message" in result

    async def test_export_invalid_format(self, service, review_repo):
        with pytest.raises(ValidationError, match="Unsupported format"):
            await service.export_reviews("u1", "xml", "out.xml")
