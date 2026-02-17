"""Pagination helper for CLI review/media listings."""

from __future__ import annotations

from typing import Any


def format_pagination(page: int, page_size: int, total: int) -> str:
    """Format pagination info string."""
    total_pages = max(1, (total + page_size - 1) // page_size)
    return f"  Page {page} of {total_pages} ({total} total) — [N]ext [P]rev [Q]uit"


def get_pagination_action() -> str | None:
    """Prompt user for pagination action. Returns 'next', 'prev', or None (quit)."""
    raw = input("  > ").strip().lower()
    if raw in ("n", "next"):
        return "next"
    if raw in ("p", "prev"):
        return "prev"
    return None  # quit pagination
