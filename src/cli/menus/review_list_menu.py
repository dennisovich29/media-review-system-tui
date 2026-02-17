"""Review list menu — paginated review listing with filters."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info, print_table
from src.cli.helpers.pagination import format_pagination, get_pagination_action
from src.shared.formatters import format_date, format_rating, format_vote


async def handle_review_list(args: Any, services: dict[str, Any]) -> None:
    """Review list handler — filterable, sortable, paginated."""
    user_svc = services["user"]
    review_svc = services["review"]

    # Check --mine flag
    user_id = None
    if getattr(args, "mine", False):
        if not user_svc.is_authenticated:
            print_error("Please sign in first to view your reviews.")
            return
        user_id = user_svc.current_user_id

    genre = getattr(args, "genre", None)
    sort = getattr(args, "sort", None)
    search = getattr(args, "search", None)
    page = getattr(args, "page", 1) or 1
    page_size = 10

    # Sort field / order
    sort_field = None
    sort_order = None
    if sort:
        if sort.startswith("-"):
            sort_field = sort[1:]
            sort_order = "desc"
        else:
            sort_field = sort
            sort_order = "asc"

    print_header("Reviews")

    while True:
        result = await review_svc.get_reviews(
            genre=genre,
            sort_field=sort_field,
            sort_order=sort_order,
            search=search,
            user_id=user_id,
            page=page,
            page_size=page_size,
        )

        reviews = result["reviews"]
        total = result["total"]

        if not reviews:
            print_info("No reviews found.")
            return

        headers = ["#", "Title", "Type", "Rating", "Vote", "Date"]
        rows = [
            [
                str(i + 1 + (page - 1) * page_size),
                r.get("media_title", "?"),
                r.get("media_type", "?"),
                format_rating(r["rating"]),
                format_vote(r["vote"]),
                format_date(r.get("created_at", "")),
            ]
            for i, r in enumerate(reviews)
        ]
        print_table(headers, rows)
        print(format_pagination(page, page_size, total))

        action = get_pagination_action()
        if action == "next":
            total_pages = max(1, (total + page_size - 1) // page_size)
            if page < total_pages:
                page += 1
            else:
                print_info("Already on last page.")
        elif action == "prev":
            if page > 1:
                page -= 1
            else:
                print_info("Already on first page.")
        else:
            return
