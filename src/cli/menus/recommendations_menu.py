"""Recommendations menu — genre-based media recommendations."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header, print_info, print_table


async def handle_recommend(services: dict[str, Any]) -> None:
    """Recommendations handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    print_header("Recommendations")
    rec_svc = services["recommendation"]
    recommendations = await rec_svc.get_recommendations(user_svc.current_user_id)

    if not recommendations:
        # Check if they have subscriptions
        notif_svc = services["notification"]
        subs = await notif_svc.get_subscriptions(user_svc.current_user_id)
        if not subs:
            print_info("No genre subscriptions found. Use 'subscribe <genre>' to get started!")
        else:
            print_info("You've reviewed all recommended media. Explore other genres!")
        return

    # Group by genre
    genres: dict[str, list] = {}
    for r in recommendations:
        genres.setdefault(r["genre"], []).append(r)

    for genre, items in genres.items():
        print(f"\n  [{genre}]")
        headers = ["Rank", "Title", "Type", "Score", "Reviews"]
        rows = [
            [
                str(item.get("genre_rank", "-")),
                item["title"],
                item["media_type"],
                f"{item['trend_score']:.2f}",
                str(item["review_count"]),
            ]
            for item in items
        ]
        print_table(headers, rows)
