"""CLI Application — REPL loop with argparse command parsing."""

from __future__ import annotations

import argparse
import shlex
import signal
import sys
from typing import Any

from src.cli.helpers.display import print_error, print_info, print_warning
from src.cli.menus.auth_menu import handle_login, handle_logout, handle_register
from src.cli.menus.bulk_import_menu import handle_import
from src.cli.menus.export_menu import handle_export
from src.cli.menus.home_menu import handle_menu
from src.cli.menus.notifications_menu import handle_notifications
from src.cli.menus.profile_menu import handle_profile
from src.cli.menus.recommendations_menu import handle_recommend
from src.cli.menus.review_detail_menu import handle_review_show
from src.cli.menus.review_list_menu import handle_review_list
from src.cli.menus.review_menu import handle_review_add
from src.cli.menus.subscriptions_menu import handle_subscribe, handle_unsubscribe
from src.cli.menus.trending_menu import handle_trending
from src.factories.service_factory import ServiceFactory
from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.notification_repository import NotificationRepository
from src.shared.config import Settings
from src.shared.constants import SYMBOL_NOTIFICATION
from src.shared.logger import get_logger
from src.threading.notification_poller import NotificationPoller

logger = get_logger("app")


def _build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="mrs", description="Media Review System", add_help=False,
    )
    sub = parser.add_subparsers(dest="command")

    # Auth
    sub.add_parser("login", help="Log in")
    sub.add_parser("register", help="Register a new account")
    sub.add_parser("logout", help="Log out")

    # Review
    review_parser = sub.add_parser("review", help="Review commands")
    review_sub = review_parser.add_subparsers(dest="review_command")

    review_add = review_sub.add_parser("add", help="Add a review")

    review_list = review_sub.add_parser("list", help="List reviews")
    review_list.add_argument("--genre", type=str, default=None)
    review_list.add_argument("--sort", type=str, default=None, help="Field to sort by (prefix - for desc)")
    review_list.add_argument("--page", type=int, default=1)
    review_list.add_argument("--search", type=str, default=None)
    review_list.add_argument("--mine", action="store_true")

    review_show = review_sub.add_parser("show", help="Show review detail")
    review_show.add_argument("id", type=str, help="Review ID")

    # Media
    sub.add_parser("trending", help="View trending media")
    sub.add_parser("recommend", help="Get recommendations")
    sub.add_parser("profile", help="View profile and stats")

    # Export
    export_parser = sub.add_parser("export", help="Export reviews")
    export_parser.add_argument("--format", type=str, default="json", choices=["json", "csv"])
    export_parser.add_argument("--output", type=str, default=None)

    # Notifications
    sub.add_parser("notifications", help="View notifications")

    # Subscribe / unsubscribe
    sub_parser = sub.add_parser("subscribe", help="Subscribe to a genre")
    sub_parser.add_argument("genre", type=str)

    unsub_parser = sub.add_parser("unsubscribe", help="Unsubscribe from a genre")
    unsub_parser.add_argument("genre", type=str)

    # Import
    import_parser = sub.add_parser("import", help="Bulk import reviews")
    import_parser.add_argument("file", type=str)

    # Menu / help
    sub.add_parser("menu", help="Show command list")
    sub.add_parser("help", help="Show command list")
    sub.add_parser("exit", help="Exit")
    sub.add_parser("quit", help="Exit")

    return parser


async def run() -> None:
    """Main application entry point — REPL loop."""
    settings = Settings()

    # Initialize database
    db = DatabaseManager(settings.db_path)
    await db.initialize()

    # Wire services
    factory = ServiceFactory(db)
    services = factory.create_all()

    # Seed media if empty
    media_svc = services["media"]
    await media_svc.seed_if_empty()

    # Clean stale sessions
    user_svc = services["user"]
    await user_svc.cleanup_stale_sessions()

    # Create notification poller
    notif_repo = NotificationRepository(db)
    poller = NotificationPoller(notif_repo)
    services["poller"] = poller

    # Build parser
    parser = _build_parser()

    # Signal handler for cleanup
    def _signal_handler(sig: int, frame: Any) -> None:
        import asyncio
        print("\n")
        print_info("Shutting down...")
        poller.stop()
        # Schedule cleanup
        loop = asyncio.get_event_loop()
        loop.create_task(_cleanup(services, db))

    signal.signal(signal.SIGINT, _signal_handler)

    print_info("Media Review System — type 'menu' for commands, 'exit' to quit.")

    # REPL loop
    while True:
        try:
            # Notification banner
            if user_svc.is_authenticated and poller.unread_count > 0:
                print(f"  {SYMBOL_NOTIFICATION} {poller.unread_count} new notification(s)")

            prompt = f"({user_svc.current_username}) > " if user_svc.is_authenticated else "> "
            raw = input(prompt).strip()

            if not raw:
                continue

            # Parse command
            try:
                tokens = shlex.split(raw)
            except ValueError:
                tokens = raw.split()

            try:
                args = parser.parse_args(tokens)
            except SystemExit:
                print_warning("Unknown command. Type 'menu' for help.")
                continue

            command = args.command

            if command in ("exit", "quit"):
                if user_svc.is_authenticated:
                    poller.stop()
                    await user_svc.logout()
                print_info("Goodbye!")
                break

            # Dispatch
            await _dispatch(command, args, services)

        except KeyboardInterrupt:
            print()
            if user_svc.is_authenticated:
                poller.stop()
                await user_svc.logout()
            print_info("Goodbye!")
            break
        except EOFError:
            break
        except Exception as exc:
            print_error(f"Unexpected error: {exc}")
            logger.exception("REPL error")

    await db.close()


async def _dispatch(command: str, args: Any, services: dict[str, Any]) -> None:
    """Route a parsed command to the correct handler."""
    if command == "login":
        await handle_login(services)
    elif command == "register":
        await handle_register(services)
    elif command == "logout":
        await handle_logout(services)
    elif command == "review":
        review_cmd = getattr(args, "review_command", None)
        if review_cmd == "add":
            await handle_review_add(services)
        elif review_cmd == "list":
            await handle_review_list(args, services)
        elif review_cmd == "show":
            await handle_review_show(args, services)
        else:
            print_warning("Usage: review [add|list|show]")
    elif command == "trending":
        await handle_trending(services)
    elif command == "recommend":
        await handle_recommend(services)
    elif command == "profile":
        await handle_profile(services)
    elif command == "export":
        await handle_export(args, services)
    elif command == "notifications":
        await handle_notifications(services)
    elif command == "subscribe":
        await handle_subscribe(args, services)
    elif command == "unsubscribe":
        await handle_unsubscribe(args, services)
    elif command == "import":
        await handle_import(args, services)
    elif command in ("menu", "help"):
        await handle_menu(services)
    else:
        print_warning("Unknown command. Type 'menu' for help.")


async def _cleanup(services: dict[str, Any], db: DatabaseManager) -> None:
    """Cleanup on signal — logout + close DB."""
    user_svc = services["user"]
    if user_svc.is_authenticated:
        await user_svc.logout()
    await db.close()
