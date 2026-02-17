"""Unit tests for domain entities and value objects."""

import uuid

import pytest

from src.domain.entities.base_entity import BaseEntity
from src.domain.entities.genre_subscription import GenreSubscription
from src.domain.entities.media import BaseMedia, Movie, Song, WebShow
from src.domain.entities.notification import Notification
from src.domain.entities.review import Review
from src.domain.entities.user import User
from src.domain.enums import MediaType
from src.domain.value_objects import Rating, TextContent


# ── BaseEntity ───────────────────────────────────────────────────────────


class TestBaseEntity:
    def test_auto_generates_uuid(self) -> None:
        entity = BaseEntity()
        uuid.UUID(entity.id)  # Should not raise

    def test_auto_generates_created_at(self) -> None:
        entity = BaseEntity()
        assert entity.created_at is not None
        assert "T" in entity.created_at  # ISO format

    def test_updated_at_defaults_none(self) -> None:
        entity = BaseEntity()
        assert entity.updated_at is None

    def test_accepts_explicit_id(self) -> None:
        entity = BaseEntity(id="custom-id")
        assert entity.id == "custom-id"


# ── Media Entities ───────────────────────────────────────────────────────


class TestMovie:
    def test_sets_media_type(self) -> None:
        movie = Movie(title="Inception", genre="action")
        assert movie.media_type == MediaType.MOVIE.value

    def test_optional_fields(self) -> None:
        movie = Movie(title="Inception", genre="action", year=2010, director="Nolan")
        assert movie.year == 2010
        assert movie.director == "Nolan"

    def test_title_required(self) -> None:
        with pytest.raises(ValueError, match="title"):
            Movie(title="", genre="action")

    def test_genre_required(self) -> None:
        with pytest.raises(ValueError, match="genre"):
            Movie(title="Inception", genre="")


class TestWebShow:
    def test_sets_media_type(self) -> None:
        show = WebShow(title="Breaking Bad", genre="drama")
        assert show.media_type == MediaType.WEB_SHOW.value

    def test_optional_fields(self) -> None:
        show = WebShow(title="Breaking Bad", genre="drama", seasons=5, platform="Netflix")
        assert show.seasons == 5
        assert show.platform == "Netflix"


class TestSong:
    def test_sets_media_type(self) -> None:
        song = Song(title="Bohemian Rhapsody", genre="rock")
        assert song.media_type == MediaType.SONG.value

    def test_optional_fields(self) -> None:
        song = Song(title="Bohemian Rhapsody", genre="rock", artist="Queen", album="Night at the Opera")
        assert song.artist == "Queen"
        assert song.album == "Night at the Opera"


class TestBaseMediaIsAbstract:
    def test_is_abstract_base_class(self) -> None:
        from abc import ABC
        assert issubclass(BaseMedia, ABC)

    def test_subclasses_are_concrete(self) -> None:
        assert issubclass(Movie, BaseMedia)
        assert issubclass(WebShow, BaseMedia)
        assert issubclass(Song, BaseMedia)


# ── Review Entity ────────────────────────────────────────────────────────


class TestReview:
    def test_valid_review(self) -> None:
        review = Review(
            user_id="u1", media_id="m1", rating=4, vote="like", body="Great movie!"
        )
        assert review.rating == 4
        assert review.vote == "like"

    def test_rating_out_of_range(self) -> None:
        with pytest.raises(ValueError, match="[Rr]ating"):
            Review(user_id="u1", media_id="m1", rating=0, vote="like", body="text")

    def test_rating_too_high(self) -> None:
        with pytest.raises(ValueError, match="[Rr]ating"):
            Review(user_id="u1", media_id="m1", rating=6, vote="like", body="text")

    def test_invalid_vote(self) -> None:
        with pytest.raises(ValueError, match="[Vv]ote"):
            Review(user_id="u1", media_id="m1", rating=3, vote="neutral", body="text")

    def test_empty_body(self) -> None:
        with pytest.raises(ValueError, match="[Bb]ody"):
            Review(user_id="u1", media_id="m1", rating=3, vote="like", body="")

    def test_user_id_required(self) -> None:
        with pytest.raises(ValueError, match="user_id"):
            Review(user_id="", media_id="m1", rating=3, vote="like", body="text")

    def test_media_id_required(self) -> None:
        with pytest.raises(ValueError, match="media_id"):
            Review(user_id="u1", media_id="", rating=3, vote="like", body="text")


# ── User Entity ──────────────────────────────────────────────────────────


class TestUser:
    def test_valid_user(self) -> None:
        user = User(username="alice", password_hash="$2b$12$hash")
        assert user.username == "alice"
        assert user.last_login is None

    def test_username_required(self) -> None:
        with pytest.raises(ValueError, match="[Uu]sername"):
            User(username="", password_hash="hash")

    def test_password_hash_required(self) -> None:
        with pytest.raises(ValueError, match="[Pp]assword"):
            User(username="alice", password_hash="")


# ── Notification Entity ──────────────────────────────────────────────────


class TestNotification:
    def test_defaults(self) -> None:
        n = Notification(user_id="u1")
        assert n.is_read is False
        assert n.event_type == "review_created"
        assert n.review_id is None


# ── GenreSubscription Entity ─────────────────────────────────────────────


class TestGenreSubscription:
    def test_creation(self) -> None:
        sub = GenreSubscription(user_id="u1", genre="action")
        assert sub.user_id == "u1"
        assert sub.genre == "action"


# ── Value Objects ────────────────────────────────────────────────────────


class TestRating:
    def test_valid(self) -> None:
        r = Rating.create(3)
        assert int(r) == 3

    def test_min(self) -> None:
        r = Rating.create(1)
        assert r.value == 1

    def test_max(self) -> None:
        r = Rating.create(5)
        assert r.value == 5

    def test_too_low(self) -> None:
        with pytest.raises(ValueError):
            Rating.create(0)

    def test_too_high(self) -> None:
        with pytest.raises(ValueError):
            Rating.create(6)

    def test_immutable(self) -> None:
        r = Rating(3)
        with pytest.raises(AttributeError):
            r.value = 4  # type: ignore[misc]


class TestTextContent:
    def test_valid(self) -> None:
        t = TextContent.create("Hello")
        assert str(t) == "Hello"

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError):
            TextContent.create("")

    def test_whitespace_only_raises(self) -> None:
        with pytest.raises(ValueError):
            TextContent.create("   ")

    def test_max_length(self) -> None:
        with pytest.raises(ValueError):
            TextContent.create("x" * 3000, max_length=2000)

    def test_immutable(self) -> None:
        t = TextContent("hi")
        with pytest.raises(AttributeError):
            t.value = "bye"  # type: ignore[misc]
