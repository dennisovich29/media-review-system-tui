"""Entry point — ``python -m src.main``."""

from __future__ import annotations

import asyncio

from src.cli.app import run


def main() -> None:
    """Launch the Media Review System REPL."""
    asyncio.run(run())


if __name__ == "__main__":
    main()
