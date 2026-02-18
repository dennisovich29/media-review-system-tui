"""Service interface contracts (ABCs).

All service methods are async.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


# ---------------------------------------------------------------------------
# Observer pattern — review event observer
# ---------------------------------------------------------------------------

class IReviewObserver(ABC):
    """Observer interface for review lifecycle events.

    Implementations are notified synchronously (awaited) by the
    ``ReviewService`` subject whenever a review is created.
    """

    @abstractmethod
    async def on_review_created(self, event: dict[str, Any]) -> None:
        """Called when a new review is successfully persisted.

        Args:
            event: Dict with keys ``review_id``, ``user_id``, ``media_id``,
                   ``media_title``, ``media_genre``, ``reviewer``.
        """
        ...


class IReviewService(ABC):
    """Interface for review business logic."""

    @abstractmethod
    def register_observer(self, observer: IReviewObserver) -> None:
        """Attach an observer to be notified on review events."""
        ...

    @abstractmethod
    async def create_review(
        self,
        user_id: str,
        media_id: str,
        rating: int,
        vote: str,
        body: str,
    ) -> dict[str, Any]:
        """Create a single review (INSERT-only, one per user per media)."""
        ...

    @abstractmethod
    async def bulk_import(
        self, user_id: str, file_path: str
    ) -> dict[str, Any]:
        """Import reviews from a file using threaded processing.

        Returns summary dict with counts: success, failed, skipped.
        """
        ...

    @abstractmethod
    async def get_reviews(
        self,
        *,
        genre: str | None = None,
        sort_field: str | None = None,
        sort_order: str | None = None,
        search: str | None = None,
        user_id: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """Retrieve paginated reviews with optional filters."""
        ...

    @abstractmethod
    async def get_statistics(self, user_id: str) -> dict[str, Any]:
        """Retrieve review statistics for a user."""
        ...


class IMediaService(ABC):
    """Interface for media business logic (read-only)."""

    @abstractmethod
    async def get_media(
        self,
        *,
        media_type: str | None = None,
        genre: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """List media items with optional filtering and pagination."""
        ...

    @abstractmethod
    async def search(
        self, keyword: str, *, page: int = 1, page_size: int = 10
    ) -> dict[str, Any]:
        """Search media by keyword in title."""
        ...

    @abstractmethod
    async def get_trending(self) -> list[dict[str, Any]]:
        """Get trending media (all-time, from materialized view)."""
        ...

    @abstractmethod
    async def get_media_by_id(self, media_id: str) -> dict[str, Any] | None:
        """Get a single media item by ID."""
        ...


class IUserService(ABC):
    """Interface for user / authentication business logic."""

    @abstractmethod
    async def register(self, username: str, password: str) -> dict[str, Any]:
        """Register a new user, auto-login, and return user dict."""
        ...

    @abstractmethod
    async def login(self, username: str, password: str) -> dict[str, Any]:
        """Authenticate a user via password and return user dict on success."""
        ...

    @abstractmethod
    async def logout(self) -> None:
        """Clear in-memory auth state."""
        ...

    @abstractmethod
    async def get_profile(self, user_id: str) -> dict[str, Any]:
        """Retrieve user profile data including stats."""
        ...


class IRecommendationService(ABC):
    """Interface for genre-based recommendations."""

    @abstractmethod
    async def get_recommendations(
        self, user_id: str, *, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get recommended media based on user's genre preferences."""
        ...


class INotificationService(ABC):
    """Interface for notifications and genre subscriptions."""

    @abstractmethod
    async def get_notifications(
        self, user_id: str, *, page: int = 1, page_size: int = 10
    ) -> dict[str, Any]:
        """Get unread notifications (auto-marks displayed as read)."""
        ...

    @abstractmethod
    async def subscribe(self, user_id: str, genre: str) -> dict[str, Any]:
        """Subscribe user to a genre."""
        ...

    @abstractmethod
    async def unsubscribe(self, user_id: str, genre: str) -> bool:
        """Unsubscribe user from a genre."""
        ...

    @abstractmethod
    async def get_subscriptions(self, user_id: str) -> list[dict[str, Any]]:
        """List all genre subscriptions for a user."""
        ...
