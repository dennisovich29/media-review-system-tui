# Implementation Plan: Media Review System (CLI)

**Branch**: `001-media-review-system` | **Date**: 2026-02-17 | **Spec**: `specs/001-media-review-system/spec.md`
**Input**: Feature specification from `.specify/memory/specification.md`
**Scope Constraint**: Only **Multithreading**, **Database (SQL/SQLite)**, and **CLI/TUI** are in scope. All other concerns (Redis caching, reinforcement learning, observer/notifications, social features, taste profiles, media catalog import) are explicitly excluded.

---

## Summary

Build a CLI-based media review system using Python 3.11, allowing users to register, authenticate, and review Movies, Web Shows, and Songs via a **persistent interactive REPL session** — the user runs the app once and enters a command loop immediately. **Media items are pre-seeded** into the database using **Faker** on first run (20 movies, 20 web shows, 20 songs — 60 total) — users do not create media; they only review existing entries. **Read operations** (view reviews, trending, search) are available **without authentication**. **Write operations** (add review, export, bulk-import, manage subscriptions, recommendations) require the user to first **sign in** with a username and password; attempting a write while unauthenticated displays `"Please sign in first"` and does not execute the command. Only after successful authentication is the OS **process ID (PID)** recorded in the `sessions` table, enabling multi-instance tracking. **argparse** parses commands typed within the session (e.g., `review add`, `review list --genre Action --search inception --mine`). The session ends **only** when the user logs out or the process is killed (no TTL-based expiry). Users submit reviews with a 1–5 rating and a **like or dislike vote on the media** (one review per user per media, enforced by a `UNIQUE` constraint — a user may bulk-submit reviews for multiple *different* media items at once). The vote (like/dislike) is part of the review itself, not a separate action — when writing a review the user also indicates whether they liked or disliked the media. All reviews are **INSERT-only** — once written, they cannot be updated or deleted. Reviews are persisted in SQLite via **aiosqlite** for asynchronous database access with proper schema design, indexing, and transactional integrity. A **SQLite trigger** on the `reviews` table automatically generates notifications for genre-subscribed users when a review is inserted. When a user reviews a media item, they are **auto-subscribed** to that media's genre (if not already subscribed). A background **asyncio task** (not a thread) polls the `notifications` table and surfaces alerts within the REPL loop. **Trending** is powered by a **materialized view** (`media_trending_mv`) that pre-aggregates review counts, average ratings, and like/dislike totals per media item; a lightweight SQL `VIEW` (`vw_trending`) reads from this materialized table — avoiding full-table scans. **Recommendations** are served by a separate `VIEW` (`vw_genre_rankings`) built on top of the same materialized data, ranking media by genre so the service simply queries the user's preferred genres. Concurrent review submissions are handled via multithreading with a thread pool and per-media-type task dispatch. The Factory pattern centralises media object creation (used by the Faker seeder). Architecture follows the four-layer constitution (CLI → Service → Repository → Domain).

---

## Scope: In vs Out

### ✅ In Scope (3 Pillars)

| Pillar | What It Covers |
|--------|---------------|
| **Database (SQL)** | SQLite schema design via **aiosqlite** (async), migrations, indexing, async connection management, transactional writes, INSERT-only reviews (each review includes a like/dislike vote on the media as a column), `UNIQUE(user_id, media_id)` on reviews (one review per user per media), read for media (pre-seeded via Faker), create/read for users, keyword search, filtering, sorting, pagination at the query level, **SQLite triggers** on review INSERT that: (1) auto-insert into `notifications` for genre-subscribed users (excluding author), (2) auto-subscribe the reviewer to the media's genre, (3) refresh the MV. `genre_subscriptions` table for user genre interests, **materialized view** (`media_trending_mv`) pre-aggregating trending stats + trigger-based refresh, `vw_trending` and `vw_genre_rankings` SQL VIEWs for trending and recommendations |
| **Multithreading** | Thread pool for concurrent review submissions, per-media-type threaded task dispatch, thread-safe SQLite access via aiosqlite, bulk review file import processed in worker threads, thread-safe session management, **asyncio background task** per CLI instance that polls the `notifications` table for new alerts |
| **CLI/TUI** | Persistent interactive REPL session — argparse parses commands typed inside a running session loop. **Read commands** (list, show, trending) work **without authentication**. `review list` supports `--search <keyword>` for keyword search and `--mine` (requires auth) to filter to current user's reviews. **Write commands** (add review, export, import, subscriptions, recommend) require login — unauthenticated attempts print `"Please sign in first"`. Each CLI process registers its PID on login for multi-instance session tracking. Interactive prompts via `input()` within command handlers. Formatted table output via helper functions. |

### ❌ Out of Scope

| Excluded Feature | Reason |
|-----------------|--------|
| Redis caching | Not one of the three pillars |
| Follow users / activity feed | Social features not in scope |
| Taste profile | Not one of the three pillars |
| Media catalog import (bulk media) | Not in scope (bulk *review* import remains as it demonstrates multithreading) |
| Compare media | Removed — not needed |
| Review edit / delete | Reviews are INSERT-only — once submitted, they cannot be updated or deleted (includes the embedded like/dislike vote) |
| User-created media (`media add`) | Removed — media is pre-seeded via Faker; users only review existing entries |
| Tags / review status workflow | Removed — reviews are always published, no draft/archived states |

