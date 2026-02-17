# Implementation Tasks: Media Review System (CLI)

**Branch**: `001-media-review-system` | **Generated**: 2026-02-17
**Source**: `specs/001-media-review-system/plan.md`
**Total Tasks**: 60 | **Phases**: 0–5

---

## How to Use This File

- Tasks are ordered by dependency — complete them **top to bottom** within each phase.
- Each task lists its **deliverables** (files to create/modify) and **acceptance criteria** (how to verify it's done).
- A task is **done** when all its acceptance criteria pass.
- **Do not skip ahead** — each phase's gate must pass before starting the next phase.
- Cross-references to plan.md sections and specification.md user stories (US) / functional requirements (FR) / success criteria (SC) are provided where applicable.

---

## Phase 0 — Research & Environment Setup

> **Goal**: Set up the project, install dependencies, and document key design decisions.

### Task 0.1 — Initialize Project with uv

**Deliverables**:
- `pyproject.toml` — project metadata, Python 3.11 requirement, dependencies
- `.gitignore` — Python, SQLite, IDE ignores
- `README.md` — placeholder with project name

**Acceptance Criteria**:
- [ ] `uv sync` runs without errors
- [ ] Dependencies installed: `aiosqlite`, `bcrypt`, `Faker`, `pytest`, `pytest-asyncio`, `pytest-cov`, `pytest-mock`
- [ ] `python --version` confirms 3.11+
- [ ] Git repo initialized with initial commit

---

### Task 0.2 — Research & Document aiosqlite Patterns

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on aiosqlite

**Acceptance Criteria**:
- [ ] Documents `async with aiosqlite.connect()` usage
- [ ] Documents WAL mode activation (`PRAGMA journal_mode=WAL`)
- [ ] Documents how aiosqlite internally wraps sqlite3 in a background thread
- [ ] Documents integration with `asyncio.run()` for the REPL event loop
- [ ] Includes code snippet for async context manager pattern

---

### Task 0.3 — Research & Document ThreadPoolExecutor + asyncio Bridging

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on threading

**Acceptance Criteria**:
- [ ] Documents `loop.run_in_executor()` pattern
- [ ] Documents `concurrent.futures.ThreadPoolExecutor` configuration
- [ ] Explains how worker threads submit results back to the asyncio event loop
- [ ] Includes code snippet for bridging

---

### Task 0.4 — Research & Document PID-Based Session Model

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on sessions

**Acceptance Criteria**:
- [ ] Documents `os.getpid()` usage for session tracking
- [ ] Documents stale PID detection strategy (`os.kill(pid, 0)` or `/proc` check)
- [ ] Documents session lifecycle: anonymous start → login records PID → logout/kill cleans up
- [ ] Documents no-TTL design (session ends only on logout or process death)

---

### Task 0.5 — Research & Document Materialized View Strategy

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on materialized views

**Acceptance Criteria**:
- [ ] Documents why SQLite lacks native MATERIALIZED VIEW
- [ ] Documents the "real table + trigger" emulation pattern
- [ ] Documents `media_trending_mv` table structure and trigger refresh logic
- [ ] Documents `vw_trending` and `vw_genre_rankings` VIEW definitions on top
- [ ] Documents trend score formula: `review_count×0.3 + avg_rating×0.4 + (likes−dislikes)×0.3`

---

### Task 0.6 — Research & Document Faker Seeding Strategy

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on Faker seeding

**Acceptance Criteria**:
- [ ] Documents seeding 20 movies, 20 web shows, 20 songs (60 total) on first DB creation
- [ ] Documents idempotency — no duplicate seeding on re-run
- [ ] Documents which Faker providers to use for realistic media data
- [ ] Documents integration with `MediaFactory` for entity creation

---

### Task 0.7 — Design REPL Session Flow

**Deliverables**:
- `specs/001-media-review-system/research.md` — section on REPL design

**Acceptance Criteria**:
- [ ] Documents the 8-step REPL flow (from plan.md Phase 4)
- [ ] Documents anonymous start → read commands available → auth gates writes
- [ ] Documents `@require_auth` decorator behavior
- [ ] Documents notification alert banner between commands

---

### 🚪 Phase 0 Gate
- [ ] `uv sync` succeeds, all dependencies installed
- [ ] `research.md` covers all 6 research topics with code snippets
- [ ] Constitution check passes (verified in plan.md)

---

## Phase 1 — Domain & Foundation

> **Goal**: Build the pure domain layer (entities, enums, value objects, exceptions, interfaces), factories, decorators, and shared utilities. Zero database or CLI code.

### Task 1.1 — Create Enums

**Deliverables**:
- `src/domain/enums.py`

**Acceptance Criteria**:
- [ ] `MediaType` enum: `movie`, `web_show`, `song`
- [ ] `Genre` enum: covers all genres used in the system
- [ ] `VoteType` enum: `like`, `dislike`
- [ ] `SortField` enum: `rating`, `date`
- [ ] `SortOrder` enum: `asc`, `desc`
- [ ] All enums are importable and have string values

**Tests**: `tests/unit/domain/test_enums.py`

---

### Task 1.2 — Create Exception Hierarchy

**Deliverables**:
- `src/domain/exceptions.py`

**Acceptance Criteria**:
- [ ] `AppError` base exception with message
- [ ] Subclasses: `ValidationError`, `EntityNotFoundError`, `DuplicateEntityError`, `RepositoryError`, `AuthenticationError`, `ServiceError`, `FactoryError`, `ConcurrencyError`
- [ ] Each exception carries a descriptive default message
- [ ] All exceptions are importable from `domain.exceptions`

**Tests**: `tests/unit/domain/test_exceptions.py`
**Ref**: Plan §X (Unified Error Hierarchy)

---

### Task 1.3 — Create Base Entity

**Deliverables**:
- `src/domain/entities/__init__.py`
- `src/domain/entities/base_entity.py`

**Acceptance Criteria**:
- [ ] Abstract `BaseEntity` with `id: str`, `created_at: str`, `updated_at: str | None`
- [ ] Auto-generates UUID `id` if not provided
- [ ] Auto-sets `created_at` to current ISO datetime if not provided

**Tests**: `tests/unit/domain/test_entities.py` (partial — base entity tests)

---

### Task 1.4 — Create Media Entities

**Deliverables**:
- `src/domain/entities/media.py`

**Acceptance Criteria**:
- [ ] Abstract `BaseMedia(BaseEntity)` with: `title`, `media_type`, `genre`, `created_at`
- [ ] `Movie(BaseMedia)` with: `year: int | None`, `director: str | None`
- [ ] `WebShow(BaseMedia)` with: `seasons: int | None`, `platform: str | None`
- [ ] `Song(BaseMedia)` with: `artist: str | None`, `album: str | None`
- [ ] Each subclass sets `media_type` from `MediaType` enum
- [ ] Validation: `title` required, `genre` required

**Tests**: `tests/unit/domain/test_entities.py` (media entity tests)
**Ref**: FR-001, FR-003, FR-004, FR-005

---

### Task 1.5 — Create Review Entity

**Deliverables**:
- `src/domain/entities/review.py`

**Acceptance Criteria**:
- [ ] `Review(BaseEntity)` with: `user_id`, `media_id`, `rating`, `vote` (VoteType), `body`, `created_at`
- [ ] Validation: `rating` between 1–5, `vote` must be valid VoteType, `body` non-empty
- [ ] No `updated_at` — reviews are INSERT-only

**Tests**: `tests/unit/domain/test_entities.py` (review entity tests)
**Ref**: FR-002, FR-009, FR-010

---

### Task 1.6 — Create User, Notification, GenreSubscription Entities

**Deliverables**:
- `src/domain/entities/user.py`
- `src/domain/entities/notification.py`
- `src/domain/entities/genre_subscription.py`

**Acceptance Criteria**:
- [ ] `User(BaseEntity)` with: `username`, `password_hash`, `created_at`, `last_login: str | None`
- [ ] `Notification(BaseEntity)` with: `user_id`, `review_id`, `media_title`, `genre`, `reviewer`, `event_type`, `is_read: bool`, `created_at`
- [ ] `GenreSubscription(BaseEntity)` with: `user_id`, `genre`, `created_at`

**Tests**: `tests/unit/domain/test_entities.py` (remaining entity tests)
**Ref**: FR-017, FR-030, FR-033

---

### Task 1.7 — Create Value Objects

**Deliverables**:
- `src/domain/value_objects.py`

**Acceptance Criteria**:
- [ ] `Rating` value object: wraps int, validates 1–5
- [ ] `TextContent` value object: wraps str, validates non-empty + max length
- [ ] Immutable (frozen dataclass or `__slots__`)
- [ ] Convenience factory methods for creation with validation

**Tests**: `tests/unit/domain/test_entities.py` (value object tests)
**Ref**: FR-012

---

### Task 1.8 — Create Interface Contracts (Repository ABCs)

**Deliverables**:
- `src/domain/interfaces/repositories.py`

**Acceptance Criteria**:
- [ ] `IMediaRepository` ABC: `seed_bulk`, `get_by_id`, `get_all`, `search_by_keyword`
- [ ] `IReviewRepository` ABC: `create`, `get_by_id`, `get_all`, `get_by_user`, `get_statistics`
- [ ] `IUserRepository` ABC: `create`, `get_by_username`, `get_by_id`, `update_last_login`, `create_session`, `get_session_by_pid`, `cleanup_stale_pids`
- [ ] `INotificationRepository` ABC: `get_unread_by_user`, `mark_as_read`, `count_unread`
- [ ] `IGenreSubscriptionRepository` ABC: `subscribe`, `unsubscribe`, `get_by_user`, `get_subscribers_by_genre`
- [ ] All methods typed with `async def` signatures

**Ref**: Plan §IX (Interface Contracts)

---

### Task 1.9 — Create Interface Contracts (Service ABCs)

**Deliverables**:
- `src/domain/interfaces/services.py`

**Acceptance Criteria**:
- [ ] `IReviewService` ABC: `create_review`, `bulk_import`, `get_reviews`, `get_statistics`
- [ ] `IMediaService` ABC: `get_media`, `search`, `get_trending`
- [ ] `IUserService` ABC: `register`, `login`, `logout`, `get_profile`
- [ ] `IRecommendationService` ABC: `get_recommendations`
- [ ] `INotificationService` ABC: `get_notifications`, `subscribe`, `unsubscribe`, `get_subscriptions`
- [ ] All methods typed with `async def` signatures

**Ref**: Plan §IX (Interface Contracts)

---

### Task 1.10 — Create MediaFactory

**Deliverables**:
- `src/factories/media_factory.py`

**Acceptance Criteria**:
- [ ] Registry-based factory: `register(media_type, class)` + `create(media_type, **kwargs)`
- [ ] Pre-registers `Movie`, `WebShow`, `Song`
- [ ] Raises `FactoryError` for unknown media types
- [ ] New types addable via `register()` — no modification to existing code (Open-Closed)

**Tests**: `tests/unit/factories/test_media_factory.py`
**Ref**: FR-028, FR-029, Plan §III

---

### Task 1.11 — Create ReviewFactory

**Deliverables**:
- `src/factories/review_factory.py`

**Acceptance Criteria**:
- [ ] `create(user_id, media_id, rating, vote, body)` → validated `Review` entity
- [ ] Validates rating (1–5), vote (like/dislike), body (non-empty, max length)
- [ ] Raises `ValidationError` on invalid input

**Tests**: `tests/unit/factories/test_review_factory.py`
**Ref**: FR-002, FR-012

---

### Task 1.12 — Create Decorators

**Deliverables**:
- `src/decorators/logging.py` — `@log_action`
- `src/decorators/validation.py` — `@validate_input`
- `src/decorators/performance.py` — `@track_performance`
- `src/decorators/auth.py` — `@require_auth`

**Acceptance Criteria**:
- [ ] `@log_action`: logs method entry (with args), exit (with result), and errors
- [ ] `@validate_input`: validates method arguments against a schema before execution
- [ ] `@track_performance`: measures and logs execution time
- [ ] `@require_auth`: checks session state — if unauthenticated, prints `"Please sign in first"` and skips execution
- [ ] All decorators work with both sync and async functions

**Tests**: `tests/unit/decorators/test_logging.py`, `test_validation.py`, `test_performance.py`
**Ref**: Plan §IV (Decorator-Driven Cross-Cutting)

---

### Task 1.13 — Create Shared Utilities

**Deliverables**:
- `src/shared/config.py` — `Settings` singleton
- `src/shared/constants.py` — app-wide constants
- `src/shared/logger.py` — centralized logger
- `src/shared/validators.py` — reusable validation functions
- `src/shared/formatters.py` — date/table formatting
- `src/shared/hashing.py` — bcrypt password hashing/verification
- `src/shared/file_parser.py` — bulk review file parser (JSON/CSV, row schema: `media_title, rating, vote, body`)

**Acceptance Criteria**:
- [ ] `Settings` singleton with: `db_path`, `thread_pool_size`, `page_size`, `poll_interval`. Env-var overrides supported.
- [ ] `constants.py`: `RATING_MIN=1`, `RATING_MAX=5`, `MAX_BODY_LENGTH`, display symbols
- [ ] `logger.py`: configured logger used by `@log_action`
- [ ] `validators.py`: `validate_rating()`, `validate_text()`, `validate_required()`
- [ ] `formatters.py`: `format_date()`, `format_table()`
- [ ] `hashing.py`: `hash_password()`, `verify_password()` using bcrypt
- [ ] `file_parser.py`: `parse_review_file(path)` → list of dicts with `media_title, rating, vote, body`. Supports JSON and CSV. CSV must have header row.

**Tests**: `tests/unit/shared/test_validators.py`, `test_formatters.py`, `test_config.py`
**Ref**: Plan §II, §VII, FR-024

---

### Task 1.14 — Create Faker Media Seeder

**Deliverables**:
- `src/shared/seeder.py`

**Acceptance Criteria**:
- [ ] `seed_media(repository: IMediaRepository)` → seeds 20 movies, 20 web shows, 20 songs (60 total)
- [ ] Uses `Faker` for realistic titles, names, years, genres
- [ ] Uses `MediaFactory` to create entity instances
- [ ] Idempotent — checks if media already exists before seeding (no duplicates on re-run)
- [ ] Async function (calls `repository.seed_bulk()`)

**Tests**: (integration test in Phase 2 — requires real repo)
**Ref**: FR-013, FR-014, FR-015, FR-016, US-16

---

### Task 1.15 — Document SQLite Schema Design

**Deliverables**:
- `specs/001-media-review-system/data-model.md`

**Acceptance Criteria**:
- [ ] Full DDL for all 6 tables + 1 MV table (copy from plan.md SQL schema section)
- [ ] Entity relationship descriptions
- [ ] Index listing with rationale
- [ ] Trigger descriptions with behavior
- [ ] VIEW definitions with purpose

---

### Task 1.16 — Create Package Init Files & Quickstart Doc

**Deliverables**:
- All `__init__.py` files for `src/`, `domain/`, `entities/`, `interfaces/`, `repositories/`, `services/`, `factories/`, `decorators/`, `shared/`, `threading/`, `cli/`, `cli/menus/`, `cli/helpers/`
- All `__init__.py` files for `tests/`, `tests/unit/`, and sub-packages
- `specs/001-media-review-system/quickstart.md`

**Acceptance Criteria**:
- [ ] All packages importable
- [ ] Quickstart doc covers: prerequisites, `uv sync`, running the app, running tests
- [ ] `conftest.py` created with placeholder fixtures

---

### 🚪 Phase 1 Gate
- [ ] All unit tests pass: `uv run pytest tests/unit/domain/ tests/unit/factories/ tests/unit/decorators/ tests/unit/shared/ -v`
- [ ] All entities, enums, exceptions, value objects, interfaces, factories, decorators, and shared utils are importable
- [ ] Zero dependencies on database or CLI code
- [ ] Type annotations on all public APIs

---

## Phase 2 — Repository Layer (Database / SQL)

> **Goal**: Implement the async SQLite persistence layer — connection manager, schema creation, all 5 repositories, triggers, views, materialized view, and Faker seeding.

### Task 2.1 — Async SQLite Connection Manager

**Deliverables**:
- `src/repositories/sqlite/connection.py`

**Acceptance Criteria**:
- [ ] `DatabaseManager` class with `async get_connection()` → `aiosqlite.Connection`
- [ ] Enables WAL mode on connection: `PRAGMA journal_mode=WAL`
- [ ] Enables foreign keys: `PRAGMA foreign_keys=ON`
- [ ] Async context manager support (`async with`)
- [ ] Connection reuse within a session (singleton-ish per app instance)

**Tests**: `tests/integration/test_sqlite_repos.py` (partial — connection tests)
**Ref**: Plan §VI

---

### Task 2.2 — SQLite Schema Creation (DDL + Triggers + Views + Indexes)

**Deliverables**:
- `src/repositories/sqlite/schema.py`
- `src/repositories/sqlite/views.py`

**Acceptance Criteria**:
- [ ] `schema.py`: `create_tables(db)` executes all DDL — 6 core tables + `media_trending_mv`
- [ ] All CHECK constraints present (`media_type`, `vote`, `rating`, `event_type`)
- [ ] All UNIQUE constraints present (`user_id+media_id` on reviews, `user_id+genre` on subscriptions)
- [ ] All FOREIGN KEY references present
- [ ] 3 triggers created: `trg_review_notify_subscribers`, `trg_review_auto_subscribe`, `trg_mv_review_insert`
- [ ] `trg_mv_review_insert` computes `trend_score` on both INSERT and ON CONFLICT paths (no `0.0` bug)
- [ ] `views.py`: `create_views(db)` creates `vw_trending` and `vw_genre_rankings`
- [ ] 15 indexes created as specified in plan.md
- [ ] Idempotent: `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`, `CREATE VIEW IF NOT EXISTS`, `CREATE TRIGGER IF NOT EXISTS`

**Tests**: `tests/integration/test_triggers.py` (trigger behavior)
**Ref**: Plan SQL Schema section, FR-006, FR-030, FR-031, FR-035, FR-036

---

### Task 2.3 — Base Repository

**Deliverables**:
- `src/repositories/base_repository.py`

**Acceptance Criteria**:
- [ ] Abstract `BaseRepository` with `db: DatabaseManager` injected
- [ ] Shared helper methods: `_execute`, `_fetch_one`, `_fetch_all` (wrapping aiosqlite calls)
- [ ] Proper error handling → raises `RepositoryError` on failures

---

### Task 2.4 — MediaRepository

**Deliverables**:
- `src/repositories/sqlite/media_repository.py`

**Acceptance Criteria**:
- [ ] Implements `IMediaRepository`
- [ ] `seed_bulk(media_list)`: inserts multiple media rows (used by Faker seeder)
- [ ] `get_by_id(id)` → `BaseMedia | None`
- [ ] `get_all(page, page_size, media_type?, genre?)` → paginated list
- [ ] `search_by_keyword(keyword)` → matches against `title` using `LIKE`
- [ ] Returns domain entities (not raw rows) — uses `MediaFactory` for reconstruction

**Tests**: `tests/integration/test_sqlite_repos.py` (media repo tests)
**Ref**: FR-016

---

### Task 2.5 — ReviewRepository

**Deliverables**:
- `src/repositories/sqlite/review_repository.py`

**Acceptance Criteria**:
- [ ] Implements `IReviewRepository`
- [ ] `create(review)`: INSERT with vote column. On UNIQUE violation → returns skip signal (not exception) for bulk import compatibility
- [ ] `get_by_id(id)` → `Review | None`
- [ ] `get_all(page, page_size, genre?, sort_field?, sort_order?, search?, user_id?)` → paginated, filtered, sorted. `search` does `LIKE` on title+body (joins `media`). `user_id` filter for `--mine`.
- [ ] `get_by_user(user_id)` → all reviews by user
- [ ] `get_statistics(user_id)` → total count, avg rating, genre distribution, streak (via SQL `LAG` window function over distinct dates)
- [ ] INSERT only — no `update` or `delete` methods

**Tests**: `tests/integration/test_sqlite_repos.py` (review repo tests)
**Ref**: FR-002, FR-007, FR-009, FR-010, FR-042

---

### Task 2.6 — UserRepository

**Deliverables**:
- `src/repositories/sqlite/user_repository.py`

**Acceptance Criteria**:
- [ ] Implements `IUserRepository`
- [ ] `create(user)` → INSERT user row
- [ ] `get_by_username(username)` → `User | None`
- [ ] `get_by_id(id)` → `User | None`
- [ ] `update_last_login(user_id)` → updates `last_login` timestamp
- [ ] `create_session(user_id, pid)` → INSERT session row
- [ ] `get_session_by_pid(pid)` → session row or None
- [ ] `delete_session(session_id)` → removes session row
- [ ] `cleanup_stale_pids()` → removes sessions where PID process is dead

**Tests**: `tests/integration/test_sqlite_repos.py` (user repo tests)
**Ref**: FR-017, FR-018, FR-022

---

### Task 2.7 — NotificationRepository

**Deliverables**:
- `src/repositories/sqlite/notification_repository.py`

**Acceptance Criteria**:
- [ ] Implements `INotificationRepository`
- [ ] `get_unread_by_user(user_id)` → list of unread `Notification` entities
- [ ] `mark_as_read(notification_ids)` → sets `is_read=1` for given IDs
- [ ] `count_unread(user_id)` → integer count

**Tests**: `tests/integration/test_sqlite_repos.py` (notification repo tests)
**Ref**: FR-034

---

### Task 2.8 — GenreSubscriptionRepository

**Deliverables**:
- `src/repositories/sqlite/genre_subscription_repository.py`

**Acceptance Criteria**:
- [ ] Implements `IGenreSubscriptionRepository`
- [ ] `subscribe(user_id, genre)` → INSERT OR IGNORE
- [ ] `unsubscribe(user_id, genre)` → DELETE row
- [ ] `get_by_user(user_id)` → list of subscribed genres
- [ ] `get_subscribers_by_genre(genre)` → list of user_ids

**Tests**: `tests/integration/test_sqlite_repos.py` (subscription repo tests)
**Ref**: FR-033

---

### Task 2.9 — Integration Tests: Triggers, Views, Seeder

**Deliverables**:
- `tests/integration/test_triggers.py`
- `tests/integration/test_sqlite_repos.py` (finalize)

**Acceptance Criteria**:
- [ ] `trg_review_notify_subscribers`: inserting a review creates notifications for genre-subscribed users (excluding author)
- [ ] `trg_review_auto_subscribe`: inserting a review auto-subscribes the reviewer to the media's genre
- [ ] `trg_mv_review_insert`: inserting a review upserts `media_trending_mv` with correct counts, avg, likes/dislikes, and trend score (including first review — no `0.0` bug)
- [ ] `vw_trending`: returns media ordered by trend score DESC
- [ ] `vw_genre_rankings`: returns media ranked within each genre
- [ ] Faker seeder populates 60 media items on empty DB and skips on populated DB
- [ ] All repository CRUD operations pass with in-memory SQLite

**Ref**: FR-030, FR-031, FR-035, US-16

---

### 🚪 Phase 2 Gate
- [ ] All integration tests pass: `uv run pytest tests/integration/ -v`
- [ ] All 3 triggers fire correctly on review INSERT
- [ ] Both VIEWs return correct data
- [ ] Faker seeder populates 60 items idempotently
- [ ] All 5 repositories pass CRUD tests
- [ ] Phase 1 tests still pass

---

## Phase 3 — Service Layer & Multithreading

> **Goal**: Implement all business logic services, the threading module, and the notification poller.

### Task 3.1 — ServiceFactory

**Deliverables**:
- `src/factories/service_factory.py`

**Acceptance Criteria**:
- [ ] Wires `DatabaseManager` → repositories → services via constructor injection
- [ ] Single factory method creates all services with proper dependency wiring
- [ ] Returns a container/dict of all service instances

**Ref**: Plan §III, §VIII

---

### Task 3.2 — ReviewService

**Deliverables**:
- `src/services/review_service.py`

**Acceptance Criteria**:
- [ ] Implements `IReviewService`
- [ ] `create_review(user_id, media_id, rating, vote, body)` → uses `ReviewFactory`, delegates to `ReviewRepository`. Rejects duplicates with `DuplicateEntityError`. INSERT-only.
- [ ] `bulk_import(user_id, file_path)` → parses file via `file_parser`, dispatches to `TaskRunner` for per-media-type threaded processing. Returns `{success, failed, skipped}` summary.
- [ ] `get_reviews(page, genre?, sort?, search?, user_id?)` → delegates to repo with filters
- [ ] `get_review(id)` → single review detail
- [ ] `get_statistics(user_id)` → total, avg rating, genre distribution, streak

**Tests**: `tests/unit/services/test_review_service.py` (mocked repo)
**Ref**: FR-002, FR-007, FR-009, FR-024, FR-027, FR-042, US-1, US-2, US-3, US-14

---

### Task 3.3 — MediaService

**Deliverables**:
- `src/services/media_service.py`

**Acceptance Criteria**:
- [ ] Implements `IMediaService`
- [ ] `get_media(id)` → single media detail
- [ ] `get_all_media(page, media_type?, genre?)` → paginated list
- [ ] `search(keyword)` → keyword search across titles
- [ ] `get_trending()` → queries `vw_trending` VIEW (all-time ranking)
- [ ] `seed_if_empty()` → calls `seeder.seed_media()` if media table is empty
- [ ] Read-only — no create/update/delete exposed

**Tests**: `tests/unit/services/test_media_service.py` (mocked repo)
**Ref**: FR-016, US-11, US-16

---

### Task 3.4 — UserService

**Deliverables**:
- `src/services/user_service.py`

**Acceptance Criteria**:
- [ ] Implements `IUserService`
- [ ] `register(username, password)` → hashes password via bcrypt, creates user, auto-logs in (records PID, starts poller)
- [ ] `login(username, password)` → verifies credentials, records PID via `os.getpid()`, starts `NotificationPoller`
- [ ] `logout(session_id)` → cancels poller task, deletes session row
- [ ] `get_profile(user_id)` → user info + stats (delegates to `ReviewService.get_statistics`)
- [ ] `cleanup_stale_sessions()` → called on startup, removes dead PIDs
- [ ] Manages session state (current user ID, session ID, authenticated flag)

**Tests**: `tests/unit/services/test_user_service.py` (mocked repo)
**Ref**: FR-017, FR-018, FR-019, FR-022, US-12

---

### Task 3.5 — RecommendationService

**Deliverables**:
- `src/services/recommendation_service.py`

**Acceptance Criteria**:
- [ ] Implements `IRecommendationService`
- [ ] `get_recommendations(user_id)` → queries `vw_genre_rankings` VIEW filtered by user's subscribed genres, excludes media already reviewed by user, returns top-ranked per genre
- [ ] Returns empty message if no subscriptions
- [ ] Returns "explore other genres" message if all subscribed media reviewed

**Tests**: `tests/unit/services/test_recommendation_service.py` (mocked repo)
**Ref**: FR-011, US-10

---

### Task 3.6 — NotificationService

**Deliverables**:
- `src/services/notification_service.py`

**Acceptance Criteria**:
- [ ] Implements `INotificationService`
- [ ] `get_notifications(user_id)` → fetches unread, auto-marks as read, returns list
- [ ] `subscribe(user_id, genre)` → delegates to `GenreSubscriptionRepository`
- [ ] `unsubscribe(user_id, genre)` → delegates to `GenreSubscriptionRepository`
- [ ] `get_subscriptions(user_id)` → list of subscribed genres

**Tests**: `tests/unit/services/test_notification_service.py` (mocked repo)
**Ref**: FR-032, FR-033, FR-034, US-15

---

### Task 3.7 — ExportService

**Deliverables**:
- `src/services/export_service.py`

**Acceptance Criteria**:
- [ ] `export_reviews(user_id, format, output_path)` → exports user's reviews with full media details
- [ ] Supports JSON and CSV formats
- [ ] JSON: array of objects with all review + media fields
- [ ] CSV: header row + data rows with all review + media fields
- [ ] Returns empty export with message if user has no reviews

**Tests**: `tests/unit/services/test_export_service.py` (mocked repo)
**Ref**: FR-038, US-13

---

### Task 3.8 — WorkerPool

**Deliverables**:
- `src/threading/worker_pool.py`

**Acceptance Criteria**:
- [ ] Wraps `ThreadPoolExecutor` with configurable `max_workers` (from `Settings`)
- [ ] `submit(callable, *args)` → submits work to pool
- [ ] `collect_results()` → gathers all futures, aggregates successes/failures
- [ ] Bridges with asyncio via `loop.run_in_executor()`
- [ ] Proper shutdown/cleanup

**Tests**: `tests/unit/threading/test_worker_pool.py`
**Ref**: FR-023, FR-026

---

### Task 3.9 — TaskRunner

**Deliverables**:
- `src/threading/task_runner.py`

**Acceptance Criteria**:
- [ ] `run(review_items, user_id)` → groups items by `media_type`, dispatches each group to `WorkerPool`
- [ ] Per-group processing: validates → looks up media by title → creates review via factory → persists
- [ ] Aggregates results: `{success: int, failed: int, skipped: int}`
- [ ] Duplicates (same user+media) counted as `skipped`, not `failed`
- [ ] Invalid data counted as `failed`

**Tests**: `tests/unit/threading/test_task_runner.py`
**Ref**: FR-025, FR-027

---

### Task 3.10 — NotificationPoller

**Deliverables**:
- `src/threading/notification_poller.py`

**Acceptance Criteria**:
- [ ] `NotificationPoller` class with `start(user_id)` and `stop()` methods
- [ ] Runs as `asyncio.create_task` — NOT a thread
- [ ] Polls `NotificationRepository.count_unread(user_id)` every N seconds (configurable via `Settings.poll_interval`)
- [ ] Stores count in a shared variable (readable by REPL loop)
- [ ] `stop()` cancels the asyncio task cleanly
- [ ] Started on login, stopped on logout

**Tests**: `tests/integration/test_notification_poller.py`
**Ref**: FR-032, US-15

---

### Task 3.11 — Base Service

**Deliverables**:
- `src/services/base_service.py`

**Acceptance Criteria**:
- [ ] Abstract `BaseService` with shared patterns (logging, error handling)
- [ ] Constructor accepts repository interfaces

---

### Task 3.12 — Concurrent Submission Integration Test

**Deliverables**:
- `tests/integration/test_threading.py`
- `tests/integration/test_bulk_import.py`

**Acceptance Criteria**:
- [ ] 50+ concurrent review writes via `run_in_executor` — no data corruption, no deadlocks
- [ ] Bulk import test: file with valid, duplicate, and invalid entries → correct summary counts
- [ ] Thread safety verified — aiosqlite serialises writes correctly

**Ref**: SC-008, SC-013

---

### 🚪 Phase 3 Gate
- [ ] All unit tests pass for services (mocked repos): `uv run pytest tests/unit/services/ -v`
- [ ] Threading unit tests pass: `uv run pytest tests/unit/threading/ -v`
- [ ] Concurrent submission integration test passes (50+ writes, zero corruption)
- [ ] Bulk import integration test passes (correct success/skip/fail counts)
- [ ] NotificationPoller integration test passes
- [ ] Phase 1 + Phase 2 tests still pass

---

## Phase 4 — CLI Layer

> **Goal**: Build the persistent REPL, argparse command parsing, all menu handlers, and CLI helpers. Zero business logic — all handlers delegate to services.

### Task 4.1 — CLI Entry Point & REPL Loop

**Deliverables**:
- `src/main.py`
- `src/cli/app.py`

**Acceptance Criteria**:
- [ ] `main.py`: calls `asyncio.run(app.run())`
- [ ] `app.py`: `run()` → initializes DB (schema + seed), cleans stale PIDs, enters REPL loop
- [ ] REPL loop: prints prompt `> `, reads input, parses with argparse, dispatches to handler
- [ ] Starts in unauthenticated state — read commands work immediately
- [ ] Handles `Ctrl+C` / `SIGTERM` → cleanup (delete session if authenticated), exit
- [ ] Handles unknown commands gracefully (prints help)
- [ ] After each command, checks poller count and prints notification banner if > 0

**Ref**: Plan Phase 4 REPL Flow steps 1–8

---

### Task 4.2 — Argparse Subparsers Setup

**Deliverables**:
- `src/cli/app.py` (extended)

**Acceptance Criteria**:
- [ ] Subparsers for: `login`, `register`, `review` (with sub-subparsers `add`, `list`, `show`), `trending`, `recommend`, `profile`, `export`, `notifications`, `subscribe`, `unsubscribe`, `import`, `menu`, `logout`
- [ ] `review list` accepts: `--genre`, `--sort`, `--page`, `--search`, `--mine`
- [ ] `review show` accepts: positional `<id>`
- [ ] `export` accepts: `--format`, `--output`
- [ ] `subscribe` / `unsubscribe` accept: positional `<genre>`
- [ ] `import` accepts: positional `<file>`
- [ ] Invalid args show help, not crash

---

### Task 4.3 — Auth Menu (login / register)

**Deliverables**:
- `src/cli/menus/auth_menu.py`

**Acceptance Criteria**:
- [ ] `login` handler: prompts username + password (via `getpass`), calls `UserService.login()`, prints success/failure
- [ ] `register` handler: prompts username + password + confirm password, calls `UserService.register()`, auto-logs in
- [ ] On success: prints welcome message, PID registered, poller started

**Ref**: US-1 (auth part), FR-017, FR-018

---

### Task 4.4 — Review Add Menu

**Deliverables**:
- `src/cli/menus/review_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] Prompts user to search/browse pre-seeded media and select by ID
- [ ] Prompts rating (1–5) with validation loop
- [ ] Prompts vote (like/dislike)
- [ ] Prompts review body text
- [ ] Calls `ReviewService.create_review()`, handles duplicate error
- [ ] Prints success confirmation

**Ref**: US-1, US-2, US-3, FR-002

---

### Task 4.5 — Review List Menu

**Deliverables**:
- `src/cli/menus/review_list_menu.py`

**Acceptance Criteria**:
- [ ] No auth required (except `--mine` flag)
- [ ] Accepts argparse flags: `--genre`, `--sort`, `--page`, `--search`, `--mine`
- [ ] `--mine` flag checks auth — prints "Please sign in first" if unauthenticated
- [ ] Displays paginated table: title, media type, rating, vote, date
- [ ] Pagination helper for next/prev/quit navigation
- [ ] Empty state message when no results

**Ref**: US-4, US-6, US-7, US-8, US-9, FR-007, SC-015, SC-016

---

### Task 4.6 — Review Detail Menu

**Deliverables**:
- `src/cli/menus/review_detail_menu.py`

**Acceptance Criteria**:
- [ ] No auth required
- [ ] `review show <id>` → full detail with all fields including like/dislike indicator
- [ ] "Review not found" for invalid IDs

**Ref**: US-5, FR-008

---

### Task 4.7 — Trending Menu

**Deliverables**:
- `src/cli/menus/trending_menu.py`

**Acceptance Criteria**:
- [ ] No auth required
- [ ] `trending` → displays all-time trending list from `vw_trending`
- [ ] Table format: rank, title, media type, genre, score, review count
- [ ] Empty state: "No trending media yet"

**Ref**: US-11, FR-036

---

### Task 4.8 — Recommendations Menu

**Deliverables**:
- `src/cli/menus/recommendations_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `recommend` → calls `RecommendationService.get_recommendations()`
- [ ] Displays results grouped by genre
- [ ] Handles no-subscriptions and all-reviewed edge cases with messages

**Ref**: US-10, FR-011

---

### Task 4.9 — Profile Menu

**Deliverables**:
- `src/cli/menus/profile_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `profile` → displays: total reviews, average rating, genre distribution, most active media type, review streak
- [ ] Streak shows consecutive UTC calendar days with ≥1 review, counted backward from today

**Ref**: US-12, FR-021, FR-042, SC-012

---

### Task 4.10 — Export Menu

**Deliverables**:
- `src/cli/menus/export_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `export [--format json] [--output reviews.json]` → calls `ExportService`
- [ ] Defaults: format=json, output=`reviews.json` in current directory
- [ ] Prints success message with file path
- [ ] Handles empty export case

**Ref**: US-13, FR-038

---

### Task 4.11 — Notifications Menu

**Deliverables**:
- `src/cli/menus/notifications_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `notifications` → lists unread notifications with: genre, media title, reviewer, timestamp
- [ ] Displayed notifications auto-marked as read (no `--mark-read` flag)
- [ ] Empty state: "No new notifications"

**Ref**: US-15, FR-034

---

### Task 4.12 — Subscriptions Menu

**Deliverables**:
- `src/cli/menus/subscriptions_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `subscribe <genre>` → subscribes user, prints confirmation
- [ ] `unsubscribe <genre>` → unsubscribes user, prints confirmation
- [ ] Invalid genre shows error

**Ref**: US-15, FR-033

---

### Task 4.13 — Bulk Import Menu

**Deliverables**:
- `src/cli/menus/bulk_import_menu.py`

**Acceptance Criteria**:
- [ ] Decorated with `@require_auth`
- [ ] `import <file>` → validates file exists, calls `ReviewService.bulk_import()`
- [ ] Shows progress indicator (dots or spinner)
- [ ] Prints summary: `✓ 45 success | ⊘ 3 skipped | ✗ 2 failed`
- [ ] File not found → clear error message

**Ref**: US-14, FR-024, FR-039, SC-013

---

### Task 4.14 — Home Menu

**Deliverables**:
- `src/cli/menus/home_menu.py`

**Acceptance Criteria**:
- [ ] `menu` → displays numbered command list
- [ ] Shows auth status indicator per command (🔓 = no auth, 🔒 = auth required)
- [ ] Shows current auth state (logged in as X / not logged in)

---

### Task 4.15 — CLI Helpers

**Deliverables**:
- `src/cli/helpers/display.py`
- `src/cli/helpers/prompts.py`
- `src/cli/helpers/pagination.py`

**Acceptance Criteria**:
- [ ] `display.py`: `print_table(headers, rows)`, `print_header(title)`, `print_divider()`
- [ ] `prompts.py`: `ask_text(prompt, required?)`, `ask_int(prompt, min, max)`, `ask_choice(options)`, `confirm(prompt)`
- [ ] `pagination.py`: `paginate(items, page, page_size)` → current page + "Page X of Y — [N]ext [P]rev [Q]uit"

---

### Task 4.16 — Logout & Session Cleanup

**Deliverables**:
- `src/cli/menus/auth_menu.py` (extended)
- `src/cli/app.py` (signal handlers)

**Acceptance Criteria**:
- [ ] `logout` → cancels poller, deletes session row, returns to unauthenticated state, prints confirmation
- [ ] Read commands still work after logout
- [ ] `Ctrl+C` handler → cleanup session if authenticated, then exit
- [ ] Stale PID cleanup on startup

**Ref**: FR-018, FR-022

---

### 🚪 Phase 4 Gate
- [ ] Manual CLI walkthrough of ALL commands succeeds
- [ ] Read commands work without auth: `review list`, `review show`, `trending`, `menu`
- [ ] Write commands blocked without auth: `review add`, `export`, `import`, `recommend`, `profile`, `notifications`, `subscribe`
- [ ] Login/register → write commands unlocked → logout → write commands blocked again
- [ ] Zero business logic in CLI files — all handlers call service methods
- [ ] All previous phase tests still pass

---

## Phase 5 — Integration, Polish & Documentation

> **Goal**: End-to-end testing, performance validation, stress tests, documentation, and final polish.

### Task 5.1 — End-to-End Integration Test

**Deliverables**:
- `tests/integration/test_e2e.py`

**Acceptance Criteria**:
- [ ] Full flow: `trending` (no auth) → `review list --search inception` (no auth) → `review add` (blocked) → `register` → `login` → `subscribe Action` → `review add` (success, picks pre-seeded media) → verify trigger notification → verify MV refresh → `review list` → `review list --mine` → filter/sort → `review show` → `trending` → `recommend` → `export` → `import <file>` → `notifications` (auto-marks read) → `logout` → `trending` (still works) → `review add` (blocked again)
- [ ] All assertions pass

**Ref**: Plan Phase 5, SC-001, SC-011

---

### Task 5.2 — Contract Tests

**Deliverables**:
- `tests/contract/test_repository_contracts.py`
- `tests/contract/test_service_contracts.py`

**Acceptance Criteria**:
- [ ] Every `IRepository` implementation honours its ABC — all abstract methods implemented
- [ ] Every `IService` implementation honours its ABC — all abstract methods implemented
- [ ] Async-compatible verification

---

### Task 5.3 — Threading Stress Test

**Deliverables**:
- `tests/integration/test_threading.py` (extended)

**Acceptance Criteria**:
- [ ] 50+ concurrent review writes via `run_in_executor`
- [ ] Zero data corruption — all expected rows present with correct data
- [ ] Zero deadlocks — test completes within timeout
- [ ] aiosqlite WAL mode enables concurrent reads during writes

**Ref**: SC-008

---

### Task 5.4 — Materialized View Consistency Test

**Deliverables**:
- `tests/integration/test_triggers.py` (extended)

**Acceptance Criteria**:
- [ ] After N review inserts (with mixed like/dislike votes), `vw_trending` returns correct aggregations
- [ ] `vw_genre_rankings` ranks correctly within each genre
- [ ] Trend score formula verified: `review_count×0.3 + avg_rating×0.4 + (likes−dislikes)×0.3`
- [ ] First review for any media computes correct trend score (not `0.0`)

**Ref**: FR-035, FR-037

---

### Task 5.5 — Performance Validation

**Deliverables**:
- `tests/integration/test_performance.py` (new)

**Acceptance Criteria**:
- [ ] Seed 10k reviews across 60 media items
- [ ] `review list` with pagination: <200ms
- [ ] `review list --search`: <200ms
- [ ] `trending`: <200ms (hits MV, no full scan)
- [ ] `recommend`: <200ms (hits VIEW, no full scan)

**Ref**: SC-007

---

### Task 5.6 — README & Documentation

**Deliverables**:
- `README.md` (full)
- `specs/001-media-review-system/data-model.md` (finalize ERD)

**Acceptance Criteria**:
- [ ] README: project overview, architecture diagram, prerequisites, quickstart (`uv sync` → `uv run python -m src.main`), CLI command reference, testing instructions
- [ ] Data-model: entity relationship diagram, all tables with columns/types/constraints, trigger behavior, VIEW descriptions
- [ ] All commands documented with examples

---

### Task 5.7 — Git Workflow Finalization

**Deliverables**:
- Clean git history

**Acceptance Criteria**:
- [ ] All commits follow conventional format (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`)
- [ ] Feature branch `001-media-review-system` is clean
- [ ] All tests pass on final commit
- [ ] `.gitignore` covers: `__pycache__`, `*.pyc`, `*.db`, `.env`, `.venv`, `dist/`, `.pytest_cache/`

**Ref**: FR-040, FR-041

---

### 🚪 Phase 5 Gate (Final)
- [ ] **All tests green**: `uv run pytest --cov=src -v` → 100% of defined tests pass
- [ ] **Coverage**: Core services and repositories have meaningful test coverage
- [ ] **Constitution re-check**: All 14 principles still satisfied
- [ ] **Zero business logic in CLI layer** — verified by code review
- [ ] **Performance**: <200ms reads on 10k reviews
- [ ] **Concurrency**: 50+ simultaneous writes, zero corruption
- [ ] **Documentation**: README and data-model complete

---

## Task Summary

| Phase | Tasks | Focus |
|-------|-------|-------|
| **Phase 0** | 0.1 – 0.7 (7 tasks) | Project setup + research |
| **Phase 1** | 1.1 – 1.16 (16 tasks) | Domain layer + foundation |
| **Phase 2** | 2.1 – 2.9 (9 tasks) | Repository layer + DB |
| **Phase 3** | 3.1 – 3.12 (12 tasks) | Service layer + threading |
| **Phase 4** | 4.1 – 4.16 (16 tasks) | CLI layer |
| **Phase 5** | 5.1 – 5.7 (7 tasks) | Integration + polish |
| **Total** | **67 tasks** | |
