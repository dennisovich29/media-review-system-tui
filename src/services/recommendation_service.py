"""RecommendationService — genre-based media recommendations."""

from __future__ import annotations

from typing import Any

from src.domain.interfaces.repositories import (
    IGenreSubscriptionRepository,
    IMediaRepository,
    IReviewRepository,
)
from src.domain.interfaces.services import IRecommendationService
from src.repositories.base_repository import BaseRepository
from src.services.base_service import BaseService


class RecommendationService(BaseService, IRecommendationService):
    """Recommend media based on user's subscribed genres.

    Uses ``vw_genre_rankings`` VIEW, filters to user's genres, and
    excludes media the user has already reviewed.
    """

    def __init__(
        self,
        media_repo: IMediaRepository,
        review_repo: IReviewRepository,
        genre_sub_repo: IGenreSubscriptionRepository,
    ) -> None:
        super().__init__()
        self._media_repo = media_repo
        self._review_repo = review_repo
        self._genre_sub_repo = genre_sub_repo

    async def get_recommendations(
        self, user_id: str, *, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get recommended media based on user's genre subscriptions.

        Returns top-ranked per genre from vw_genre_rankings, excluding
        media the user has already reviewed.
        """
        subs = await self._genre_sub_repo.get_by_user(user_id)
        if not subs:
            return []  # No subscriptions — CLI shows "subscribe first" message

        genres = [s["genre"] for s in subs]

        # Get user's already-reviewed media IDs
        user_reviews = await self._review_repo.get_all(
            user_id=user_id, page=1, page_size=9999,
        )
        reviewed_ids = {r["media_id"] for r in user_reviews}

        # Query vw_genre_rankings filtered by subscribed genres
        repo = self._media_repo
        if not isinstance(repo, BaseRepository):
            return []

        placeholders = ",".join("?" for _ in genres)
        rows = await repo._fetch_all(
            f"""
            SELECT * FROM vw_genre_rankings
            WHERE genre IN ({placeholders})
            ORDER BY genre, genre_rank
            """,
            tuple(genres),
        )

        # Filter out already-reviewed media and limit
        recommendations = [
            r for r in rows if r["media_id"] not in reviewed_ids
        ][:limit]

        if not recommendations and reviewed_ids:
            # All subscribed media reviewed — CLI will show "explore other genres"
            return []

        self._log_action("get_recommendations", user_id=user_id, count=len(recommendations))
        return recommendations