---

## Technical Context

**Language/Version**: Python 3.11
**Package Manager**: uv
**Primary Dependencies**:
- **aiosqlite** — async SQLite access (wraps sqlite3 with asyncio; SQLite itself does not offer a native async API — aiosqlite runs a dedicated background thread internally that serialises all DB calls, and exposes an `async/await` interface so the rest of the app can use asyncio without blocking the event loop)
- **argparse** (stdlib) — parses commands typed inside the persistent REPL session
- **bcrypt** — password hashing
- **Faker** — generates realistic media seed data (movies, web shows, songs) on first run
- **threading** (stdlib) — concurrency (`ThreadPoolExecutor` for bulk review imports)
- **asyncio** (stdlib) — event loop for aiosqlite async DB operations + background notification polling task
- **os** (stdlib) — PID retrieval via `os.getpid()`
**CLI Framework**: Persistent interactive REPL — user runs the app and enters the command loop immediately. Read commands work without login; write commands require authentication. argparse (stdlib) with subparsers parses each command line within the loop.
**Storage**: SQLite via aiosqlite (sole persistence layer — no external DB or cache)
**Session Model**: The app starts in an **unauthenticated (anonymous) state** — read operations are available immediately. When the user runs `login` or `register` and provides valid credentials, `os.getpid()` is recorded in the `sessions` table, the NotificationPoller starts, and write operations are unlocked. Session has **no TTL** — it ends only when the user explicitly logs out or the process is killed. Stale PIDs (dead processes) are cleaned on startup.
**Voting**: Each review includes a `vote` column (`like` or `dislike`) indicating the reviewer's sentiment toward the media item. The vote is submitted as part of the review — there is no separate voting command or table. Since reviews are INSERT-only (one per user per media), the vote is permanent.
**Trending**: Materialized view (`media_trending_mv`) pre-aggregates per-media stats (review count, avg rating, total likes, total dislikes — computed from `reviews.vote`). `vw_trending` VIEW reads from the MV. Refreshed via trigger on `reviews`.
**Recommendations**: `vw_genre_rankings` VIEW ranks media by genre using MV data. Service queries user's top-rated genres and returns top-ranked media the user hasn't reviewed.
**Testing**: pytest, pytest-asyncio, pytest-cov, pytest-mock
**Target Platform**: Cross-platform terminal (Linux / macOS / Windows)
**Project Type**: Single modular project — fully self-contained, zero external services
**Version Control**: Git with conventional commits, feature-branch workflow
**Performance Goals**: <200ms SQLite reads for collections up to 10k reviews; bulk review imports processed concurrently via thread pool; trending/recommendation queries hit materialized view (no full scans)
**Constraints**: <100MB memory footprint; thread-safe DB writes via aiosqlite’s connection serialization; offline-capable (SQLite always available)
**Scale/Scope**: Single-machine, multi-CLI-instance, multi-user local application

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Plan Compliance | How |
|---|-----------|----------------|-----|
| I | Strict Layered Architecture | ✅ PASS | Four directories: `domain/`, `repositories/`, `services/`, `cli/`. Dependency direction enforced via imports. CLI layer has zero business logic. |
| II | Zero Duplication & DRY | ✅ PASS | Base classes for entities (`BaseMedia`), repositories (`BaseRepository`), services (`BaseService`). Shared validators and formatters in `shared/`. |
| III | OOP & Factory Pattern | ✅ PASS | `MediaFactory` creates Movie/WebShow/Song. `ReviewFactory` creates Review entities. No direct instantiation outside factories. New types extend via registration. |
| IV | Decorator-Driven Cross-Cutting | ✅ PASS | Custom decorators for: `@log_action`, `@validate_input`, `@track_performance`, `@require_auth` (gates write operations — returns "Please sign in first" if unauthenticated). No ad-hoc logging. |
| V | Testability & Clean Code | ✅ PASS | All services/repositories accept interfaces via constructor injection. pytest with mocks covers business logic without CLI or real DB. Type annotations and docstrings mandatory. |
| VI | Thread Safety | ✅ PASS | aiosqlite serialises writes via its internal connection thread. Shared state protected by `asyncio.Lock`. Worker pool uses `concurrent.futures.ThreadPoolExecutor` bridged with `asyncio.run_in_executor()`. NotificationPoller runs as an asyncio background task (not a thread). |
| VII | Centralized Configuration | ✅ PASS | `Settings` singleton in `shared/config.py`. All paths, DB URIs read from one source. Env-var overrides supported. |
| VIII | No Circular Dependencies | ✅ PASS | Strict DAG: `domain` ← `repositories` ← `services` ← `cli`. `shared/` is leaf-level (imported by all, imports none above domain). Factories import domain only. |
| IX | Interface Contracts | ✅ PASS | ABCs: `IMediaRepository`, `IReviewRepository`, `IUserRepository`, `INotificationRepository`, `IGenreSubscriptionRepository`, `IReviewService`, `IMediaService`, `IUserService`, `IRecommendationService`, `INotificationService`. |
| X | Unified Error Hierarchy | ✅ PASS | `AppError` base → `ValidationError`, `EntityNotFoundError`, `DuplicateEntityError`, `RepositoryError`, `AuthenticationError`, `ServiceError`, `FactoryError`, `ConcurrencyError`. |
| XI | Test-First Development | ✅ PASS | Tests written per phase; unit tests run without CLI or DB (mocked). |
| XII | Type Safety & Documentation | ✅ PASS | All public APIs typed and documented. mypy/pyright compatible. |
| XIII | DRY Compliance in Review | ✅ PASS | Validated at each phase gate — no duplication across media type logic. |
| XIV | Scalability-First Decisions | ✅ PASS | Interface-driven design allows swapping SQLite for PostgreSQL, CLI for a TUI/web frontend — zero service changes. |

