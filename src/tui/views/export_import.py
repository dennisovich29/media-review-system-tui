"""Export / Import view — export reviews and bulk import."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Input, Rule, Select, Static


_FORMAT_OPTIONS: list[tuple[str, str]] = [
    ("JSON", "json"),
    ("CSV", "csv"),
]


class ExportImportView(VerticalScroll):
    """Export user reviews and bulk import from file."""

    def compose(self) -> ComposeResult:
        yield Static("📦 Export / Import", classes="view-title")

        # ── Export section ──────────────────────────────
        with Vertical(classes="form-section"):
            yield Static("📤 Export Reviews", classes="form-section-title")
            with Horizontal(classes="filter-bar"):
                yield Select(
                    _FORMAT_OPTIONS,
                    prompt="Format",
                    value="json",
                    id="export-format",
                )
                yield Input(
                    placeholder="Output file path (e.g. reviews.json)",
                    id="export-output",
                )
                yield Button("Export", id="btn-export", variant="success")
            yield Static("", id="export-status")

        yield Rule()

        # ── Import section ──────────────────────────────
        with Vertical(classes="form-section"):
            yield Static("📥 Bulk Import", classes="form-section-title")
            with Horizontal(classes="filter-bar"):
                yield Input(
                    placeholder="Path to JSON import file…",
                    id="import-file",
                )
                yield Button("Import", id="btn-import", variant="warning")
            yield Static("", id="import-status")

    def load_data(self) -> None:
        """No-op — nothing to pre-load."""

    # ── Export ───────────────────────────────────────────
    @on(Button.Pressed, "#btn-export")
    @work(exclusive=True)
    async def do_export(self) -> None:
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        export_svc = app.services.get("export")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated:
            app.notify("Please log in first.", severity="warning")
            return

        fmt_sel = self.query_one("#export-format", Select)
        fmt = fmt_sel.value if fmt_sel.value is not Select.BLANK else "json"
        output = self.query_one("#export-output", Input).value.strip()
        if not output:
            output = f"reviews.{fmt}"

        try:
            result = await export_svc.export_reviews(
                user_svc.current_user_id, fmt, output,
            )
            if result["count"] == 0:
                msg = result.get("message", "No reviews to export.")
                self.query_one("#export-status", Static).update(f"[dim]{msg}[/dim]")
            else:
                self.query_one("#export-status", Static).update(
                    f"[green]✓ Exported {result['count']} reviews to "
                    f"{result['path']} ({result['format'].upper()})[/green]"
                )
        except Exception as exc:
            app.notify(str(exc), severity="error")

    # ── Import ───────────────────────────────────────────
    @on(Button.Pressed, "#btn-import")
    @work(exclusive=True)
    async def do_import(self) -> None:
        app = self.app
        user_svc = app.services.get("user")  # type: ignore[attr-defined]
        review_svc = app.services.get("review")  # type: ignore[attr-defined]

        if not user_svc or not user_svc.is_authenticated:
            app.notify("Please log in first.", severity="warning")
            return

        file_path = self.query_one("#import-file", Input).value.strip()
        if not file_path:
            app.notify("Please provide a file path.", severity="warning")
            return

        try:
            result = await review_svc.bulk_import(user_svc.current_user_id, file_path)
            self.query_one("#import-status", Static).update(
                f"[green]✓ {result['success']} success[/green] | "
                f"[yellow]⊘ {result['skipped']} skipped[/yellow] | "
                f"[red]✗ {result['failed']} failed[/red]"
            )
        except Exception as exc:
            app.notify(str(exc), severity="error")
