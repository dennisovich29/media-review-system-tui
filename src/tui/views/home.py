"""Home view — welcome screen and command reference."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import DataTable, Rule, Static


_COMMANDS = [
    ("🏠 Home", "🔓", "View this welcome screen"),
    ("📋 Reviews", "🔓", "Browse and filter reviews"),
    ("➕ Add Review", "🔒", "Write a new review"),
    ("🔥 Trending", "🔓", "View trending media"),
    ("💡 Recommendations", "🔒", "Get personalized recommendations"),
    ("👤 Profile", "🔒", "View your profile and stats"),
    ("🔔 Notifications", "🔒", "View your notifications"),
    ("📡 Subscriptions", "🔒", "Manage genre subscriptions"),
    ("📦 Export / Import", "🔒", "Export or bulk-import reviews"),
    ("🔑 Login", "🔓", "Log in to your account"),
    ("📝 Register", "🔓", "Create a new account"),
    ("🚪 Logout", "🔒", "Log out"),
]

_WELCOME_TEXT = """\
Welcome to the [bold]Media Review System[/bold]!

Rate movies, web shows, and songs.  Subscribe to genres to get
notified when new reviews are posted.  View trending media and
get personalized recommendations based on your taste.

[bold]Getting started:[/bold]
  1.  Click [bold]Register[/bold] or press [bold]Ctrl+L[/bold] to create an account
  2.  Browse [bold]Trending[/bold] media to discover what's popular
  3.  Click [bold]Add Review[/bold] or press [bold]Ctrl+N[/bold] to write your first review
  4.  [bold]Subscribe[/bold] to your favorite genres for notifications

[dim]🔓 = public   🔒 = requires login[/dim]
"""


class HomeView(VerticalScroll):
    """Welcome screen with command reference table."""

    def compose(self) -> ComposeResult:
        yield Static("🎬 Media Review System", classes="view-title")
        yield Static(_WELCOME_TEXT, classes="welcome-box", markup=True)
        yield Rule()
        yield Static("📋 Available Commands", classes="view-title")
        yield DataTable(id="command-table", classes="command-table")

    def on_mount(self) -> None:
        """Populate the command reference table."""
        table = self.query_one("#command-table", DataTable)
        table.cursor_type = "row"
        table.add_columns("Command", "Auth", "Description")
        for cmd, auth, desc in _COMMANDS:
            table.add_row(cmd, auth, desc)
