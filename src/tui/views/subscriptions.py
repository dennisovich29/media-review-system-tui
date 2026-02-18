"""Subscriptions view — manage genre subscriptions."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, DataTable, Select, Static

from src.domain.enums import Genre

_GENRE_OPTIONS: list[tuple[str, str]] = [(g.value, g.value) for g in Genre]


class SubscriptionsView(VerticalScroll):
    """Subscribe / unsubscribe to genre notification channels."""

    def compose(self) -> ComposeResult:
        yield Static("📡 Genre Subscriptions", classes="view-title")
        with Horizontal(classes="action-bar"):
            yield Select(
                _GENRE_OPTIONS,
                prompt="Choose genre…",
                allow_blank=True,
                id="sub-genre-select",
            )
            yield Button("Subscribe", id="btn-subscribe", variant="success")
            yield Button("🔄 Refresh", id="btn-refresh-subs", variant="primary")
        yield Static("", id="subs-status")
        yield DataTable(id="subs-table")

    # ── Data loading ────────────────────────────────────
    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch current subscriptions."""
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        notif_svc = app.services.get("notification")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated or not notif_svc:
            return

        try:
            subs = await notif_svc.get_subscriptions(user_svc.current_user_id)
        except Exception as exc:
            app.notify(str(exc), severity="error")
            return

        table = self.query_one("#subs-table", DataTable)
        table.clear(columns=True)
        table.cursor_type = "row"
        table.add_columns("Genre", "Subscribed Since")

        if not subs:
            self.query_one("#subs-status", Static).update(
                "[dim]No subscriptions yet. Pick a genre and click Subscribe![/dim]"
            )
            return

        self.query_one("#subs-status", Static).update(
            f"[dim]{len(subs)} active subscription(s). "
            f"Select a row and press Enter to unsubscribe.[/dim]"
        )
        for s in subs:
            table.add_row(
                s.get("genre", "?"),
                str(s.get("created_at", "?"))[:10],
                key=s.get("genre", ""),
            )

    # ── Events ──────────────────────────────────────────
    @on(Button.Pressed, "#btn-subscribe")
    @work(exclusive=True)
    async def do_subscribe(self) -> None:
        """Subscribe to the selected genre."""
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        notif_svc = app.services.get("notification")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated:
            app.notify("Please log in first.", severity="warning")
            return

        select = self.query_one("#sub-genre-select", Select)
        genre = select.value
        if genre is Select.BLANK:
            app.notify("Please choose a genre.", severity="warning")
            return

        try:
            await notif_svc.subscribe(user_svc.current_user_id, genre)
            app.notify(f"Subscribed to '{genre}'.", severity="information")
            self.load_data()
        except Exception as exc:
            app.notify(str(exc), severity="error")

    @on(DataTable.RowSelected, "#subs-table")
    @work(exclusive=True)
    async def do_unsubscribe(self, event: DataTable.RowSelected) -> None:
        """Unsubscribe from the selected genre (row click)."""
        genre = str(event.row_key.value)
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        notif_svc = app.services.get("notification")  # type: ignore[attr-defined]

        if not user_svc or not notif_svc:
            return

        try:
            removed = await notif_svc.unsubscribe(user_svc.current_user_id, genre)
            if removed:
                app.notify(f"Unsubscribed from '{genre}'.", severity="information")
            else:
                app.notify(f"Not subscribed to '{genre}'.", severity="warning")
            self.load_data()
        except Exception as exc:
            app.notify(str(exc), severity="error")

    @on(Button.Pressed, "#btn-refresh-subs")
    def refresh(self) -> None:
        self.load_data()
