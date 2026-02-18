"""Contract tests — verify every concrete implementation honours its ABC.

Checks that:
- All IRepository abstract methods are implemented by SQLite repos
- All IService abstract methods are implemented by service classes
- Async method signatures match
"""

from __future__ import annotations

import inspect

import pytest

# ── Repository interfaces & implementations ───────────────────────────────
from src.domain.interfaces.repositories import (
    IGenreSubscriptionRepository,
    IMediaRepository,
    INotificationRepository,
    IReviewRepository,
    IUserRepository,
)
from src.repositories.sqlite.genre_subscription_repository import (
    GenreSubscriptionRepository,
)
from src.repositories.sqlite.media_repository import MediaRepository
from src.repositories.sqlite.notification_repository import NotificationRepository
from src.repositories.sqlite.review_repository import ReviewRepository
from src.repositories.sqlite.user_repository import UserRepository

# ── Service interfaces & implementations ──────────────────────────────────
from src.domain.interfaces.services import (
    IMediaService,
    INotificationService,
    IRecommendationService,
    IReviewObserver,
    IReviewService,
    IUserService,
)
from src.services.media_service import MediaService
from src.services.notification_service import NotificationService
from src.services.recommendation_service import RecommendationService
from src.services.review_service import ReviewService
from src.services.user_service import UserService


def _get_abstract_methods(interface_cls: type) -> set[str]:
    """Return set of abstract method names defined on an ABC."""
    return {
        name
        for name, _ in inspect.getmembers(interface_cls, predicate=inspect.isfunction)
        if getattr(getattr(interface_cls, name), "__isabstractmethod__", False)
    }


def _verify_implementation(interface_cls: type, impl_cls: type) -> None:
    """Assert that impl_cls implements all abstract methods of interface_cls."""
    abstract_methods = _get_abstract_methods(interface_cls)
    assert abstract_methods, f"{interface_cls.__name__} has no abstract methods"

    for method_name in abstract_methods:
        assert hasattr(impl_cls, method_name), (
            f"{impl_cls.__name__} missing method '{method_name}' "
            f"from {interface_cls.__name__}"
        )
        impl_method = getattr(impl_cls, method_name)
        assert callable(impl_method), (
            f"{impl_cls.__name__}.{method_name} is not callable"
        )

        # Verify it's async (coroutine function)
        if inspect.iscoroutinefunction(getattr(interface_cls, method_name)):
            assert inspect.iscoroutinefunction(impl_method), (
                f"{impl_cls.__name__}.{method_name} should be async"
            )


# ══════════════════════════════════════════════════════════════════════════
# Repository Contract Tests
# ══════════════════════════════════════════════════════════════════════════


class TestRepositoryContracts:
    """Every SQLite repository implements all abstract methods from its ABC."""

    def test_media_repository_honours_interface(self):
        _verify_implementation(IMediaRepository, MediaRepository)

    def test_review_repository_honours_interface(self):
        _verify_implementation(IReviewRepository, ReviewRepository)

    def test_user_repository_honours_interface(self):
        _verify_implementation(IUserRepository, UserRepository)

    def test_notification_repository_honours_interface(self):
        _verify_implementation(INotificationRepository, NotificationRepository)

    def test_genre_subscription_repository_honours_interface(self):
        _verify_implementation(IGenreSubscriptionRepository, GenreSubscriptionRepository)

    def test_no_extra_abstract_methods_left(self):
        """Instantiation must be possible (all abstracts implemented).

        We can't instantiate without constructor args, but we can verify
        the class has no __abstractmethods__ set.
        """
        for impl_cls in [
            MediaRepository,
            ReviewRepository,
            UserRepository,
            NotificationRepository,
            GenreSubscriptionRepository,
        ]:
            remaining = getattr(impl_cls, "__abstractmethods__", set())
            assert not remaining, (
                f"{impl_cls.__name__} still has abstract methods: {remaining}"
            )


# ══════════════════════════════════════════════════════════════════════════
# Service Contract Tests
# ══════════════════════════════════════════════════════════════════════════


class TestServiceContracts:
    """Every service class implements all abstract methods from its ABC."""

    def test_review_service_honours_interface(self):
        _verify_implementation(IReviewService, ReviewService)

    def test_media_service_honours_interface(self):
        _verify_implementation(IMediaService, MediaService)

    def test_user_service_honours_interface(self):
        _verify_implementation(IUserService, UserService)

    def test_recommendation_service_honours_interface(self):
        _verify_implementation(IRecommendationService, RecommendationService)

    def test_notification_service_honours_interface(self):
        _verify_implementation(INotificationService, NotificationService)

    def test_notification_service_honours_observer_interface(self):
        _verify_implementation(IReviewObserver, NotificationService)

    def test_no_extra_abstract_methods_left_services(self):
        """Service classes should have no remaining abstract methods."""
        for impl_cls in [
            ReviewService,
            MediaService,
            UserService,
            RecommendationService,
            NotificationService,
        ]:
            remaining = getattr(impl_cls, "__abstractmethods__", set())
            assert not remaining, (
                f"{impl_cls.__name__} still has abstract methods: {remaining}"
            )

    def test_async_method_signatures_match(self):
        """All service async methods are actually coroutine functions."""
        pairs = [
            (IReviewService, ReviewService),
            (IMediaService, MediaService),
            (IUserService, UserService),
            (IRecommendationService, RecommendationService),
            (INotificationService, NotificationService),
        ]
        for iface, impl in pairs:
            for name in _get_abstract_methods(iface):
                iface_method = getattr(iface, name)
                impl_method = getattr(impl, name)
                if inspect.iscoroutinefunction(iface_method):
                    assert inspect.iscoroutinefunction(impl_method), (
                        f"{impl.__name__}.{name} must be async"
                    )
