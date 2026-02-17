"""App-wide constants."""

# Rating bounds
RATING_MIN: int = 1
RATING_MAX: int = 5

# Text limits
MAX_BODY_LENGTH: int = 2000
MAX_USERNAME_LENGTH: int = 50
MIN_PASSWORD_LENGTH: int = 4

# Pagination
DEFAULT_PAGE_SIZE: int = 10

# Threading
DEFAULT_THREAD_POOL_SIZE: int = 4

# Notification polling
DEFAULT_POLL_INTERVAL_SECONDS: float = 5.0

# Database
DEFAULT_DB_PATH: str = "media_reviews.db"

# Faker seeding
SEED_COUNT_PER_TYPE: int = 20

# Display symbols
SYMBOL_LIKE: str = "👍"
SYMBOL_DISLIKE: str = "👎"
SYMBOL_STAR: str = "★"
SYMBOL_STAR_EMPTY: str = "☆"
SYMBOL_NOTIFICATION: str = "🔔"
SYMBOL_WARNING: str = "⚠"
SYMBOL_SUCCESS: str = "✓"
SYMBOL_ERROR: str = "✗"
SYMBOL_DIVIDER: str = "─" * 60