---

## Project Structure

### Documentation

```text
specs/001-media-review-system/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output (SQLite schema, entity relationships)
├── quickstart.md        # Phase 1 output (dev setup with uv)
├── contracts/           # Phase 1 output (interface ABCs between layers)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code

```text
src/
├── __init__.py
├── main.py                        # Entry point — bootstraps app via factories
│
├── domain/                        # Layer 1: Pure domain (depends on nothing)
│   ├── __init__.py
│   ├── enums.py                   # MediaType, Genre, SortField, SortOrder, VoteType (like/dislike — used as review.vote field)
│   ├── exceptions.py              # AppError hierarchy (§X)
│   ├── entities/
│   │   ├── __init__.py
│   │   ├── base_entity.py         # Abstract BaseEntity (id, created_at, updated_at)
│   │   ├── media.py               # BaseMedia(ABC), Movie, WebShow, Song
│   │   ├── review.py              # Review entity (includes vote: like/dislike for the media)
│   │   ├── user.py                # User entity
│   │   ├── notification.py        # Notification entity (trigger-generated)
│   │   └── genre_subscription.py  # GenreSubscription entity (user ↔ genre interest)
│   ├── value_objects.py           # Rating, TextContent, and convenience factories
│   └── interfaces/
│       ├── __init__.py
│       ├── repositories.py        # IMediaRepository, IReviewRepository, IUserRepository, INotificationRepository, IGenreSubscriptionRepository (ABCs)
│       └── services.py            # IReviewService, IMediaService, IUserService, IRecommendationService, INotificationService (ABCs)
│
├── repositories/                  # Layer 2: Persistence only (depends on domain)
│   ├── __init__.py
│   ├── base_repository.py         # Abstract base with shared SQLite helpers
│   └── sqlite/
│       ├── __init__.py
│       ├── connection.py          # Async SQLite connection manager via aiosqlite (WAL mode, async context manager)
│       ├── schema.py              # DDL statements, migrations, index creation, materialized view table, triggers
│       ├── views.py               # SQL VIEW definitions: vw_trending, vw_genre_rankings
│       ├── media_repository.py    # SQLite implementation of IMediaRepository
│       ├── review_repository.py   # SQLite implementation of IReviewRepository (includes vote column)
│       ├── user_repository.py     # SQLite implementation of IUserRepository
│       ├── notification_repository.py  # SQLite implementation of INotificationRepository
│       └── genre_subscription_repository.py # SQLite implementation of IGenreSubscriptionRepository
│
├── services/                      # Layer 3: Business logic (depends on domain + repositories via interfaces)
│   ├── __init__.py
│   ├── base_service.py            # Abstract base with shared service patterns
│   ├── media_service.py           # Media read-only queries, search, trending via vw_trending VIEW
│   ├── review_service.py          # Review INSERT only (includes like/dislike vote on the media), bulk submission via threading, statistics
│   ├── user_service.py            # Registration, authentication, session management
│   ├── recommendation_service.py  # Queries vw_genre_rankings VIEW for user’s preferred genres
│   ├── notification_service.py    # Fetch/dismiss notifications, manage genre subscriptions
│   └── export_service.py          # JSON/CSV export of user reviews
│
├── factories/                     # Centralized object creation (§III)
│   ├── __init__.py
│   ├── media_factory.py           # Creates Movie/WebShow/Song from raw input via registry
│   ├── review_factory.py          # Creates Review entities with validation
│   └── service_factory.py         # Wires repositories → services → injects dependencies
│
├── decorators/                    # Cross-cutting concerns (§IV)
│   ├── __init__.py
│   ├── logging.py                 # @log_action — standardized method entry/exit/error logging
│   ├── validation.py              # @validate_input — schema validation before execution
│   ├── performance.py             # @track_performance — execution time measurement
│   └── auth.py                    # @require_auth — gates write operations; prints "Please sign in first" if unauthenticated
│
├── shared/                        # Reusable utilities (§II — DRY)
│   ├── __init__.py
│   ├── config.py                  # Settings singleton (§VII) — DB path, thread pool size, page size
│   ├── constants.py               # App-wide constants (rating bounds, lengths, display symbols)
│   ├── logger.py                  # Centralized logger setup (used by @log_action)
│   ├── validators.py              # Reusable validation functions (rating, text length, required fields)
│   ├── formatters.py              # Date formatting, table formatting
│   ├── hashing.py                 # Password hashing/verification utilities
│   ├── file_parser.py            # Parse bulk review files (JSON/CSV) for threaded import — expected row schema: media_title, rating, vote, body
│   └── seeder.py                 # Faker-based media seeder — generates 20 movies, 20 web shows, 20 songs (60 total) on first DB creation
│
├── threading/                     # Concurrency management (§VI)
│   ├── __init__.py
│   ├── worker_pool.py             # ThreadPoolExecutor wrapper for concurrent review submissions
│   ├── task_runner.py             # Per-media-type threaded task dispatch + result aggregation
│   └── notification_poller.py     # asyncio background task that polls notifications table for current user
│
└── cli/                           # Layer 4: Presentation only (depends on services via interfaces)
    ├── __init__.py
    ├── app.py                     # CLI entry point — persistent REPL loop, argparse subparsers, PID registration, asyncio event loop
    ├── menus/                         # Command handlers (called by argparse dispatch inside REPL loop)
    │   ├── __init__.py
    │   ├── auth_menu.py           # `login` / `register` — interactive prompts, PID session
    │   ├── home_menu.py           # `menu` — interactive numbered menu (shows available commands)
    │   ├── review_menu.py         # `review add` — INSERT only, includes like/dislike vote
    │   ├── review_list_menu.py    # `review list [--genre X] [--sort rating] [--page 2] [--search keyword] [--mine]`
    │   ├── review_detail_menu.py  # `review show <id>` — full detail with like/dislike indicator
    │   ├── recommendations_menu.py# `recommend` — display genre-ranked recommendations from vw_genre_rankings
    │   ├── profile_menu.py        # `profile` — user stats
    │   ├── trending_menu.py       # `trending` — reads from vw_trending VIEW (all-time ranking)
    │   ├── export_menu.py         # `export [--format json] [--output path]`
    │   ├── notifications_menu.py  # `notifications` — lists unread, auto-marks displayed as read
    │   ├── subscriptions_menu.py  # `subscribe <genre>` / `unsubscribe <genre>`
    │   └── bulk_import_menu.py    # `import <file>` — threaded import with progress
    └── helpers/
        ├── __init__.py
        ├── display.py             # Table formatting, section headers, dividers
        ├── prompts.py             # Reusable input helpers — validated text, int-in-range, yes/no confirm
        └── pagination.py          # Page navigation helper — show page N of M, next/prev/quit prompts
