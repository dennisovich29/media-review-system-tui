"""User entity."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.entities.base_entity import BaseEntity


@dataclass
class User(BaseEntity):
    """A registered user of the system.

    Attributes:
        username: Unique username.
        password_hash: bcrypt-hashed password.
        last_login: ISO-8601 timestamp of last login, or None.
    """

    username: str = ""
    password_hash: str = ""
    last_login: str | None = None

    def __post_init__(self) -> None:
        if not self.username:
            raise ValueError("Username is required.")
        if not self.password_hash:
            raise ValueError("Password hash is required.")
