"""Export menu — export user reviews to JSON/CSV."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info, print_success


async def handle_export(args: Any, services: dict[str, Any]) -> None:
    """Export handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    fmt = getattr(args, "format", "json") or "json"
    output = getattr(args, "output", None) or f"reviews.{fmt}"

    print_header("Export Reviews")

    export_svc = services["export"]
    result = await export_svc.export_reviews(
        user_svc.current_user_id, fmt, output,
    )

    if result["count"] == 0:
        print_info(result.get("message", "No reviews to export."))
    else:
        print_success(f"Exported {result['count']} reviews to {result['path']} ({result['format'].upper()})")