```

### Tests

```text
tests/
├── __init__.py
├── conftest.py                    # Shared fixtures: mock repos, test factories, thread helpers
├── unit/
│   ├── __init__.py
│   ├── domain/
│   │   ├── test_entities.py       # Entity creation, validation, value objects
│   │   ├── test_enums.py          # Enum completeness
│   │   └── test_exceptions.py     # Exception hierarchy and messages
│   ├── services/
│   │   ├── test_review_service.py # Create (with vote), bulk submit, statistics, duplicate rejection (mocked repo)
│   │   ├── test_media_service.py  # Media CRUD, search, trending via VIEW (mocked repo)
│   │   ├── test_user_service.py   # Registration, auth, sessions (mocked repo)
│   │   ├── test_recommendation_service.py # Recommendation logic (mocked repo)
│   │   ├── test_notification_service.py # Notification fetch/dismiss, subscription CRUD (mocked repo)
│   │   └── test_export_service.py # Export formatting (mocked repo)
│   ├── factories/
│   │   ├── test_media_factory.py  # Factory registration, creation, unknown type error
│   │   └── test_review_factory.py # Review factory validation
│   ├── decorators/
│   │   ├── test_logging.py        # @log_action captures entry/exit
│   │   ├── test_validation.py     # @validate_input rejects bad data
│   │   └── test_performance.py    # @track_performance timing
│   ├── threading/
│   │   ├── test_worker_pool.py    # Pool submission, result collection, error handling
│   │   └── test_task_runner.py    # Per-media-type dispatch, aggregation
│   └── shared/
│       ├── test_validators.py     # Validator functions edge cases
│       ├── test_formatters.py     # Date formatting, table formatting
│       └── test_config.py         # Settings singleton, env overrides
├── integration/
│   ├── __init__.py
│   ├── test_sqlite_repos.py       # Real SQLite (in-memory) CRUD for all repositories
│   ├── test_threading.py          # Concurrent submission integrity — verify no data corruption/deadlocks
│   ├── test_bulk_import.py        # End-to-end threaded file import with result aggregation
│   ├── test_triggers.py           # Verify SQLite triggers fire on review INSERT and populate notifications + refresh MV (including like/dislike aggregation) + auto-subscribe to genre
│   └── test_notification_poller.py# Background asyncio poller picks up new notifications for subscribed user
└── contract/
    ├── __init__.py
    ├── test_repository_contracts.py # Verify all IRepository implementations honour ABC
    └── test_service_contracts.py    # Verify all IService implementations honour ABC
