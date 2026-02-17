"""Integration test — NotificationPoller with in-memory SQLite."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

import pytest

from src.repositories.sqlite.connection import DatabaseManager
from src.repositories.sqlite.notification_repository import NotificationRepository
from src.repositories.sqlite.user_repository import UserRepository
from src.threading.notification_poller import NotificationPoller


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    return str(uuid.uuid4())


@pytest.fixture
async def db():
    manager = DatabaseManager(":memory:")
    await manager.initialize()
    yield manager
    await manager.close()


@pytest.fixture
async def notif_repo(db):
    return NotificationRepository(db)


@pytest.fixture
async def user_repo(db):
    return UserRepository(db)


class TestNotificationPoller:

    async def test_polls_and_updates_count(self, db, notif_repo, user_repo):
        user = await user_repo.create({
            "id": _uid(), "username": "poller_user", "password_hash": "h",
            "created_at": _now(), "last_login": None,
        })

        # Insert a notification directly
        conn = await db.get_connection()
        await conn.execute(
            """INSERT INTO notifications
               (id, user_id, review_id, media_title, genre, reviewer, event_type, is_read, created_at)
               VALUES (?, ?, NULL, ?, ?, ?, ?, 0, ?)""",
            (_uid(), user["id"], "Film", "Action", "bob", "review_created", _now()),
        )
        await conn.commit()

        poller = NotificationPoller(notif_repo, poll_interval=0.1)
        poller.start(user["id"])
        assert poller.is_running

        # Give poller time to run
        await asyncio.sleep(0.3)

        assert poller.unread_count == 1

        poller.stop()
        assert not poller.is_running
        assert poller.unread_count == 0

    async def test_stop_when_not_started(self, notif_repo):
        poller = NotificationPoller(notif_repo, poll_interval=0.1)
        poller.stop()  # should not raise
        assert not poller.is_running
