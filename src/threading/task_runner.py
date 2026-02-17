"""TaskRunner — groups review import items by media type and dispatches to WorkerPool."""

from __future__ import annotations

import asyncio
from typing import Any

from src.domain.exceptions import ValidationError
from src.domain.interfaces.repositories import IMediaRepository, IReviewRepository
from src.factories.review_factory import ReviewFactory
from src.shared.logger import get_logger
from src.threading.worker_pool import WorkerPool

logger = get_logger("task_runner")


class TaskRunner:
    """Dispatches bulk-import review items to a worker pool, grouped by media type.

    Per-group processing: validate → look up media by title → create review
    via factory → persist.  Aggregates results.
    """

    def __init__(
        self,
        media_repo: IMediaRepository,
        review_repo: IReviewRepository,
        pool: WorkerPool | None = None,
    ) -> None:
        self._media_repo = media_repo
        self._review_repo = review_repo
        self._pool = pool or WorkerPool()

    async def run(
        self, review_items: list[dict[str, Any]], user_id: str
    ) -> dict[str, int]:
        """Process import items concurrently.

        Groups items by media type after looking up each media title,
        dispatches groups to worker threads, and aggregates results.

        Returns:
            Dict with ``success``, ``failed``, ``skipped`` counts.
        """
        success = 0
        failed = 0
        skipped = 0

        loop = asyncio.get_running_loop()

        async def _process_item(item: dict[str, Any]) -> str:
            try:
                media = await self._media_repo.get_by_title(item["media_title"])
                if media is None:
                    return "failed"

                review_entity = ReviewFactory.create(
                    user_id=user_id,
                    media_id=media["id"],
                    rating=item["rating"],
                    vote=item["vote"],
                    body=item["body"],
                )

                review_dict = {
                    "id": review_entity.id,
                    "user_id": review_entity.user_id,
                    "media_id": review_entity.media_id,
                    "rating": review_entity.rating,
                    "vote": review_entity.vote,
                    "body": review_entity.body,
                    "created_at": review_entity.created_at,
                }
                result = await self._review_repo.create(review_dict)

                if result.get("__skipped__"):
                    return "skipped"
                return "success"
            except ValidationError:
                return "skipped"
            except Exception as exc:
                logger.warning("Item failed: %s — %s", item.get("media_title", "?"), exc)
                return "failed"

        tasks = [_process_item(item) for item in review_items]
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

        logger.info(
            "TaskRunner finished: %d success, %d failed, %d skipped.",
            success, failed, skipped,
        )

        return {"success": success, "failed": failed, "skipped": skipped}

    def shutdown(self) -> None:
        """Shutdown the underlying worker pool."""
        self._pool.shutdown()
