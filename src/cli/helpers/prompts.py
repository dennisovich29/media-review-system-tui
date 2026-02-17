"""CLI prompt helpers — user input with validation."""

from __future__ import annotations

import getpass


def ask_text(prompt: str, *, required: bool = True) -> str:
    """Prompt for text input."""
    while True:
        value = input(f"  {prompt}: ").strip()
        if value or not required:
            return value
        print("  ⚠ This field is required.")


def ask_password(prompt: str = "Password") -> str:
    """Prompt for a password (hidden input)."""
    return getpass.getpass(f"  {prompt}: ")


def ask_int(prompt: str, *, min_val: int = 1, max_val: int = 5) -> int:
    """Prompt for an integer within a range."""
    while True:
        raw = input(f"  {prompt} ({min_val}-{max_val}): ").strip()
        try:
            val = int(raw)
            if min_val <= val <= max_val:
                return val
            print(f"  ⚠ Must be between {min_val} and {max_val}.")
        except ValueError:
            print("  ⚠ Please enter a valid number.")


def ask_choice(options: list[str], prompt: str = "Choose") -> str:
    """Prompt user to select from a list of options."""
    for i, opt in enumerate(options, 1):
        print(f"  [{i}] {opt}")
    while True:
        raw = input(f"  {prompt} (1-{len(options)}): ").strip()
        try:
            idx = int(raw)
            if 1 <= idx <= len(options):
                return options[idx - 1]
            print(f"  ⚠ Choose 1-{len(options)}.")
        except ValueError:
            print("  ⚠ Enter a number.")


def confirm(prompt: str = "Continue?") -> bool:
    """Yes/no confirmation prompt."""
    val = input(f"  {prompt} [y/N]: ").strip().lower()
    return val in ("y", "yes")
