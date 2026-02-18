# Implementation Example — Media Review System

A complete walkthrough of the CLI application, demonstrating every command in a realistic session.

---

## 1. Launching the Application

```
$ uv run python -m src.main

  ℹ Media Review System — type 'menu' for commands, 'exit' to quit.
>
```

On first launch, the system auto-seeds **60 media items** (20 movies, 20 web shows, 20 songs).

---

## 2. Viewing the Command Menu

```
> menu

────────────────────────────────────────────────────────────
  Media Review System  (Not logged in)
────────────────────────────────────────────────────────────

  🔓 menu               Show this command list
  🔓 login              Log in to your account
  🔓 register           Create a new account
  🔓 review list        List reviews (--genre, --sort, --search, --mine, --page)
  🔓 review show        Show review detail (review show <id>)
  🔒 review add         Write a new review
  🔓 trending           View trending media
  🔒 recommend          Get personalized recommendations
  🔒 profile            View your profile and stats
  🔒 export             Export your reviews (--format, --output)
  🔒 notifications      View your notifications
  🔒 subscribe          Subscribe to a genre (subscribe <genre>)
  🔒 unsubscribe        Unsubscribe from a genre (unsubscribe <genre>)
  🔒 import             Bulk import reviews (import <file>)
  🔒 logout             Log out
  🔓 exit               Exit the application
```

---

## 3. Browsing Without Login (Public Commands)

### Trending — no reviews yet

```
> trending

────────────────────────────────────────────────────────────
  Trending Media
────────────────────────────────────────────────────────────
  ℹ No trending media yet.
```

### Review list — empty

```
> review list

────────────────────────────────────────────────────────────
  Reviews
────────────────────────────────────────────────────────────
  ℹ No reviews found.
```

### Trying a protected command — blocked

```
> review add
  ✗ Please sign in first.
```

---

## 4. Registering a New Account

```
> register

────────────────────────────────────────────────────────────
  Register
────────────────────────────────────────────────────────────
  Username: alice
  Password: ********
  Confirm password: ********
  ✓ Account created! Welcome, alice!
```

The prompt now shows the logged-in username:

```
(alice) >
```

---

## 5. Subscribing to a Genre

```
(alice) > subscribe Action
  ✓ Subscribed to Action.

(alice) > subscribe Sci-Fi
  ✓ Subscribed to Sci-Fi.
```

---

## 6. Adding a Review

```
(alice) > review add

────────────────────────────────────────────────────────────
  Add Review
────────────────────────────────────────────────────────────
  Search media by title: dark

  # | Title                | Type  | Genre
  --+----------------------+-------+--------
  1 | The Dark Knight      | movie | Action
  2 | Dark Souls: The Show | web_show | Action
  3 | Dark Side of the Moon| song  | Rock

  Select # (or 'q' to cancel): 1
  ℹ Reviewing: The Dark Knight
  Rating (1-5): 5
  Vote (like/dislike): like
  Review text: An absolute masterpiece of cinema. Heath Ledger's Joker is iconic.
  ✓ Review for 'The Dark Knight' submitted!
```

> Behind the scenes, the review INSERT trigger:
> - Updates `media_trending_mv` with the new trend score
> - Auto-subscribes alice to the "Action" genre (already subscribed, so no-op)

---

## 7. Viewing Trending Media

```
(alice) > trending

────────────────────────────────────────────────────────────
  Trending Media
────────────────────────────────────────────────────────────
  Rank | Title           | Type  | Genre  | Score | Reviews
  -----+-----------------+-------+--------+-------+--------
  1    | The Dark Knight | movie | Action | 2.60  | 1
```

> **Trend score**: `1 × 0.3 + 5.0 × 0.4 + (1 − 0) × 0.3 = 0.3 + 2.0 + 0.3 = 2.60`

---

## 8. Second User — Triggers Notification

Open a second session (or log out and register):

