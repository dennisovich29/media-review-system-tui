"""Trending view — all-time trending media table."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Button, DataTable, Static


class TrendingView(VerticalScroll):
    """Displays trending media from the vw_trending materialized view."""

    def compose(self) -> ComposeResult:
        yield Static("🔥 Trending Media", classes="view-title")
        yield Button("🔄 Refresh", id="btn-refresh-trending", variant="primary")
        yield DataTable(id="trending-table")

    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch and display trending media."""
        media_svc = self.app.services.get("media")  # type: ignore[attr-defined]
        if not media_svc:
            return

        try:
            trending = await media_svc.get_trending()
        except Exception as exc:
            self.app.notify(str(exc), severity="error")
            return

        table = self.query_one("#trending-table", DataTable)
        table.clear(columns=True)
        table.cursor_type = "row"
        table.add_columns("Rank", "Title", "Type", "Genre", "Score", "Reviews")

        if not trending:
            self.app.notify("No trending media yet.", severity="information")
            return

        for i, t in enumerate(trending):
            table.add_row(
                str(i + 1),
                t["title"],
                t["media_type"],
                t["genre"],
                f"{t['trend_score']:.2f}",
                str(t["review_count"]),
            )

    @on(Button.Pressed, "#btn-refresh-trending")
    def refresh(self) -> None:
        self.load_data()
