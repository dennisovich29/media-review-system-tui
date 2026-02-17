# Media Review System (CLI)

A CLI-based media review system built with Python 3.11. Review Movies, Web Shows, and Songs with ratings, like/dislike votes, trending analytics, and genre-based recommendations.

## Architecture

Four-layer design: `domain/` → `repositories/` → `services/` → `cli/`

## Quick Start

```bash
# Install dependencies
uv sync

# Run the application
uv run python -m src.main

# Run tests
uv run pytest -v
```

## Tech Stack

- **Python 3.13** with asyncio
- **aiosqlite** — async SQLite access
- **Faker** — media seed data generation
- **bcrypt** — password hashing
- **argparse** — CLI command parsing