```
(alice) > logout
  ✓ Goodbye, alice!

> register

────────────────────────────────────────────────────────────
  Register
────────────────────────────────────────────────────────────
  Username: bob
  Password: ********
  Confirm password: ********
  ✓ Account created! Welcome, bob!

(bob) > review add

────────────────────────────────────────────────────────────
  Add Review
────────────────────────────────────────────────────────────
  Search media by title: inception
  # | Title     | Type  | Genre
  --+-----------+-------+--------
  1 | Inception | movie | Action

  Select # (or 'q' to cancel): 1
  ℹ Reviewing: Inception
  Rating (1-5): 4
  Vote (like/dislike): like
  Review text: Mind-bending brilliance from Nolan.
  ✓ Review for 'Inception' submitted!
```

> Since alice is subscribed to "Action", the `trg_review_notify_subscribers` trigger creates a notification for her.

---

## 9. Checking Notifications (as Alice)

```
(bob) > logout
  ✓ Goodbye, bob!

> login

────────────────────────────────────────────────────────────
  Login
────────────────────────────────────────────────────────────
  Username: alice
  Password: ********
  ✓ Welcome back, alice!

  🔔 1 new notification(s)

(alice) > notifications

────────────────────────────────────────────────────────────
  Notifications
────────────────────────────────────────────────────────────
  Genre  | Media     | Reviewer | Date
  -------+-----------+----------+-----------
  Action | Inception | bob      | 2026-02-18
  ℹ 1 notification(s) marked as read.
```

---

## 10. Listing Reviews with Filters

### All reviews

```
(alice) > review list

────────────────────────────────────────────────────────────
  Reviews
────────────────────────────────────────────────────────────
  #  | Title           | Type  | Rating | Vote    | Date
  ---+-----------------+-------+--------+---------+-----------
  1  | The Dark Knight | movie | ★★★★★ | 👍 like | 2026-02-18
  2  | Inception       | movie | ★★★★☆ | 👍 like | 2026-02-18
  Page 1 of 1 — [N]ext [P]rev [Q]uit
```

### Filter by genre

```
(alice) > review list --genre Action

  #  | Title           | Type  | Rating | Vote    | Date
  ---+-----------------+-------+--------+---------+-----------
  1  | The Dark Knight | movie | ★★★★★ | 👍 like | 2026-02-18
  2  | Inception       | movie | ★★★★☆ | 👍 like | 2026-02-18
  Page 1 of 1 — [N]ext [P]rev [Q]uit
```

### Search reviews

```
(alice) > review list --search "masterpiece"

  #  | Title           | Type  | Rating | Vote    | Date
  ---+-----------------+-------+--------+---------+-----------
  1  | The Dark Knight | movie | ★★★★★ | 👍 like | 2026-02-18
  Page 1 of 1 — [N]ext [P]rev [Q]uit
```

### My reviews only

```
(alice) > review list --mine

  #  | Title           | Type  | Rating | Vote    | Date
  ---+-----------------+-------+--------+---------+-----------
  1  | The Dark Knight | movie | ★★★★★ | 👍 like | 2026-02-18
  Page 1 of 1 — [N]ext [P]rev [Q]uit
```

### Sort by rating (descending)

```
(alice) > review list --sort -rating

  #  | Title           | Type  | Rating | Vote    | Date
  ---+-----------------+-------+--------+---------+-----------
  1  | The Dark Knight | movie | ★★★★★ | 👍 like | 2026-02-18
  2  | Inception       | movie | ★★★★☆ | 👍 like | 2026-02-18
  Page 1 of 1 — [N]ext [P]rev [Q]uit
```

---

## 11. Recommendations

```
(alice) > recommend

────────────────────────────────────────────────────────────
  Recommendations
────────────────────────────────────────────────────────────

  [Action]
  Rank | Title           | Type     | Score | Reviews
  -----+-----------------+----------+-------+--------
  2    | Inception       | movie    | 2.30  | 1
  3    | Die Hard        | movie    | 0.00  | 0

  [Sci-Fi]
  Rank | Title             | Type  | Score | Reviews
  -----+-------------------+-------+-------+--------
  1    | Interstellar      | movie | 0.00  | 0
  2    | The Matrix        | movie | 0.00  | 0
```

> Only shows media alice has **not** reviewed, grouped by subscribed genres.

---

## 12. Viewing Profile & Stats

