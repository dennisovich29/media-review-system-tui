"""Parse bulk review import files (JSON and CSV).

Expected row schema: ``media_title, rating, vote, body``.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.domain.exceptions import ValidationError


def parse_review_file(file_path: str) -> list[dict[str, Any]]:
    """Parse a review import file and return a list of row dicts.

    Supports ``.json`` and ``.csv`` formats.

    JSON format::

        [
            {"media_title": "...", "rating": 4, "vote": "like", "body": "..."},
            ...
        ]

    CSV format (header row required)::

        media_title,rating,vote,body
        Some Movie,4,like,Great film!

    Args:
        file_path: Path to the import file.

    Returns:
        A list of dicts each containing ``media_title``, ``rating``,
        ``vote``, ``body``.

    Raises:
        ValidationError: If the file format is unsupported, the file cannot
            be read, or rows are missing required fields.
    """
    path = Path(file_path)
    if not path.exists():
        raise ValidationError(f"File not found: {file_path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        return _parse_json(path)
    elif suffix == ".csv":
        return _parse_csv(path)
    else:
        raise ValidationError(
            f"Unsupported file format '{suffix}'. Use .json or .csv."
        )


_REQUIRED_FIELDS = {"media_title", "rating", "vote", "body"}


def _parse_json(path: Path) -> list[dict[str, Any]]:
    """Parse a JSON array of review objects."""
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValidationError(f"Invalid JSON file: {exc}") from exc

    if not isinstance(data, list):
        raise ValidationError("JSON file must contain a top-level array.")

    rows: list[dict[str, Any]] = []
    for i, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValidationError(f"Row {i}: expected an object, got {type(item).__name__}.")
        _validate_fields(item, i)
        rows.append(_normalise_row(item))

    return rows


def _parse_csv(path: Path) -> list[dict[str, Any]]:
    """Parse a CSV file with a header row."""
    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise ValidationError("CSV file has no header row.")
            rows: list[dict[str, Any]] = []
            for i, row in enumerate(reader, start=2):  # row 1 is header
                _validate_fields(row, i)
                rows.append(_normalise_row(row))
    except csv.Error as exc:
        raise ValidationError(f"Invalid CSV file: {exc}") from exc

    return rows


def _validate_fields(row: dict[str, Any], row_num: int) -> None:
    """Ensure all required fields are present."""
    missing = _REQUIRED_FIELDS - set(row.keys())
    if missing:
        raise ValidationError(
            f"Row {row_num}: missing required fields: {', '.join(sorted(missing))}"
        )


def _normalise_row(row: dict[str, Any]) -> dict[str, Any]:
    """Normalise field types (CSV values are all strings)."""
    return {
        "media_title": str(row["media_title"]).strip(),
        "rating": int(row["rating"]),
        "vote": str(row["vote"]).strip().lower(),
        "body": str(row["body"]).strip(),
    }
