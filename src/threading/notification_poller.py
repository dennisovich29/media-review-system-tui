"""NotificationPoller — asyncio-based background polling for unread notification count."""

from __future__ import annotations

import asyncio
from typing import Any

from src.domain.interfaces.repositories import INotificationRepository
from src.shared.config import Settings
from src.shared.logger import get_logger

logger = get_logger("notification_poller")


class NotificationPoller:
    """Polls ``NotificationRepository.count_unread`` on a configurable interval.

    Runs as an ``asyncio.Task`` (NOT a thread).  Started on login, stopped
    on logout.  Stores the latest count in a shared attribute readable
    by the REPL loop.
    """

    def __init__(
        self,
        notification_repo: INotificationRepository,
        poll_interval: float | None = None,
    ) -> None:
        self._notif_repo = notification_repo
        self._interval = poll_interval or Settings().poll_interval
        self._task: asyncio.Task[None] | None = None
        self.unread_count: int = 0
        self._user_id: str | None = None

    def start(self, user_id: str) -> None:
        """Start polling in the background."""
        self._user_id = user_id
        if self._task is not None and not self._task.done():
            self._task.cancel()

        self._task = asyncio.ensure_future(self._poll_loop())
        logger.debug("NotificationPoller started for user %s (every %.1fs).", user_id, self._interval)

    def stop(self) -> None:
        """Stop the polling task."""
        if self._task is not None and not self._task.done():
            self._task.cancel()
            logger.debug("NotificationPoller stopped.")
        self._task = None
        self.unread_count = 0
        self._user_id = None

    async def _poll_loop(self) -> None:
        """Internal polling loop — runs until cancelled."""
        try:
            while True:
                if self._user_id:
                    try:
                        self.unread_count = await self._notif_repo.count_unread(
                            self._user_id
                        )
                    except Exception as exc:
                        logger.warning("Poller error: %s", exc)
                await asyncio.sleep(self._interval)
        except asyncio.CancelledError:
            pass  # Normal shutdown

    @property
    def is_running(self) -> bool:
        """Check if poller is actively running."""
        return self._task is not None and not self._task.done()
