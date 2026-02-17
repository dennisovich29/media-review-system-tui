"""Unit tests for ReviewFactory."""

import pytest

from src.domain.entities.review import Review
from src.domain.exceptions import ValidationError
from src.factories.review_factory import ReviewFactory


class TestReviewFactory:
    def test_create_valid(self) -> None:
        review = ReviewFactory.create(
            user_id="u1", media_id="m1", rating=4, vote="like", body="Great!"
        )
        assert isinstance(review, Review)
        assert review.rating == 4
        assert review.vote == "like"

    def test_invalid_rating(self) -> None:
        with pytest.raises(ValidationError, match="rating"):
            ReviewFactory.create(
                user_id="u1", media_id="m1", rating=0, vote="like", body="text"
            )

    def test_invalid_vote(self) -> None:
        with pytest.raises(ValidationError, match="vote"):
            ReviewFactory.create(
                user_id="u1", media_id="m1", rating=3, vote="meh", body="text"
            )

    def test_empty_body(self) -> None:
        with pytest.raises(ValidationError, match="body"):
            ReviewFactory.create(
                user_id="u1", media_id="m1", rating=3, vote="like", body=""
            )

    def test_missing_user_id(self) -> None:
        with pytest.raises(ValidationError, match="user_id"):
            ReviewFactory.create(
                user_id="", media_id="m1", rating=3, vote="like", body="text"
            )

    def test_missing_media_id(self) -> None:
        with pytest.raises(ValidationError, match="media_id"):
            ReviewFactory.create(
                user_id="u1", media_id="", rating=3, vote="like", body="text"
            )

    def test_body_too_long(self) -> None:
        with pytest.raises(ValidationError, match="body"):
            ReviewFactory.create(
                user_id="u1", media_id="m1", rating=3, vote="like", body="x" * 3000
            )

    def test_multiple_errors_joined(self) -> None:
        with pytest.raises(ValidationError) as exc_info:
            ReviewFactory.create(
                user_id="", media_id="", rating=0, vote="bad", body=""
            )
        msg = str(exc_info.value)
        assert "user_id" in msg
        assert "media_id" in msg
