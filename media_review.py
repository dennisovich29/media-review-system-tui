"""Convenience wrapper — run from the project root.

Usage:
    python media_review.py --list
    python media_review.py --review <media_id> <rating> <comment>
    python media_review.py --bulk-review <file>
    python media_review.py --search <title>
    python media_review.py --top-rated
    python media_review.py --recommend <user_id>
    python media_review.py --notification <user_id>
"""

from src.main import main

if __name__ == "__main__":
    main()
