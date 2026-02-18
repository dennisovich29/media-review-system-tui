"""Media seeder — seeds real movies, shows, and music into separate tables.

Idempotent: checks count before seeding to avoid duplicates on re-run.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from src.domain.interfaces.repositories import IMediaRepository
from src.shared.logger import get_logger

logger = get_logger("seeder")


def _uid() -> str:
    return str(uuid.uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Real seed data ────────────────────────────────────────────────────

MOVIES: list[dict[str, Any]] = [
    {"id": _uid(), "title": "The Shawshank Redemption", "genre": "Drama", "year": 1994, "director": "Frank Darabont", "created_at": _now()},
    {"id": _uid(), "title": "The Dark Knight", "genre": "Action", "year": 2008, "director": "Christopher Nolan", "created_at": _now()},
    {"id": _uid(), "title": "Inception", "genre": "Sci-Fi", "year": 2010, "director": "Christopher Nolan", "created_at": _now()},
    {"id": _uid(), "title": "Pulp Fiction", "genre": "Drama", "year": 1994, "director": "Quentin Tarantino", "created_at": _now()},
    {"id": _uid(), "title": "The Godfather", "genre": "Drama", "year": 1972, "director": "Francis Ford Coppola", "created_at": _now()},
    {"id": _uid(), "title": "Interstellar", "genre": "Sci-Fi", "year": 2014, "director": "Christopher Nolan", "created_at": _now()},
    {"id": _uid(), "title": "The Matrix", "genre": "Action", "year": 1999, "director": "Wachowskis", "created_at": _now()},
    {"id": _uid(), "title": "Forrest Gump", "genre": "Comedy", "year": 1994, "director": "Robert Zemeckis", "created_at": _now()},
    {"id": _uid(), "title": "Fight Club", "genre": "Thriller", "year": 1999, "director": "David Fincher", "created_at": _now()},
    {"id": _uid(), "title": "The Conjuring", "genre": "Horror", "year": 2013, "director": "James Wan", "created_at": _now()},
    {"id": _uid(), "title": "Titanic", "genre": "Romance", "year": 1997, "director": "James Cameron", "created_at": _now()},
    {"id": _uid(), "title": "Planet Earth", "genre": "Documentary", "year": 2006, "director": "Alastair Fothergill", "created_at": _now()},
    {"id": _uid(), "title": "Avengers: Endgame", "genre": "Action", "year": 2019, "director": "Russo Brothers", "created_at": _now()},
    {"id": _uid(), "title": "Parasite", "genre": "Thriller", "year": 2019, "director": "Bong Joon-ho", "created_at": _now()},
    {"id": _uid(), "title": "The Notebook", "genre": "Romance", "year": 2004, "director": "Nick Cassavetes", "created_at": _now()},
]

SHOWS: list[dict[str, Any]] = [
    {"id": _uid(), "title": "Breaking Bad", "genre": "Drama", "seasons": 5, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Stranger Things", "genre": "Sci-Fi", "seasons": 4, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Game of Thrones", "genre": "Drama", "seasons": 8, "platform": "HBO Max", "created_at": _now()},
    {"id": _uid(), "title": "The Office", "genre": "Comedy", "seasons": 9, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Friends", "genre": "Comedy", "seasons": 10, "platform": "HBO Max", "created_at": _now()},
    {"id": _uid(), "title": "Money Heist", "genre": "Thriller", "seasons": 5, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "The Mandalorian", "genre": "Action", "seasons": 3, "platform": "Disney+", "created_at": _now()},
    {"id": _uid(), "title": "Wednesday", "genre": "Horror", "seasons": 1, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "The Crown", "genre": "Drama", "seasons": 6, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Our Planet", "genre": "Documentary", "seasons": 2, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Squid Game", "genre": "Thriller", "seasons": 2, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "The Boys", "genre": "Action", "seasons": 4, "platform": "Amazon Prime", "created_at": _now()},
    {"id": _uid(), "title": "Bridgerton", "genre": "Romance", "seasons": 3, "platform": "Netflix", "created_at": _now()},
    {"id": _uid(), "title": "Loki", "genre": "Sci-Fi", "seasons": 2, "platform": "Disney+", "created_at": _now()},
    {"id": _uid(), "title": "Black Mirror", "genre": "Sci-Fi", "seasons": 6, "platform": "Netflix", "created_at": _now()},
]

MUSIC: list[dict[str, Any]] = [
    {"id": _uid(), "title": "Bohemian Rhapsody", "genre": "Rock", "artist": "Queen", "album": "A Night at the Opera", "created_at": _now()},
    {"id": _uid(), "title": "Blinding Lights", "genre": "Pop", "artist": "The Weeknd", "album": "After Hours", "created_at": _now()},
    {"id": _uid(), "title": "Lose Yourself", "genre": "Hip-Hop", "artist": "Eminem", "album": "8 Mile Soundtrack", "created_at": _now()},
    {"id": _uid(), "title": "Shape of You", "genre": "Pop", "artist": "Ed Sheeran", "album": "Divide", "created_at": _now()},
    {"id": _uid(), "title": "Stairway to Heaven", "genre": "Rock", "artist": "Led Zeppelin", "album": "Led Zeppelin IV", "created_at": _now()},
    {"id": _uid(), "title": "Take Five", "genre": "Jazz", "artist": "Dave Brubeck", "album": "Time Out", "created_at": _now()},
    {"id": _uid(), "title": "Strobe", "genre": "Electronic", "artist": "Deadmau5", "album": "For Lack of a Better Name", "created_at": _now()},
    {"id": _uid(), "title": "Clair de Lune", "genre": "Classical", "artist": "Claude Debussy", "album": "Suite Bergamasque", "created_at": _now()},
    {"id": _uid(), "title": "Billie Jean", "genre": "Pop", "artist": "Michael Jackson", "album": "Thriller", "created_at": _now()},
    {"id": _uid(), "title": "Smells Like Teen Spirit", "genre": "Rock", "artist": "Nirvana", "album": "Nevermind", "created_at": _now()},
    {"id": _uid(), "title": "HUMBLE.", "genre": "Hip-Hop", "artist": "Kendrick Lamar", "album": "DAMN.", "created_at": _now()},
    {"id": _uid(), "title": "Get Lucky", "genre": "Electronic", "artist": "Daft Punk", "album": "Random Access Memories", "created_at": _now()},
    {"id": _uid(), "title": "So What", "genre": "Jazz", "artist": "Miles Davis", "album": "Kind of Blue", "created_at": _now()},
    {"id": _uid(), "title": "Someone Like You", "genre": "Pop", "artist": "Adele", "album": "21", "created_at": _now()},
    {"id": _uid(), "title": "Hotel California", "genre": "Rock", "artist": "Eagles", "album": "Hotel California", "created_at": _now()},
]


async def seed_media(repository: IMediaRepository) -> int:
    """Seed the database with real media data if empty.

    Returns:
        Number of media items seeded (0 if already populated).
    """
    existing = await repository.count()
    if existing > 0:
        logger.info("Database already has %d media items — skipping seed.", existing)
        return 0

    count = await repository.seed_bulk(MOVIES, SHOWS, MUSIC)
    logger.info("Seeded %d media items.", count)
    return count
