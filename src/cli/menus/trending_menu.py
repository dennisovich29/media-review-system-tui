"""Trending menu — display all-time trending media."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_header, print_info, print_table


async def handle_trending(services: dict[str, Any]) -> None:
    """Trending handler — displays all-time trending from vw_trending."""
    media_svc = services["media"]
    trending = await media_svc.get_trending()

    print_header("Trending Media")

    if not trending:
        print_info("No trending media yet.")
        return

    headers = ["Rank", "Title", "Type", "Genre", "Score", "Reviews"]
    rows = [
        [
            str(i + 1),
            t["title"],
            t["media_type"],
            t["genre"],
            f"{t['trend_score']:.2f}",
            str(t["review_count"]),
        ]
        for i, t in enumerate(trending)
    ]
    print_table(headers, rows)
