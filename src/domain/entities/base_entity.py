"""Base entity with auto-generated id and created_at."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _generate_id() -> str:
    """Generate a new UUID4 string."""
    return str(uuid.uuid4())


def _now_iso() -> str:
    """Return the current UTC datetime as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class BaseEntity:
    """Abstract base for all domain entities.

    Attributes:
        id: Unique identifier (UUID4 string, auto-generated if not provided).
        created_at: ISO-8601 UTC timestamp of creation.
        updated_at: ISO-8601 UTC timestamp of last update, or None.
    """

    id: str = field(default_factory=_generate_id)
    created_at: str = field(default_factory=_now_iso)
    updated_at: str | None = field(default=None)
