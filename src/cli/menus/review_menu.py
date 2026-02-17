"""Review add menu — create a single review."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info, print_success, print_table
from src.cli.helpers.prompts import ask_choice, ask_int, ask_text
from src.domain.exceptions import DuplicateEntityError, EntityNotFoundError, ValidationError


async def handle_review_add(services: dict[str, Any]) -> None:
    """Review add handler — search/browse media, rate, vote, write body."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    print_header("Add Review")

    media_svc = services["media"]
    review_svc = services["review"]

    # Search for media
    keyword = ask_text("Search media by title")
    result = await media_svc.search(keyword, page=1, page_size=10)
    items = result["items"]

    if not items:
        print_info("No media found matching your search.")
        return

    # Display results
    headers = ["#", "Title", "Type", "Genre"]
    rows = [
        [str(i + 1), m["title"], m["media_type"], m["genre"]]
        for i, m in enumerate(items)
    ]
    print_table(headers, rows)

    # Select media
    while True:
        raw = input("  Select # (or 'q' to cancel): ").strip()
        if raw.lower() == "q":
            return
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(items):
                selected = items[idx]
                break
            print_error(f"Choose 1-{len(items)}.")
        except ValueError:
            print_error("Enter a number.")

    print_info(f"Reviewing: {selected['title']}")

    # Rating
    rating = ask_int("Rating", min_val=1, max_val=5)

    # Vote
    vote = ask_choice(["like", "dislike"], "Vote")

    # Body
    body = ask_text("Review text")

    try:
        await review_svc.create_review(
            user_id=user_svc.current_user_id,
            media_id=selected["id"],
            rating=rating,
            vote=vote,
            body=body,
        )
        print_success(f"Review for '{selected['title']}' submitted!")
    except DuplicateEntityError:
        print_error("You have already reviewed this media.")
    except (ValidationError, EntityNotFoundError) as exc:
        print_error(str(exc))
