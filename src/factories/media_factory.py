"""MediaFactory — registry-based factory for creating media entities.

Pre-registers Movie, WebShow, Song.  New types can be added via ``register()``
without modifying existing code (Open-Closed principle).
"""

from __future__ import annotations

from typing import Any, Type

from src.domain.entities.media import BaseMedia, Movie, Song, WebShow
from src.domain.enums import MediaType
from src.domain.exceptions import FactoryError


class MediaFactory:
    """Registry-based factory for creating concrete media entities."""

    def __init__(self) -> None:
        self._registry: dict[str, Type[BaseMedia]] = {}
        # Pre-register the three built-in media types.
        self.register(MediaType.MOVIE.value, Movie)
        self.register(MediaType.WEB_SHOW.value, WebShow)
        self.register(MediaType.SONG.value, Song)

    def register(self, media_type: str, cls: Type[BaseMedia]) -> None:
        """Register a media type → concrete class mapping.

        Args:
            media_type: The media type key (e.g. ``"movie"``).
            cls: The concrete ``BaseMedia`` subclass to instantiate.
        """
        self._registry[media_type] = cls

    def create(self, media_type: str, **kwargs: Any) -> BaseMedia:
        """Create a media entity of the given type.

        Args:
            media_type: Registered type key.
            **kwargs: Constructor keyword arguments forwarded to the class.

        Returns:
            A concrete ``BaseMedia`` subclass instance.

        Raises:
            FactoryError: If ``media_type`` is not registered.
        """
        cls = self._registry.get(media_type)
        if cls is None:
            available = ", ".join(sorted(self._registry.keys()))
            raise FactoryError(
                f"Unknown media type '{media_type}'. "
                f"Available types: {available}"
            )
        return cls(**kwargs)

    @property
    def registered_types(self) -> list[str]:
        """Return a sorted list of registered media type keys."""
        return sorted(self._registry.keys())
