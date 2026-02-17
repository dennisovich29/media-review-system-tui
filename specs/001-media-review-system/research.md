# Research Notes: Media Review System (CLI)

**Branch**: `001-media-review-system` | **Date**: 2026-02-17

---

## 1. aiosqlite Async Patterns

### What aiosqlite Does

SQLite has no native async API. **aiosqlite** wraps the standard `sqlite3` module by running a dedicated background thread that serialises all database calls. It exposes an `async/await` interface so the rest of the application can use asyncio without blocking the event loop.

### Connection Pattern

```python
import aiosqlite

async def get_connection(db_path: str) -> aiosqlite.Connection:
    db = await aiosqlite.connect(db_path)
    await db.execute("PRAGMA journal_mode=WAL")     # concurrent reads
    await db.execute("PRAGMA foreign_keys=ON")       # enforce FK constraints
    db.row_factory = aiosqlite.Row                   # dict-like row access
    return db
```

### Async Context Manager

```python
async with aiosqlite.connect("media_review.db") as db:
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    
    # Read
    async with db.execute("SELECT * FROM media WHERE id = ?", (media_id,)) as cursor:
        row = await cursor.fetchone()
    
    # Write (auto-commits unless inside explicit transaction)
    await db.execute("INSERT INTO reviews (...) VALUES (...)", params)
    await db.commit()
```

### WAL Mode

Write-Ahead Logging (WAL) allows **concurrent reads while a write is in progress**. This is critical for our multi-instance CLI design — one instance can write a review while another reads the trending list.

```sql
PRAGMA journal_mode=WAL;
```

