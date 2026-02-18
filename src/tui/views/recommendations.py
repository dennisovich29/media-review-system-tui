"""Recommendations view — genre-grouped media recommendations."""

from __future__ import annotations

from typing import Any

from textual import on, work
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Button, DataTable, Static


class RecommendationsView(VerticalScroll):
    """Displays personalized recommendations grouped by genre."""

    def compose(self) -> ComposeResult:
        yield Static("💡 Recommendations", classes="view-title")
        yield Button("🔄 Refresh", id="btn-refresh-recs", variant="primary")
        yield Static("", id="recs-content")

    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch recommendations and build genre-grouped tables."""
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        rec_svc = app.services.get("recommendation")  # type: ignore[attr-defined]
        notif_svc = app.services.get("notification")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated:
            return

        try:
            recommendations = await rec_svc.get_recommendations(user_svc.current_user_id)
        except Exception as exc:
            app.notify(str(exc), severity="error")
            return

        # Remove any previously mounted recommendation widgets
        for widget in self.query(".rec-group"):
            await widget.remove()

        if not recommendations:
            subs = await notif_svc.get_subscriptions(user_svc.current_user_id) if notif_svc else []
            if not subs:
                msg = "No genre subscriptions found. Use Subscriptions to get started!"
            else:
                msg = "You've reviewed all recommended media. Explore other genres!"
            self.query_one("#recs-content", Static).update(f"[dim]{msg}[/dim]")
            return

        self.query_one("#recs-content", Static).update("")

        # Group by genre
        genres: dict[str, list[dict[str, Any]]] = {}
        for r in recommendations:
            genres.setdefault(r["genre"], []).append(r)

        for genre, items in genres.items():
            title = Static(f"\n  [{genre}]", classes="rec-genre-title rec-group", markup=True)
            table = DataTable(classes="rec-group")
            table.cursor_type = "row"
            table.add_columns("Rank", "Title", "Type", "Score", "Reviews")
            for item in items:
                table.add_row(
                    str(item.get("genre_rank", "-")),
                    item["title"],
                    item["media_type"],
                    f"{item['trend_score']:.2f}",
                    str(item["review_count"]),
                )
            await self.mount(title)
            await self.mount(table)

    @on(Button.Pressed, "#btn-refresh-recs")
    def refresh(self) -> None:
        self.load_data()
