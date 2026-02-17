"""Profile menu — user stats display."""

from __future__ import annotations

from typing import Any

from src.cli.helpers.display import print_error, print_header
from src.shared.formatters import format_rating


async def handle_profile(services: dict[str, Any]) -> None:
    """Profile handler — requires auth."""
    user_svc = services["user"]
    if not user_svc.is_authenticated:
        print_error("Please sign in first.")
        return

    print_header(f"Profile: {user_svc.current_username}")

    # User info
    profile = await user_svc.get_profile(user_svc.current_user_id)
    print(f"  Username:    {profile['username']}")
    print(f"  Member since: {profile.get('created_at', '?')[:10]}")

    # Review stats
    review_svc = services["review"]
    stats = await review_svc.get_statistics(user_svc.current_user_id)

    print(f"\n  Total reviews:    {stats['total']}")
    print(f"  Average rating:   {stats['avg_rating']:.1f} / 5")
    print(f"  Review streak:    {stats['streak']} day(s)")

    if stats.get("most_active_type"):
        print(f"  Most active type: {stats['most_active_type']}")

    genre_dist = stats.get("genre_distribution", {})
    if genre_dist:
        print("\n  Genre Distribution:")
        for genre, count in sorted(genre_dist.items(), key=lambda x: -x[1]):
            print(f"    {genre}: {count}")
