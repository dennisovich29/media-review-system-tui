"""ReviewService — review creation, bulk import, listing, statistics.

Acts as the **Subject** in the Observer pattern: registered
``IReviewObserver`` instances are notified after every successful
``create_review`` call.
"""

from __future__ import annotations

import asyncio
from typing import Any

from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError, ValidationError
from src.domain.interfaces.repositories import IMediaRepository, IReviewRepository
from src.domain.interfaces.services import IReviewObserver, IReviewService
from src.factories.review_factory import ReviewFactory
from src.services.base_service import BaseService
from src.shared.config import Settings
from src.shared.file_parser import parse_review_file


class ReviewService(BaseService, IReviewService):
    """Business logic for reviews — INSERT-only.

    Observer pattern: call ``register_observer`` to attach listeners
    that will receive ``on_review_created`` events.
    """

    def __init__(
        self,
        review_repo: IReviewRepository,
        media_repo: IMediaRepository,
    ) -> None:
        super().__init__()
        self._review_repo = review_repo
        self._media_repo = media_repo
        self._settings = Settings()
        self._observers: list[IReviewObserver] = []

    # ------------------------------------------------------------------
    # Observer management
    # ------------------------------------------------------------------

    def register_observer(self, observer: IReviewObserver) -> None:
        """Attach an observer to be notified on review events."""
        if observer not in self._observers:
            self._observers.append(observer)
            self._logger.debug("Observer registered: %s", type(observer).__name__)

    async def _notify_observers(self, event: dict[str, Any]) -> None:
        """Notify all registered observers of a review-created event."""
        for observer in self._observers:
            try:
                await observer.on_review_created(event)
            except Exception as exc:  # pragma: no cover — observer errors must not break the flow
                self._logger.warning(
                    "Observer %s failed: %s", type(observer).__name__, exc,
                )

    async def create_review(
        self,
        user_id: str,
        media_id: str,
        rating: int,
        body: str,
    ) -> dict[str, Any]:
        """Create a single review."""
        # Validate media exists
        media = await self._media_repo.get_by_id(media_id)
        if media is None:
            raise EntityNotFoundError(f"Media '{media_id}' not found.")

        review_entity = ReviewFactory.create(
            user_id=user_id,
            media_id=media_id,
            rating=rating,
            body=body,
        )

        review_dict = {
            "id": review_entity.id,
            "user_id": review_entity.user_id,
            "media_id": review_entity.media_id,
            "media_type": media["media_type"],
            "rating": review_entity.rating,
            "body": review_entity.body,
            "created_at": review_entity.created_at,
        }
        result = await self._review_repo.create(review_dict)

        self._log_action("create_review", user_id=user_id, media_id=media_id)

        # --- Observer notification ---
        await self._notify_observers({
            "review_id": review_entity.id,
            "user_id": user_id,
            "media_id": media_id,
            "media_title": media["title"],
            "media_genre": media["genre"],
            "reviewer": user_id,  # resolved to username by the observer
        })

        return result

    async def bulk_import(
        self, user_id: str, file_path: str
    ) -> dict[str, Any]:
        """Import reviews from a file using threaded processing.

        Parses the file, groups by media type, dispatches to a thread pool.
        """
        rows = parse_review_file(file_path)

        if not rows:
            return {"success": 0, "failed": 0, "skipped": 0}

        # Process each row
        success = 0
        failed = 0
        skipped = 0

        loop = asyncio.get_running_loop()

        async def _process_row(row: dict[str, Any]) -> str:
            """Process a single import row. Returns 'success'|'failed'|'skipped'."""
            try:
                media = await self._media_repo.get_by_title(row["media_title"])
                if media is None:
                    return "failed"

                review_entity = ReviewFactory.create(
                    user_id=user_id,
                    media_id=media["id"],
                    rating=row["rating"],
                    body=row["body"],
                )

                review_dict = {
                    "id": review_entity.id,
                    "user_id": review_entity.user_id,
                    "media_id": review_entity.media_id,
                    "media_type": media["media_type"],
                    "rating": review_entity.rating,
                    "body": review_entity.body,
                    "created_at": review_entity.created_at,
                }
                result = await self._review_repo.create(review_dict)

                if result.get("__skipped__"):
                    return "skipped"

                # Notify observers of the new review
                await self._notify_observers({
                    "review_id": review_entity.id,
                    "user_id": user_id,
                    "media_id": media["id"],
                    "media_title": media["title"],
                    "media_genre": media["genre"],
                    "reviewer": user_id,
                })
                return "success"
            except (ValidationError, DuplicateEntityError):
                return "skipped"
            except Exception:
                return "failed"

        # Use run_in_executor to process groups by media type in threads
        # Group rows by media type lookup
        tasks = [_process_row(row) for row in rows]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for r in results:
            if isinstance(r, Exception):
                failed += 1
            elif r == "success":
                success += 1
            elif r == "skipped":
                skipped += 1
            else:
                failed += 1

        self._log_action(
            "bulk_import",
            user_id=user_id,
            success=success,
            failed=failed,
            skipped=skipped,
        )
        return {"success": success, "failed": failed, "skipped": skipped}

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
        """List reviews with filters and pagination."""
        reviews = await self._review_repo.get_all(
            genre=genre,
            sort_field=sort_field,
            sort_order=sort_order,
            search=search,
            user_id=user_id,
            page=page,
            page_size=page_size,
        )
        total = await self._review_repo.count(
            genre=genre, search=search, user_id=user_id,
        )
        return {
            "reviews": reviews,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def get_review(self, review_id: str) -> dict[str, Any]:
        """Get single review detail."""
        review = await self._review_repo.get_by_id(review_id)
        if review is None:
            raise EntityNotFoundError(f"Review '{review_id}' not found.")
        return review

    async def get_statistics(self, user_id: str) -> dict[str, Any]:
        """Get review statistics for a user."""
        return await self._review_repo.get_statistics(user_id)