```

### Infrastructure

```text
pyproject.toml                     # uv project config — deps: aiosqlite, bcrypt, Faker, pytest, pytest-asyncio
README.md                          # Quickstart, architecture overview
.gitignore                         # Python, SQLite, IDE ignores
```

**Structure Decision**: Single-project layout selected. All code lives under `src/` with layered sub-packages mirroring the four constitutional layers plus cross-cutting modules (`factories/`, `decorators/`, `shared/`, `threading/`). CLI runs as a persistent REPL session with argparse for in-loop command parsing, aiosqlite for async DB. Media is pre-seeded via Faker on first DB creation — users only review existing entries. Trending and recommendations powered by SQL VIEWs on a materialized view table. Tests mirror the source structure. No external services required — SQLite is the sole data store.

---

## Phased Implementation Roadmap

### Phase 0 — Research & Environment Setup
- Design persistent REPL session flow: app starts → command loop (read commands available immediately, write commands gated by `@require_auth` — prints "Please sign in first" if unauthenticated) → `login`/`register` authenticates and records PID → write commands unlocked → `logout` or process kill ends session
- Confirm aiosqlite async patterns: `async with aiosqlite.connect()`, WAL mode, connection pooling, integration with `asyncio.run()`. Note: SQLite has no native async API — aiosqlite wraps sqlite3 in a dedicated background thread and exposes `async/await` so the app’s event loop is never blocked.
- Confirm `concurrent.futures.ThreadPoolExecutor` bridging with asyncio via `loop.run_in_executor()`
- Design PID-based session model: `os.getpid()` on login, no TTL — session dies only on logout or process kill, stale PID detection via `os.kill(pid, 0)` or `/proc` check
- Design materialized view strategy: `media_trending_mv` table refreshed by trigger on `reviews` (which includes the vote column), `vw_trending` and `vw_genre_rankings` VIEWs on top
- Design Faker-based media seeding strategy: on first DB creation, seed 20 movies, 20 web shows, and 20 songs (60 total) with realistic data via Faker; users only review pre-existing media
- Set up uv project, install dependencies (aiosqlite, bcrypt, Faker, pytest, pytest-asyncio)
- **Gate**: Constitution Check ✅ (above)

### Phase 1 — Domain & Foundation
- Domain entities: BaseEntity, BaseMedia (Movie, WebShow, Song), Review (includes vote: like/dislike for the media), User, Notification, GenreSubscription
- Value objects: Rating, TextContent
- Enums: MediaType, Genre, VoteType (like/dislike), SortField, SortOrder
- Exception hierarchy: AppError → ValidationError, EntityNotFoundError, DuplicateEntityError, RepositoryError, AuthenticationError, ServiceError, FactoryError, ConcurrencyError
- Interface contracts (ABCs): IMediaRepository, IReviewRepository, IUserRepository, INotificationRepository, IGenreSubscriptionRepository, IReviewService, IMediaService, IUserService, IRecommendationService, INotificationService
- Factories: MediaFactory (registry-based), ReviewFactory
- Decorators: @log_action, @validate_input, @track_performance, @require_auth
- Shared utilities: config, logger, validators, formatters, hashing, file_parser
- SQLite schema design and data-model documentation
- **Gate**: Unit tests pass for domain + factories + decorators + shared

### Phase 2 — Repository Layer (Database / SQL)
- Async SQLite connection manager via **aiosqlite** (`async with aiosqlite.connect()`, WAL mode, `aiosqlite.Connection` as async context manager)
- SQLite schema creation: `media`, `reviews` (includes `vote` column), `users`, `sessions`, `genre_subscriptions`, `notifications` tables + `media_trending_mv` materialized table with proper indexes, foreign keys, and constraints
- **SQLite Triggers** (INSERT-only — no UPDATE/DELETE triggers needed):
  - `trg_review_notify_subscribers` — on review INSERT, auto-insert into `notifications` for genre-subscribed users (excluding author)
  - `trg_review_auto_subscribe` — on review INSERT, auto-subscribe the reviewer to the reviewed media's genre (INSERT OR IGNORE into `genre_subscriptions`)
  - `trg_mv_review_insert` — on review INSERT, upsert `media_trending_mv` row for the affected media_id (aggregates review_count, avg_rating, total_likes, total_dislikes from `reviews.vote`)
- **SQL VIEWs**:
  - `vw_trending` — reads from `media_trending_mv`, computes trend score, ordered by score DESC
  - `vw_genre_rankings` — reads from `media_trending_mv`, ranks media per genre for recommendations
- `MediaRepository` (async): seed_bulk (used by Faker seeder on first run), get_by_id, get_all, search_by_keyword
- `ReviewRepository` (async): create with vote (rejects duplicate user+media via UNIQUE constraint — returns skip signal for bulk imports), get_by_id, get_all (paginated + filtered + sorted), get_by_user, get_statistics, keyword search across title+body (INSERT only — no update, no delete)
- `UserRepository` (async): create, get_by_username, get_by_id, update_last_login, session CRUD (create with PID, get_by_pid, cleanup stale PIDs)
- `NotificationRepository` (async): get_unread_by_user, mark_as_read (auto-marks displayed notifications), count_unread
- `GenreSubscriptionRepository` (async): subscribe, unsubscribe, get_by_user, get_subscribers_by_genre
- Materialized view refresh function: re-aggregates review count, avg rating, total likes, total dislikes from `reviews.vote` for a given media_id
- **Gate**: Integration tests pass for all repos using in-memory aiosqlite. INSERT triggers pass (subscriber notification + auto-subscribe + MV refresh with vote aggregation). VIEWs return correct trending/ranking data. Faker seeder populates media table on empty DB.

### Phase 3 — Service Layer & Multithreading
- `ServiceFactory`: wires all repositories → services via constructor injection
- `ReviewService` (async): create review with like/dislike vote on the media (INSERT only, one per user per media — rejects duplicates; no edit, no delete; triggers auto-subscribe reviewer to genre), bulk review submission for multiple *different* media via `ThreadPoolExecutor` bridged with `asyncio.run_in_executor()` (import file rows contain `media_title, rating, vote, body` — system looks up media by title), review statistics (total, avg rating, genre distribution, streak — streak = consecutive calendar days UTC with ≥1 review, counted backward from today, computed via SQL window function `LAG` over distinct dates)
- `MediaService` (async): media read-only queries, search, trending via `vw_trending` VIEW query (all-time ranking — no time-window filter). Media is pre-seeded via Faker on first DB creation (20 movies, 20 web shows, 20 songs — 60 total) — no user-facing create/update/delete.
- `UserService` (async): registration (bcrypt hashing), login (validates username + password, records PID on success, starts NotificationPoller), PID-aware session management (stale PIDs cleaned on startup), profile data. Session has no TTL — ends only on logout or process death. App starts in unauthenticated state — read operations available immediately, write operations gated by `@require_auth`.
- `RecommendationService` (async): queries `vw_genre_rankings` VIEW for the user’s top-rated genres, returns top-ranked media per genre that the user hasn’t reviewed. Results categorised by genre.
- `NotificationService` (async): fetch unread notifications for user (auto-marks displayed as read), manage genre subscriptions (subscribe/unsubscribe/list)
- `ExportService` (async): export user reviews to JSON/CSV
- **Threading module**:
  - `WorkerPool`: `ThreadPoolExecutor` wrapper bridged with asyncio via `loop.run_in_executor()`, configurable pool size, submit/collect results, error aggregation
  - `TaskRunner`: dispatches bulk review items to per-media-type threads, aggregates success/failure/skip counts (duplicates — same user+media — counted as skipped, not failed), reports results
  - `NotificationPoller`: **asyncio background task** (`asyncio.create_task`) started on login, polls `notifications` table every N seconds (configurable) for unread notifications for the current user, stores count in a shared variable, REPL loop reads count and prints alert banner (e.g., "🔔 3 new notifications") between commands
- **Gate**: Unit tests pass for all services (mocked repos). Concurrent submission integration test passes — no data corruption or deadlocks under 50 simultaneous writes.

### Phase 4 — CLI Layer
- CLI entry point: starts persistent REPL session, runs `asyncio.run()` to host the event loop, argparse with subparsers parses each command line typed by the user inside the loop
- **REPL Flow**:
  1. App starts → prompt: `> ` — user is **unauthenticated**; read commands work immediately
  2. User may type any command; **write commands** are gated by `@require_auth` — if unauthenticated, prints `"⚠ Please sign in first (use 'login' or 'register')"` and returns to prompt
  3. User runs `login` → enters username + password → on success: PID registered via `os.getpid()`, NotificationPoller asyncio task started, write commands unlocked
  4. User runs `register` → creates account + auto-login → same as step 3
  5. Command loop continues: user types commands (e.g., `review add`, `trending`), argparse parses and dispatches to handler
  6. After each command, REPL checks poller's notification count and prints alert if > 0 (only when authenticated)
  7. `logout` → poller task cancelled, session row deleted, returns to unauthenticated state (read commands still work)
  8. Process kill (Ctrl+C / SIGTERM) → cleanup handler deletes session row
- **Commands** (each handler in `menus/`, dispatched by argparse inside REPL):
  - **No auth required:**
    - `login` / `register`: interactive prompts via `input()` + `getpass`, PID stored in session on success
    - `review list [--genre X] [--sort rating] [--page 2] [--search keyword] [--mine]`: paginated list with argparse flags for filtering/sorting/searching. `--search` does keyword search across titles and bodies. `--mine` requires auth and shows only the current user's reviews.
    - `review show <id>`: full review display with rating + like/dislike indicator
    - `trending`: reads from `vw_trending` VIEW — all-time ranking, no full-table scan
    - `menu`: display numbered command list with auth indicators
  - **Auth required** (`@require_auth` — prints "Please sign in first" if unauthenticated):
    - `recommend`: display recommendations from `vw_genre_rankings` filtered by the user's genre subscriptions
    - `review add`: pick existing media (by ID or search), rating (1–5), like/dislike vote ("like"/1 or "dislike"/-1), review body. One review per media — duplicate rejected with clear message. INSERT only — cannot be edited or deleted after submission. Auto-subscribes the user to the media's genre.
    - `profile`: user stats — total reviews, average rating, genre distribution, most active type, review streak (consecutive days with ≥1 review, counted backward from today)
    - `export [--format json] [--output reviews.json]`: export with argparse flags
    - `notifications`: list unread notifications — displayed notifications are automatically marked as read
    - `subscribe <genre>` / `unsubscribe <genre>`: manage genre subscriptions
    - `import <file>`: threaded bulk import with progress dots, summary report (duplicates skipped silently — counted in "skipped" category). File rows contain: `media_title, rating, vote, body` — system looks up media by title.
    - `logout`: poller task cancelled, session row deleted, returns to unauthenticated state
- **Helpers**:
  - `display.py`: formatted table output (`tabulate`-style), section headers, dividers
  - `prompts.py`: reusable validated input — `ask_text()`, `ask_int(min, max)`, `ask_choice(options)`, `confirm()`
  - `pagination.py`: page navigation — "Page 1 of 5 — [N]ext [P]rev [Q]uit"
- **PID Lifecycle**:
  - On app start → unauthenticated state (no PID, no session row, no poller)
  - On login → `os.getpid()` saved to `sessions.pid`, **NotificationPoller asyncio task started**, write commands unlocked
  - On logout / exit → **poller task cancelled**, session row deleted, returns to unauthenticated state
  - On startup → stale PIDs (dead processes) cleaned from sessions table
- **Notification Alert Banner** (only when authenticated):
  - After each command completes, REPL checks poller's shared notification count (skipped if unauthenticated)
  - If count > 0, prints: `"🔔 You have {count} new notification(s) — type 'notifications' to view"`
  - Non-blocking — does not interrupt user input
- **Gate**: Manual CLI walkthrough of all commands. Zero business logic in CLI files — all handlers delegate to async services.

### Phase 5 — Integration, Polish & Documentation
- End-to-end integration tests: start app → `trending` (works without auth) → `review list --search inception` (works without auth) → `review add` (blocked: "Please sign in first") → `register` → `login` → `subscribe Action` → `review add` (with like/dislike, picks from pre-seeded media) → verify trigger-generated notification → verify MV refresh → `review list` → `review list --mine` → filter → sort → `review show` → `trending` → `recommend` → `export` → `import <file>` → `notifications` (auto-marks as read) → `logout` → `trending` (still works) → `review add` (blocked again)
- Contract tests: verify all repository and service implementations honour their ABCs (async-compatible)
- Threading stress test: 50+ concurrent writes via `run_in_executor`, verify data integrity and zero deadlocks
- Materialized view consistency test: after N review inserts (with votes), verify `vw_trending` and `vw_genre_rankings` return correct aggregations
- Performance validation: 10k reviews, pagination and search under 200ms, trending/recommendation queries hit MV (no full scans)
- README with quickstart, architecture overview, usage examples
- Data-model documentation with ERD
- Git workflow finalisation (tags, changelog)
- **Gate**: All tests green. Constitution re-check passes. No business logic in CLI layer.

---

## Key SQL Schema Overview

```sql
-- ═══════════════════════════════════════════════
-- CORE TABLES
-- ═══════════════════════════════════════════════

