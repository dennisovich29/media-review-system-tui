"""Shared test fixtures."""

from __future__ import annotations

import pytest

from src.factories.media_factory import MediaFactory
from src.factories.review_factory import ReviewFactory


@pytest.fixture
def media_factory() -> MediaFactory:
    """Return a fresh MediaFactory instance."""
    return MediaFactory()


@pytest.fixture
def review_factory() -> ReviewFactory:
    """Return the ReviewFactory class (static methods)."""
    return ReviewFactory()
