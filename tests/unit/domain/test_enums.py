"""Unit tests for domain enums."""

import pytest

from src.domain.enums import Genre, MediaType, SortField, SortOrder, VoteType


class TestMediaType:
    def test_values(self) -> None:
        assert MediaType.MOVIE.value == "movie"
        assert MediaType.WEB_SHOW.value == "web_show"
        assert MediaType.SONG.value == "song"

    def test_member_count(self) -> None:
        assert len(MediaType) == 3

    def test_string_coercion(self) -> None:
        assert str(MediaType.MOVIE) == "MediaType.MOVIE"
        assert MediaType.MOVIE.value == "movie"


class TestGenre:
    def test_contains_expected_genres(self) -> None:
        expected = {
            "Action", "Comedy", "Drama", "Horror", "Sci-Fi",
            "Thriller", "Romance", "Documentary",
            "Pop", "Rock", "Hip-Hop", "Jazz", "Electronic", "Classical",
        }
        actual = {g.value for g in Genre}
        assert actual == expected

    def test_member_count(self) -> None:
        assert len(Genre) == 14


class TestVoteType:
    def test_values(self) -> None:
        assert VoteType.LIKE.value == "like"
        assert VoteType.DISLIKE.value == "dislike"

    def test_member_count(self) -> None:
        assert len(VoteType) == 2


class TestSortField:
    def test_values(self) -> None:
        assert SortField.RATING.value == "rating"
        assert SortField.DATE.value == "date"


class TestSortOrder:
    def test_values(self) -> None:
        assert SortOrder.ASC.value == "asc"
        assert SortOrder.DESC.value == "desc"


class TestEnumsAreStrings:
    """All enums inherit from str — can be compared directly to strings."""

    def test_media_type_is_str(self) -> None:
        assert isinstance(MediaType.MOVIE, str)

    def test_genre_is_str(self) -> None:
        assert isinstance(Genre.ACTION, str)

    def test_vote_type_is_str(self) -> None:
        assert isinstance(VoteType.LIKE, str)
