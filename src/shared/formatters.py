"""Date formatting and table formatting utilities."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.shared.constants import SYMBOL_DIVIDER, SYMBOL_LIKE, SYMBOL_DISLIKE, SYMBOL_STAR, SYMBOL_STAR_EMPTY


def format_date(iso_string: str | None, *, include_time: bool = False) -> str:
    """Format an ISO-8601 date string for display.

    Args:
        iso_string: ISO date string, or ``None``.
        include_time: If ``True``, include HH:MM.

    Returns:
        Formatted date string, or ``"—"`` if input is ``None``.
    """
    if not iso_string:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_string)
        if include_time:
            return dt.strftime("%Y-%m-%d %H:%M")
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return iso_string


def format_rating(rating: int, max_rating: int = 5) -> str:
    """Return star-based rating display, e.g. ``★★★☆☆``."""
    filled = SYMBOL_STAR * rating
    empty = SYMBOL_STAR_EMPTY * (max_rating - rating)
    return f"{filled}{empty} ({rating}/{max_rating})"


def format_vote(vote: str) -> str:
    """Return a vote icon, e.g. ``👍`` or ``👎``."""
    if vote == "like":
        return SYMBOL_LIKE
    elif vote == "dislike":
        return SYMBOL_DISLIKE
    return vote


def format_table(
    headers: list[str],
    rows: list[list[str]],
    *,
    col_widths: list[int] | None = None,
) -> str:
    """Format rows into a simple text table.

    Args:
        headers: Column header strings.
        rows: List of rows, each a list of cell strings.
        col_widths: Optional explicit column widths.

    Returns:
        Multi-line string with aligned columns.
    """
    if not headers:
        return ""

    # Auto-compute widths if not given
    if col_widths is None:
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(str(cell)))

    lines: list[str] = []

    # Header
    header_line = "  ".join(
        str(h).ljust(col_widths[i] if i < len(col_widths) else len(h))
        for i, h in enumerate(headers)
    )
    lines.append(header_line)

    # Separator
    sep = "  ".join("─" * w for w in col_widths)
    lines.append(sep)

    # Rows
    for row in rows:
        row_line = "  ".join(
            str(cell).ljust(col_widths[i] if i < len(col_widths) else len(str(cell)))
            for i, cell in enumerate(row)
        )
        lines.append(row_line)

    return "\n".join(lines)


def section_header(title: str) -> str:
    """Return a section header with divider."""
    return f"\n{SYMBOL_DIVIDER}\n  {title}\n{SYMBOL_DIVIDER}"


def format_count(count: int, noun: str) -> str:
    """Pluralise a count, e.g. ``3 reviews``."""
    if count == 1:
        return f"{count} {noun}"
    return f"{count} {noun}s"