CREATE TABLE users (
    id          TEXT PRIMARY KEY,
    username    TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    last_login  TEXT
);

CREATE TABLE sessions (
    session_id  TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    pid         INTEGER NOT NULL,          -- OS process ID of the CLI instance
    created_at  TEXT NOT NULL
    -- No expires_at — session ends only on logout or process death
);

CREATE TABLE media (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    media_type  TEXT NOT NULL CHECK(media_type IN ('movie','web_show','song')),
    genre       TEXT NOT NULL,             -- single main genre
    year        INTEGER,          -- Movie only
    director    TEXT,             -- Movie only
    seasons     INTEGER,          -- WebShow only
    platform    TEXT,             -- WebShow only
    artist      TEXT,             -- Song only
    album       TEXT,             -- Song only
    created_at  TEXT NOT NULL
);

CREATE TABLE reviews (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    media_id    TEXT NOT NULL REFERENCES media(id),
    rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    vote        TEXT NOT NULL CHECK(vote IN ('like','dislike')),  -- like/dislike for the media (submitted with the review)
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    UNIQUE(user_id, media_id)      -- one review per user per media (INSERT-only: immutable once written)
);

CREATE TABLE genre_subscriptions (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    genre       TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    UNIQUE(user_id, genre)        -- one subscription per user per genre
);

