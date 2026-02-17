"""Unit tests for shared formatters."""

import pytest

from src.shared.formatters import (
    format_count,
    format_date,
    format_rating,
    format_table,
    format_vote,
    section_header,
)


class TestFormatDate:
    def test_iso_date(self) -> None:
        assert format_date("2024-01-15T10:30:00+00:00") == "2024-01-15"

    def test_with_time(self) -> None:
        result = format_date("2024-01-15T10:30:00+00:00", include_time=True)
        assert "10:30" in result

    def test_none(self) -> None:
        assert format_date(None) == "—"

    def test_empty(self) -> None:
        assert format_date("") == "—"


class TestFormatRating:
    def test_3_of_5(self) -> None:
        result = format_rating(3)
        assert "★★★" in result
        assert "☆☆" in result

    def test_5_of_5(self) -> None:
        result = format_rating(5)
        assert "☆" not in result


class TestFormatVote:
    def test_like(self) -> None:
        assert "👍" in format_vote("like")

    def test_dislike(self) -> None:
        assert "👎" in format_vote("dislike")


class TestFormatTable:
    def test_basic_table(self) -> None:
        result = format_table(
            headers=["Name", "Age"],
            rows=[["Alice", "30"], ["Bob", "25"]],
        )
        assert "Name" in result
        assert "Alice" in result
        assert "Bob" in result

    def test_empty_headers(self) -> None:
        assert format_table(headers=[], rows=[]) == ""


class TestFormatCount:
    def test_singular(self) -> None:
        assert format_count(1, "review") == "1 review"

    def test_plural(self) -> None:
        assert format_count(3, "review") == "3 reviews"


class TestSectionHeader:
    def test_contains_title(self) -> None:
        result = section_header("Trending")
        assert "Trending" in result
