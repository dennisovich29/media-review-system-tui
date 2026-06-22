"""ReviewService — review creation, bulk import (4 concurrency modes), listing.

Acts as the **Subject** in the Observer pattern: registered
``IReviewObserver`` instances are notified after every successful
``create_review`` call.

Concurrency modes for ``bulk_import``:

- **seq**              – Sequential for-loop (baseline).
- **async**            – ``asyncio.gather`` (cooperative, default).
- **thread**           – ``ThreadPoolExecutor`` (OS threads).
- **multiprocessing**  – ``ProcessPoolExecutor`` (separate processes).
"""

from __future__ import annotations

import asyncio
import uuid
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError, ValidationError
from src.domain.interfaces.repositories import IMediaRepository, IReviewRepository
from src.domain.interfaces.services import IReviewObserver, IReviewService
from src.factories.review_factory import ReviewFactory
from src.services.base_service import BaseService
from src.shared.config import Settings
from src.shared.file_parser import parse_review_file


# ── Standalone workers for thread / multiprocessing modes ─────────────
# Must be top-level (picklable) for ProcessPoolExecutor.


def _worker_process_row(db_path: str, user_id: str, row: dict[str, Any]) -> str:
    """Sync wrapper — each thread/process gets its own event-loop + DB conn.

    Returns ``'success'`` or ``'failed'``.
    """
    return asyncio.run(_worker_async(db_path, user_id, row))


async def _worker_async(db_path: str, user_id: str, row: dict[str, Any]) -> str:
    """Process one review row with a fresh database connection."""
    conn = await aiosqlite.connect(db_path)
    conn.row_factory = aiosqlite.Row  # type: ignore[assignment]
    await conn.execute("PRAGMA journal_mode=WAL")
    await conn.execute("PRAGMA foreign_keys=ON")
    try:
        cursor = await conn.execute(
            "SELECT * FROM media_all WHERE LOWER(title) = LOWER(?)",
            (row["media_title"],),
        )
        result = await cursor.fetchone()
        if result is None:
            return "failed"
        media = dict(result)

        review_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        await conn.execute(
            """INSERT INTO reviews
               (id, user_id, media_id, media_type, rating, body, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (review_id, user_id, media["id"], media["media_type"],
             int(row["rating"]), row["body"], now),
        )
        await conn.commit()
        return "success"
    except Exception:
        return "failed"
    finally:
        await conn.close()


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

    # ------------------------------------------------------------------
    # Bulk import — 4 concurrency modes
    # ------------------------------------------------------------------

    async def bulk_import(
        self,
        user_id: str,
        file_path: str,
        concurrency: str = "async",
    ) -> dict[str, Any]:
        """Import reviews from a file with selectable concurrency mode.

        Args:
            user_id: Owning user UUID.
            file_path: Path to CSV/JSON.
            concurrency: One of ``seq``, ``async``, ``thread``, ``multiprocessing``.

        Returns:
            Dict with ``success``, ``failed``, ``skipped`` counts.
        """
        rows = parse_review_file(file_path)
        if not rows:
            return {"success": 0, "failed": 0, "skipped": 0}

        if concurrency == "seq":
            results = await self._bulk_sequential(user_id, rows)
        elif concurrency == "thread":
            results = await self._bulk_threaded(user_id, rows)
        elif concurrency == "multiprocessing":
            results = await self._bulk_multiprocess(user_id, rows)
        else:  # default: async
            results = await self._bulk_async(user_id, rows)

        success = results.count("success")
        failed = results.count("failed")
        skipped = results.count("skipped")

        self._log_action(
            "bulk_import",
            user_id=user_id,
            mode=concurrency,
            total_rows=len(rows),
            success=success,
            failed=failed,
            skipped=skipped,
        )
        return {"success": success, "failed": failed, "skipped": skipped}

    # ── Sequential mode ───────────────────────────────────────────────

    async def _bulk_sequential(
        self, user_id: str, rows: list[dict[str, Any]],
    ) -> list[str]:
        """Process rows one-by-one (baseline)."""
        results: list[str] = []
        for row in rows:
            r = await self._process_single_row(user_id, row)
            results.append(r)
        return results

    # ── Async mode ────────────────────────────────────────────────────

    async def _bulk_async(
        self, user_id: str, rows: list[dict[str, Any]],
    ) -> list[str]:
        """Process rows concurrently with ``asyncio.gather``."""
        tasks = [self._process_single_row(user_id, row) for row in rows]
        return list(await asyncio.gather(*tasks))

    # ── Thread mode ───────────────────────────────────────────────────

    async def _bulk_threaded(
        self, user_id: str, rows: list[dict[str, Any]],
    ) -> list[str]:
        """Dispatch rows to a ``ThreadPoolExecutor`` (OS threads)."""
        db_path = self._settings.db_path
        pool_size = self._settings.thread_pool_size
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=pool_size) as pool:
            futures = [
                loop.run_in_executor(pool, _worker_process_row, db_path, user_id, row)
                for row in rows
            ]
            return list(await asyncio.gather(*futures))

    # ── Multiprocessing mode ──────────────────────────────────────────

    async def _bulk_multiprocess(
        self, user_id: str, rows: list[dict[str, Any]],
    ) -> list[str]:
        """Dispatch rows to a ``ProcessPoolExecutor`` (separate processes)."""
        db_path = self._settings.db_path
        pool_size = self._settings.thread_pool_size
        loop = asyncio.get_running_loop()
        with ProcessPoolExecutor(max_workers=pool_size) as pool:
            futures = [
                loop.run_in_executor(pool, _worker_process_row, db_path, user_id, row)
                for row in rows
            ]
            return list(await asyncio.gather(*futures))

    # ── Common single-row processor (for seq & async modes) ───────────

    async def _process_single_row(
        self, user_id: str, row: dict[str, Any],
    ) -> str:
        """Process one import row via the shared repo connection.

        Returns ``'success'`` | ``'failed'`` | ``'skipped'``.
        """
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

            # Notify observers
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