CREATE TABLE notifications (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),  -- recipient (the subscribed user)
    review_id   TEXT REFERENCES reviews(id),         -- nullable (review may not exist for all event types)
    media_title TEXT NOT NULL,
    genre       TEXT NOT NULL,
    reviewer    TEXT NOT NULL,                       -- username of review author
    event_type  TEXT NOT NULL CHECK(event_type IN ('review_created')),  -- genre subscription notification
    is_read     INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL
);

-- ═══════════════════════════════════════════════
-- MATERIALIZED VIEW TABLE (manually maintained)
-- SQLite has no native MATERIALIZED VIEW — we use
-- a real table + triggers to keep it in sync.
-- ═══════════════════════════════════════════════

CREATE TABLE media_trending_mv (
    media_id      TEXT PRIMARY KEY REFERENCES media(id),
    media_type    TEXT NOT NULL,
    genre         TEXT NOT NULL,
    title         TEXT NOT NULL,
    review_count  INTEGER NOT NULL DEFAULT 0,
    avg_rating    REAL NOT NULL DEFAULT 0.0,
    total_likes   INTEGER NOT NULL DEFAULT 0,
    total_dislikes INTEGER NOT NULL DEFAULT 0,
    trend_score   REAL NOT NULL DEFAULT 0.0,        -- computed: f(review_count, avg_rating, likes, dislikes)
    last_refreshed TEXT NOT NULL
);

-- ═══════════════════════════════════════════════
-- SQL VIEWs (lightweight reads on top of MV)
-- ═══════════════════════════════════════════════

-- Trending: ordered by trend_score (all-time ranking)
CREATE VIEW vw_trending AS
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

-- Genre Rankings: for recommendations — ranks media within each genre
CREATE VIEW vw_genre_rankings AS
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

-- ═══════════════════════════════════════════════
-- TRIGGERS: notification generation
-- ═══════════════════════════════════════════════

-- On INSERT: notify all users subscribed to the review's media genre (except the author)
CREATE TRIGGER trg_review_notify_subscribers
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

