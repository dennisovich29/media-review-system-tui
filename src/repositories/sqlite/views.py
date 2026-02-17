"""SQL VIEW definitions — vw_trending, vw_genre_rankings."""

from __future__ import annotations

import aiosqlite

from src.shared.logger import get_logger

logger = get_logger("views")

_VIEWS_SQL = """
CREATE VIEW IF NOT EXISTS vw_trending AS
SELECT
    mv.media_id,
    mv.title,
    mv.media_type,
    mv.genre,
    mv.review_count,
    mv.avg_rating,
    mv.total_likes,
    mv.total_dislikes,
    mv.trend_score
FROM media_trending_mv mv
ORDER BY mv.trend_score DESC;

CREATE VIEW IF NOT EXISTS vw_genre_rankings AS
SELECT
    mv.media_id,
    mv.title,
    mv.media_type,
    mv.genre,
    mv.review_count,
    mv.avg_rating,
    mv.total_likes,
    mv.total_dislikes,
    mv.trend_score,
    RANK() OVER (PARTITION BY mv.genre ORDER BY mv.trend_score DESC) AS genre_rank
FROM media_trending_mv mv
WHERE mv.review_count > 0;
"""


async def create_views(db: aiosqlite.Connection) -> None:
    """Create SQL VIEWs. Idempotent (``IF NOT EXISTS``)."""
    await db.executescript(_VIEWS_SQL)
    await db.commit()
    logger.info("Views created.")
