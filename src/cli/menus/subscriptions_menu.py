"""Subscriptions menu — subscribe/unsubscribe to genres."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_success
from src.domain.exceptions import ValidationError


async def handle_subscribe(args: Any, services: dict[str, Any]) -> None:
    """Subscribe handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    genre = getattr(args, "genre", None)
    if not genre:
        print_error("Please provide a genre.")
        return

    try:
        notif_svc = services["notification"]
        await notif_svc.subscribe(user_svc.current_user_id, genre)
        print_success(f"Subscribed to '{genre}'.")
    except ValidationError as exc:
        print_error(str(exc))


async def handle_unsubscribe(args: Any, services: dict[str, Any]) -> None:
    """Unsubscribe handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    genre = getattr(args, "genre", None)
    if not genre:
        print_error("Please provide a genre.")
        return

    try:
        notif_svc = services["notification"]
        removed = await notif_svc.unsubscribe(user_svc.current_user_id, genre)
        if removed:
            print_success(f"Unsubscribed from '{genre}'.")
        else:
            print_error(f"You are not subscribed to '{genre}'.")
    except ValidationError as exc:
        print_error(str(exc))
