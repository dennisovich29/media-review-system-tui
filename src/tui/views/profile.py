"""Profile view — user stats display."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Button, Static


class ProfileView(VerticalScroll):
    """Displays user profile information and review statistics."""

    def compose(self) -> ComposeResult:
        yield Static("👤 Profile", classes="view-title")
        yield Button("🔄 Refresh", id="btn-refresh-profile", variant="primary")
        yield Static("", id="profile-content")

    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch and render profile + statistics."""
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        review_svc = app.services.get("review")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated:
            return

        try:
            profile = await user_svc.get_profile(user_svc.current_user_id)
            stats = await review_svc.get_statistics(user_svc.current_user_id)
        except Exception as exc:
            app.notify(str(exc), severity="error")
            return

        lines = [
            f"  [bold]Username:[/bold]       {profile['username']}",
            f"  [bold]Member since:[/bold]   {str(profile.get('created_at', '?'))[:10]}",
            "",
            f"  [bold]Total reviews:[/bold]  {stats['total']}",
            f"  [bold]Average rating:[/bold] {stats['avg_rating']:.1f} / 5",
            f"  [bold]Review streak:[/bold]  {stats['streak']} day(s)",
        ]

        if stats.get("most_active_type"):
            lines.append(f"  [bold]Most active:[/bold]   {stats['most_active_type']}")

        genre_dist = stats.get("genre_distribution", {})
        if genre_dist:
            lines.append("")
            lines.append("  [bold]Genre Distribution:[/bold]")
            for genre, count in sorted(genre_dist.items(), key=lambda x: -x[1]):
                bar = "█" * min(count, 20)
                lines.append(f"    {genre:<14} {bar} {count}")

        self.query_one("#profile-content", Static).update("\n".join(lines))

    @on(Button.Pressed, "#btn-refresh-profile")
    def refresh(self) -> None:
        self.load_data()
