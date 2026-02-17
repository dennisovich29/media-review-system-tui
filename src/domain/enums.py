"""Domain enums — MediaType, Genre, VoteType, SortField, SortOrder."""

from enum import Enum


class MediaType(str, Enum):
    """Types of media that can be reviewed."""

    MOVIE = "movie"
    WEB_SHOW = "web_show"
    SONG = "song"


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


class VoteType(str, Enum):
    """Like or dislike vote on a media item, submitted as part of a review."""

    LIKE = "like"
    DISLIKE = "dislike"


class SortField(str, Enum):
    """Fields by which reviews can be sorted."""

    RATING = "rating"
    DATE = "date"


class SortOrder(str, Enum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"
