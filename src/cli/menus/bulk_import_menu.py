"""Bulk import menu — import reviews from a file."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_success


async def handle_import(args: Any, services: dict[str, Any]) -> None:
    """Import handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    file_path = getattr(args, "file", None)
    if not file_path:
        print_error("Please provide a file path.")
        return

    print_header("Bulk Import")
    print("  Importing reviews...")

    review_svc = services["review"]
    try:
        result = await review_svc.bulk_import(user_svc.current_user_id, file_path)
        print_success(
            f"✓ {result['success']} success | "
            f"⊘ {result['skipped']} skipped | "
            f"✗ {result['failed']} failed"
        )
    except Exception as exc:
        print_error(str(exc))
