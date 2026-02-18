"""Review detail screen — full review display modal."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from src.domain.exceptions import EntityNotFoundError
from src.shared.formatters import format_date, format_rating, format_vote


class ReviewDetailScreen(ModalScreen[None]):
    """Modal showing full details for a single review."""

    BINDINGS = [("escape", "close", "Close")]

    def __init__(self, review_id: str) -> None:
        super().__init__()
        self._review_id = review_id

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-dialog"):
            yield Static("📖 Review Detail", classes="dialog-title")
            yield Static("Loading…", id="detail-content")
            with Vertical(classes="action-bar"):
                yield Button("Close", variant="primary", id="btn-close-detail")

    async def on_mount(self) -> None:
        await self._load_review()

    @work(exclusive=True)
    async def _load_review(self) -> None:
        review_svc = self.app.services.get("review")  # type: ignore[attr-defined]
        if not review_svc:
            return

        try:
            review = await review_svc.get_review(self._review_id)
        except EntityNotFoundError:
            self.query_one("#detail-content", Static).update("[red]Review not found.[/red]")
            return
        except Exception as exc:
            self.query_one("#detail-content", Static).update(f"[red]Error: {exc}[/red]")
            return

        lines = [
            f"  [bold]Media:[/bold]      {review.get('media_title', '?')}",
            f"  [bold]Type:[/bold]       {review.get('media_type', '?')}",
            f"  [bold]Genre:[/bold]      {review.get('media_genre', '?')}",
            f"  [bold]Rating:[/bold]     {format_rating(review['rating'])}",
            f"  [bold]Vote:[/bold]       {format_vote(review['vote'])}",
            f"  [bold]Reviewer:[/bold]   {review.get('reviewer', '?')}",
            f"  [bold]Date:[/bold]       {format_date(review.get('created_at', ''))}",
            "",
            f"  [bold]Body:[/bold]",
            f"  {review.get('body', '—')}",
        ]
        self.query_one("#detail-content", Static).update("\n".join(lines))

    @on(Button.Pressed, "#btn-close-detail")
    def close_detail(self) -> None:
        self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)
