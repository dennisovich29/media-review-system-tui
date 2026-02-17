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
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    last_login    TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id  TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    pid         INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS media (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    media_type  TEXT NOT NULL CHECK(media_type IN ('movie','web_show','song')),
    genre       TEXT NOT NULL,
    year        INTEGER,
    director    TEXT,
    seasons     INTEGER,
    platform    TEXT,
    artist      TEXT,
    album       TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    media_id    TEXT NOT NULL REFERENCES media(id),
    rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    vote        TEXT NOT NULL CHECK(vote IN ('like','dislike')),
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    UNIQUE(user_id, media_id)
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
    media_id       TEXT PRIMARY KEY REFERENCES media(id),
    media_type     TEXT NOT NULL,
    genre          TEXT NOT NULL,
    title          TEXT NOT NULL,
    review_count   INTEGER NOT NULL DEFAULT 0,
    avg_rating     REAL NOT NULL DEFAULT 0.0,
    total_likes    INTEGER NOT NULL DEFAULT 0,
    total_dislikes INTEGER NOT NULL DEFAULT 0,
    trend_score    REAL NOT NULL DEFAULT 0.0,
    last_refreshed TEXT NOT NULL
);
"""

# ─── Triggers ────────────────────────────────────────────────────────────

_TRIGGERS_SQL = """
CREATE TRIGGER IF NOT EXISTS trg_review_notify_subscribers
AFTER INSERT ON reviews
BEGIN
    INSERT INTO notifications (id, user_id, review_id, media_title, genre, reviewer, event_type, is_read, created_at)
    SELECT
        lower(hex(randomblob(16))),
        gs.user_id,
        NEW.id,
        m.title,
        m.genre,
        u.username,
        'review_created',
        0,
        datetime('now')
    FROM genre_subscriptions gs
    JOIN media m ON m.id = NEW.media_id
    JOIN users u ON u.id = NEW.user_id
    WHERE gs.genre = m.genre
      AND gs.user_id != NEW.user_id;
END;

CREATE TRIGGER IF NOT EXISTS trg_review_auto_subscribe
AFTER INSERT ON reviews
BEGIN
    INSERT OR IGNORE INTO genre_subscriptions (id, user_id, genre, created_at)
    SELECT
        lower(hex(randomblob(16))),
        NEW.user_id,
        m.genre,
        datetime('now')
    FROM media m
    WHERE m.id = NEW.media_id;
END;

CREATE TRIGGER IF NOT EXISTS trg_mv_review_insert
AFTER INSERT ON reviews
BEGIN
    INSERT INTO media_trending_mv (media_id, media_type, genre, title, review_count, avg_rating, total_likes, total_dislikes, trend_score, last_refreshed)
    SELECT
        m.id, m.media_type, m.genre, m.title,
        (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id) AS rc,
        (SELECT COALESCE(AVG(r.rating), 0) FROM reviews r WHERE r.media_id = m.id) AS ar,
        (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id AND r.vote = 'like') AS tl,
        (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id AND r.vote = 'dislike') AS td,
        (  (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id) * 0.3
         + (SELECT COALESCE(AVG(r.rating), 0) FROM reviews r WHERE r.media_id = m.id) * 0.4
         + ((SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id AND r.vote = 'like')
          - (SELECT COUNT(*) FROM reviews r WHERE r.media_id = m.id AND r.vote = 'dislike')) * 0.3
        ),
        datetime('now')
    FROM media m WHERE m.id = NEW.media_id
    ON CONFLICT(media_id) DO UPDATE SET
        review_count   = excluded.review_count,
        avg_rating     = excluded.avg_rating,
        total_likes    = excluded.total_likes,
        total_dislikes = excluded.total_dislikes,
        trend_score    = (excluded.review_count * 0.3) + (excluded.avg_rating * 0.4) + ((excluded.total_likes - excluded.total_dislikes) * 0.3),
        last_refreshed = excluded.last_refreshed;
END;
"""

# ─── Indexes ─────────────────────────────────────────────────────────────

_INDEXES_SQL = """
CREATE INDEX IF NOT EXISTS idx_reviews_user      ON reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_reviews_media     ON reviews(media_id);
CREATE INDEX IF NOT EXISTS idx_reviews_rating    ON reviews(rating);
CREATE INDEX IF NOT EXISTS idx_reviews_vote      ON reviews(vote);
CREATE INDEX IF NOT EXISTS idx_reviews_date      ON reviews(created_at);
CREATE INDEX IF NOT EXISTS idx_media_type        ON media(media_type);
CREATE INDEX IF NOT EXISTS idx_media_genre       ON media(genre);
CREATE INDEX IF NOT EXISTS idx_sessions_pid      ON sessions(pid);
CREATE INDEX IF NOT EXISTS idx_sessions_user     ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_genre_sub_user    ON genre_subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_genre_sub_genre   ON genre_subscriptions(genre);
CREATE INDEX IF NOT EXISTS idx_notif_user_read   ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_notif_created     ON notifications(created_at);
"""


async def create_tables(db: aiosqlite.Connection) -> None:
    """Execute all DDL statements — tables, triggers, indexes.

    Idempotent (``IF NOT EXISTS`` everywhere).
    """
    await db.executescript(_TABLES_SQL)
    # Triggers must be executed one by one (executescript splits on `;`,
    # but trigger bodies contain `;` — so we execute each separately).
    for trigger_sql in _split_triggers(_TRIGGERS_SQL):
        await db.execute(trigger_sql)
    await db.executescript(_INDEXES_SQL)
    await db.commit()
    logger.info("Tables, triggers, and indexes created.")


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
