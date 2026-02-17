# Quickstart: Media Review System

## Prerequisites

- **Python 3.11+**
- **uv** (package manager) — [install guide](https://docs.astral.sh/uv/getting-started/installation/)

## Setup

```bash
# Clone / navigate to project
cd Review_System_TUI

# Install all dependencies (including dev)
uv sync

# Verify
uv run python --version   # should print 3.11+
```

## Run the App

```bash
uv run python -m src.main
```

The app starts a persistent REPL session. Read commands work immediately; write commands require `login` or `register` first.

## Run Tests

```bash
# All tests
uv run pytest -v

# Unit tests only
uv run pytest tests/unit/ -v

# With coverage
uv run pytest --cov=src --cov-report=term-missing

# Specific test file
uv run pytest tests/unit/domain/test_entities.py -v
```

## Project Structure

```
src/
├── domain/          # Layer 1: Entities, enums, value objects, interfaces
├── repositories/    # Layer 2: SQLite persistence via aiosqlite
├── services/        # Layer 3: Business logic
├── factories/       # Object creation (MediaFactory, ReviewFactory)
├── decorators/      # Cross-cutting (@log_action, @require_auth, etc.)
├── shared/          # Config, validators, formatters, hashing, seeder
├── threading/       # Worker pool, task runner, notification poller
└── cli/             # Layer 4: REPL, menus, helpers
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MRS_DB_PATH` | `media_reviews.db` | SQLite database file path |
| `MRS_THREAD_POOL_SIZE` | `4` | Thread pool size for bulk imports |
| `MRS_PAGE_SIZE` | `10` | Default pagination page size |
| `MRS_POLL_INTERVAL` | `5.0` | Notification poll interval (seconds) |
