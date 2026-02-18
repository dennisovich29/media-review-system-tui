"""ServiceFactory — wires repositories → services via constructor injection."""

from __future__ import annotations

from typing import Any

from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.genre_subscription_repository import (
    GenreSubscriptionRepository,
)
from src.repositories.sqlite.media_repository import MediaRepository
from src.repositories.sqlite.notification_repository import NotificationRepository
from src.repositories.sqlite.review_repository import ReviewRepository
from src.repositories.sqlite.user_repository import UserRepository
from src.services.export_service import ExportService
from src.services.media_service import MediaService
from src.services.notification_service import NotificationService
from src.services.recommendation_service import RecommendationService
from src.services.review_service import ReviewService
from src.services.user_service import UserService


class ServiceFactory:
    """Dependency-injection factory: DatabaseManager → repos → services.

    Usage::

        factory = ServiceFactory(db_manager)
        services = factory.create_all()
        review_svc = services["review"]
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    def create_all(self) -> dict[str, Any]:
        """Create and wire all service instances.

        Returns:
            Dict keyed by service name with fully wired service objects.
        """
        # Repositories
        media_repo = MediaRepository(self._db)
        review_repo = ReviewRepository(self._db)
        user_repo = UserRepository(self._db)
        notif_repo = NotificationRepository(self._db)
        genre_sub_repo = GenreSubscriptionRepository(self._db)

        # Services
        review_svc = ReviewService(review_repo, media_repo)
        media_svc = MediaService(media_repo)
        user_svc = UserService(user_repo)
        recommendation_svc = RecommendationService(media_repo, review_repo, genre_sub_repo)
        notification_svc = NotificationService(notif_repo, genre_sub_repo, user_repo)
        export_svc = ExportService(review_repo)

        # Observer pattern: NotificationService observes ReviewService
        review_svc.register_observer(notification_svc)

        return {
            "review": review_svc,
            "media": media_svc,
            "user": user_svc,
            "recommendation": recommendation_svc,
            "notification": notification_svc,
            "export": export_svc,
        }
