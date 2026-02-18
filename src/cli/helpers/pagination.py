"""Pagination helper for CLI review/media listings."""

from __future__ import annotations


def format_pagination(page: int, page_size: int, total: int) -> str:
    """Format pagination info string."""
    total_pages = max(1, (total + page_size - 1) // page_size)
    return f"  Page {page} of {total_pages} ({total} total) — use --page N to navigate"
