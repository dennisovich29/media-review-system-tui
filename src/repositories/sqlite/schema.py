"""SQLite DDL — tables, triggers, indexes.

All statements use ``IF NOT EXISTS`` for idempotency.
"""

from __future__ import annotations

import aiosqlite

from src.shared.logger import get_logger

logger = get_logger("schema")

# ─── Core Tables ────────────────────────────────────────────────────────

_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS movies (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    genre       TEXT NOT NULL,
    year        INTEGER,
    director    TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shows (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    genre       TEXT NOT NULL,
    seasons     INTEGER,
    platform    TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS music (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    genre       TEXT NOT NULL,
    artist      TEXT,
    album       TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    media_id    TEXT NOT NULL,
    media_type  TEXT NOT NULL CHECK(media_type IN ('movie','show','music')),
    rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS genre_subscriptions (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    genre       TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    UNIQUE(user_id, genre)
);

CREATE TABLE IF NOT EXISTS notifications (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    review_id   TEXT REFERENCES reviews(id),
    media_title TEXT NOT NULL,
    genre       TEXT NOT NULL,
    reviewer    TEXT NOT NULL,
    event_type  TEXT NOT NULL CHECK(event_type IN ('review_created')),
    is_read     INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS media_trending_mv (
    media_id       TEXT PRIMARY KEY,
    media_type     TEXT NOT NULL,
    genre          TEXT NOT NULL,
    title          TEXT NOT NULL,
    review_count   INTEGER NOT NULL DEFAULT 0,
    avg_rating     REAL NOT NULL DEFAULT 0.0,
    trend_score    REAL NOT NULL DEFAULT 0.0,
    last_refreshed TEXT NOT NULL
);
"""

# ─── View: union of all 3 media tables ───────────────────────────────────

_MEDIA_VIEW_SQL = """
CREATE VIEW IF NOT EXISTS media_all AS
SELECT id, title, 'movie' AS media_type, genre, year, director, NULL AS seasons, NULL AS platform, NULL AS artist, NULL AS album, created_at FROM movies
UNION ALL
SELECT id, title, 'show'  AS media_type, genre, NULL, NULL, seasons, platform, NULL, NULL, created_at FROM shows
UNION ALL
SELECT id, title, 'music' AS media_type, genre, NULL, NULL, NULL, NULL, artist, album, created_at FROM music;
"""

# ─── Triggers ────────────────────────────────────────────────────────────

_TRIGGERS_SQL = """
CREATE TRIGGER IF NOT EXISTS trg_review_auto_subscribe
AFTER INSERT ON reviews
BEGIN
    INSERT OR IGNORE INTO genre_subscriptions (id, user_id, genre, created_at)
    SELECT
        lower(hex(randomblob(16))),
        NEW.user_id,
        m.genre,
        datetime('now')
    FROM media_all m
    WHERE m.id = NEW.media_id;
END;

CREATE TRIGGER IF NOT EXISTS trg_mv_review_insert
AFTER INSERT ON reviews
BEGIN
    INSERT INTO media_trending_mv (media_id, media_type, genre, title, review_count, avg_rating, trend_score, last_refreshed)
    SELECT
        m.id, m.media_type, m.genre, m.title,
        (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id) AS rc,
        (SELECT COALESCE(AVG(r.rating), 0) FROM reviews r WHERE r.media_id = m.id) AS ar,
        (  (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id) * 0.4
         + (SELECT COALESCE(AVG(r.rating), 0) FROM reviews r WHERE r.media_id = m.id) * 0.6
        ),
        datetime('now')
    FROM media_all m WHERE m.id = NEW.media_id
    ON CONFLICT(media_id) DO UPDATE SET
        review_count   = excluded.review_count,
        avg_rating     = excluded.avg_rating,
        trend_score    = (excluded.review_count * 0.4) + (excluded.avg_rating * 0.6),
        last_refreshed = excluded.last_refreshed;
END;
"""

# ─── Indexes ─────────────────────────────────────────────────────────────

_INDEXES_SQL = """
CREATE INDEX IF NOT EXISTS idx_reviews_user      ON reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_reviews_media     ON reviews(media_id);
CREATE INDEX IF NOT EXISTS idx_reviews_rating    ON reviews(rating);
CREATE INDEX IF NOT EXISTS idx_reviews_date      ON reviews(created_at);
CREATE INDEX IF NOT EXISTS idx_movies_genre      ON movies(genre);
CREATE INDEX IF NOT EXISTS idx_shows_genre       ON shows(genre);
CREATE INDEX IF NOT EXISTS idx_music_genre       ON music(genre);
CREATE INDEX IF NOT EXISTS idx_genre_sub_user    ON genre_subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_genre_sub_genre   ON genre_subscriptions(genre);
CREATE INDEX IF NOT EXISTS idx_notif_user_read   ON notifications(user_id, is_read);
"""


async def create_tables(db: aiosqlite.Connection) -> None:
    """Execute all DDL statements — tables, views, triggers, indexes."""
    await db.executescript(_TABLES_SQL)
    await db.executescript(_MEDIA_VIEW_SQL)
    for trigger_sql in _split_triggers(_TRIGGERS_SQL):
        await db.execute(trigger_sql)
    await db.executescript(_INDEXES_SQL)
    await db.commit()
    logger.info("Tables, views, triggers, and indexes created.")


def _split_triggers(sql: str) -> list[str]:
    """Split a multi-trigger SQL string into individual CREATE TRIGGER statements."""
    triggers: list[str] = []
    current: list[str] = []
    for line in sql.strip().splitlines():
        stripped = line.strip()
        if stripped.upper().startswith("CREATE TRIGGER"):
            current = [line]
        elif stripped == "END;":
            current.append(line)
            triggers.append("\n".join(current))
            current = []
        elif current:
            current.append(line)
    return triggers