```
(alice) > profile

────────────────────────────────────────────────────────────
  Profile: alice
────────────────────────────────────────────────────────────
  Username:    alice
  Member since: 2026-02-18

  Total reviews:    1
  Average rating:   5.0 / 5
  Review streak:    1 day(s)
  Most active type: movie

  Genre Distribution:
    Action: 1
```

---

## 13. Exporting Reviews

### JSON export

```
(alice) > export --format json --output my_reviews.json

────────────────────────────────────────────────────────────
  Export Reviews
────────────────────────────────────────────────────────────
  ✓ Exported 1 reviews to my_reviews.json (JSON)
```

Output file (`my_reviews.json`):
```json
[
  {
    "id": "a1b2c3d4-...",
    "media_title": "The Dark Knight",
    "media_type": "movie",
    "genre": "Action",
    "rating": 5,
    "vote": "like",
    "body": "An absolute masterpiece of cinema. Heath Ledger's Joker is iconic.",
    "created_at": "2026-02-18T10:30:00+00:00"
  }
]
```

### CSV export

```
(alice) > export --format csv

────────────────────────────────────────────────────────────
  Export Reviews
────────────────────────────────────────────────────────────
  ✓ Exported 1 reviews to reviews.csv (CSV)
```

---

## 14. Bulk Import

Create an import file (`import_data.json`):
```json
[
  {"media_title": "Interstellar", "rating": 5, "vote": "like", "body": "A visual marvel."},
  {"media_title": "The Matrix", "rating": 4, "vote": "like", "body": "Red pill, always."}
]
```

Then import:

```
(alice) > import import_data.json

────────────────────────────────────────────────────────────
  Bulk Import
────────────────────────────────────────────────────────────
  ✓ Import complete: 2 success, 0 failed, 0 skipped.
```

---

## 15. Duplicate Review Protection

```
(alice) > review add

────────────────────────────────────────────────────────────
  Add Review
────────────────────────────────────────────────────────────
  Search media by title: dark knight
  # | Title           | Type  | Genre
  --+-----------------+-------+--------
  1 | The Dark Knight | movie | Action

  Select # (or 'q' to cancel): 1
  ℹ Reviewing: The Dark Knight
  Rating (1-5): 4
  Vote (like/dislike): dislike
  Review text: Changed my mind
  ✗ You have already reviewed this media.
```

---

## 16. Subscribing & Unsubscribing

```
(alice) > subscribe Horror
  ✓ Subscribed to Horror.

(alice) > subscribe InvalidGenre
  ✗ Unknown genre 'InvalidGenre'. Valid: Action, Classical, Comedy, Documentary, ...

(alice) > unsubscribe Horror
  ✓ Unsubscribed from Horror.
```

---

## 17. Updated Trending (After Multiple Reviews)

```
(alice) > trending

────────────────────────────────────────────────────────────
  Trending Media
────────────────────────────────────────────────────────────
  Rank | Title           | Type  | Genre  | Score | Reviews
  -----+-----------------+-------+--------+-------+--------
  1    | The Dark Knight | movie | Action | 2.60  | 1
  2    | Interstellar    | movie | Sci-Fi | 2.60  | 1
  3    | The Matrix      | movie | Sci-Fi | 2.30  | 1
  4    | Inception       | movie | Action | 2.30  | 1
```

---

## 18. Logout & Exit

```
(alice) > logout
  ✓ Goodbye, alice!

> exit
  ℹ Goodbye!
```

---

## Key Behaviors Summary

| Feature | Behavior |
|---------|----------|
| **Auto-seed** | 60 media items created on first launch |
| **One review per media** | `UNIQUE(user_id, media_id)` enforced — duplicates blocked |
| **Auto-subscribe** | Reviewing media auto-subscribes you to its genre |
| **Trigger notifications** | Subscribers get notified when someone else reviews in their genre |
| **Auto-mark read** | Viewing notifications automatically marks them as read |
| **MV refresh** | Trending scores update instantly via INSERT trigger |
| **Session cleanup** | Stale PID sessions cleaned on startup |
| **Ctrl+C safe** | Signal handler logs out and cleans session before exit |
| **Password hashing** | bcrypt with salt — passwords never stored in plaintext |
| **WAL mode** | SQLite concurrent reads during writes |
