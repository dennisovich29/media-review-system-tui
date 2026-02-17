"""Unit tests for MediaFactory."""

import pytest

from src.domain.entities.media import Movie, Song, WebShow
from src.domain.enums import MediaType
from src.domain.exceptions import FactoryError
from src.factories.media_factory import MediaFactory


class TestMediaFactory:
    def test_create_movie(self, media_factory: MediaFactory) -> None:
        movie = media_factory.create(MediaType.MOVIE.value, title="Inception", genre="action")
        assert isinstance(movie, Movie)
        assert movie.title == "Inception"
        assert movie.media_type == "movie"

    def test_create_web_show(self, media_factory: MediaFactory) -> None:
        show = media_factory.create(MediaType.WEB_SHOW.value, title="BB", genre="drama")
        assert isinstance(show, WebShow)

    def test_create_song(self, media_factory: MediaFactory) -> None:
        song = media_factory.create(MediaType.SONG.value, title="Hey Jude", genre="rock")
        assert isinstance(song, Song)

    def test_unknown_type_raises(self, media_factory: MediaFactory) -> None:
        with pytest.raises(FactoryError, match="Unknown media type"):
            media_factory.create("podcast", title="Test", genre="drama")

    def test_registered_types(self, media_factory: MediaFactory) -> None:
        types = media_factory.registered_types
        assert "movie" in types
        assert "web_show" in types
        assert "song" in types

    def test_register_new_type(self, media_factory: MediaFactory) -> None:
        """Open-Closed: new type addable without modifying existing code."""

        class Podcast(Movie):
            pass

        media_factory.register("podcast", Podcast)
        item = media_factory.create("podcast", title="Tech Talk", genre="documentary")
        assert isinstance(item, Podcast)
