"""Unit tests for UserService (mocked repo)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from src.domain.exceptions import AuthenticationError, ValidationError
from src.services.user_service import UserService


@pytest.fixture
def user_repo():
    return AsyncMock()


@pytest.fixture
def service(user_repo):
    svc = UserService(user_repo)
    return svc


class TestRegister:

    async def test_register_success(self, service, user_repo):
        user_repo.create.return_value = {
            "id": "u1", "username": "alice", "password_hash": "h",
        }
        user_repo.delete_session.return_value = None
        user_repo.create_session.return_value = {"session_id": "s1"}

        result = await service.register("alice", "password123")
        assert result["username"] == "alice"
        assert service.is_authenticated is True

    async def test_register_empty_username(self, service):
        with pytest.raises(ValidationError):
            await service.register("", "password123")

    async def test_register_short_password(self, service):
        with pytest.raises(ValidationError):
            await service.register("alice", "ab")


class TestLogin:

    async def test_login_success(self, service, user_repo):
        user_repo.get_by_username.return_value = {
            "id": "u1", "username": "bob",
            "password_hash": "$2b$12$fakehashvalue",
        }
        user_repo.delete_session.return_value = None
        user_repo.create_session.return_value = {"session_id": "s1"}

        with patch("src.services.user_service.verify_password", return_value=True):
            result = await service.login("bob", "password123")
        assert result["username"] == "bob"
        assert service.is_authenticated is True

    async def test_login_wrong_username(self, service, user_repo):
        user_repo.get_by_username.return_value = None

        with pytest.raises(AuthenticationError):
            await service.login("ghost", "password123")

    async def test_login_wrong_password(self, service, user_repo):
        user_repo.get_by_username.return_value = {
            "id": "u1", "username": "bob",
            "password_hash": "$2b$12$fakehashvalue",
        }

        with patch("src.services.user_service.verify_password", return_value=False):
            with pytest.raises(AuthenticationError):
                await service.login("bob", "wrongpass")


class TestLogout:

    async def test_logout_clears_state(self, service, user_repo):
        # Simulate logged-in state
        service.is_authenticated = True
        service.current_user_id = "u1"
        service.current_username = "alice"
        service.session_id = "s1"
        user_repo.delete_session.return_value = None

        await service.logout()
        assert service.is_authenticated is False
        assert service.current_user_id is None

    async def test_logout_when_not_authenticated(self, service, user_repo):
        await service.logout()
        user_repo.delete_session.assert_not_called()


class TestGetProfile:

    async def test_returns_profile_without_password(self, service, user_repo):
        user_repo.get_by_id.return_value = {
            "id": "u1", "username": "alice", "password_hash": "secret",
            "created_at": "2025-01-01",
        }
        profile = await service.get_profile("u1")
        assert "password_hash" not in profile
        assert profile["username"] == "alice"
