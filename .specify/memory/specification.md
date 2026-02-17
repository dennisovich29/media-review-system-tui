# Feature Specification: Media Review System (CLI)

**Feature Branch**: `001-media-review-system`  
**Created**: 2026-02-16  
**Status**: Draft  
**Input**: User description: "develop a cli based media review system that allows users to review movies, web shows and songs, store ratings and retrieve recommendations."

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Review a Movie (Priority: P1)

A user launches the CLI, signs in, runs `review add`, picks an existing Movie from the pre-seeded media catalog, enters a 1–5 rating, a like/dislike vote on the media, and a text review body. The system validates all inputs, stores the review (INSERT-only), and confirms success. The user is auto-subscribed to the movie's genre.

**Why this priority**: Reviewing a movie is the core use case — without it, the system delivers zero value.

**Independent Test**: Can be fully tested by adding a single movie review via the CLI and verifying the review appears in the stored data.

**Acceptance Scenarios**:

1. **Given** the user is authenticated, **When** the user runs `review add`, picks a Movie from pre-seeded media, and fills all required fields with valid data, **Then** the review is persisted and a success confirmation is displayed.
2. **Given** the user is adding a review, **When** they enter an invalid rating (e.g., 0 or 6), **Then** the system shows a validation error and prompts re-entry without losing other fields.
3. **Given** the user has already reviewed this movie, **When** they try to review it again, **Then** the system rejects the duplicate with a clear message (one review per user per media).

---

### User Story 2 – Review a Web Show (Priority: P1)

A user runs `review add`, picks an existing Web Show from the pre-seeded catalog, enters a 1–5 rating, a like/dislike vote, and a text review body. The system validates, stores (INSERT-only), and confirms. Auto-subscribes the user to the genre.

**Why this priority**: Web shows are a first-class media type equal in importance to movies. Supports the same core flow extended to a different entity shape.

**Independent Test**: Can be tested by adding a web show review and verifying persistence and display independently of movie reviews.

**Acceptance Scenarios**:

1. **Given** the user is authenticated, **When** the user adds a valid web show review, **Then** it is stored and confirmation is shown.

---

### User Story 3 – Review a Song (Priority: P1)

A user runs `review add`, picks an existing Song from the pre-seeded catalog, enters a 1–5 rating, a like/dislike vote, and a text review body. The system validates, stores (INSERT-only), and confirms. Auto-subscribes the user to the genre.

**Why this priority**: Songs are the third core media type. Completing this story means all three media types are reviewable, reaching feature parity.

**Independent Test**: Can be tested by adding a song review and confirming it is stored and retrievable separately from movies and web shows.

**Acceptance Scenarios**:

1. **Given** the user is authenticated, **When** the user adds a valid song review, **Then** it is stored and confirmation is shown.

---

### User Story 4 – View All Reviews (Priority: P1)

A user runs `review list` from the CLI. The system displays a paginated list of all stored reviews across all media types, showing title, media type, rating, and date. The user can scroll through pages. **No authentication required** — anyone can browse reviews.

**Why this priority**: Users must be able to see what has been reviewed. Without retrieval, stored reviews have no visibility.

**Independent Test**: Can be tested by pre-loading a set of reviews and confirming the list renders correctly with proper pagination.

**Acceptance Scenarios**:

1. **Given** reviews exist, **When** the user runs `review list`, **Then** a paginated list is displayed with title, media type, rating, and date.
2. **Given** no reviews exist, **When** the user runs `review list`, **Then** a friendly "No reviews yet" message is shown.
3. **Given** more reviews than one page allows, **When** the user navigates forward, **Then** the next page of results is displayed.

---

### User Story 5 – View Single Review Detail (Priority: P2)

The user runs `review show <id>` to see a review's full detail — all fields, the complete review body, the rating, and the like/dislike indicator. **No authentication required.**

**Why this priority**: Builds on Story 4; provides depth after the user has browsing capability.

**Independent Test**: Can be tested by selecting a known review and verifying all stored fields render correctly.

**Acceptance Scenarios**:

1. **Given** a review exists, **When** the user runs `review show <id>`, **Then** the full detail view is shown with all fields including the like/dislike vote.
2. **Given** the review ID does not exist, **Then** the system displays "Review not found."

---

### User Story 6 – Filter Reviews by Genre (Priority: P2)

The user can filter the review list by genre using `review list --genre Action`. **No authentication required.**

