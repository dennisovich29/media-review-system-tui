"""Auth menu — login and register handlers."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_success
from src.cli.helpers.prompts import ask_password, ask_text
from src.domain.exceptions import AuthenticationError, DuplicateEntityError, ValidationError


async def handle_login(services: dict[str, Any]) -> None:
    """Login handler — prompts username + password."""
    print_header("Login")
    user_svc = services["user"]

    username = ask_text("Username")
    password = ask_password()

    try:
        user = await user_svc.login(username, password)
        print_success(f"Welcome back, {user['username']}!")

        # Start notification poller
        if "poller" in services:
            services["poller"].start(user_svc.current_user_id)
    except AuthenticationError as exc:
        print_error(str(exc))


async def handle_register(services: dict[str, Any]) -> None:
    """Register handler — prompts username + password + confirmation."""
    print_header("Register")
    user_svc = services["user"]

    username = ask_text("Username")
    password = ask_password("Password")
    confirm = ask_password("Confirm password")

    if password != confirm:
        print_error("Passwords do not match.")
        return

    try:
        user = await user_svc.register(username, password)
        print_success(f"Account created! Welcome, {user['username']}!")

        # Start notification poller
        if "poller" in services:
            services["poller"].start(user_svc.current_user_id)
    except (ValidationError, DuplicateEntityError) as exc:
        print_error(str(exc))


async def handle_logout(services: dict[str, Any]) -> None:
    """Logout handler — cancels poller, deletes session, returns to unauth."""
    user_svc = services["user"]

    if not user_svc.is_authenticated:
        print_error("Not logged in.")
        return

    username = user_svc.current_username

    # Stop poller
    if "poller" in services:
        services["poller"].stop()

    await user_svc.logout()
    print_success(f"Goodbye, {username}!")
