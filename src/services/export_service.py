"""ExportService — export user reviews to JSON or CSV."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.domain.exceptions import ValidationError
from src.domain.interfaces.repositories import IReviewRepository
from src.services.base_service import BaseService


class ExportService(BaseService):
    """Export a user's reviews with full media details to JSON or CSV."""

    def __init__(self, review_repo: IReviewRepository) -> None:
        super().__init__()
        self._review_repo = review_repo

    async def export_reviews(
        self,
        user_id: str,
        fmt: str = "json",
        output_path: str = "reviews.json",
    ) -> dict[str, Any]:
        """Export reviews for a user.

        Args:
            user_id: User whose reviews to export.
            fmt: ``"json"`` or ``"csv"``.
            output_path: Destination file path.

        Returns:
            Dict with ``path``, ``count``, ``format``.
        """
        fmt = fmt.lower()
        if fmt not in ("json", "csv"):
            raise ValidationError(f"Unsupported format '{fmt}'. Use 'json' or 'csv'.")

        # Fetch all user reviews (no pagination limit for export)
        reviews = await self._review_repo.get_by_user(
            user_id, page=1, page_size=99999,
        )

        if not reviews:
            return {"path": output_path, "count": 0, "format": fmt, "message": "No reviews to export."}

        path = Path(output_path)
        if fmt == "json":
            self._write_json(reviews, path)
        else:
            self._write_csv(reviews, path)

        self._log_action("export_reviews", user_id=user_id, count=len(reviews), format=fmt)
        return {"path": str(path), "count": len(reviews), "format": fmt}

    def _write_json(self, reviews: list[dict[str, Any]], path: Path) -> None:
        """Write reviews as a JSON array."""
        with path.open("w", encoding="utf-8") as f:
            json.dump(reviews, f, indent=2, default=str)

    def _write_csv(self, reviews: list[dict[str, Any]], path: Path) -> None:
        """Write reviews as CSV with header row."""
        if not reviews:
            return

        fieldnames = list(reviews[0].keys())
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(reviews)
