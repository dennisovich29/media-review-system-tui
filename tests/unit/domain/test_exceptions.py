"""Unit tests for exception hierarchy."""

import pytest

from src.domain.exceptions import (
    AppError,
    AuthenticationError,
    ConcurrencyError,
    DuplicateEntityError,
    EntityNotFoundError,
    FactoryError,
    RepositoryError,
    ServiceError,
    ValidationError,
)


class TestAppErrorHierarchy:
    """All custom exceptions inherit from AppError."""

    @pytest.mark.parametrize(
        "exc_cls",
        [
            ValidationError,
            EntityNotFoundError,
            DuplicateEntityError,
            RepositoryError,
            AuthenticationError,
            ServiceError,
            FactoryError,
            ConcurrencyError,
        ],
    )
    def test_inherits_app_error(self, exc_cls: type) -> None:
        assert issubclass(exc_cls, AppError)

    @pytest.mark.parametrize(
        "exc_cls",
        [
            ValidationError,
            EntityNotFoundError,
            DuplicateEntityError,
            RepositoryError,
            AuthenticationError,
            ServiceError,
            FactoryError,
            ConcurrencyError,
        ],
    )
    def test_inherits_exception(self, exc_cls: type) -> None:
        assert issubclass(exc_cls, Exception)


class TestDefaultMessages:
    def test_app_error(self) -> None:
        assert "application error" in str(AppError()).lower()

    def test_validation_error(self) -> None:
        assert "validation" in str(ValidationError()).lower()

    def test_entity_not_found(self) -> None:
        assert "not found" in str(EntityNotFoundError()).lower()

    def test_duplicate_entity(self) -> None:
        assert "duplicate" in str(DuplicateEntityError()).lower() or "already exists" in str(DuplicateEntityError()).lower()

    def test_authentication_error(self) -> None:
        assert "authentication" in str(AuthenticationError()).lower()


class TestCustomMessages:
    def test_custom_message(self) -> None:
        exc = ValidationError("Rating out of range")
        assert str(exc) == "Rating out of range"

    def test_raises_and_catches(self) -> None:
        with pytest.raises(AppError):
            raise ValidationError("bad input")
