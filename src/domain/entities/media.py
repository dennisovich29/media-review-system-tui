"""Media entities — BaseMedia (ABC), Movie, WebShow, Song."""

from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field

from src.domain.entities.base_entity import BaseEntity
from src.domain.enums import MediaType


@dataclass
class BaseMedia(BaseEntity, ABC):
    """Abstract base for all reviewable media items.

    Attributes:
        title: The media title (required).
        media_type: One of movie, web_show, song.
        genre: Single main genre string (required).
    """

    title: str = ""
    media_type: str = ""
    genre: str = ""

    def __post_init__(self) -> None:
        if not self.title:
            raise ValueError("Media title is required.")
        if not self.genre:
            raise ValueError("Media genre is required.")


@dataclass
class Movie(BaseMedia):
    """A reviewable movie.

    Attributes:
        year: Release year (optional).
        director: Director name (optional).
    """

    year: int | None = None
    director: str | None = None

    def __post_init__(self) -> None:
        self.media_type = MediaType.MOVIE.value
        super().__post_init__()


@dataclass
class WebShow(BaseMedia):
    """A reviewable web show / TV series.

    Attributes:
        seasons: Number of seasons (optional).
        platform: Streaming platform name (optional).
    """

    seasons: int | None = None
    platform: str | None = None

    def __post_init__(self) -> None:
        self.media_type = MediaType.WEB_SHOW.value
        super().__post_init__()


@dataclass
class Song(BaseMedia):
    """A reviewable song.

    Attributes:
        artist: Performing artist (optional).
        album: Album name (optional).
    """

    artist: str | None = None
    album: str | None = None

    def __post_init__(self) -> None:
        self.media_type = MediaType.SONG.value
        super().__post_init__()
