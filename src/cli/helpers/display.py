"""CLI display helpers — tables, headers, dividers."""

from __future__ import annotations

from src.shared.constants import SYMBOL_DIVIDER


def print_header(title: str) -> None:
    """Print a styled section header."""
    print(f"\n{SYMBOL_DIVIDER}")
    print(f"  {title}")
    print(SYMBOL_DIVIDER)


def print_divider() -> None:
    """Print a horizontal divider."""
    print(SYMBOL_DIVIDER)


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Print a simple table with aligned columns."""
    if not headers:
        return

    # Calculate column widths
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(str(cell)))

    # Header
    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep_line = "-+-".join("-" * w for w in widths)
    print(f"  {header_line}")
    print(f"  {sep_line}")

    # Rows
    if not rows:
        print("  (no results)")
        return

    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            w = widths[i] if i < len(widths) else 10
            cells.append(str(cell).ljust(w))
        print(f"  {' | '.join(cells)}")


def print_success(msg: str) -> None:
    """Print a success message."""
    print(f"  ✓ {msg}")


def print_error(msg: str) -> None:
    """Print an error message."""
    print(f"  ✗ {msg}")


def print_info(msg: str) -> None:
    """Print an informational message."""
    print(f"  ℹ {msg}")


def print_warning(msg: str) -> None:
    """Print a warning message."""
    print(f"  ⚠ {msg}")
