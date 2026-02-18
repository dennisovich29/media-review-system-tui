"""Domain enums — MediaType, Genre, SortField, SortOrder."""

from enum import Enum


class MediaType(str, Enum):
    """Types of media that can be reviewed."""

    MOVIE = "movie"
    SHOW = "show"
    MUSIC = "music"


class Genre(str, Enum):
    """Media genres supported by the system."""

    ACTION = "Action"
    COMEDY = "Comedy"
    DRAMA = "Drama"
    HORROR = "Horror"
    SCI_FI = "Sci-Fi"
    THRILLER = "Thriller"
    ROMANCE = "Romance"
    DOCUMENTARY = "Documentary"
    POP = "Pop"
    ROCK = "Rock"
    HIP_HOP = "Hip-Hop"
    JAZZ = "Jazz"
    ELECTRONIC = "Electronic"
    CLASSICAL = "Classical"


class SortField(str, Enum):
    """Fields by which reviews can be sorted."""

    RATING = "rating"
    DATE = "date"


class SortOrder(str, Enum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"
