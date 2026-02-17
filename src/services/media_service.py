"""MediaService — media listing, search, trending (read-only)."""

from __future__ import annotations

from typing import Any

from src.domain.interfaces.repositories import IMediaRepository
from src.domain.interfaces.services import IMediaService
from src.repositories.base_repository import BaseRepository
from src.services.base_service import BaseService
from src.shared.seeder import seed_media


class MediaService(BaseService, IMediaService):
    """Read-only media service — no create/update/delete exposed."""

    def __init__(self, media_repo: IMediaRepository) -> None:
        super().__init__()
        self._media_repo = media_repo

    async def get_media(
        self,
        *,
        media_type: str | None = None,
        genre: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """List media with optional filters and pagination."""
        items = await self._media_repo.get_all(
            media_type=media_type, genre=genre, page=page, page_size=page_size,
        )
        total = await self._media_repo.count(media_type=media_type, genre=genre)
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def search(
        self, keyword: str, *, page: int = 1, page_size: int = 10
    ) -> dict[str, Any]:
        """Search media by keyword in title."""
        items = await self._media_repo.search_by_keyword(
            keyword, page=page, page_size=page_size,
        )
        return {"items": items, "keyword": keyword, "page": page}

    async def get_trending(self) -> list[dict[str, Any]]:
        """Get trending media from vw_trending (all-time ranking)."""
        # Query the view directly via the repo's base _fetch_all
        repo = self._media_repo
        if isinstance(repo, BaseRepository):
            return await repo._fetch_all("SELECT * FROM vw_trending")
        return []

    async def get_media_by_id(self, media_id: str) -> dict[str, Any] | None:
        """Get a single media item."""
        return await self._media_repo.get_by_id(media_id)

    async def seed_if_empty(self) -> int:
        """Seed media table if empty. Returns count seeded."""
        count = await seed_media(self._media_repo)
        if count > 0:
            self._log_action("seed_media", count=count)
        return count
