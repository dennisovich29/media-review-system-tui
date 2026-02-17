"""Repository interface contracts (ABCs).

All repository methods are async — implementations use aiosqlite.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IMediaRepository(ABC):
    """Interface for media persistence."""

    @abstractmethod
    async def seed_bulk(self, media_items: list[dict[str, Any]]) -> int:
        """Insert multiple media items in bulk. Returns count inserted."""
        ...

    @abstractmethod
    async def get_by_id(self, media_id: str) -> dict[str, Any] | None:
        """Retrieve a single media item by ID."""
        ...

    @abstractmethod
    async def get_all(
        self,
        *,
        media_type: str | None = None,
        genre: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> list[dict[str, Any]]:
        """List media items with optional type/genre filtering and pagination."""
        ...

    @abstractmethod
    async def search_by_keyword(
        self, keyword: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """Search media items by keyword in title."""
        ...

    @abstractmethod
    async def get_by_title(self, title: str) -> dict[str, Any] | None:
        """Retrieve a single media item by exact title (case-insensitive)."""
        ...

    @abstractmethod
    async def count(
        self, *, media_type: str | None = None, genre: str | None = None
    ) -> int:
        """Return total count of media matching the filter."""
        ...


class IReviewRepository(ABC):
    """Interface for review persistence (INSERT-only)."""

    @abstractmethod
    async def create(self, review: dict[str, Any]) -> dict[str, Any]:
        """Insert a new review. Raises DuplicateEntityError on unique violation."""
        ...

    @abstractmethod
    async def get_by_id(self, review_id: str) -> dict[str, Any] | None:
        """Retrieve a single review by ID."""
        ...

    @abstractmethod
    async def get_all(
        self,
        *,
        genre: str | None = None,
        sort_field: str | None = None,
        sort_order: str | None = None,
        search: str | None = None,
        user_id: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> list[dict[str, Any]]:
        """List reviews with optional filtering, sorting, search, pagination."""
        ...

    @abstractmethod
    async def get_by_user(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """List reviews by a specific user."""
        ...

    @abstractmethod
    async def get_statistics(self, user_id: str) -> dict[str, Any]:
        """Return review statistics for a user (total, avg rating, streak, etc.)."""
        ...

    @abstractmethod
    async def count(
        self,
        *,
        genre: str | None = None,
        search: str | None = None,
        user_id: str | None = None,
    ) -> int:
        """Return total review count matching the filter."""
        ...


class IUserRepository(ABC):
    """Interface for user persistence and session management."""

    @abstractmethod
    async def create(self, user: dict[str, Any]) -> dict[str, Any]:
        """Create a new user. Raises DuplicateEntityError if username taken."""
        ...

    @abstractmethod
    async def get_by_username(self, username: str) -> dict[str, Any] | None:
        """Retrieve a user by username."""
        ...

    @abstractmethod
    async def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Retrieve a user by ID."""
        ...

    @abstractmethod
    async def update_last_login(self, user_id: str, timestamp: str) -> None:
        """Update the user's last_login timestamp."""
        ...

    @abstractmethod
    async def create_session(self, session: dict[str, Any]) -> dict[str, Any]:
        """Create a session record (PID-based)."""
        ...

    @abstractmethod
    async def get_session_by_pid(self, pid: int) -> dict[str, Any] | None:
        """Retrieve the session for a given PID."""
        ...

    @abstractmethod
    async def delete_session(self, pid: int) -> None:
        """Delete the session for a given PID."""
        ...

    @abstractmethod
    async def cleanup_stale_pids(self, active_pids: list[int]) -> int:
        """Remove sessions whose PIDs are no longer alive. Returns count removed."""
        ...


class INotificationRepository(ABC):
    """Interface for notification persistence."""

    @abstractmethod
    async def get_unread_by_user(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> list[dict[str, Any]]:
        """Get unread notifications for a user."""
        ...

    @abstractmethod
    async def mark_as_read(self, notification_ids: list[str]) -> int:
        """Mark notifications as read. Returns count updated."""
        ...

    @abstractmethod
    async def count_unread(self, user_id: str) -> int:
        """Count unread notifications for a user."""
        ...


class IGenreSubscriptionRepository(ABC):
    """Interface for genre subscription persistence."""

    @abstractmethod
    async def subscribe(self, subscription: dict[str, Any]) -> dict[str, Any]:
        """Create a genre subscription. No-op if already exists."""
        ...

    @abstractmethod
    async def unsubscribe(self, user_id: str, genre: str) -> bool:
        """Remove a genre subscription. Returns True if removed, False if not found."""
        ...

    @abstractmethod
    async def get_by_user(self, user_id: str) -> list[dict[str, Any]]:
        """List all genre subscriptions for a user."""
        ...

    @abstractmethod
    async def get_subscribers_by_genre(self, genre: str) -> list[dict[str, Any]]:
        """List all users subscribed to a genre."""
        ...
