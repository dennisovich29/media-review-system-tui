"""Reviews view — paginated, filterable review listing."""

from __future__ import annotations

from typing import Any

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Checkbox, DataTable, Input, Select, Static

from src.domain.enums import Genre
from src.shared.formatters import format_date, format_rating, format_vote


_GENRE_OPTIONS: list[tuple[str, str]] = [(g.value, g.value) for g in Genre]
_SORT_OPTIONS: list[tuple[str, str]] = [
    ("Rating ↑", "rating"),
    ("Rating ↓", "-rating"),
    ("Date ↑", "date"),
    ("Date ↓", "-date"),
]


class ReviewListView(VerticalScroll):
    """Paginated review listing with genre / sort / search filters."""

    DEFAULT_CSS = """
    ReviewListView { padding: 0 1; }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._page: int = 1
        self._page_size: int = 10
        self._total: int = 0

    def compose(self) -> ComposeResult:
        yield Static("📋 Reviews", classes="view-title")
        with Horizontal(classes="filter-bar"):
            yield Select(
                _GENRE_OPTIONS,
                prompt="All Genres",
                allow_blank=True,
                id="filter-genre",
            )
            yield Select(
                _SORT_OPTIONS,
                prompt="Sort by",
                allow_blank=True,
                id="filter-sort",
            )
            yield Input(placeholder="Search title…", id="filter-search")
            yield Checkbox("My Reviews", id="filter-mine")
            yield Button("🔍 Search", id="btn-search-reviews", variant="primary")
        yield DataTable(id="reviews-table")
        with Horizontal(classes="pagination-bar"):
            yield Button("◀ Prev", id="btn-prev-page")
            yield Static("Page 1", id="page-info", classes="pagination-info")
            yield Button("Next ▶", id="btn-next-page")

    # ── Data loading ────────────────────────────────────
    @work(exclusive=True)
    async def load_data(self) -> None:
        """Fetch reviews with current filters and populate the table."""
        app = self.app
        review_svc = app.services.get("review")  # type: ignore[attr-defined]
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        if not review_svc:
            return

        # Read filter values
        genre_sel = self.query_one("#filter-genre", Select)
        sort_sel = self.query_one("#filter-sort", Select)
        search_inp = self.query_one("#filter-search", Input)
        mine_cb = self.query_one("#filter-mine", Checkbox)

        genre = genre_sel.value if genre_sel.value is not Select.BLANK else None
        sort_raw = sort_sel.value if sort_sel.value is not Select.BLANK else None
        search = search_inp.value.strip() or None

        sort_field = sort_order = None
        if sort_raw:
            if sort_raw.startswith("-"):
                sort_field, sort_order = sort_raw[1:], "desc"
            else:
                sort_field, sort_order = sort_raw, "asc"

        user_id = None
        if mine_cb.value and user_svc and user_svc.is_authenticated:
            user_id = user_svc.current_user_id

        try:
            result = await review_svc.get_reviews(
                genre=genre,
                sort_field=sort_field,
                sort_order=sort_order,
                search=search,
                user_id=user_id,
                page=self._page,
                page_size=self._page_size,
            )
        except Exception as exc:
            app.notify(str(exc), severity="error")
            return

        reviews: list[dict[str, Any]] = result["reviews"]
        self._total = result["total"]

        # Populate table
        table = self.query_one("#reviews-table", DataTable)
        table.clear(columns=True)
        table.cursor_type = "row"
        table.add_columns("#", "Title", "Type", "Rating", "Vote", "Date")
        for i, r in enumerate(reviews):
            table.add_row(
                str(i + 1 + (self._page - 1) * self._page_size),
                r.get("media_title", "?"),
                r.get("media_type", "?"),
                format_rating(r["rating"]),
                format_vote(r["vote"]),
                format_date(r.get("created_at", "")),
                key=r["id"],
            )

        # Update pagination label
        total_pages = max(1, (self._total + self._page_size - 1) // self._page_size)
        self.query_one("#page-info", Static).update(
            f"Page {self._page} / {total_pages}  ({self._total} total)"
        )

    # ── Events ──────────────────────────────────────────
    @on(Button.Pressed, "#btn-search-reviews")
    def do_search(self) -> None:
        self._page = 1
        self.load_data()

    @on(Button.Pressed, "#btn-prev-page")
    def prev_page(self) -> None:
        if self._page > 1:
            self._page -= 1
            self.load_data()
        else:
            self.app.notify("Already on first page.", severity="information")

    @on(Button.Pressed, "#btn-next-page")
    def next_page(self) -> None:
        total_pages = max(1, (self._total + self._page_size - 1) // self._page_size)
        if self._page < total_pages:
            self._page += 1
            self.load_data()
        else:
            self.app.notify("Already on last page.", severity="information")

    @on(DataTable.RowSelected, "#reviews-table")
    def show_review_detail(self, event: DataTable.RowSelected) -> None:
        """Push a detail modal for the selected review."""
        review_id = str(event.row_key.value)
        from src.tui.screens.review_detail import ReviewDetailScreen

        self.app.push_screen(ReviewDetailScreen(review_id))
