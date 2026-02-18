# Media Review System (CLI)

A terminal-based media review system built with Python. Review **Movies**, **Web Shows**, and **Songs** with 1–5 star ratings, like/dislike votes, trending analytics, genre subscriptions, and personalized recommendations — all from a REPL command line.

---

## Architecture

Four-layer design with strict dependency flow:

```
┌──────────────────────────────────────────────────────────────┐
│  CLI Layer (src/cli/)                                        │
│  argparse REPL · menu handlers · display helpers             │
├──────────────────────────────────────────────────────────────┤
│  Service Layer (src/services/)                               │
│  ReviewService · MediaService · UserService                  │
│  RecommendationService · NotificationService · ExportService │
├──────────────────────────────────────────────────────────────┤
│  Repository Layer (src/repositories/)                        │
│  BaseRepository · 5 concrete SQLite repos                    │
├──────────────────────────────────────────────────────────────┤
│  Domain Layer (src/domain/)                                  │
│  Entities · Enums · Value Objects · Interfaces · Exceptions  │
└──────────────────────────────────────────────────────────────┘
     Cross-cutting: factories/ · decorators/ · shared/ · threading/
```

- **Domain** — pure Python, zero I/O, no framework dependencies
- **Repositories** — async SQLite via aiosqlite, WAL mode, foreign keys
- **Services** — business logic, validation, orchestration
- **CLI** — thin presentation layer; zero business logic

---

## Prerequisites

