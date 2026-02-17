"""Unit tests for @validate_input decorator."""

from __future__ import annotations

import pytest

from src.decorators.validation import validate_input
from src.domain.exceptions import ValidationError


class TestValidateInput:
    def test_passes_valid(self) -> None:
        @validate_input(x=lambda v: v > 0)
        def square(x: int) -> int:
            return x * x

        assert square(x=3) == 9

    def test_rejects_invalid(self) -> None:
        @validate_input(x=lambda v: v > 0)
        def square(x: int) -> int:
            return x * x

        with pytest.raises(ValidationError):
            square(x=-1)

    @pytest.mark.asyncio
    async def test_async_passes_valid(self) -> None:
        @validate_input(name=lambda v: bool(v.strip()))
        async def greet(name: str) -> str:
            return f"Hello {name}"

        assert await greet(name="World") == "Hello World"

    @pytest.mark.asyncio
    async def test_async_rejects_invalid(self) -> None:
        @validate_input(name=lambda v: bool(v.strip()))
        async def greet(name: str) -> str:
            return f"Hello {name}"

        with pytest.raises(ValidationError):
            await greet(name="  ")

    def test_multiple_validators(self) -> None:
        @validate_input(a=lambda v: v > 0, b=lambda v: v > 0)
        def add(a: int, b: int) -> int:
            return a + b

        assert add(a=1, b=2) == 3

        with pytest.raises(ValidationError):
            add(a=-1, b=2)
