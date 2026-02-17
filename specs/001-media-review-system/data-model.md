# Data Model: Media Review System

**Source**: `plan.md` § SQL Schema  
**Date**: 2026-02-17

---

## Entity Relationships

```
Users ──1:N──▶ Reviews ──N:1──▶ Media
Users ──1:N──▶ Sessions (PID-based, no TTL)
Users ──1:N──▶ GenreSubscriptions ──N:1──▶ Genre
Users ──1:N──▶ Notifications ◀── Triggers on Reviews
Media ──1:1──▶ MediaTrendingMV ◀── Trigger on Reviews
```

- **Users → Reviews**: One user may author many reviews (one per media item, `UNIQUE(user_id, media_id)`).
- **Reviews → Media**: Each review belongs to one media item. Review includes a `vote` column (like/dislike).
- **Users → Sessions**: One user may have multiple active CLI sessions (one per PID). No TTL.
- **Users → GenreSubscriptions**: A user may subscribe to many genres. Auto-created on review insert.
- **Users → Notifications**: Trigger-generated when a subscribed genre receives a new review.
- **Media → MediaTrendingMV**: Materialized view row per media, refreshed via trigger on review INSERT.

---

## Tables (6 + 1 MV)

### users
| Column | Type | Constraints |
|--------|------|-------------|
| id | TEXT | PRIMARY KEY |
| username | TEXT | UNIQUE NOT NULL |
| password_hash | TEXT | NOT NULL |
| created_at | TEXT | NOT NULL |
| last_login | TEXT | nullable |

### sessions
| Column | Type | Constraints |
|--------|------|-------------|
| session_id | TEXT | PRIMARY KEY |
| user_id | TEXT | NOT NULL, FK → users(id) |
| pid | INTEGER | NOT NULL |
| created_at | TEXT | NOT NULL |

### media
| Column | Type | Constraints |
|--------|------|-------------|
| id | TEXT | PRIMARY KEY |
| title | TEXT | NOT NULL |
| media_type | TEXT | NOT NULL, CHECK IN (movie, web_show, song) |
| genre | TEXT | NOT NULL |
| year | INTEGER | nullable (Movie) |
| director | TEXT | nullable (Movie) |
| seasons | INTEGER | nullable (WebShow) |
| platform | TEXT | nullable (WebShow) |
| artist | TEXT | nullable (Song) |
| album | TEXT | nullable (Song) |
| created_at | TEXT | NOT NULL |

### reviews
| Column | Type | Constraints |
|--------|------|-------------|
| id | TEXT | PRIMARY KEY |
| user_id | TEXT | NOT NULL, FK → users(id) |
| media_id | TEXT | NOT NULL, FK → media(id) |
| rating | INTEGER | NOT NULL, CHECK 1–5 |
| vote | TEXT | NOT NULL, CHECK IN (like, dislike) |
| body | TEXT | NOT NULL |
| created_at | TEXT | NOT NULL |
| | | UNIQUE(user_id, media_id) |

### genre_subscriptions
| Column | Type | Constraints |
|--------|------|-------------|
| id | TEXT | PRIMARY KEY |
| user_id | TEXT | NOT NULL, FK → users(id) |
| genre | TEXT | NOT NULL |
| created_at | TEXT | NOT NULL |
| | | UNIQUE(user_id, genre) |

### notifications
| Column | Type | Constraints |
|--------|------|-------------|
| id | TEXT | PRIMARY KEY |
| user_id | TEXT | NOT NULL, FK → users(id) |
| review_id | TEXT | FK → reviews(id), nullable |
| media_title | TEXT | NOT NULL |
| genre | TEXT | NOT NULL |
| reviewer | TEXT | NOT NULL |
| event_type | TEXT | NOT NULL, CHECK IN (review_created) |
| is_read | INTEGER | NOT NULL DEFAULT 0 |
| created_at | TEXT | NOT NULL |

### media_trending_mv (Materialized View Table)
| Column | Type | Constraints |
|--------|------|-------------|
| media_id | TEXT | PRIMARY KEY, FK → media(id) |
| media_type | TEXT | NOT NULL |
| genre | TEXT | NOT NULL |
| title | TEXT | NOT NULL |
| review_count | INTEGER | NOT NULL DEFAULT 0 |
| avg_rating | REAL | NOT NULL DEFAULT 0.0 |
| total_likes | INTEGER | NOT NULL DEFAULT 0 |
| total_dislikes | INTEGER | NOT NULL DEFAULT 0 |
| trend_score | REAL | NOT NULL DEFAULT 0.0 |
| last_refreshed | TEXT | NOT NULL |

---

## SQL VIEWs (2)

### vw_trending
Reads from `media_trending_mv`, orders by `trend_score DESC`. All-time ranking — no time-window filter.

### vw_genre_rankings
Reads from `media_trending_mv`, applies `RANK() OVER (PARTITION BY genre ORDER BY trend_score DESC)`. Only includes media with `review_count > 0`.

---

## Triggers (3)

### trg_review_notify_subscribers
**Event**: AFTER INSERT ON reviews  
**Action**: Insert notification for each user subscribed to the reviewed media's genre (excluding the author).

### trg_review_auto_subscribe
**Event**: AFTER INSERT ON reviews  
**Action**: Auto-subscribe the reviewer to the media's genre (INSERT OR IGNORE into genre_subscriptions).

### trg_mv_review_insert
**Event**: AFTER INSERT ON reviews  
**Action**: UPSERT `media_trending_mv` row for the affected media_id. Computes `review_count`, `avg_rating`, `total_likes`, `total_dislikes`, and `trend_score` from all reviews for that media. Both INSERT and ON CONFLICT paths compute the trend score to avoid the first-review-gets-0.0 bug.

**Trend Score Formula**: `review_count × 0.3 + avg_rating × 0.4 + (total_likes − total_dislikes) × 0.3`

---

## Indexes (13)

| Index | Table | Column(s) | Rationale |
|-------|-------|-----------|-----------|
| idx_reviews_user | reviews | user_id | Filter reviews by user |
| idx_reviews_media | reviews | media_id | Filter reviews by media |
| idx_reviews_rating | reviews | rating | Sort by rating |
| idx_reviews_vote | reviews | vote | Aggregate likes/dislikes |
| idx_reviews_date | reviews | created_at | Sort by date, streak calc |
| idx_media_type | media | media_type | Filter by type |
| idx_media_genre | media | genre | Filter by genre |
| idx_sessions_pid | sessions | pid | Lookup session by PID |
| idx_sessions_user | sessions | user_id | Lookup sessions by user |
| idx_genre_sub_user | genre_subscriptions | user_id | User's subscriptions |
| idx_genre_sub_genre | genre_subscriptions | genre | Subscribers for a genre |
| idx_notif_user_read | notifications | user_id, is_read | Unread notifications |
| idx_notif_created | notifications | created_at | Order by recency |