- Readers don't block writers
- Writers don't block readers
- Only one writer at a time (aiosqlite's internal thread handles serialisation)

### Integration with asyncio.run()

The REPL's entry point uses `asyncio.run()` to host the event loop. All database operations are `await`-ed within this loop:

```python
import asyncio

async def main():
    db = await aiosqlite.connect("media_review.db")
    # ... REPL loop ...
    await db.close()

if __name__ == "__main__":
    asyncio.run(main())
```

### Key Constraints

- **One connection per app instance** — aiosqlite connections are not thread-safe across multiple asyncio event loops.
- **Writes are serialised** — aiosqlite's internal thread ensures only one write executes at a time, preventing corruption.
- **Row factory** — set `db.row_factory = aiosqlite.Row` for dict-like access, or use `sqlite3.Row`.

---

## 2. ThreadPoolExecutor + asyncio Bridging

### The Problem

Bulk review imports need to process hundreds of reviews concurrently. asyncio is single-threaded — CPU-bound or blocking I/O work should be offloaded to threads.

### Solution: `loop.run_in_executor()`

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

async def bulk_import(reviews: list[dict]) -> dict:
    loop = asyncio.get_running_loop()
    executor = ThreadPoolExecutor(max_workers=3)  # one per media type
    
    # Group by media type
    groups = group_by_media_type(reviews)
    
    # Submit each group to thread pool
    futures = []
    for media_type, group in groups.items():
        future = loop.run_in_executor(executor, process_group, group)
        futures.append(future)
    
    # Wait for all to complete
    results = await asyncio.gather(*futures, return_exceptions=True)
    
    executor.shutdown(wait=False)
    return aggregate_results(results)
```

### How It Works

1. `loop.run_in_executor(executor, fn, *args)` submits `fn` to the `ThreadPoolExecutor`
2. Returns an `asyncio.Future` that resolves when the thread completes
3. `asyncio.gather()` waits for all futures concurrently
4. The event loop remains responsive (not blocked) during thread execution

### Thread Safety with aiosqlite

Each worker thread cannot directly use the aiosqlite connection (it's tied to the asyncio event loop). Instead:

- **Option A**: Workers prepare validated data, then the main async context writes to DB.
- **Option B**: Workers use their own synchronous `sqlite3` connections (WAL mode allows concurrent reads).

For our design, **Option A** is preferred — workers validate, create entities via factories, and return them. The main service method then writes all results via aiosqlite in a single transaction.

### Per-Media-Type Dispatch

```python
def process_movie_reviews(reviews: list[dict]) -> list[Result]:
    results = []
    for raw in reviews:
        try:
            review = ReviewFactory.create(**raw)  # validate + create entity
            results.append(Result(success=True, review=review))
        except ValidationError as e:
            results.append(Result(success=False, error=str(e)))
    return results
```

---

## 3. PID-Based Session Model

### Design

Each CLI instance is a separate OS process. On login, the process's PID is recorded in the `sessions` table:

```python
import os

pid = os.getpid()  # e.g., 12345
```

### Session Lifecycle

```
1. App starts → unauthenticated (no session row, no PID)
2. User runs `login` → credentials validated → session row created:
     INSERT INTO sessions (session_id, user_id, pid, created_at)
     VALUES (uuid4(), user_id, os.getpid(), datetime.now())
3. Session active — write commands unlocked, poller running
4. User runs `logout` → session row deleted, poller cancelled → unauthenticated
5. Process killed → session row becomes stale (PID no longer alive)
```

### Stale PID Detection

On startup, clean up sessions whose PID no longer corresponds to a running process:

```python
import os
import signal

def is_pid_alive(pid: int) -> bool:
    """Check if a process with the given PID is still running."""
    try:
        os.kill(pid, 0)  # signal 0 = no signal, just check existence
        return True
    except OSError:
        return False  # process is dead

async def cleanup_stale_sessions(db):
    async with db.execute("SELECT session_id, pid FROM sessions") as cursor:
        rows = await cursor.fetchall()
    
    for row in rows:
        if not is_pid_alive(row["pid"]):
            await db.execute("DELETE FROM sessions WHERE session_id = ?", (row["session_id"],))
    await db.commit()
```

### Windows Compatibility

`os.kill(pid, 0)` works on Windows with Python 3.11+ but may behave differently for processes owned by other users. For robustness, wrap in try/except and treat any `OSError` as "dead".

### No TTL

Sessions have no expiration time. They persist until:
- The user explicitly logs out (`logout` command)
- The process dies and the next startup cleans the stale PID

---

## 4. Materialized View Strategy

### Why Not Native MATERIALIZED VIEW?

SQLite does not support `CREATE MATERIALIZED VIEW`. We emulate it with a **real table** (`media_trending_mv`) and **triggers** that keep it in sync with the `reviews` table.

### Architecture

```
reviews (source of truth — includes vote column)
    │
    │ trigger: trg_mv_review_insert (fires on INSERT)
    ▼
media_trending_mv (table — pre-aggregated stats)
    │
    ├──▶ vw_trending (VIEW — ordered by trend_score DESC)
    └──▶ vw_genre_rankings (VIEW — ranked by genre)
```

### Trigger Refresh Logic

On every review INSERT, `trg_mv_review_insert` performs an **upsert**:

1. **First review for a media** → INSERT a new row into `media_trending_mv` with computed stats
2. **Subsequent reviews** → ON CONFLICT(media_id) DO UPDATE — re-aggregate all stats from `reviews`

```sql
-- The trend_score is computed on BOTH the INSERT and UPDATE paths:
trend_score = (review_count * 0.3) + (avg_rating * 0.4) + ((total_likes - total_dislikes) * 0.3)
```

### VIEWs on Top

VIEWs are lightweight — they just read from the pre-aggregated MV table:

- `vw_trending`: `SELECT ... FROM media_trending_mv ORDER BY trend_score DESC`
- `vw_genre_rankings`: `SELECT ..., RANK() OVER (PARTITION BY genre ORDER BY trend_score DESC) FROM media_trending_mv WHERE review_count > 0`

### Performance Benefit

Without MV: `SELECT AVG(rating), COUNT(*) FROM reviews GROUP BY media_id` → full table scan on every trending request.

With MV: `SELECT * FROM vw_trending LIMIT 10` → reads pre-aggregated table, O(1) per row.

---

## 5. Faker Seeding Strategy

### Seed Quantities

- 20 Movies, 20 Web Shows, 20 Songs = **60 total media items**

### Faker Providers

```python
from faker import Faker

fake = Faker()

# Movie
movie = {
    "title": fake.catch_phrase(),         # e.g., "Proactive motivating protocol"
    "media_type": "movie",
    "genre": fake.random_element(["Action", "Comedy", "Drama", "Horror", "Sci-Fi", "Thriller"]),
    "year": fake.random_int(min=1980, max=2026),
    "director": fake.name(),
}

# Web Show
show = {
    "title": fake.bs().title(),           # e.g., "Leverage Vertical Markets"
    "media_type": "web_show",
    "genre": fake.random_element(["Action", "Comedy", "Drama", "Horror", "Sci-Fi", "Thriller"]),
    "seasons": fake.random_int(min=1, max=10),
    "platform": fake.random_element(["Netflix", "Amazon Prime", "Disney+", "Hulu", "HBO Max"]),
}

# Song
song = {
    "title": fake.sentence(nb_words=3).rstrip("."),  # e.g., "Blue Ocean Sky"
    "media_type": "song",
    "genre": fake.random_element(["Pop", "Rock", "Hip-Hop", "Jazz", "Electronic", "Classical"]),
    "artist": fake.name(),
    "album": fake.catch_phrase(),
}
```

### Idempotency

```python
async def seed_media(repo: IMediaRepository) -> None:
    existing = await repo.get_all(page=1, page_size=1)
    if existing:
        return  # already seeded — skip
    
    media_items = generate_media()  # creates 60 items via Faker + MediaFactory
    await repo.seed_bulk(media_items)
```

### Integration with MediaFactory

The seeder creates raw dicts from Faker, then passes them through `MediaFactory.create()` to get validated domain entities. This ensures seeded data follows the same validation rules as user-created data.

---

## 6. REPL Session Flow

### 8-Step Flow

```
Step 1: App starts → asyncio.run(main())
        → DB initialized (schema + indexes + triggers + views)
        → Faker seeder runs if media table is empty
        → Stale PIDs cleaned
        → Prompt: `> ` (unauthenticated)

Step 2: User types any command
        → argparse parses it
        → If write command + unauthenticated → @require_auth prints
          "⚠ Please sign in first (use 'login' or 'register')"
        → Returns to prompt

Step 3: User runs `login`
        → Prompts: username, password (via getpass)
        → On success: PID recorded, NotificationPoller started, write commands unlocked
        → On failure: "Invalid credentials" → back to prompt

Step 4: User runs `register`
        → Prompts: username, password, confirm password
        → Creates account → auto-login (same as step 3)

Step 5: Command loop continues
        → User types commands (e.g., `review add`, `trending`)
        → argparse dispatches to the correct handler in `menus/`

Step 6: After each command completes
        → REPL checks poller's notification count (only if authenticated)
        → If count > 0: prints "🔔 You have {count} new notification(s) — type 'notifications' to view"

Step 7: User runs `logout`
        → NotificationPoller cancelled
        → Session row deleted from DB
        → Returns to unauthenticated state
        → Read commands still work

Step 8: Process killed (Ctrl+C / SIGTERM)
        → Signal handler catches it
        → Cancels poller if running
        → Deletes session row if authenticated
        → Closes DB connection
        → Exits cleanly
```

### @require_auth Decorator

```python
from functools import wraps

def require_auth(func):
    @wraps(func)
    async def wrapper(ctx, *args, **kwargs):
        if not ctx.is_authenticated:
            print("⚠ Please sign in first (use 'login' or 'register')")
            return
        return await func(ctx, *args, **kwargs)
    return wrapper
```

### Notification Alert Banner

```python
# Inside REPL loop, after each command:
if ctx.is_authenticated and ctx.poller:
    count = ctx.poller.unread_count
    if count > 0:
        print(f"\n🔔 You have {count} new notification(s) — type 'notifications' to view")
```

### Command Categories

**No auth required**: `login`, `register`, `review list`, `review show`, `trending`, `menu`
**Auth required**: `review add`, `recommend`, `profile`, `export`, `notifications`, `subscribe`, `unsubscribe`, `import`, `logout`

Note: `review list --mine` is a special case — the `review list` command itself is public, but the `--mine` flag requires auth. The handler checks auth only when `--mine` is used.
