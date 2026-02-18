"""Entry point — ``python media_review.py <command> [args]``.

Step 1: Set your identity (once per terminal):
    --user <username>                   Set active user (auto-creates)

Step 2: Run commands as that user:
    --list                              View all media
    --review <name> <rating> <comment>  Add a review
    --bulk-review <file>                Bulk import reviews (CSV/JSON)
    --search <title>                    Search media by title
    --top-rated                         Show top-rated media
    --recommend                         Recommendations for you
    --notification                      View your notifications
"""

from __future__ import annotations

import argparse
import asyncio
import os
import uuid
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.factories.service_factory import ServiceFactory
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.config import Settings

_USER_DIR = Path(__file__).resolve().parent.parent / ".users"


# ── helpers ───────────────────────────────────────────────────────────

def _user_file() -> Path:
    """Return a per-terminal user file.

    Uses the TERMINAL_PID env var (set by the shell wrapper) to scope
    user identity per terminal session. Falls back to parent PID.
    """
    _USER_DIR.mkdir(exist_ok=True)
    shell_pid = os.environ.get("TERMINAL_PID", str(os.getppid()))
    return _USER_DIR / f".current_user_{shell_pid}"


# ── helpers ───────────────────────────────────────────────────────────

def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Print a simple aligned table."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(str(cell)))

    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep_line = "-+-".join("-" * w for w in widths)
    print(header_line)
    print(sep_line)
    for row in rows:
        cells = [str(cell).ljust(widths[i]) if i < len(widths) else str(cell) for i, cell in enumerate(row)]
        print(" | ".join(cells))


def _save_username(username: str) -> None:
    """Persist active username to a per-terminal file."""
    _user_file().write_text(username.strip(), encoding="utf-8")


def _load_username() -> str:
    """Load active username from per-terminal file, or exit with helpful message."""
    f = _user_file()
    if not f.exists():
        print("Error: no active user. Run  --user <username>  first.", file=sys.stderr)
        sys.exit(1)
    name = f.read_text(encoding="utf-8").strip()
    if not name:
        print("Error: no active user. Run  --user <username>  first.", file=sys.stderr)
        sys.exit(1)
    return name


async def _get_or_create_user(username: str, services: dict[str, Any]) -> dict[str, Any]:
    """Return existing user or auto-create one."""
    repo = services["user"]._user_repo
    user = await repo.get_by_username(username)
    if user:
        return user
    now = datetime.now(timezone.utc).isoformat()
    user = {
        "id": str(uuid.uuid4()),
        "username": username,
        "created_at": now,
    }
    return await repo.create(user)


# ── command handlers ──────────────────────────────────────────────────

async def cmd_user(username: str, services: dict[str, Any]) -> None:
    """--user : Set active user (auto-creates in DB)."""
    user = await _get_or_create_user(username, services)
    _save_username(username)
    print(f"Switched to user '{username}'. All commands now run as {username}.")


async def cmd_list(services: dict[str, Any]) -> None:
    """--list : View all media."""
    media_svc = services["media"]
    result = await media_svc.get_media(page=1, page_size=100)
    items = result["items"]
    if not items:
        print("No media found.")
        return
    headers = ["ID", "Title", "Type", "Genre"]
    rows = [[m["id"], m["title"], m["media_type"], m["genre"]] for m in items]
    _print_table(headers, rows)
    print(f"\nTotal: {result['total']}")


async def cmd_review(name: str, rating: int, comment: str, services: dict[str, Any]) -> None:
    """--review : Add a single review as the active user."""
    username = _load_username()
    user = await _get_or_create_user(username, services)
    media_svc = services["media"]
    review_svc = services["review"]

    media = await media_svc._media_repo.get_by_title(name)
    if media is None:
        print(f"Error: no media found with name '{name}'.", file=sys.stderr)
        sys.exit(1)

    try:
        result = await review_svc.create_review(
            user_id=user["id"],
            media_id=media["id"],
            rating=rating,
            body=comment,
        )
        print(f"[{username}] Review added for '{media['title']}' (ID: {result['id']})")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


async def cmd_bulk_review(file_path: str, services: dict[str, Any]) -> None:
    """--bulk-review : Import reviews from a CSV/JSON file."""
    username = _load_username()
    user = await _get_or_create_user(username, services)
    review_svc = services["review"]
    try:
        result = await review_svc.bulk_import(user["id"], file_path)
        print(f"[{username}] Success: {result['success']}  Skipped: {result['skipped']}  Failed: {result['failed']}")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


