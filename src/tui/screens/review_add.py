"""Review add screen — multi-step review creation modal."""

from __future__ import annotations

from typing import Any

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Input, Select, Static, TextArea

from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError, ValidationError


_RATING_OPTIONS: list[tuple[str, int]] = [
    ("★☆☆☆☆  (1)", 1),
    ("★★☆☆☆  (2)", 2),
    ("★★★☆☆  (3)", 3),
    ("★★★★☆  (4)", 4),
    ("★★★★★  (5)", 5),
]

_VOTE_OPTIONS: list[tuple[str, str]] = [
    ("👍 Like", "like"),
    ("👎 Dislike", "dislike"),
]


class ReviewAddScreen(ModalScreen[bool]):
    """Multi-step screen: search media → select → rate → vote → submit."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self) -> None:
        super().__init__()
        self._selected_media: dict[str, Any] | None = None

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-dialog-wide"):
            yield Static("➕ Add Review", classes="dialog-title")

            # ── Step 1: Search ────────────────────────
            yield Static("[bold]Step 1:[/bold] Search for media", markup=True)
            with Horizontal(classes="search-row"):
                yield Input(placeholder="Search media by title…", id="search-media")
                yield Button("🔍 Search", id="btn-search-media", variant="primary")
            yield DataTable(id="search-results")

            # ── Step 2: Review form (shown after selection) ──
            yield Static("", id="selected-label")
            yield Static("[bold]Step 2:[/bold] Write your review", id="form-label", markup=True)
            with Horizontal(classes="form-row"):
                yield Select(
                    _RATING_OPTIONS,
                    prompt="Rating (1-5)",
                    id="review-rating",
                )
                yield Select(
                    _VOTE_OPTIONS,
                    prompt="Vote",
                    id="review-vote",
                )
            yield TextArea(id="review-body")
            with Horizontal(classes="action-bar"):
                yield Button("✓ Submit Review", variant="success", id="btn-submit-review")
                yield Button("Cancel", variant="default", id="btn-cancel-review")

    def on_mount(self) -> None:
        # Hide form elements until media is selected
        self._toggle_form(False)
        self.query_one("#search-media", Input).focus()

    def _toggle_form(self, show: bool) -> None:
        """Show or hide the review form section."""
        for widget_id in (
            "#selected-label", "#form-label", "#review-rating",
            "#review-vote", "#review-body", "#btn-submit-review",
        ):
            try:
                self.query_one(widget_id).display = show
            except Exception:
                pass

    # ── Search ──────────────────────────────────────────
    @on(Button.Pressed, "#btn-search-media")
    @work(exclusive=True)
    async def do_search(self) -> None:
        keyword = self.query_one("#search-media", Input).value.strip()
        if not keyword:
            self.app.notify("Enter a search term.", severity="warning")
            return

        media_svc = self.app.services.get("media")  # type: ignore[attr-defined]
        if not media_svc:
            return

        try:
            result = await media_svc.search(keyword, page=1, page_size=10)
        except Exception as exc:
            self.app.notify(str(exc), severity="error")
            return

        items = result["items"]
        table = self.query_one("#search-results", DataTable)
        table.clear(columns=True)
        table.cursor_type = "row"
        table.add_columns("#", "Title", "Type", "Genre")

        if not items:
            self.app.notify("No media found matching your search.", severity="information")
            return

        for i, m in enumerate(items):
            table.add_row(
                str(i + 1),
                m["title"],
                m["media_type"],
                m["genre"],
                key=m["id"],
            )
        # Store items for later lookup
        self._search_items = {m["id"]: m for m in items}

    @on(Input.Submitted, "#search-media")
    def search_on_enter(self) -> None:
        self.do_search()

    # ── Select media ────────────────────────────────────
    @on(DataTable.RowSelected, "#search-results")
    def select_media(self, event: DataTable.RowSelected) -> None:
        media_id = str(event.row_key.value)
        items = getattr(self, "_search_items", {})
        selected = items.get(media_id)
        if not selected:
            return

        self._selected_media = selected
        self.query_one("#selected-label", Static).update(
            f"[green]Selected:[/green] {selected['title']} "
            f"({selected['media_type']} — {selected['genre']})"
        )
        self._toggle_form(True)

    # ── Submit ──────────────────────────────────────────
    @on(Button.Pressed, "#btn-submit-review")
    @work(exclusive=True)
    async def do_submit(self) -> None:
        if not self._selected_media:
            self.app.notify("Please select a media item first.", severity="warning")
            return

        rating_sel = self.query_one("#review-rating", Select)
        vote_sel = self.query_one("#review-vote", Select)
        body_area = self.query_one("#review-body", TextArea)

        if rating_sel.value is Select.BLANK:
            self.app.notify("Please select a rating.", severity="warning")
            return
        if vote_sel.value is Select.BLANK:
            self.app.notify("Please select a vote.", severity="warning")
            return

        rating: int = rating_sel.value  # type: ignore[assignment]
        vote: str = vote_sel.value  # type: ignore[assignment]
        body = body_area.text.strip()

        user_svc = self.app.services.get("user")  # type: ignore[attr-defined]
        review_svc = self.app.services.get("review")  # type: ignore[attr-defined]

        if not user_svc or not review_svc:
            return

        try:
            await review_svc.create_review(
                user_id=user_svc.current_user_id,
                media_id=self._selected_media["id"],
                rating=rating,
                vote=vote,
                body=body,
            )
            self.app.notify(
                f"Review for '{self._selected_media['title']}' submitted!",
                severity="information",
            )
            self.dismiss(True)
        except DuplicateEntityError:
            self.app.notify("You have already reviewed this media.", severity="error")
        except (ValidationError, EntityNotFoundError) as exc:
            self.app.notify(str(exc), severity="error")
        except Exception as exc:
            self.app.notify(f"Error: {exc}", severity="error")

    # ── Cancel ──────────────────────────────────────────
    @on(Button.Pressed, "#btn-cancel-review")
    def cancel(self) -> None:
        self.dismiss(False)

    def action_cancel(self) -> None:
        self.dismiss(False)