- **Python 3.11+** (tested with 3.13)
- **[uv](https://docs.astral.sh/uv/)** package manager

---

## Quick Start

```bash
# Clone & enter
cd Review_System_TUI

# Install dependencies
uv sync

# Run the application
uv run python -m src.main

# Or use the entry point
uv run media-review
```

On first launch the system seeds **60 media items** (20 movies, 20 web shows, 20 songs) automatically.

> 📖 See the full [Implementation Example](specs/001-media-review-system/implementation-example.md) for a step-by-step CLI walkthrough with sample output.

---

## CLI Command Reference

### Authentication

| Command | Auth? | Description |
|---------|-------|-------------|
| `register` | — | Create a new account (auto-login) |
| `login` | — | Log in with username + password |
| `logout` | 🔒 | End session |

### Reviews

| Command | Auth? | Description |
|---------|-------|-------------|
| `review add` | 🔒 | Search for media, then rate (1–5), vote (like/dislike), and write a review |
| `review list` | 🔓 | Paginated review listing |
| `review list --genre Action` | 🔓 | Filter by genre |
| `review list --sort rating` | 🔓 | Sort by field |
| `review list --search "dark"` | 🔓 | Full-text search in review body / media title |
| `review list --mine` | 🔒 | Show only your reviews |
| `review list --page 2` | 🔓 | Pagination |
| `review show <id>` | 🔓 | Full review detail |

### Discovery

| Command | Auth? | Description |
|---------|-------|-------------|
| `trending` | 🔓 | All-time trending media ranked by trend score |
| `recommend` | 🔒 | Genre-based recommendations (based on subscriptions) |

### Notifications & Subscriptions

| Command | Auth? | Description |
|---------|-------|-------------|
| `notifications` | 🔒 | View unread notifications (auto-marks as read) |
| `subscribe <genre>` | 🔒 | Subscribe to a genre for notifications |
| `unsubscribe <genre>` | 🔒 | Unsubscribe from a genre |

### Data Management

| Command | Auth? | Description |
|---------|-------|-------------|
| `export --format json --output reviews.json` | 🔒 | Export your reviews to JSON |
| `export --format csv` | 🔒 | Export your reviews to CSV |
| `import <file>` | 🔒 | Bulk import reviews from JSON/CSV file |
| `profile` | 🔒 | View your stats (total reviews, avg rating, genre breakdown) |

### Navigation

| Command | Description |
|---------|-------------|
| `menu` / `help` | Show all commands with auth indicators |
| `exit` / `quit` | Clean exit (auto-logout if authenticated) |
| `Ctrl+C` | Signal exit with session cleanup |

🔓 = available without login · 🔒 = requires login

---

## Supported Genres

**Film/TV**: Action, Comedy, Drama, Horror, Sci-Fi, Thriller, Romance, Documentary

**Music**: Pop, Rock, Hip-Hop, Jazz, Electronic, Classical

---

## Trending Score Formula

```
trend_score = review_count × 0.3 + avg_rating × 0.4 + (likes − dislikes) × 0.3
```

Computed via SQLite trigger on every review INSERT and stored in a materialized view table (`media_trending_mv`).

---

## Bulk Import Format

**JSON** (`import reviews.json`):
```json
[
  {"media_title": "Inception", "rating": 5, "vote": "like", "body": "Masterpiece!"},
  {"media_title": "The Matrix", "rating": 4, "vote": "like", "body": "Classic"}
]
```

**CSV** (`import reviews.csv`):
```csv
media_title,rating,vote,body
Inception,5,like,Masterpiece!
The Matrix,4,like,Classic
```

---

## Database

- **Engine**: SQLite (via aiosqlite, async)
- **Mode**: WAL (Write-Ahead Logging) for concurrent read/write
- **Location**: `media_reviews.db` (configurable via `MRS_DB_PATH` env var)
- **Schema**: 6 tables + 1 materialized view table + 3 triggers + 13 indexes + 2 SQL views

See [specs/001-media-review-system/data-model.md](specs/001-media-review-system/data-model.md) for the full ERD and schema documentation.

---

## Testing

```bash
# Run all tests
uv run pytest -v

# Run with coverage
uv run pytest --cov=src -v

# Run specific test category
uv run pytest tests/unit/ -v          # Unit tests (mocked)
uv run pytest tests/integration/ -v   # Integration tests (in-memory SQLite)
uv run pytest tests/contract/ -v      # Contract tests (ABC verification)
```

### Test Categories

| Category | Location | Description |
|----------|----------|-------------|
| Unit | `tests/unit/` | Domain entities, factories, services (mocked repos) |
| Integration | `tests/integration/` | Full DB tests — repos, triggers, views, threading, E2E |
| Contract | `tests/contract/` | ABC interface compliance verification |
| Performance | `tests/integration/test_performance.py` | Latency on 10k review dataset |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MRS_DB_PATH` | `media_reviews.db` | SQLite database file path |
| `MRS_LOG_LEVEL` | `INFO` | Logging verbosity |

---

## Project Structure

```
src/
├── domain/                  # Layer 1 — Pure domain model
│   ├── entities.py          # Movie, WebShow, Song, Review, User
│   ├── enums.py             # MediaType, Genre, VoteType, SortField
│   ├── exceptions.py        # DuplicateEntityError, ValidationError, etc.
│   ├── value_objects.py     # Rating, Vote
│   └── interfaces/          # ABCs for repos & services
├── repositories/            # Layer 2 — Data access
│   ├── base_repository.py   # Shared async SQLite helpers
│   └── sqlite/              # Concrete implementations
│       ├── connection.py    # DatabaseManager (WAL, FK, schema init)
│       ├── schema.py        # DDL — tables, triggers, indexes
│       ├── views.py         # SQL VIEWs
│       └── *_repository.py  # 5 concrete repos
├── services/                # Layer 3 — Business logic
│   ├── review_service.py    # Create, import, list, statistics
│   ├── media_service.py     # Search, trending, seed
│   ├── user_service.py      # Register, login, logout, sessions
│   ├── recommendation_service.py
│   ├── notification_service.py
│   └── export_service.py    # JSON/CSV export
├── cli/                     # Layer 4 — Presentation
│   ├── app.py               # REPL loop + argparse
│   ├── helpers/             # Display, prompts, pagination
│   └── menus/               # 12 command handlers
├── factories/               # DI wiring
├── decorators/              # Cross-cutting concerns
├── threading/               # Worker pool, poller
├── shared/                  # Config, logging, hashing, seeder
└── main.py                  # Entry point
```

---

## Tech Stack

| Component | Library | Purpose |
|-----------|---------|---------|
| Async DB | aiosqlite | Non-blocking SQLite access |
| Passwords | bcrypt | Secure password hashing |
| Seed data | Faker | Realistic media item generation |
| CLI parsing | argparse | Command + subcommand routing |
| Testing | pytest + pytest-asyncio | Async test support |

---

## License

This project is provided as-is for educational and personal use.
