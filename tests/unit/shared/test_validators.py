"""Unit tests for shared validators."""

import pytest

from src.shared.validators import (
    validate_genre,
    validate_page,
    validate_rating,
    validate_required,
    validate_text,
    validate_vote,
)


class TestValidateRating:
    @pytest.mark.parametrize("val", [1, 2, 3, 4, 5])
    def test_valid(self, val: int) -> None:
        assert validate_rating(val) == val

    @pytest.mark.parametrize("val", [0, 6, -1, 100])
    def test_invalid(self, val: int) -> None:
        with pytest.raises(ValueError):
            validate_rating(val)

    def test_non_int(self) -> None:
        with pytest.raises(ValueError):
            validate_rating(3.5)  # type: ignore[arg-type]


class TestValidateVote:
    def test_like(self) -> None:
        assert validate_vote("like") == "like"

    def test_dislike(self) -> None:
        assert validate_vote("dislike") == "dislike"

    def test_invalid(self) -> None:
        with pytest.raises(ValueError):
            validate_vote("neutral")


class TestValidateText:
    def test_valid(self) -> None:
        assert validate_text("Hello") == "Hello"

    def test_empty(self) -> None:
        with pytest.raises(ValueError):
            validate_text("")

    def test_whitespace(self) -> None:
        with pytest.raises(ValueError):
            validate_text("   ")

    def test_too_long(self) -> None:
        with pytest.raises(ValueError):
            validate_text("x" * 3000, max_length=2000)


class TestValidateRequired:
    def test_valid(self) -> None:
        assert validate_required("value") == "value"

    def test_none(self) -> None:
        with pytest.raises(ValueError):
            validate_required(None)

    def test_empty(self) -> None:
        with pytest.raises(ValueError):
            validate_required("")


class TestValidateGenre:
    def test_valid(self) -> None:
        assert validate_genre("Action") == "Action"

    def test_invalid(self) -> None:
        with pytest.raises(ValueError):
            validate_genre("reggae")


class TestValidatePage:
    def test_valid(self) -> None:
        assert validate_page(1) == 1

    def test_zero(self) -> None:
        with pytest.raises(ValueError):
            validate_page(0)

    def test_negative(self) -> None:
        with pytest.raises(ValueError):
            validate_page(-1)