-- On INSERT: auto-subscribe the reviewer to the media's genre (if not already subscribed)
CREATE TRIGGER trg_review_auto_subscribe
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

-- ═══════════════════════════════════════════════
-- TRIGGERS: materialized view refresh
-- These keep media_trending_mv in sync with
-- the reviews table (which includes the vote column).
-- ═══════════════════════════════════════════════

-- On review INSERT: upsert MV row for the affected media
CREATE TRIGGER trg_mv_review_insert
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
        review_count  = excluded.review_count,
        avg_rating    = excluded.avg_rating,
        total_likes   = excluded.total_likes,
        total_dislikes= excluded.total_dislikes,
        trend_score   = (excluded.review_count * 0.3) + (excluded.avg_rating * 0.4) + ((excluded.total_likes - excluded.total_dislikes) * 0.3),
        last_refreshed= excluded.last_refreshed;
END;

-- No separate vote triggers — vote is a column on reviews, aggregated by trg_mv_review_insert

-- ═══════════════════════════════════════════════
-- PERFORMANCE INDEXES
-- ═══════════════════════════════════════════════

CREATE INDEX idx_reviews_user       ON reviews(user_id);
CREATE INDEX idx_reviews_media      ON reviews(media_id);
CREATE INDEX idx_reviews_rating     ON reviews(rating);
CREATE INDEX idx_reviews_vote       ON reviews(vote);           -- for like/dislike aggregation
CREATE INDEX idx_reviews_date       ON reviews(created_at);
CREATE INDEX idx_media_type         ON media(media_type);
CREATE INDEX idx_media_genre        ON media(genre);
CREATE INDEX idx_sessions_pid       ON sessions(pid);
CREATE INDEX idx_sessions_user      ON sessions(user_id);
CREATE INDEX idx_genre_sub_user     ON genre_subscriptions(user_id);
CREATE INDEX idx_genre_sub_genre    ON genre_subscriptions(genre);
CREATE INDEX idx_notif_user_read    ON notifications(user_id, is_read);
CREATE INDEX idx_notif_created      ON notifications(created_at);
CREATE INDEX idx_mv_genre           ON media_trending_mv(genre);
CREATE INDEX idx_mv_trend_score     ON media_trending_mv(trend_score DESC);
```

---

## Key Concurrency & Async Design

```text
┌──────────────────────────────────────────────────────┐
│     CLI Layer (persistent REPL + PID: os.getpid())   │
│  User types commands in a loop:                      │
│  `import <file>` → bulk review import                │
│  `review add`    → single review (rating + vote)     │
│  `review list`   → browse/search/filter reviews      │
└──────────────┬───────────────────────────────────────┘
               │ awaits async service methods
┌──────────────▼───────────────────────────────────────┐
│        asyncio Event Loop (asyncio.run())             │
│                                                       │
│  ┌─────────────────────────────────────────────┐     │
│  │ NotificationPoller (asyncio.create_task)     │     │
│  │ Polls notifications table every N seconds    │     │
│  │ Updates shared count variable                │     │
│  └─────────────────────────────────────────────┘     │
│                                                       │
│  ReviewService / MediaService (async)                 │
│    → bulk imports delegate to ThreadPoolExecutor      │
│      via loop.run_in_executor()                       │
└──────────────┬───────────────────────────────────────┘
               │
┌──────────────▼───────────────────────────────────────┐
│              TaskRunner                              │
│  Groups reviews by media_type                        │
│  Submits each group to WorkerPool                    │
│  Aggregates results: {success, failed, skipped}      │
└──────────────┬───────────────────────────────────────┘
               │
┌──────────────▼───────────────────────────────────────┐
│  WorkerPool (ThreadPoolExecutor + run_in_executor)    │
│  Thread 1: process Movie reviews                     │
│  Thread 2: process WebShow reviews                   │
│  Thread 3: process Song reviews                      │
│  Each thread → validates → creates entity via        │
│    factory → writes to SQLite via aiosqlite           │
└──────────────┬───────────────────────────────────────┘
               │ all writes go through
┌──────────────▼───────────────────────────────────────┐
│       aiosqlite Connection Manager                    │
│  Internal connection thread serialises writes         │
│  WAL mode enables concurrent reads                   │
│  async with aiosqlite.connect() as db                 │
│                                                       │
│  Triggers auto-fire on INSERT only:                   │
│    → trg_review_notify_subscribers → notifications    │
│    → trg_review_auto_subscribe → genre_subscriptions  │
│    → trg_mv_review_insert → MV (counts + votes)      │
└──────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────┐
│        Materialized View Data Flow                    │
│                                                       │
│  reviews (includes vote column)                       │
│       │ (trigger on INSERT only)                       │
│       ▼                                               │
│  media_trending_mv (table — pre-aggregated stats)     │
│       │                                               │
│       ├──▶ vw_trending  (VIEW — ordered by score)     │
│       └──▶ vw_genre_rankings (VIEW — ranked by genre) │
│                                                       │
│  trend_score = review_count×0.3 + avg_rating×0.4      │
│              + (likes − dislikes)×0.3                  │
└──────────────────────────────────────────────────────┘
```

---

## Complexity Tracking

> No constitutional violations identified. All architectural decisions align with the 14 principles. Scope reduced to 3 pillars (Multithreading, Database SQL, CLI/TUI) — simpler than the full spec.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| *None*    | —          | —                                    |