**Why this priority**: As the review list grows, filtering is essential for usability.

**Independent Test**: Can be tested by creating reviews of different genres and confirming the filter returns only the selected genre.

**Acceptance Scenarios**:

1. **Given** reviews of multiple genres exist, **When** the user filters by "Action", **Then** only action reviews are shown.
2. **Given** no reviews match the genre filter, **Then** an empty-state message is shown.

---

### User Story 7 – Sort Reviews (Priority: P2)

The user can sort the review list by rating or date using `review list --sort rating`. **No authentication required.**

**Why this priority**: Sorting enhances browsing and pairs naturally with filtering.

**Independent Test**: Can be tested by creating reviews with different dates and ratings and verifying sort order changes correctly.

**Acceptance Scenarios**:

1. **Given** multiple reviews exist, **When** the user sorts by rating descending, **Then** the highest-rated review appears first.
2. **Given** multiple reviews exist, **When** the user sorts by date ascending, **Then** the oldest review appears first.

---

### User Story 8 – Search Reviews by Keyword (Priority: P2)

The user can search reviews by keyword using `review list --search inception`. The system searches across media titles and review bodies, returning matching results. **No authentication required.**

**Why this priority**: Keyword search enhances discoverability in large review collections.

**Independent Test**: Can be tested by searching for a known word in a review title or body and verifying it appears in results.

**Acceptance Scenarios**:

1. **Given** a review for media titled "Inception" exists, **When** the user runs `review list --search Incep`, **Then** that review appears in results.
2. **Given** no reviews match the keyword, **Then** a "No results found" message is displayed.

---

### User Story 9 – View My Reviews (Priority: P2)

The authenticated user can filter the review list to show only their own reviews using `review list --mine`. **Requires authentication.**

**Why this priority**: Users need to see their own review history before using profile or export features.

**Independent Test**: Can be tested by having multiple users' reviews and verifying `--mine` returns only the current user's reviews.

**Acceptance Scenarios**:

1. **Given** User A and User B both have reviews, **When** User A runs `review list --mine`, **Then** only User A's reviews are shown.
2. **Given** the user has no reviews, **When** they run `review list --mine`, **Then** a "You haven't reviewed anything yet" message is shown.

---

### User Story 10 – Get Recommendations (Priority: P2)

