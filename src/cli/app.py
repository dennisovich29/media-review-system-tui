"""CLI Application — REPL loop with argparse-based command dispatching."""

from __future__ import annotations

import argparse
import shlex
import signal
import sys
from typing import Any

from src.cli.helpers.display import print_error, print_info, print_warning
from src.cli.commands.auth_cmd import handle_login, handle_logout, handle_register
from src.cli.commands.import_cmd import handle_import
from src.cli.commands.export_cmd import handle_export
from src.cli.commands.help_cmd import handle_help
from src.cli.commands.notifications_cmd import handle_notifications
from src.cli.commands.profile_cmd import handle_profile
from src.cli.commands.recommend_cmd import handle_recommend
from src.cli.commands.review_show_cmd import handle_review_show
from src.cli.commands.review_list_cmd import handle_review_list
from src.cli.commands.review_add_cmd import handle_review_add
from src.cli.commands.subscribe_cmd import handle_subscribe, handle_unsubscribe
from src.cli.commands.trending_cmd import handle_trending
from src.factories.service_factory import ServiceFactory
from src.repositories.sqlite.connection import DatabaseManager
from src.shared.config import Settings
from src.shared.logger import get_logger

logger = get_logger("app")

# ---------------------------------------------------------------------------
# Command table — maps command name → handler coroutine
# Every handler has the signature:  async def handler(args, services) -> None
# ---------------------------------------------------------------------------
_COMMAND_TABLE: dict[str, Any] = {}


def _register_commands() -> None:
    """Populate the command dispatch table."""
    _COMMAND_TABLE.update({
        "login":         handle_login,
        "register":      handle_register,
        "logout":        handle_logout,
        "trending":      handle_trending,
        "recommend":     handle_recommend,
        "profile":       handle_profile,
        "export":        handle_export,
        "notifications": handle_notifications,
        "subscribe":     handle_subscribe,
        "unsubscribe":   handle_unsubscribe,
        "import":        handle_import,
        "help":          handle_help,
    })


# ---------------------------------------------------------------------------
# Argparse parser — defines every command & its arguments
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser with all subcommands and inline arguments."""
    parser = argparse.ArgumentParser(
        prog="mrs", description="Media Review System", add_help=False,
    )
    sub = parser.add_subparsers(dest="command")

    # Auth — support inline --username / --password
    login_p = sub.add_parser("login", help="Log in")
    login_p.add_argument("--username", type=str, default=None, help="Username")
    login_p.add_argument("--password", type=str, default=None, help="Password")

    reg_p = sub.add_parser("register", help="Register a new account")
    reg_p.add_argument("--username", type=str, default=None, help="Username")
    reg_p.add_argument("--password", type=str, default=None, help="Password")

    sub.add_parser("logout", help="Log out")

    # Review subcommands
    review_parser = sub.add_parser("review", help="Review commands")
    review_sub = review_parser.add_subparsers(dest="review_command")

    review_add = review_sub.add_parser("add", help="Add a review")
    review_add.add_argument("--media", type=str, default=None, help="Media title to search")
    review_add.add_argument("--media-id", type=str, default=None, help="Media ID (from search results)")
    review_add.add_argument("--rating", type=int, default=None, help="Rating 1-5")
    review_add.add_argument("--vote", type=str, default=None, choices=["like", "dislike"], help="like or dislike")
    review_add.add_argument("--body", type=str, default=None, help="Review body text")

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

    # Help / exit
    sub.add_parser("help", help="Show command reference")
    sub.add_parser("exit", help="Exit")
    sub.add_parser("quit", help="Exit")

    return parser


# ---------------------------------------------------------------------------
# REPL entry point
# ---------------------------------------------------------------------------

async def run() -> None:
    """Main application entry point — command-based REPL loop."""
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

    user_svc = services["user"]

    # Register command table
    _register_commands()

    # Build parser
    parser = _build_parser()

    # Signal handler for cleanup
    def _signal_handler(sig: int, frame: Any) -> None:
        import asyncio
        print("\n")
        print_info("Shutting down...")
        loop = asyncio.get_event_loop()
        loop.create_task(_cleanup(services, db))

    signal.signal(signal.SIGINT, _signal_handler)

    print_info("Media Review System — type 'help' for commands, 'exit' to quit.")

    # REPL loop
    while True:
        try:
            prompt = f"({user_svc.current_username}) mrs> " if user_svc.is_authenticated else "mrs> "
            raw = input(prompt).strip()

            if not raw:
                continue

            # Tokenize
            try:
                tokens = shlex.split(raw)
            except ValueError:
                tokens = raw.split()

            # Parse
            try:
                args = parser.parse_args(tokens)
            except SystemExit:
                print_warning("Unknown command. Type 'help' for available commands.")
                continue

            command = args.command

            if command in ("exit", "quit"):
                if user_svc.is_authenticated:
                    await user_svc.logout()
                print_info("Goodbye!")
                break

            # Dispatch via command table or review sub-commands
            await _dispatch(command, args, services)

        except KeyboardInterrupt:
            print()
            if user_svc.is_authenticated:
                await user_svc.logout()
            print_info("Goodbye!")
            break
        except EOFError:
            break
        except Exception as exc:
            print_error(f"Unexpected error: {exc}")
            logger.exception("REPL error")

    await db.close()


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

async def _dispatch(command: str, args: Any, services: dict[str, Any]) -> None:
    """Route a parsed command to its handler via the command table."""
    # Handle the nested review sub-commands separately
    if command == "review":
        review_cmd = getattr(args, "review_command", None)
        if review_cmd == "add":
            await handle_review_add(args, services)
        elif review_cmd == "list":
            await handle_review_list(args, services)
        elif review_cmd == "show":
            await handle_review_show(args, services)
        else:
            print_warning("Usage: review <add|list|show> [OPTIONS]")
        return

    handler = _COMMAND_TABLE.get(command)
    if handler:
        await handler(args, services)
    else:
        print_warning("Unknown command. Type 'help' for available commands.")


async def _cleanup(services: dict[str, Any], db: DatabaseManager) -> None:
    """Cleanup on signal — logout + close DB."""
    user_svc = services["user"]
    if user_svc.is_authenticated:
        await user_svc.logout()
    await db.close()
