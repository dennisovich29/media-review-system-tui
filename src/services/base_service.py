"""BaseService — abstract base with shared patterns for all services."""

from __future__ import annotations

from abc import ABC

from src.shared.logger import get_logger


class BaseService(ABC):
    """Abstract service base providing logging and common helpers.

    Concrete services inherit from this and their respective ``I*Service``
    interface.  Constructor accepts repository interfaces injected by
    ``ServiceFactory``.
    """

    def __init__(self) -> None:
        self._logger = get_logger(self.__class__.__name__)

    def _log_action(self, action: str, **context: object) -> None:
        """Log a service action with optional context."""
        extra = " ".join(f"{k}={v}" for k, v in context.items()) if context else ""
        self._logger.info("[%s] %s %s", self.__class__.__name__, action, extra)
