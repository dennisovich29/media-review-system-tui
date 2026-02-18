"""Notifications view — unread notification listing."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Button, DataTable, Static

from src.shared.formatters import format_date


class NotificationsView(VerticalScroll):
    """Displays unread notifications and auto-marks them as read."""

    def compose(self) -> ComposeResult:
        yield Static("🔔 Notifications", classes="view-title")
        yield Button("🔄 Refresh", id="btn-refresh-notifs", variant="primary")
        yield DataTable(id="notifs-table")
        yield Static("", id="notifs-status")

    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch notifications and populate the table."""
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        notif_svc = app.services.get("notification")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated or not notif_svc:
            return

        try:
            result = await notif_svc.get_notifications(user_svc.current_user_id)
        except Exception as exc:
            app.notify(str(exc), severity="error")
            return

        notifications = result["notifications"]
        table = self.query_one("#notifs-table", DataTable)
        table.clear(columns=True)
        table.cursor_type = "row"
        table.add_columns("Genre", "Media", "Reviewer", "Date")

        if not notifications:
            self.query_one("#notifs-status", Static).update(
                "[dim]No new notifications.[/dim]"
            )
            return

        for n in notifications:
            table.add_row(
                n.get("genre", "?"),
                n.get("media_title", "?"),
                n.get("reviewer", "?"),
                format_date(n.get("created_at", "")),
            )

        self.query_one("#notifs-status", Static).update(
            f"[dim]{len(notifications)} notification(s) marked as read.[/dim]"
        )

    @on(Button.Pressed, "#btn-refresh-notifs")
    def refresh(self) -> None:
        self.load_data()
