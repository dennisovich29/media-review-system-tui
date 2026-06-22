# Media Review System — CLI

A Python command-line media review system featuring **Movies**, **Web Shows**, and **Music** with ratings, trending scores, genre-based recommendations, and notification subscriptions.

---

## ✅ Mentor Requirements Checklist

| # | Requirement | Status |
|---|-------------|--------|
| 1 | **Multithreading** — 4 concurrency modes (`seq`, `thread`, `async`, `multiprocessing`) via `--concurrency` flag | ✅ |
| 2 | **Factory Pattern** — `MediaFactory` registry for Movie / Show / Music entities | ✅ |
| 3 | **Observer Pattern** — `ReviewService` (Subject) → `NotificationService` (Observer) | ✅ |
| 4 | **User Identity via `--as`** — inline `--as <username>` flag, auto-creates users in SQLite | ✅ |
| 5 | **Recommendation System** — genre-based recommendations via `vw_genre_rankings` | ✅ |
| 6 | **5 000-Record CSV Benchmark** — `generate_csv.py` + `benchmark.py` comparing all 4 modes | ✅ |

---

## Quick Start

### Prerequisites

- **Python 3.11+** (tested with 3.13)
- **[uv](https://docs.astral.sh/uv/)** package manager

### Install & Seed

```bash
uv sync                                        # install dependencies
uv run python media_review.py --list           # auto-seeds 45 media items on first run
```

---

## Commands

### 1. List All Media

```bash
uv run python media_review.py --list
```

### 2. Add a Review

```bash
uv run python media_review.py --review "Inception" 5 "Mind-blowing film!" --as dennis
```

### 3. Bulk Import Reviews

```bash
uv run python media_review.py --bulk-review reviews.csv --as dennis
uv run python media_review.py --bulk-review reviews.csv --as dennis --concurrency thread
uv run python media_review.py --bulk-review reviews.csv --as dennis --concurrency multiprocessing
```

**Concurrency modes:**

| Mode | Description |
|------|-------------|
| `seq` | Sequential `for`-loop (baseline) |
| `thread` | `ThreadPoolExecutor` — OS threads |
| `async` | `asyncio.gather` — cooperative (default) |
| `multiprocessing` | `ProcessPoolExecutor` — separate processes |

### 4. Search Media

```bash
uv run python media_review.py --search "dark"
```

### 5. Top Rated (Trending)

```bash
uv run python media_review.py --top-rated
```

### 6. Recommendations

```bash
uv run python media_review.py --recommend --as dennis
```

### 7. Notifications

```bash
uv run python media_review.py --notification --as dennis
```

---

## Benchmark Experiment (5 000 Records)

```bash
# Step 1: generate the CSV
uv run python generate_csv.py            # → benchmark_reviews.csv (5 000 rows)

# Step 2: run the benchmark
uv run python benchmark.py               # compares all 4 modes, prints table
```

Sample output:

```
=================================================================
  Benchmark: 5000 reviews × 4 concurrency modes
=================================================================

  Running [seq] …           12.340s  (ok=5000 fail=0)
  Running [thread] …         4.210s  (ok=5000 fail=0)
  Running [async] …          3.870s  (ok=5000 fail=0)
  Running [multiprocessing]  5.620s  (ok=5000 fail=0)

=================================================================
  Mode                  Time (s)    Success     Failed
  -------------------------------------------------------
  seq                     12.340       5000          0
  thread                   4.210       5000          0
  async                    3.870       5000          0
  multiprocessing          5.620       5000          0
=================================================================

  ⚡ Fastest: async (3.870s)
```

*(Times will vary by machine.)*

---

## Architecture

### Design Patterns

#### Factory Pattern — `MediaFactory`

Registry-based factory in `src/factories/media_factory.py`. Each media type (Movie, Show, Music) is registered and instantiated through the factory.

```
MediaFactory.register(MediaType.MOVIE, Movie)
MediaFactory.register(MediaType.SHOW,  Show)
MediaFactory.register(MediaType.MUSIC, Music)
entity = MediaFactory.create(MediaType.MOVIE, **kwargs)
```

#### Observer Pattern — Review → Notification

`ReviewService` is the **Subject**; `NotificationService` is the **Observer**.

```
review_svc.register_observer(notification_svc)
# After create_review() → notification_svc.on_review_created(event)
```

When a review is created, all users subscribed to that media's genre receive a notification — without `ReviewService` knowing anything about notifications.

#### User Identity via `--as`

Commands that need a user accept the `--as <username>` flag. The user is auto-created in SQLite on first use — no registration, no passwords, no external services:

```bash
uv run python media_review.py --review "Inception" 5 "Great" --as dennis
#                                                             ^^^^^^^^^^^
```

### Database

| Table | Purpose |
|-------|---------|
| `movies` | Movie-specific columns (year, director) |
| `shows` | Show-specific columns (seasons, platform) |
| `music` | Music-specific columns (artist, album) |
| `media_all` | UNION ALL view of all 3 tables |
| `reviews` | User reviews (1–5 rating + body) |
| `users` | Auto-created users (just username) |
| `genre_subscriptions` | Auto-subscribe on review (trigger) |
| `notifications` | Genre-based notifications |
| `media_trending_mv` | Materialised trending scores (trigger-maintained) |

**Triggers:**
- `trg_review_auto_subscribe` — auto-subscribes reviewer to the media's genre.
- `trg_mv_review_insert` — updates the trending materialised view with `score = count×0.4 + avg_rating×0.6`.

### Concurrency Modes (Multithreading)

All four modes live in `src/services/review_service.py`:

| Mode | Implementation | How it works |
|------|---------------|--------------|
| `seq` | `for row in rows: await process(row)` | One review at a time |
| `async` | `asyncio.gather(*tasks)` | Cooperative concurrency on one thread |
| `thread` | `ThreadPoolExecutor` + `run_in_executor` | Each thread gets its own event loop + DB connection |
| `multiprocessing` | `ProcessPoolExecutor` + `run_in_executor` | Each process gets its own event loop + DB connection |

Thread/multiprocessing workers use a standalone top-level function (`_worker_process_row`) that creates its own `aiosqlite` connection per worker, ensuring thread-safety and process isolation.

---

## Project Structure

```
src/
├── main.py                  # CLI entry point (argparse, --as flag)
├── domain/
│   ├── entities/            # Movie, Show, Music, Review, User dataclasses
│   ├── enums.py             # MediaType, Genre, SortField, SortOrder
│   ├── exceptions.py        # Custom exception hierarchy
│   └── interfaces/          # ABC interfaces for repos & services
├── factories/
│   ├── media_factory.py     # Registry-based media factory
│   ├── review_factory.py    # Review entity factory
│   └── service_factory.py   # DI wiring (repos → services → observers)
├── repositories/sqlite/     # aiosqlite repositories
├── services/
│   ├── review_service.py    # Subject + 4 bulk-import concurrency modes
│   ├── notification_service.py  # Observer (IReviewObserver)
│   ├── recommendation_service.py
│   └── ...
├── shared/                  # Config, seeder, file parser, validators
└── threading/               # WorkerPool, TaskRunner helpers

generate_csv.py              # Generate 5 000-row benchmark CSV
benchmark.py                 # Time all 4 concurrency modes
media_review.py              # Convenience wrapper entry point
```

---

## CSV / JSON Import Format

**CSV** (header row required):

```csv
media_title,rating,body
Inception,5,Mind-blowing visuals
Breaking Bad,4,Slow start but amazing payoff
```

**JSON**:

```json
[
  {"media_title": "Inception", "rating": 5, "body": "Mind-blowing visuals"},
  {"media_title": "Breaking Bad", "rating": 4, "body": "Slow start but amazing payoff"}
]
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MRS_DB_PATH` | `media_reviews.db` | SQLite database file path |
| `MRS_THREAD_POOL_SIZE` | `4` | Worker count for thread / multiprocessing modes |

---

## Tech Stack

| Component | Library | Purpose |
|-----------|---------|---------|
| Async DB | aiosqlite | Non-blocking SQLite access |
| CLI | argparse | Command routing + `--as` / `--concurrency` flags |
| Concurrency | asyncio, threading, multiprocessing | 4 bulk-import modes |