The authenticated user runs `recommend`. The system queries `vw_genre_rankings` (a SQL VIEW over the materialized view) filtered by the user's genre subscriptions and returns top-ranked media per genre that the user hasn't reviewed yet. **Requires authentication** (needs user's genre subscriptions).

**Why this priority**: This is the key differentiator feature. Depends on having stored reviews to generate meaningful suggestions via genre subscriptions.

**Independent Test**: Can be tested by pre-loading reviews and genre subscriptions with clear patterns and verifying the recommendation output matches the user's subscribed genres.

**Acceptance Scenarios**:

1. **Given** the user is subscribed to Action and Sci-Fi, **When** they run `recommend`, **Then** the system shows top-ranked Action and Sci-Fi media from `vw_genre_rankings`.
2. **Given** the user has no genre subscriptions, **When** they run `recommend`, **Then** the system displays "Add some reviews first to get personalized recommendations."
3. **Given** the user has reviewed all media in their subscribed genres, **Then** the system shows "No new recommendations — explore other genres!"

---

### User Story 11 – View Trending Media (Priority: P2)

The user runs `trending` to see the most reviewed and highest-scored media across all time. The data is served from the `vw_trending` VIEW (built on `media_trending_mv` materialized view) — no full-table scan. **No authentication required.**

**Why this priority**: Provides discovery of popular content, driving engagement.

**Independent Test**: Can be tested by inserting reviews and verifying the trending list ranks media correctly by trend score.

**Acceptance Scenarios**:

1. **Given** media has been reviewed, **When** the user runs `trending`, **Then** media appear ranked by trend score (all-time).
2. **Given** no reviews exist, **Then** a "No trending media yet" message is shown.

---

### User Story 12 – User Profile & Stats (Priority: P2)

The authenticated user runs `profile` to view their stats: total reviews, average rating, genre distribution, most active media type, and review streak (consecutive calendar days with at least one review, counted backward from today). **Requires authentication.**

**Why this priority**: Gives users self-insight into their reviewing patterns.

**Independent Test**: Can be tested by pre-loading a known set of reviews for a user and verifying the computed stats match.

**Acceptance Scenarios**:

1. **Given** a user has 20 reviews across 3 genres, **When** they run `profile`, **Then** the system shows total=20, genre breakdown, and average rating.
2. **Given** a user has reviewed on 5 consecutive days, **Then** the streak shows 5.
3. **Given** a user reviewed today but not yesterday, **Then** the streak shows 1 (only today counts).

---

### User Story 13 – Export Reviews (Priority: P2)

The authenticated user runs `export [--format json] [--output reviews.json]` to export their reviews including full media details (all type-specific fields). **Requires authentication.**

**Why this priority**: Allows users to back up or share their review data.

**Independent Test**: Can be tested by exporting a known set of reviews and verifying the output file matches expected content.

**Acceptance Scenarios**:

1. **Given** the user has reviews, **When** they run `export --format json`, **Then** a JSON file is created with all their reviews plus full media details.
2. **Given** the user has no reviews, **Then** an empty export is produced with a message.

---

### User Story 14 – Bulk Review Import (Priority: P2)

The authenticated user runs `import <file>` to bulk-import reviews from a JSON or CSV file. Each row must contain: `media_title`, `rating`, `vote`, `body` — the system looks up media by title. The import is processed via a thread pool for concurrency. Duplicate reviews (same user + media) are **skipped silently** and counted in the summary. **Requires authentication.**

**Why this priority**: Demonstrates multithreading with a real use case.

**Independent Test**: Can be tested by importing a file with valid, duplicate, and invalid entries and verifying the summary counts.

**Acceptance Scenarios**:

1. **Given** a valid JSON file with 50 review entries for pre-seeded media, **When** the user imports it, **Then** all 50 are persisted and the summary shows 50 successes.
2. **Given** 5 entries duplicate existing reviews (same user + media), **Then** those 5 are skipped and the summary reports them in the "skipped" count.
3. **Given** 3 entries have invalid data, **Then** those 3 fail validation and the summary reports errors.

---

### User Story 15 – Genre Subscriptions & Notifications (Priority: P2)

The authenticated user manages genre subscriptions via `subscribe <genre>` / `unsubscribe <genre>`. When any user reviews a media item in a subscribed genre, a notification is inserted via SQLite trigger. The user views notifications via `notifications` — displayed notifications are automatically marked as read. Users are auto-subscribed to a genre when they review media of that genre. **Requires authentication.**

**Why this priority**: Keeps users engaged by alerting them to relevant new reviews.

**Independent Test**: Can be tested by subscribing to a genre, another user posting a review in that genre, and verifying a notification appears.

**Acceptance Scenarios**:

1. **Given** User A is subscribed to "Action", **When** User B reviews an Action movie, **Then** User A gets a notification.
2. **Given** User A reviews a Sci-Fi movie and was not subscribed to Sci-Fi, **Then** User A is auto-subscribed to Sci-Fi.
3. **Given** User A runs `notifications`, **Then** unread notifications are listed and automatically marked as read.

---

### User Story 16 – Pre-Seeded Media Catalog (Priority: P1)

On first database creation, the system automatically seeds the media table with a realistic catalog of **20 Movies, 20 Web Shows, and 20 Songs (60 total)** generated via **Faker**. Users do not create media — they only review what already exists.

**Why this priority**: Without media data, users cannot submit reviews. Seeding is a prerequisite for all review stories.

**Independent Test**: Can be tested by starting with an empty database and verifying that media rows are populated after initialization.

**Acceptance Scenarios**:

1. **Given** the database is created for the first time, **Then** the media table is populated with 20 Faker-generated movies, 20 web shows, and 20 songs (60 total).
2. **Given** the database already has media data, **When** the app starts again, **Then** no duplicate seeding occurs.

---

### Edge Cases

- What happens when the database file is missing or corrupted on startup? → System creates a fresh database file, seeds media via Faker, and warns the user.
- What happens when the user enters extremely long text for a review body? → Validation enforces a maximum length; text is rejected with a clear error.
- What happens when the rating is a float like 3.5? → Rejected; only integers 1–5 are accepted.
- What happens if the database becomes unwritable mid-session? → Repository layer catches the I/O error and raises a domain-specific `RepositoryError`.
- What happens if a bulk review import file is empty? → System reports "No entries found in file" and persists nothing.
- What happens if an unauthenticated user tries a write command? → System prints "Please sign in first" and does not execute the command.
- What happens if a user tries to review the same media twice? → Rejected with a duplicate error (UNIQUE constraint on user_id + media_id).
- What happens if a bulk import references a media title that doesn't exist in the pre-seeded catalog? → That entry fails validation and is counted in the "failed" summary.

---

## Requirements *(mandatory)*

### Functional Requirements

#### Core Media & Reviews
- **FR-001**: System MUST support three media types: Movie, Web Show, and Song.
- **FR-002**: System MUST allow creating a review with: media reference (selected from pre-seeded catalog), rating (1–5 integer), like/dislike vote on the media, and review body. Reviews are INSERT-only — once submitted, they cannot be updated or deleted.
- **FR-003**: Movies have: title, release year, director (optional), genre.
- **FR-004**: Web Shows have: title, season count, platform (optional), genre.
- **FR-005**: Songs have: title, artist, album (optional), genre.
- **FR-006**: System MUST persist all data to SQLite via aiosqlite with proper schema design, indexing, and transactional integrity.
- **FR-007**: System MUST display reviews in a paginated, sortable, filterable list via the CLI. Supports `--genre`, `--sort`, `--page`, `--search` (keyword search across titles and bodies), and `--mine` (requires auth — shows only current user's reviews).
- **FR-008**: System MUST allow viewing the full detail of any single review.
- **FR-009**: System MUST enforce one review per user per media item via a `UNIQUE(user_id, media_id)` constraint.
- **FR-010**: System MUST include a like/dislike vote as part of each review (embedded `vote` column — not a separate table or action).
- **FR-011**: System MUST provide recommendations from a `vw_genre_rankings` SQL VIEW, filtered by the user's genre subscriptions.
- **FR-012**: System MUST validate all inputs at the domain layer before persistence — ratings within range, text within length bounds, required fields present.

#### Media Seeding
- **FR-013**: System MUST pre-seed the media table with **20 movies, 20 web shows, and 20 songs (60 total)** of realistic data generated via **Faker** on first database creation.
- **FR-014**: Seeding MUST produce movies, web shows, and songs with appropriate type-specific fields.
- **FR-015**: Seeding MUST be idempotent — re-running on an already-populated database MUST NOT create duplicates.
- **FR-016**: Users MUST NOT be able to create, edit, or delete media entries — media is read-only from the user's perspective.

#### User Management & Authentication
- **FR-017**: System MUST support user registration with unique username and hashed password (bcrypt).
- **FR-018**: System MUST support user login with PID-based session management — PID recorded on login, session ends on logout or process kill (no TTL).
- **FR-019**: System MUST start in an unauthenticated state — read operations available immediately, write operations gated by `@require_auth`.
- **FR-020**: System MUST track which user authored each review.
- **FR-021**: System MUST allow users to view their own review history, profile stats, and review streak.
- **FR-022**: System MUST clean stale PIDs (dead processes) from the sessions table on startup.

#### Multithreading & Concurrent Submission
- **FR-023**: System MUST use multithreading to handle concurrent review submissions — multiple CLI instances can submit reviews simultaneously.
- **FR-024**: System MUST support bulk review import from a file (JSON or CSV) with row schema `media_title, rating, vote, body` — system looks up media by title. Processed in worker threads via `ThreadPoolExecutor`.
- **FR-025**: System MUST use per-media-type threaded task dispatch for concurrent processing.
- **FR-026**: All database writes MUST be thread-safe via aiosqlite's connection serialisation.
- **FR-027**: Duplicate reviews in bulk import MUST be skipped silently and counted in the summary report.

#### Factory Pattern for Media Types
- **FR-028**: System MUST use the Factory Design Pattern to instantiate Movie, WebShow, and Song entities — no direct instantiation outside factories. Used by the Faker seeder.
- **FR-029**: Adding a new media type MUST require only a new subclass and a factory registration — no modification to existing factory or service code (Open-Closed Principle).

#### Notifications via SQLite Triggers
- **FR-030**: System MUST use SQLite triggers on review INSERT to auto-insert notifications for genre-subscribed users (excluding the review author).
- **FR-031**: System MUST use a SQLite trigger on review INSERT to auto-subscribe the reviewer to the media's genre (`INSERT OR IGNORE`).
- **FR-032**: System MUST provide an asyncio background task (NotificationPoller) that polls the notifications table and surfaces alerts in the REPL loop.
- **FR-033**: Users MUST be able to subscribe to and unsubscribe from genres.
- **FR-034**: When the user views notifications via the `notifications` command, displayed notifications MUST be automatically marked as read.

#### Trending & Materialized View
- **FR-035**: System MUST maintain a materialized view (`media_trending_mv`) pre-aggregating review counts, average ratings, and like/dislike totals per media item, refreshed via trigger on review INSERT.
- **FR-036**: System MUST provide a `vw_trending` SQL VIEW over the materialized view for trending queries — no full-table scan.
- **FR-037**: Trend score formula: `review_count * 0.3 + avg_rating * 0.4 + (likes - dislikes) * 0.3`.

#### Export & Import
- **FR-038**: System MUST support exporting user reviews (with full media details) to JSON or CSV via `export` command with argparse flags.
- **FR-039**: System MUST support bulk review import via `import <file>` with threaded processing and a summary report.

#### Git Version Control
- **FR-040**: Project MUST use Git with a structured branching workflow (feature branches, main branch protection).
- **FR-041**: All commits MUST follow conventional commit message format.

#### Additional Features
- **FR-042**: System MUST provide a review streak tracker — consecutive calendar days (UTC) with at least one review, counted backward from today, computed on-demand via SQL `LAG` window function.

### Key Entities

- **User**: Represents a registered user. Attributes — id, username, password_hash, created_at. Relationships: owns many Reviews, has many GenreSubscriptions, has many Notifications.
- **Session**: Represents an active user login. Attributes — id, user_id, pid, created_at. PID recorded on login, row deleted on logout/exit. No TTL — session lives until logout or process death.
- **Media** (abstract): Pre-seeded reviewable items (read-only from user perspective). Attributes — id, title, media_type, genre, created_at. Subtypes: Movie (year, director), WebShow (seasons, platform), Song (artist, album). Generated via Faker on first DB creation.
- **Review**: Tied to one User and one Media item. Attributes — id, user_id, media_id, rating (1–5), vote ('like' or 'dislike'), body, created_at. INSERT-only — cannot be updated or deleted. UNIQUE constraint on (user_id, media_id).
- **GenreSubscription**: Ties a User to a genre they are interested in. Attributes — id, user_id, genre, created_at. Auto-created when a user reviews media of that genre.
- **Notification**: Persisted alert for a user. Attributes — id, user_id, review_id, media_title, genre, reviewer, event_type ('review_created'), is_read, created_at. Created by SQLite trigger on review INSERT. Auto-marked as read when displayed via `notifications` command.
- **MediaTrendingMV**: Materialized view table. Attributes — media_id, media_type, genre, title, review_count, avg_rating, total_likes, total_dislikes, trend_score, last_refreshed. Refreshed by trigger on review INSERT.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can register, log in, and create/view reviews for all three media types (pre-seeded via Faker) within a single CLI session.
- **SC-002**: Recommendations reflect the user's genre subscriptions — if a user is subscribed to Action, Action media dominates the recommendation list.
- **SC-003**: All input validation errors display clear, actionable messages without crashing the application.
- **SC-004**: Data persists correctly across application restarts in SQLite — reviews saved in session N are fully visible in session N+1.
- **SC-005**: The entire business logic layer is testable via unit tests with zero dependency on the CLI or actual database I/O.
- **SC-006**: No code duplication exists across media-type-specific logic — shared behavior is abstracted.
- **SC-007**: SQLite reads return in under 200ms for collections up to 10k reviews; trending/recommendation queries hit materialized view (no full scans).
- **SC-008**: Concurrent review submissions from multiple CLI instances do not corrupt data or cause deadlocks.
- **SC-009**: Notifications appear in the CLI's REPL alert banner within the polling interval after a relevant review is published.
- **SC-010**: A new media type can be added by creating one subclass and one factory registration with zero changes to existing modules.
- **SC-011**: Unauthenticated users can read (review list, review show, trending) but cannot write (add review, export, import, recommend) — write attempts display "Please sign in first."
- **SC-012**: Review streak is accurately computed as consecutive UTC calendar days with at least one review.
- **SC-013**: Bulk review import of 500 entries completes concurrently via thread pool with an accurate summary report (successes, skipped duplicates, failures).
- **SC-014**: On first run, the media table is automatically populated with Faker-generated data — users can immediately browse and review media.
- **SC-015**: `review list --search <keyword>` returns matching results across media titles and review bodies.
- **SC-016**: `review list --mine` shows only the authenticated user's reviews.
