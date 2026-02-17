"""Review detail menu — show full review details."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info
from src.domain.exceptions import EntityNotFoundError
from src.shared.formatters import format_date, format_rating, format_vote


async def handle_review_show(args: Any, services: dict[str, Any]) -> None:
    """Review show handler — full detail for a single review."""
    review_svc = services["review"]
    review_id = getattr(args, "id", None)

    if not review_id:
        print_error("Please provide a review ID.")
        return

    try:
        review = await review_svc.get_review(review_id)
    except EntityNotFoundError:
        print_error("Review not found.")
        return

    print_header(f"Review: {review.get('media_title', '?')}")
    print(f"  Media:     {review.get('media_title', '?')}")
    print(f"  Type:      {review.get('media_type', '?')}")
    print(f"  Genre:     {review.get('media_genre', '?')}")
    print(f"  Rating:    {format_rating(review['rating'])}")
    print(f"  Vote:      {format_vote(review['vote'])}")
    print(f"  Reviewer:  {review.get('reviewer', '?')}")
    print(f"  Date:      {format_date(review.get('created_at', ''))}")
    print(f"  Body:      {review.get('body', '')}")
