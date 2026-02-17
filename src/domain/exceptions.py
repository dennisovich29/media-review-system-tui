"""Unified exception hierarchy (Constitution §X).

AppError is the base for all application-specific exceptions.
Each subclass carries a descriptive default message.
"""


class AppError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str = "An application error occurred.") -> None:
        self.message = message
        super().__init__(self.message)


class ValidationError(AppError):
    """Raised when input data fails validation."""

    def __init__(self, message: str = "Validation failed.") -> None:
        super().__init__(message)


class EntityNotFoundError(AppError):
    """Raised when a requested entity does not exist."""

    def __init__(self, message: str = "Entity not found.") -> None:
        super().__init__(message)


class DuplicateEntityError(AppError):
    """Raised when a uniqueness constraint is violated."""

    def __init__(self, message: str = "Entity already exists.") -> None:
        super().__init__(message)


class RepositoryError(AppError):
    """Raised when a database/persistence operation fails."""

    def __init__(self, message: str = "Repository operation failed.") -> None:
        super().__init__(message)


class AuthenticationError(AppError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed.") -> None:
        super().__init__(message)


class ServiceError(AppError):
    """Raised when a service-layer operation fails."""

    def __init__(self, message: str = "Service operation failed.") -> None:
        super().__init__(message)


class FactoryError(AppError):
    """Raised when a factory cannot create the requested object."""

    def __init__(self, message: str = "Factory creation failed.") -> None:
        super().__init__(message)


class ConcurrencyError(AppError):
    """Raised when a concurrency/threading issue occurs."""

    def __init__(self, message: str = "Concurrency error occurred.") -> None:
        super().__init__(message)
