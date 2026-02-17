"""UserService — registration, login, logout, profile, session management."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any

from src.domain.exceptions import (
    AuthenticationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from src.domain.interfaces.repositories import IUserRepository
from src.domain.interfaces.services import IUserService
from src.services.base_service import BaseService
from src.shared.constants import MAX_USERNAME_LENGTH, MIN_PASSWORD_LENGTH
from src.shared.hashing import hash_password, verify_password


class UserService(BaseService, IUserService):
    """User auth and session management.

    Maintains in-memory session state (current_user_id, session_id, etc.)
    alongside persistent PID-based session rows.
    """

    def __init__(self, user_repo: IUserRepository) -> None:
        super().__init__()
        self._user_repo = user_repo

        # In-memory session state
        self.current_user_id: str | None = None
        self.current_username: str | None = None
        self.session_id: str | None = None
        self.is_authenticated: bool = False

    async def register(self, username: str, password: str) -> dict[str, Any]:
        """Register a new user, auto-login, and return user dict."""
        self._validate_credentials(username, password)

        now = datetime.now(timezone.utc).isoformat()
        user = {
            "id": str(uuid.uuid4()),
            "username": username,
            "password_hash": hash_password(password),
            "created_at": now,
            "last_login": now,
        }
        created = await self._user_repo.create(user)

        # Auto-login
        await self._create_session(created["id"], username)
        self._log_action("register", username=username)
        return created

    async def login(self, username: str, password: str) -> dict[str, Any]:
        """Authenticate a user. Records PID and returns user dict on success."""
        user = await self._user_repo.get_by_username(username)
        if user is None:
            raise AuthenticationError("Invalid username or password.")

        if not verify_password(password, user["password_hash"]):
            raise AuthenticationError("Invalid username or password.")

        now = datetime.now(timezone.utc).isoformat()
        await self._user_repo.update_last_login(user["id"], now)
        await self._create_session(user["id"], username)
        self._log_action("login", username=username)
        return user

    async def logout(self) -> None:
        """End current session."""
        if not self.is_authenticated:
            return

        pid = os.getpid()
        await self._user_repo.delete_session(pid)
        self._log_action("logout", username=self.current_username)

        self.current_user_id = None
        self.current_username = None
        self.session_id = None
        self.is_authenticated = False

    async def get_profile(self, user_id: str) -> dict[str, Any]:
        """Retrieve user profile data."""
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise EntityNotFoundError(f"User '{user_id}' not found.")

        # Remove password hash from profile
        profile = dict(user)
        profile.pop("password_hash", None)
        return profile

    async def cleanup_stale_sessions(self) -> int:
        """Remove sessions whose PIDs are no longer alive. Called on startup."""
        # On Windows, we can't easily check PIDs, but we can still
        # clean up by providing our own PID as the only active one
        active_pids = [os.getpid()]
        removed = await self._user_repo.cleanup_stale_pids(active_pids)
        if removed > 0:
            self._log_action("cleanup_stale_sessions", removed=removed)
        return removed

    async def _create_session(self, user_id: str, username: str) -> None:
        """Create a session record and update in-memory state."""
        pid = os.getpid()

        # Delete any existing session for this PID
        await self._user_repo.delete_session(pid)

        session = {
            "session_id": str(uuid.uuid4()),
            "user_id": user_id,
            "pid": pid,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await self._user_repo.create_session(session)

        self.current_user_id = user_id
        self.current_username = username
        self.session_id = session["session_id"]
        self.is_authenticated = True

    def _validate_credentials(self, username: str, password: str) -> None:
        """Validate registration input."""
        errors: list[str] = []
        if not username or not username.strip():
            errors.append("Username is required.")
        elif len(username) > MAX_USERNAME_LENGTH:
            errors.append(f"Username must not exceed {MAX_USERNAME_LENGTH} characters.")
        if not password or len(password) < MIN_PASSWORD_LENGTH:
            errors.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if errors:
            from src.domain.exceptions import ValidationError
            raise ValidationError(" | ".join(errors))
