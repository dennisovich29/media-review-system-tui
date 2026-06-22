"""Benchmark — compare the 4 concurrency modes for bulk review import.

Usage:
    uv run python benchmark.py                # default 5 000 rows
    uv run python benchmark.py 1000           # custom row count

Workflow per mode:
    1. Delete the temp benchmark DB.
    2. Initialise schema + seed 45 media items.
    3. Create a benchmark user.
    4. Time the bulk import of the CSV file.
    5. Print result row.
After all modes, print a comparison table.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
import uuid
from datetime import datetime, timezone

from src.factories.service_factory import ServiceFactory
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.config import Settings

# ── Config ────────────────────────────────────────────────────────────

MODES = ["seq", "thread", "async", "multiprocessing"]
CSV_FILE = "benchmark_reviews.csv"
BENCH_DB = "benchmark_test.db"


async def _ensure_user(services: dict) -> dict:
    """Create (or fetch) the benchmark user."""
    repo = services["user"]._user_repo
    user = await repo.get_by_username("benchmarker")
    if user:
        return user
    now = datetime.now(timezone.utc).isoformat()
    return await repo.create({
        "id": str(uuid.uuid4()),
        "username": "benchmarker",
        "created_at": now,
    })


async def run_single(mode: str) -> dict:
    """Run one benchmark pass for *mode*.  Returns timing + counts."""
    # Fresh DB each time
    if os.path.exists(BENCH_DB):
        os.remove(BENCH_DB)

    # Point Settings at the benchmark DB
    Settings.reset()
    os.environ["MRS_DB_PATH"] = BENCH_DB
    Settings()  # re-init singleton with new path

    db = DatabaseManager(BENCH_DB)
    await db.initialize()
    factory = ServiceFactory(db)
    services = factory.create_all()
    await services["media"].seed_if_empty()

    user = await _ensure_user(services)

    start = time.perf_counter()
    result = await services["review"].bulk_import(
        user["id"], CSV_FILE, concurrency=mode,
    )
    elapsed = time.perf_counter() - start

    await db.close()
    return {"mode": mode, "time": elapsed, **result}


async def main() -> None:
    row_count = int(sys.argv[1]) if len(sys.argv) > 1 else 5000

    # Generate the CSV if missing
    if not os.path.exists(CSV_FILE):
        from generate_csv import generate
        generate(row_count, CSV_FILE)

    print(f"\n{'='*65}")
    print(f"  Benchmark: {row_count} reviews × 4 concurrency modes")
    print(f"{'='*65}\n")

    results: list[dict] = []
    for mode in MODES:
        print(f"  Running [{mode}] …", end=" ", flush=True)
        data = await run_single(mode)
        results.append(data)
        print(f"{data['time']:.3f}s  (ok={data['success']} fail={data['failed']})")

    # ── Summary table ─────────────────────────────────────────────────
    print(f"\n{'='*65}")
    print(f"  {'Mode':<20} {'Time (s)':>10} {'Success':>10} {'Failed':>10}")
    print(f"  {'-'*55}")
    for d in results:
        print(f"  {d['mode']:<20} {d['time']:>10.3f} {d['success']:>10} {d['failed']:>10}")
    print(f"{'='*65}")

    # Find fastest
    fastest = min(results, key=lambda r: r["time"])
    print(f"\n  ⚡ Fastest: {fastest['mode']} ({fastest['time']:.3f}s)\n")

    # Cleanup
    if os.path.exists(BENCH_DB):
        os.remove(BENCH_DB)
    # Restore default db path
    os.environ.pop("MRS_DB_PATH", None)
    Settings.reset()


if __name__ == "__main__":
    asyncio.run(main())
