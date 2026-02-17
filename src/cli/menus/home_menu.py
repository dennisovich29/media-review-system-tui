"""Home menu — display available commands."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_header


_COMMANDS = [
    ("menu",          "🔓", "Show this command list"),
    ("login",         "🔓", "Log in to your account"),
    ("register",      "🔓", "Create a new account"),
    ("review list",   "🔓", "List reviews (--genre, --sort, --search, --mine, --page)"),
    ("review show",   "🔓", "Show review detail (review show <id>)"),
    ("review add",    "🔒", "Write a new review"),
    ("trending",      "🔓", "View trending media"),
    ("recommend",     "🔒", "Get personalized recommendations"),
    ("profile",       "🔒", "View your profile and stats"),
    ("export",        "🔒", "Export your reviews (--format, --output)"),
    ("notifications", "🔒", "View your notifications"),
    ("subscribe",     "🔒", "Subscribe to a genre (subscribe <genre>)"),
    ("unsubscribe",   "🔒", "Unsubscribe from a genre (unsubscribe <genre>)"),
    ("import",        "🔒", "Bulk import reviews (import <file>)"),
    ("logout",        "🔒", "Log out"),
    ("exit",          "🔓", "Exit the application"),
]


async def handle_menu(services: dict[str, Any]) -> None:
    """Display the command menu."""
    user_svc = services["user"]
    if user_svc.is_authenticated:
        status = f"Logged in as: {user_svc.current_username}"
    else:
        status = "Not logged in"

    print_header(f"Media Review System  ({status})")
    print()
    for cmd, auth, desc in _COMMANDS:
        print(f"  {auth} {cmd:<18} {desc}")
    print()
