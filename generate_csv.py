"""Generate a 5 000-row benchmark CSV of review data.

Usage:
    uv run python generate_csv.py              # → benchmark_reviews.csv
    uv run python generate_csv.py 10000        # custom count
    uv run python generate_csv.py 5000 out.csv # custom count + filename
"""

from __future__ import annotations

import csv
import random
import sys

# ── The 45 real media titles from the seeder ──────────────────────────

TITLES: list[str] = [
    # Movies (15)
    "The Shawshank Redemption", "The Dark Knight", "Inception",
    "Pulp Fiction", "The Godfather", "Interstellar", "The Matrix",
    "Forrest Gump", "Fight Club", "The Conjuring", "Titanic",
    "Planet Earth", "Avengers: Endgame", "Parasite", "The Notebook",
    # Shows (15)
    "Breaking Bad", "Stranger Things", "Game of Thrones", "The Office",
    "Friends", "Money Heist", "The Mandalorian", "Wednesday",
    "The Crown", "Our Planet", "Squid Game", "The Boys",
    "Bridgerton", "Loki", "Black Mirror",
    # Music (15)
    "Bohemian Rhapsody", "Blinding Lights", "Lose Yourself",
    "Shape of You", "Stairway to Heaven", "Take Five", "Strobe",
    "Clair de Lune", "Billie Jean", "Smells Like Teen Spirit",
    "HUMBLE.", "Get Lucky", "So What", "Someone Like You",
    "Hotel California",
]

BODIES: list[str] = [
    "Absolutely loved it — a masterpiece from start to finish.",
    "Solid effort but a few pacing issues in the middle act.",
    "Exceeded all expectations, highly recommended.",
    "Not my cup of tea, felt overly long.",
    "A groundbreaking piece that redefined the genre.",
    "Entertaining enough for a weekend watch.",
    "Beautifully crafted with stunning attention to detail.",
    "The storyline was predictable but the execution saved it.",
    "An emotional rollercoaster, truly unforgettable.",
    "Decent but nothing that hasn't been done before.",
    "Brilliant performances across the board.",
    "A must-experience cultural milestone.",
    "Slightly overrated in my opinion, though still good.",
    "The production quality is next level.",
    "Refreshingly original — a breath of fresh air.",
    "Lost interest halfway through, not for everyone.",
    "Peak storytelling combined with flawless visuals.",
    "Fun and engaging, perfect for a casual evening.",
    "One of the best I've encountered in years.",
    "A bit rough around the edges but has heart.",
]


def generate(count: int = 5000, output: str = "benchmark_reviews.csv") -> str:
    """Write *count* random review rows to *output* and return the path."""
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["media_title", "rating", "body"])
        for _ in range(count):
            writer.writerow([
                random.choice(TITLES),
                random.randint(1, 5),
                random.choice(BODIES),
            ])
    print(f"✔ Generated {count} review rows → {output}")
    return output


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    out = sys.argv[2] if len(sys.argv) > 2 else "benchmark_reviews.csv"
    generate(n, out)
