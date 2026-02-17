"""Faker-based media seeder — seeds 20 movies, 20 web shows, 20 songs on first DB creation.

Idempotent: checks media count before seeding to avoid duplicates on re-run.
Uses MediaFactory for entity creation.
"""

from __future__ import annotations

import random
from typing import Any

from faker import Faker

from src.domain.enums import Genre, MediaType
from src.domain.interfaces.repositories import IMediaRepository
from src.factories.media_factory import MediaFactory
from src.shared.constants import SEED_COUNT_PER_TYPE
from src.shared.logger import get_logger

logger = get_logger("seeder")

# Genre pools per media type
_MOVIE_GENRES = [
    Genre.ACTION, Genre.COMEDY, Genre.DRAMA, Genre.HORROR,
    Genre.SCI_FI, Genre.THRILLER, Genre.ROMANCE, Genre.DOCUMENTARY,
]
_SHOW_GENRES = [
    Genre.ACTION, Genre.COMEDY, Genre.DRAMA, Genre.HORROR,
    Genre.SCI_FI, Genre.THRILLER, Genre.ROMANCE, Genre.DOCUMENTARY,
]
_SONG_GENRES = [
    Genre.POP, Genre.ROCK, Genre.HIP_HOP, Genre.JAZZ,
    Genre.ELECTRONIC, Genre.CLASSICAL,
]

_PLATFORMS = ["Netflix", "Amazon Prime", "Disney+", "Hulu", "HBO Max", "Apple TV+"]

fake = Faker()
Faker.seed(42)
random.seed(42)

factory = MediaFactory()


def _generate_movies(count: int) -> list[dict[str, Any]]:
    """Generate seed data dicts for Movie entities."""
    items: list[dict[str, Any]] = []
    for _ in range(count):
        movie = factory.create(
            MediaType.MOVIE.value,
            title=fake.catch_phrase(),
            genre=random.choice(_MOVIE_GENRES).value,
            year=random.randint(1980, 2025),
            director=fake.name(),
        )
        items.append({
            "id": movie.id,
            "title": movie.title,
            "media_type": movie.media_type,
            "genre": movie.genre,
            "year": movie.year,
            "director": movie.director,
            "created_at": movie.created_at,
        })
    return items


def _generate_web_shows(count: int) -> list[dict[str, Any]]:
    """Generate seed data dicts for WebShow entities."""
    items: list[dict[str, Any]] = []
    for _ in range(count):
        show = factory.create(
            MediaType.WEB_SHOW.value,
            title=fake.bs().title(),
            genre=random.choice(_SHOW_GENRES).value,
            seasons=random.randint(1, 10),
            platform=random.choice(_PLATFORMS),
        )
        items.append({
            "id": show.id,
            "title": show.title,
            "media_type": show.media_type,
            "genre": show.genre,
            "seasons": show.seasons,
            "platform": show.platform,
            "created_at": show.created_at,
        })
    return items


def _generate_songs(count: int) -> list[dict[str, Any]]:
    """Generate seed data dicts for Song entities."""
    items: list[dict[str, Any]] = []
    for _ in range(count):
        song = factory.create(
            MediaType.SONG.value,
            title=fake.sentence(nb_words=3).rstrip("."),
            genre=random.choice(_SONG_GENRES).value,
            artist=fake.name(),
            album=fake.catch_phrase(),
        )
        items.append({
            "id": song.id,
            "title": song.title,
            "media_type": song.media_type,
            "genre": song.genre,
            "artist": song.artist,
            "album": song.album,
            "created_at": song.created_at,
        })
    return items


async def seed_media(repository: IMediaRepository) -> int:
    """Seed the database with Faker-generated media if empty.

    Args:
        repository: An ``IMediaRepository`` implementation.

    Returns:
        Number of media items seeded (0 if already populated).
    """
    existing = await repository.count()
    if existing > 0:
        logger.info("Database already has %d media items — skipping seed.", existing)
        return 0

    all_items: list[dict[str, Any]] = []
    all_items.extend(_generate_movies(SEED_COUNT_PER_TYPE))
    all_items.extend(_generate_web_shows(SEED_COUNT_PER_TYPE))
    all_items.extend(_generate_songs(SEED_COUNT_PER_TYPE))

    count = await repository.seed_bulk(all_items)
    logger.info("Seeded %d media items (%d per type).", count, SEED_COUNT_PER_TYPE)
    return count