async def cmd_search(title: str, services: dict[str, Any]) -> None:
    """--search : Search media by title."""
    media_svc = services["media"]
    result = await media_svc.search(title)
    items = result["items"]
    if not items:
        print(f"No media found matching '{title}'.")
        return
    headers = ["ID", "Title", "Type", "Genre"]
    rows = [[m["id"], m["title"], m["media_type"], m["genre"]] for m in items]
    _print_table(headers, rows)


async def cmd_top_rated(services: dict[str, Any]) -> None:
    """--top-rated : Show top-rated media (trending view)."""
    media_svc = services["media"]
    trending = await media_svc.get_trending()
    if not trending:
        print("No ratings yet.")
        return
    headers = ["Rank", "Title", "Type", "Genre", "Score", "Reviews"]
    rows = [
        [str(i + 1), t["title"], t["media_type"], t["genre"],
         f"{t['trend_score']:.2f}", str(t["review_count"])]
        for i, t in enumerate(trending)
    ]
    _print_table(headers, rows)


async def cmd_recommend(services: dict[str, Any]) -> None:
    """--recommend : Get recommendations for the active user."""
    username = _load_username()
    user = await _get_or_create_user(username, services)
    rec_svc = services["recommendation"]
    recommendations = await rec_svc.get_recommendations(user["id"])
    if not recommendations:
        print(f"[{username}] No recommendations. Review something first to auto-subscribe to genres.")
        return
    headers = ["Title", "Type", "Genre", "Score", "Reviews"]
    rows = [
        [r["title"], r["media_type"], r["genre"],
         f"{r['trend_score']:.2f}", str(r["review_count"])]
        for r in recommendations
    ]
    print(f"[{username}] Recommendations:")
    _print_table(headers, rows)


async def cmd_notification(services: dict[str, Any]) -> None:
    """--notification : View notifications for the active user."""
    username = _load_username()
    user = await _get_or_create_user(username, services)
    notif_svc = services["notification"]
    result = await notif_svc.get_notifications(user["id"])
    notifications = result["notifications"]
    if not notifications:
        print(f"[{username}] No new notifications.")
        return
    headers = ["Genre", "Media", "Reviewer", "Date"]
    rows = [
        [n.get("genre", "?"), n.get("media_title", "?"),
         n.get("reviewer", "?"), n.get("created_at", "?")[:10]]
        for n in notifications
    ]
    print(f"[{username}] Notifications:")
    _print_table(headers, rows)
    print(f"\n{len(notifications)} notification(s) marked as read.")


# ── argparse & main ──────────────────────────────────────────────────

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="media_review.py",
        description="Media Review System — run --user <name> first, then other commands.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--user", metavar="USERNAME",
                       help="Set active user (auto-creates, persists across commands)")
    group.add_argument("--list", action="store_true", help="View all media")
    group.add_argument("--review", nargs=3, metavar=("NAME", "RATING", "COMMENT"),
                       help="Add a review: <name> <rating> <comment>")
    group.add_argument("--bulk-review", metavar="FILE",
                       help="Bulk import reviews from a CSV/JSON file")
    group.add_argument("--search", metavar="TITLE", help="Search media by title")
    group.add_argument("--top-rated", action="store_true", help="Show top-rated media")
    group.add_argument("--recommend", action="store_true", help="Get recommendations for you")
    group.add_argument("--notification", action="store_true", help="View your notifications")
    return parser


async def _run(args: argparse.Namespace) -> None:
    settings = Settings()
    db = DatabaseManager(settings.db_path)
    await db.initialize()

    factory = ServiceFactory(db)
    services = factory.create_all()

    # Seed media if the table is empty
    await services["media"].seed_if_empty()

    try:
        if args.user:
            await cmd_user(args.user, services)
        elif args.list:
            await cmd_list(services)
        elif args.review:
            name, rating_str, comment = args.review
            try:
                rating = int(rating_str)
            except ValueError:
                print(f"Error: rating must be a number, got '{rating_str}'", file=sys.stderr)
                sys.exit(1)
            await cmd_review(name, rating, comment, services)
        elif args.bulk_review:
            await cmd_bulk_review(args.bulk_review, services)
        elif args.search:
            await cmd_search(args.search, services)
        elif args.top_rated:
            await cmd_top_rated(services)
        elif args.recommend:
            await cmd_recommend(services)
        elif args.notification:
            await cmd_notification(services)
    finally:
        await db.close()


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    asyncio.run(_run(args))


if __name__ == "__main__":
    main()
