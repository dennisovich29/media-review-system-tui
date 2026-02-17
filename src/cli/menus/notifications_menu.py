"""Notifications menu — view unread notifications."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info, print_table
from src.shared.formatters import format_date


async def handle_notifications(services: dict[str, Any]) -> None:
    """Notifications handler — requires auth. Auto-marks as read."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    print_header("Notifications")
    notif_svc = services["notification"]
    result = await notif_svc.get_notifications(user_svc.current_user_id)

    notifications = result["notifications"]
    if not notifications:
        print_info("No new notifications.")
        return

    headers = ["Genre", "Media", "Reviewer", "Date"]
    rows = [
        [
            n.get("genre", "?"),
            n.get("media_title", "?"),
            n.get("reviewer", "?"),
            format_date(n.get("created_at", "")),
        ]
        for n in notifications
    ]
    print_table(headers, rows)
    print_info(f"{len(notifications)} notification(s) marked as read.")
