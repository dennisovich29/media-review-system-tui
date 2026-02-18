# Media Review System — UML Diagrams

> All diagrams use [Mermaid](https://mermaid.js.org/) syntax.  
> Render in GitHub, GitLab, VS Code (Markdown Preview Mermaid Support), or any Mermaid-compatible viewer.

---

## Table of Contents

1. [Class Diagram — Domain Entities](#1-class-diagram--domain-entities)
2. [Class Diagram — Domain Enums & Value Objects](#2-class-diagram--domain-enums--value-objects)
3. [Class Diagram — Exception Hierarchy](#3-class-diagram--exception-hierarchy)
4. [Class Diagram — Repository Interfaces & Implementations](#4-class-diagram--repository-interfaces--implementations)
5. [Class Diagram — Service Interfaces & Implementations](#5-class-diagram--service-interfaces--implementations)
6. [Class Diagram — Factories](#6-class-diagram--factories)
7. [Class Diagram — Threading & Concurrency](#7-class-diagram--threading--concurrency)
8. [Class Diagram — Decorators (Cross-Cutting Concerns)](#8-class-diagram--decorators-cross-cutting-concerns)
9. [Class Diagram — Shared / Infrastructure](#9-class-diagram--shared--infrastructure)
10. [Package Diagram — High-Level Architecture](#10-package-diagram--high-level-architecture)
11. [Entity-Relationship Diagram (ERD)](#11-entity-relationship-diagram-erd)
12. [Sequence Diagram — User Registration Flow](#12-sequence-diagram--user-registration-flow)
13. [Sequence Diagram — Create Review Flow](#13-sequence-diagram--create-review-flow)
14. [Sequence Diagram — Bulk Import Flow](#14-sequence-diagram--bulk-import-flow)
15. [Sequence Diagram — Notification Polling Flow](#15-sequence-diagram--notification-polling-flow)
16. [Sequence Diagram — Get Recommendations Flow](#16-sequence-diagram--get-recommendations-flow)
17. [Sequence Diagram — Export Reviews Flow](#17-sequence-diagram--export-reviews-flow)
18. [Activity Diagram — REPL Command Loop](#18-activity-diagram--repl-command-loop)
19. [Activity Diagram — Review Creation Validation](#19-activity-diagram--review-creation-validation)
20. [State Diagram — User Session Lifecycle](#20-state-diagram--user-session-lifecycle)
21. [State Diagram — Notification Poller Lifecycle](#21-state-diagram--notification-poller-lifecycle)
22. [Component Diagram — System Architecture](#22-component-diagram--system-architecture)
23. [Deployment Diagram](#23-deployment-diagram)

---

## 1. Class Diagram — Domain Entities

![Domain_Entities](Domain_Entities.png)

```mermaid
classDiagram
    class BaseEntity {
        +str id
        +str created_at
        +str|None updated_at
    }

    class User {
        +str username
        +str password_hash
        +str|None last_login
        +__post_init__() void
    }

    class BaseMedia {
        <<abstract>>
        +str title
        +str media_type
        +str genre
        +__post_init__() void
    }

    class Movie {
        +int|None year
        +str|None director
        +__post_init__() void
    }

    class WebShow {
        +int|None seasons
        +str|None platform
        +__post_init__() void
    }

    class Song {
        +str|None artist
        +str|None album
        +__post_init__() void
    }

    class Review {
        +str user_id
        +str media_id
        +int rating
        +str vote
        +str body
        +__post_init__() void
    }

    class Notification {
        +str user_id
        +str|None review_id
        +str media_title
        +str genre
        +str reviewer
        +str event_type
        +bool is_read
    }

    class GenreSubscription {
        +str user_id
        +str genre
    }

    BaseEntity <|-- User
    BaseEntity <|-- BaseMedia
    BaseEntity <|-- Review
    BaseEntity <|-- Notification
    BaseEntity <|-- GenreSubscription
    BaseMedia <|-- Movie
    BaseMedia <|-- WebShow
    BaseMedia <|-- Song

    User "1" --> "*" Review : writes
    BaseMedia "1" --> "*" Review : reviewed in
    User "1" --> "*" GenreSubscription : subscribes
    User "1" --> "*" Notification : receives
    Review "1" --> "0..*" Notification : triggers
```

---

## 2. Class Diagram — Domain Enums & Value Objects

![Domain Enums & Value Objects](Images/Domain_Enum_val_Diagram.png)

```mermaid
classDiagram
    class MediaType {
        <<enumeration>>
        MOVIE = "movie"
        WEB_SHOW = "web_show"
        SONG = "song"
    }

    class Genre {
        <<enumeration>>
        ACTION = "Action"
        COMEDY = "Comedy"
        DRAMA = "Drama"
        HORROR = "Horror"
        SCI_FI = "Sci-Fi"
        THRILLER = "Thriller"
        ROMANCE = "Romance"
        DOCUMENTARY = "Documentary"
        POP = "Pop"
        ROCK = "Rock"
        HIP_HOP = "Hip-Hop"
        JAZZ = "Jazz"
        ELECTRONIC = "Electronic"
        CLASSICAL = "Classical"
    }

    class VoteType {
        <<enumeration>>
        LIKE = "like"
        DISLIKE = "dislike"
    }

    class SortField {
        <<enumeration>>
        RATING = "rating"
        DATE = "date"
    }

    class SortOrder {
        <<enumeration>>
        ASC = "asc"
        DESC = "desc"
    }

    class Rating {
        <<frozen dataclass>>
        +int value
        +__post_init__() void
        +create(int raw)$ Rating
        +__int__() int
    }

    class TextContent {
        <<frozen dataclass>>
        +str value
        +int max_length
        +__post_init__() void
        +create(str raw, int max_length)$ TextContent
        +__str__() str
    }

    Rating ..> SortField : used for sorting
    Review ..> VoteType : uses
    BaseMedia ..> MediaType : uses
    BaseMedia ..> Genre : uses
```

---

## 3. Class Diagram — Exception Hierarchy

![Exception Hierarchy](Images/Exception_hier.png)

```mermaid
classDiagram
    class Exception {
        <<built-in>>
    }

    class AppError {
        +str message
        +__init__(str message)
    }

    class ValidationError {
        +__init__(str message)
    }

    class EntityNotFoundError {
        +__init__(str message)
    }

    class DuplicateEntityError {
        +__init__(str message)
    }

    class RepositoryError {
        +__init__(str message)
    }

    class AuthenticationError {
        +__init__(str message)
    }

    class ServiceError {
        +__init__(str message)
    }

    class FactoryError {
        +__init__(str message)
    }

    class ConcurrencyError {
        +__init__(str message)
    }

    Exception <|-- AppError
    AppError <|-- ValidationError
    AppError <|-- EntityNotFoundError
    AppError <|-- DuplicateEntityError
    AppError <|-- RepositoryError
    AppError <|-- AuthenticationError
    AppError <|-- ServiceError
    AppError <|-- FactoryError
    AppError <|-- ConcurrencyError
```

---

## 4. Class Diagram — Repository Interfaces & Implementations

```mermaid
classDiagram
    class IMediaRepository {
        <<interface>>
        +seed_bulk(list items)* int
        +get_by_id(str media_id)* dict|None
        +get_all(str media_type, str genre, int page, int page_size)* list
        +search_by_keyword(str keyword, int page, int page_size)* list
        +get_by_title(str title)* dict|None
        +count(str media_type, str genre)* int
    }

    class IReviewRepository {
        <<interface>>
        +create(dict review)* dict
        +get_by_id(str review_id)* dict|None
        +get_all(str genre, str sort_field, str sort_order, str search, str user_id, int page, int page_size)* list
        +get_by_user(str user_id, int page, int page_size)* list
        +get_statistics(str user_id)* dict
        +count(str genre, str search, str user_id)* int
    }

    class IUserRepository {
        <<interface>>
        +create(dict user)* dict
        +get_by_username(str username)* dict|None
        +get_by_id(str user_id)* dict|None
        +update_last_login(str user_id, str timestamp)* void
        +create_session(dict session)* dict
        +get_session_by_pid(int pid)* dict|None
        +delete_session(int pid)* void
        +cleanup_stale_pids(list active_pids)* int
    }

    class INotificationRepository {
        <<interface>>
        +get_unread_by_user(str user_id, int page, int page_size)* list
        +mark_as_read(list notification_ids)* int
        +count_unread(str user_id)* int
    }

    class IGenreSubscriptionRepository {
        <<interface>>
        +subscribe(dict subscription)* dict
        +unsubscribe(str user_id, str genre)* bool
        +get_by_user(str user_id)* list
        +get_subscribers_by_genre(str genre)* list
    }

    class BaseRepository {
        <<abstract>>
        -DatabaseManager _db
        +__init__(DatabaseManager db_manager)
        #_get_conn() Connection
        #_execute(str sql, tuple params) Cursor
        #_fetch_one(str sql, tuple params) dict|None
        #_fetch_all(str sql, tuple params) list
        #_execute_returning(str sql, tuple params) dict|None
    }

    class MediaRepository {
        +seed_bulk(list items) int
        +get_by_id(str media_id) dict|None
        +get_all(...) list
        +search_by_keyword(str keyword, ...) list
        +get_by_title(str title) dict|None
        +count(...) int
    }

    class ReviewRepository {
        +create(dict review) dict
        +get_by_id(str review_id) dict|None
        +get_all(...) list
        +get_by_user(str user_id, ...) list
        +get_statistics(str user_id) dict
        +count(...) int
    }

    class UserRepository {
        +create(dict user) dict
        +get_by_username(str username) dict|None
        +get_by_id(str user_id) dict|None
        +update_last_login(str user_id, str ts) void
        +create_session(dict session) dict
        +get_session_by_pid(int pid) dict|None
        +delete_session(int pid) void
        +cleanup_stale_pids(list pids) int
    }

    class NotificationRepository {
        +get_unread_by_user(str user_id, ...) list
        +mark_as_read(list ids) int
        +count_unread(str user_id) int
    }

    class GenreSubscriptionRepository {
        +subscribe(dict sub) dict
        +unsubscribe(str user_id, str genre) bool
        +get_by_user(str user_id) list
        +get_subscribers_by_genre(str genre) list
    }

    IMediaRepository <|.. MediaRepository
    IReviewRepository <|.. ReviewRepository
    IUserRepository <|.. UserRepository
    INotificationRepository <|.. NotificationRepository
    IGenreSubscriptionRepository <|.. GenreSubscriptionRepository

    BaseRepository <|-- MediaRepository
    BaseRepository <|-- ReviewRepository
    BaseRepository <|-- UserRepository
    BaseRepository <|-- NotificationRepository
    BaseRepository <|-- GenreSubscriptionRepository

    BaseRepository --> DatabaseManager : uses
```

---

## 5. Class Diagram — Service Interfaces & Implementations

```mermaid
classDiagram
    class BaseService {
        <<abstract>>
        #Logger _logger
        +__init__()
        #_log_action(str action, **context) void
    }

    class IReviewService {
        <<interface>>
        +create_review(str user_id, str media_id, int rating, str vote, str body)* dict
        +bulk_import(str user_id, str file_path)* dict
        +get_reviews(str genre, str sort_field, str sort_order, str search, str user_id, int page, int page_size)* dict
        +get_statistics(str user_id)* dict
    }

    class IMediaService {
        <<interface>>
        +get_media(str media_type, str genre, int page, int page_size)* dict
        +search(str keyword, int page, int page_size)* dict
        +get_trending()* list
        +get_media_by_id(str media_id)* dict|None
    }

    class IUserService {
        <<interface>>
        +register(str username, str password)* dict
        +login(str username, str password)* dict
        +logout()* void
        +get_profile(str user_id)* dict
    }

    class IRecommendationService {
        <<interface>>
        +get_recommendations(str user_id, int limit)* list
    }

    class INotificationService {
        <<interface>>
        +get_notifications(str user_id, int page, int page_size)* dict
        +subscribe(str user_id, str genre)* dict
        +unsubscribe(str user_id, str genre)* bool
        +get_subscriptions(str user_id)* list
    }

    class ReviewService {
        -IReviewRepository _review_repo
        -IMediaRepository _media_repo
        -Settings _settings
        +create_review(...) dict
        +bulk_import(str user_id, str file_path) dict
        +get_reviews(...) dict
        +get_review(str review_id) dict
        +get_statistics(str user_id) dict
    }

    class MediaService {
        -IMediaRepository _media_repo
        +get_media(...) dict
        +search(str keyword, ...) dict
        +get_trending() list
        +get_media_by_id(str media_id) dict|None
        +seed_if_empty() int
    }

    class UserService {
        -IUserRepository _user_repo
        +str|None current_user_id
        +str|None current_username
        +str|None session_id
        +bool is_authenticated
        +register(str username, str password) dict
        +login(str username, str password) dict
        +logout() void
        +get_profile(str user_id) dict
        +cleanup_stale_sessions() int
        -_create_session(str user_id, str username) void
        -_validate_credentials(str username, str password) void
    }

    class NotificationService {
        -INotificationRepository _notif_repo
        -IGenreSubscriptionRepository _genre_sub_repo
        +get_notifications(str user_id, ...) dict
        +subscribe(str user_id, str genre) dict
        +unsubscribe(str user_id, str genre) bool
        +get_subscriptions(str user_id) list
        -_validate_genre(str genre) void
    }

    class RecommendationService {
        -IMediaRepository _media_repo
        -IReviewRepository _review_repo
        -IGenreSubscriptionRepository _genre_sub_repo
        +get_recommendations(str user_id, int limit) list
    }

    class ExportService {
        -IReviewRepository _review_repo
        +export_reviews(str user_id, str fmt, str output_path) dict
        -_write_json(list reviews, Path path) void
        -_write_csv(list reviews, Path path) void
    }

    BaseService <|-- ReviewService
    BaseService <|-- MediaService
    BaseService <|-- UserService
    BaseService <|-- NotificationService
    BaseService <|-- RecommendationService
    BaseService <|-- ExportService

    IReviewService <|.. ReviewService
    IMediaService <|.. MediaService
    IUserService <|.. UserService
    INotificationService <|.. NotificationService
    IRecommendationService <|.. RecommendationService

    ReviewService --> IReviewRepository : depends on
    ReviewService --> IMediaRepository : depends on
    MediaService --> IMediaRepository : depends on
    UserService --> IUserRepository : depends on
    NotificationService --> INotificationRepository : depends on
    NotificationService --> IGenreSubscriptionRepository : depends on
    RecommendationService --> IMediaRepository : depends on
    RecommendationService --> IReviewRepository : depends on
    RecommendationService --> IGenreSubscriptionRepository : depends on
    ExportService --> IReviewRepository : depends on
```

---

## 6. Class Diagram — Factories

```mermaid
classDiagram
    class ServiceFactory {
        -DatabaseManager _db
        +__init__(DatabaseManager db_manager)
        +create_all() dict~str, Any~
    }

    class MediaFactory {
        -dict _registry
        +__init__()
        +register(str media_type, Type cls) void
        +create(str media_type, **kwargs) BaseMedia
        +registered_types() list~str~
    }

    class ReviewFactory {
        +create(str user_id, str media_id, int rating, str vote, str body)$ Review
    }

    ServiceFactory --> DatabaseManager : receives
    ServiceFactory ..> MediaRepository : creates
    ServiceFactory ..> ReviewRepository : creates
    ServiceFactory ..> UserRepository : creates
    ServiceFactory ..> NotificationRepository : creates
    ServiceFactory ..> GenreSubscriptionRepository : creates
    ServiceFactory ..> ReviewService : creates
    ServiceFactory ..> MediaService : creates
    ServiceFactory ..> UserService : creates
    ServiceFactory ..> RecommendationService : creates
    ServiceFactory ..> NotificationService : creates
    ServiceFactory ..> ExportService : creates

    MediaFactory ..> Movie : creates
    MediaFactory ..> WebShow : creates
    MediaFactory ..> Song : creates
    MediaFactory --> BaseMedia : produces

    ReviewFactory ..> Review : creates
    ReviewFactory ..> ValidationError : throws
```

---

## 7. Class Diagram — Threading & Concurrency

```mermaid
classDiagram
    class WorkerPool {
        -int _max_workers
        -ThreadPoolExecutor|None _executor
        -list~Future~ _futures
        +__init__(int max_workers)
        +submit(Callable fn, *args) Future
        +submit_async(Callable fn, *args) Any
        +collect_results() dict
        +shutdown(bool wait) void
        -_ensure_executor() ThreadPoolExecutor
    }

    class TaskRunner {
        -IMediaRepository _media_repo
        -IReviewRepository _review_repo
        -WorkerPool _pool
        +__init__(IMediaRepository, IReviewRepository, WorkerPool)
        +run(list items, str user_id) dict~str, int~
    }

    class NotificationPoller {
        -INotificationRepository _notif_repo
        -float _interval
        -Task|None _task
        +int unread_count
        -str|None _user_id
        +start(str user_id) void
        +stop() void
        +is_running() bool
        -_poll_loop() void
    }

    TaskRunner --> WorkerPool : uses
    TaskRunner --> IMediaRepository : queries
    TaskRunner --> IReviewRepository : persists to
    TaskRunner --> ReviewFactory : validates with

    NotificationPoller --> INotificationRepository : polls

    WorkerPool --> ThreadPoolExecutor : wraps
```

---

## 8. Class Diagram — Decorators (Cross-Cutting Concerns)

```mermaid
classDiagram
    class require_auth {
        <<decorator>>
        +__call__(func) wrapper
        -_is_authenticated(args) bool
    }

    class log_action {
        <<decorator>>
        +__call__(func) wrapper
        -_log_entry(func, args, kwargs) void
        -_log_exit(func, result) void
        -_log_error(func, exc) void
    }

    class validate_input {
        <<decorator>>
        +__call__(**validators) decorator
        -_run_validators(func, validators, args, kwargs) void
    }

    class track_performance {
        <<decorator>>
        +__call__(func) wrapper
    }

    note for require_auth "Checks session auth state.\nPrints warning if unauthenticated.\nSupports sync & async."
    note for log_action "Logs ENTER / EXIT / ERROR\nwith args and result.\nSupports sync & async."
    note for validate_input "Runs per-argument validators\nbefore function execution.\nRaises ValidationError."
    note for track_performance "Measures wall-clock time\nvia time.perf_counter().\nSupports sync & async."
```

---

## 9. Class Diagram — Shared / Infrastructure

```mermaid
classDiagram
    class Settings {
        <<singleton>>
        -Settings _instance$
        -Lock _lock$
        +str db_path
        +int thread_pool_size
        +int page_size
        +float poll_interval
        +__new__() Settings
        -_init_defaults() void
        +as_dict() dict
        +reset()$ void
    }

    class DatabaseManager {
        -str _db_path
        -Connection|None _connection
        +__init__(str db_path)
        +get_connection() Connection
        +close() void
        +initialize() void
        +__aenter__() DatabaseManager
        +__aexit__() void
    }

    class Constants {
        <<module>>
        +int RATING_MIN = 1
        +int RATING_MAX = 5
        +int MAX_BODY_LENGTH = 2000
        +int MAX_USERNAME_LENGTH = 50
        +int MIN_PASSWORD_LENGTH = 4
        +int DEFAULT_PAGE_SIZE = 10
        +int DEFAULT_THREAD_POOL_SIZE = 4
        +float DEFAULT_POLL_INTERVAL_SECONDS = 5.0
        +str DEFAULT_DB_PATH
        +int SEED_COUNT_PER_TYPE = 20
    }

    Settings --> Constants : reads defaults from
    DatabaseManager ..> aiosqlite : wraps
```

---

## 10. Package Diagram — High-Level Architecture

![Package Diagram - Architecture](Images/Package_Architecture.png)

```mermaid
graph TB
    subgraph Presentation["Presentation Layer"]
        CLI["cli/app.py<br/>(REPL Loop)"]
        Menus["cli/menus/<br/>(Command Handlers)"]
        Helpers["cli/helpers/<br/>(Display, Pagination, Prompts)"]
    end

    subgraph Application["Application / Service Layer"]
        ReviewSvc["ReviewService"]
        MediaSvc["MediaService"]
        UserSvc["UserService"]
        NotifSvc["NotificationService"]
        RecommendSvc["RecommendationService"]
        ExportSvc["ExportService"]
    end

    subgraph Domain["Domain Layer"]
        Entities["Entities<br/>(User, Media, Review,<br/>Notification, GenreSubscription)"]
        Interfaces["Interfaces<br/>(I*Repository, I*Service)"]
        Enums["Enums & Value Objects"]
        Exceptions["Exception Hierarchy"]
    end

    subgraph Infrastructure["Infrastructure Layer"]
        SQLiteRepos["repositories/sqlite/<br/>(Concrete Repositories)"]
        DBManager["DatabaseManager<br/>(aiosqlite)"]
        Schema["Schema + Triggers + Views"]
    end

    subgraph CrossCutting["Cross-Cutting Concerns"]
        Factories["Factories<br/>(Service, Media, Review)"]
        Decorators["Decorators<br/>(auth, logging, validation, perf)"]
        Threading["Threading<br/>(WorkerPool, TaskRunner, Poller)"]
        Shared["Shared<br/>(Config, Logger, Hashing, etc.)"]
    end

    CLI --> Menus
    Menus --> Helpers
    Menus --> Application

    Application --> Interfaces
    Application --> Entities
    Application --> Enums

    SQLiteRepos -.->|implements| Interfaces
    SQLiteRepos --> DBManager
    DBManager --> Schema

    Factories --> Application
    Factories --> SQLiteRepos
    Decorators -.->|wraps| Menus
    Threading --> Application
    Shared --> Application
    Shared --> Infrastructure
```

---

## 11. Entity-Relationship Diagram (ERD)

![ER-Diagram](Images/ER_Diagram.png)

```mermaid
erDiagram
    USERS {
        TEXT id PK
        TEXT username UK "UNIQUE NOT NULL"
        TEXT password_hash "NOT NULL"
        TEXT created_at "NOT NULL"
        TEXT last_login
    }

    SESSIONS {
        TEXT session_id PK
        TEXT user_id FK "REFERENCES users(id)"
        INTEGER pid "NOT NULL"
        TEXT created_at "NOT NULL"
    }

    MEDIA {
        TEXT id PK
        TEXT title "NOT NULL"
        TEXT media_type "CHECK(movie|web_show|song)"
        TEXT genre "NOT NULL"
        INTEGER year
        TEXT director
        INTEGER seasons
        TEXT platform
        TEXT artist
        TEXT album
        TEXT created_at "NOT NULL"
    }

    REVIEWS {
        TEXT id PK
        TEXT user_id FK "REFERENCES users(id)"
        TEXT media_id FK "REFERENCES media(id)"
        INTEGER rating "CHECK(1-5)"
        TEXT vote "CHECK(like|dislike)"
        TEXT body "NOT NULL"
        TEXT created_at "NOT NULL"
    }

    GENRE_SUBSCRIPTIONS {
        TEXT id PK
        TEXT user_id FK "REFERENCES users(id)"
        TEXT genre "NOT NULL"
        TEXT created_at "NOT NULL"
    }

    NOTIFICATIONS {
        TEXT id PK
        TEXT user_id FK "REFERENCES users(id)"
        TEXT review_id FK "REFERENCES reviews(id)"
        TEXT media_title "NOT NULL"
        TEXT genre "NOT NULL"
        TEXT reviewer "NOT NULL"
        TEXT event_type "CHECK(review_created)"
        INTEGER is_read "DEFAULT 0"
        TEXT created_at "NOT NULL"
    }

    MEDIA_TRENDING_MV {
        TEXT media_id PK "REFERENCES media(id)"
        TEXT media_type "NOT NULL"
        TEXT genre "NOT NULL"
        TEXT title "NOT NULL"
        INTEGER review_count "DEFAULT 0"
        REAL avg_rating "DEFAULT 0.0"
        INTEGER total_likes "DEFAULT 0"
        INTEGER total_dislikes "DEFAULT 0"
        REAL trend_score "DEFAULT 0.0"
        TEXT last_refreshed "NOT NULL"
    }

    USERS ||--o{ SESSIONS : "has"
    USERS ||--o{ REVIEWS : "writes"
    USERS ||--o{ GENRE_SUBSCRIPTIONS : "subscribes to"
    USERS ||--o{ NOTIFICATIONS : "receives"
    MEDIA ||--o{ REVIEWS : "reviewed in"
    REVIEWS ||--o{ NOTIFICATIONS : "triggers"
    MEDIA ||--o| MEDIA_TRENDING_MV : "materialized in"
    REVIEWS }o--|| USERS : "UNIQUE(user_id, media_id)"
```

---

## 12. Sequence Diagram — User Registration Flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as CLI REPL
    participant AuthMenu as auth_menu
    participant UserSvc as UserService
    participant UserRepo as UserRepository
    participant DB as SQLite

    U->>CLI: register
    CLI->>AuthMenu: handle_register(services)
    AuthMenu->>U: prompt username
    U-->>AuthMenu: "alice"
    AuthMenu->>U: prompt password
    U-->>AuthMenu: "secret123"

    AuthMenu->>UserSvc: register("alice", "secret123")
    UserSvc->>UserSvc: _validate_credentials()
    UserSvc->>UserSvc: hash_password("secret123")
    UserSvc->>UserRepo: create(user_dict)
    UserRepo->>DB: INSERT INTO users(...)
    DB-->>UserRepo: row
    UserRepo-->>UserSvc: user_dict

    UserSvc->>UserRepo: delete_session(pid)
    UserSvc->>UserRepo: create_session(session_dict)
    UserRepo->>DB: INSERT INTO sessions(...)
    DB-->>UserRepo: session

    UserSvc->>UserSvc: set in-memory state (is_authenticated=True)
    UserSvc-->>AuthMenu: user_dict
    AuthMenu->>CLI: print success message
    CLI->>CLI: Start NotificationPoller
```

---

## 13. Sequence Diagram — Create Review Flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as CLI REPL
    participant ReviewMenu as review_menu
    participant ReviewSvc as ReviewService
    participant ReviewFactory as ReviewFactory
    participant MediaRepo as MediaRepository
    participant ReviewRepo as ReviewRepository
    participant DB as SQLite

    U->>CLI: review add
    CLI->>ReviewMenu: handle_review_add(services)

    Note over ReviewMenu: @require_auth check

    ReviewMenu->>U: prompt media_id
    U-->>ReviewMenu: "abc-123"
    ReviewMenu->>U: prompt rating (1-5)
    U-->>ReviewMenu: 4
    ReviewMenu->>U: prompt vote (like/dislike)
    U-->>ReviewMenu: "like"
    ReviewMenu->>U: prompt body
    U-->>ReviewMenu: "Great movie!"

    ReviewMenu->>ReviewSvc: create_review(user_id, "abc-123", 4, "like", "Great movie!")
    ReviewSvc->>MediaRepo: get_by_id("abc-123")
    MediaRepo->>DB: SELECT * FROM media WHERE id=?
    DB-->>MediaRepo: media_row
    MediaRepo-->>ReviewSvc: media_dict

    ReviewSvc->>ReviewFactory: create(user_id, media_id, 4, "like", "Great movie!")
    ReviewFactory->>ReviewFactory: validate inputs
    ReviewFactory-->>ReviewSvc: Review entity

    ReviewSvc->>ReviewRepo: create(review_dict)
    ReviewRepo->>DB: INSERT INTO reviews(...)
    DB-->>ReviewRepo: review_row

    Note over DB: trg_review_auto_subscribe fires
    Note over DB: trg_review_notify_subscribers fires
    Note over DB: trg_mv_review_insert fires

    ReviewRepo-->>ReviewSvc: result_dict
    ReviewSvc-->>ReviewMenu: result_dict
    ReviewMenu->>CLI: print success
```

---

## 14. Sequence Diagram — Bulk Import Flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as CLI REPL
    participant ImportMenu as bulk_import_menu
    participant ReviewSvc as ReviewService
    participant FileParser as file_parser
    participant MediaRepo as MediaRepository
    participant ReviewFactory as ReviewFactory
    participant ReviewRepo as ReviewRepository
    participant DB as SQLite

    U->>CLI: import reviews.csv
    CLI->>ImportMenu: handle_import(services, "reviews.csv")

    Note over ImportMenu: @require_auth check

    ImportMenu->>ReviewSvc: bulk_import(user_id, "reviews.csv")
    ReviewSvc->>FileParser: parse_review_file("reviews.csv")
    FileParser-->>ReviewSvc: list[row_dicts]

    loop For each row (async gather)
        ReviewSvc->>MediaRepo: get_by_title(row.media_title)
        MediaRepo->>DB: SELECT * FROM media WHERE title=?
        DB-->>MediaRepo: media_dict
        MediaRepo-->>ReviewSvc: media_dict

        ReviewSvc->>ReviewFactory: create(user_id, media_id, rating, vote, body)
        ReviewFactory-->>ReviewSvc: Review entity

        ReviewSvc->>ReviewRepo: create(review_dict)
        ReviewRepo->>DB: INSERT INTO reviews(...)
        DB-->>ReviewRepo: result

        Note over DB: Triggers fire per insert
    end

    ReviewSvc-->>ImportMenu: {success: N, failed: M, skipped: K}
    ImportMenu->>CLI: print summary
```

---

## 15. Sequence Diagram — Notification Polling Flow

```mermaid
sequenceDiagram
    participant Poller as NotificationPoller
    participant NotifRepo as NotificationRepository
    participant DB as SQLite
    participant CLI as CLI REPL

    Note over Poller: Started on user login

    loop Every poll_interval (5s default)
        Poller->>NotifRepo: count_unread(user_id)
        NotifRepo->>DB: SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0
        DB-->>NotifRepo: count
        NotifRepo-->>Poller: unread_count
        Poller->>Poller: self.unread_count = count
    end

    Note over CLI: On each REPL prompt
    CLI->>Poller: read poller.unread_count
    alt unread_count > 0
        CLI->>CLI: Display "🔔 N new notification(s)"
    end

    Note over Poller: Stopped on logout
```

---

## 16. Sequence Diagram — Get Recommendations Flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as CLI REPL
    participant RecMenu as recommendations_menu
    participant RecSvc as RecommendationService
    participant GenreSubRepo as GenreSubscriptionRepository
    participant ReviewRepo as ReviewRepository
    participant MediaRepo as MediaRepository (BaseRepository)
    participant DB as SQLite

    U->>CLI: recommend
    CLI->>RecMenu: handle_recommend(services)

    Note over RecMenu: @require_auth check

    RecMenu->>RecSvc: get_recommendations(user_id)

    RecSvc->>GenreSubRepo: get_by_user(user_id)
    GenreSubRepo->>DB: SELECT * FROM genre_subscriptions WHERE user_id=?
    DB-->>GenreSubRepo: subscription_rows
    GenreSubRepo-->>RecSvc: subscriptions list

    alt No subscriptions
        RecSvc-->>RecMenu: empty list
        RecMenu->>CLI: "Subscribe to genres first"
    else Has subscriptions
        RecSvc->>ReviewRepo: get_all(user_id=user_id, page_size=9999)
        ReviewRepo->>DB: SELECT * FROM reviews WHERE user_id=?
        DB-->>ReviewRepo: user_reviews
        ReviewRepo-->>RecSvc: reviewed media IDs

        RecSvc->>MediaRepo: _fetch_all("SELECT * FROM vw_genre_rankings WHERE genre IN (...)")
        MediaRepo->>DB: query vw_genre_rankings
        DB-->>MediaRepo: ranked_rows
        MediaRepo-->>RecSvc: ranked media

        RecSvc->>RecSvc: filter out already-reviewed
        RecSvc-->>RecMenu: recommendations list
        RecMenu->>CLI: display table
    end
```

---

## 17. Sequence Diagram — Export Reviews Flow

```mermaid
sequenceDiagram
    actor U as User
    participant CLI as CLI REPL
    participant ExportMenu as export_menu
    participant ExportSvc as ExportService
    participant ReviewRepo as ReviewRepository
    participant DB as SQLite
    participant FS as File System

    U->>CLI: export --format csv --output my_reviews.csv
    CLI->>ExportMenu: handle_export(services, format="csv", output="my_reviews.csv")

    Note over ExportMenu: @require_auth check

    ExportMenu->>ExportSvc: export_reviews(user_id, "csv", "my_reviews.csv")

    ExportSvc->>ExportSvc: validate format ("csv" ✓)
    ExportSvc->>ReviewRepo: get_by_user(user_id, page=1, page_size=99999)
    ReviewRepo->>DB: SELECT * FROM reviews WHERE user_id=?
    DB-->>ReviewRepo: all user reviews
    ReviewRepo-->>ExportSvc: reviews list

    alt format == "csv"
        ExportSvc->>FS: _write_csv(reviews, "my_reviews.csv")
    else format == "json"
        ExportSvc->>FS: _write_json(reviews, path)
    end

    ExportSvc-->>ExportMenu: {path, count, format}
    ExportMenu->>CLI: print "Exported N reviews to my_reviews.csv"
```

---

## 18. Activity Diagram — REPL Command Loop

```mermaid
flowchart TD
    A([Start Application]) --> B[Initialize DatabaseManager]
    B --> C[Create Schema: Tables, Triggers, Views, Indexes]
    C --> D[Wire Services via ServiceFactory]
    D --> E[Seed Media if Empty]
    E --> F[Cleanup Stale Sessions]
    F --> G[Print Welcome Message]

    G --> H{Read User Input}
    H -->|empty| H
    H -->|"exit" / "quit"| Z([Shutdown & Exit])

    H -->|command| I[Parse with argparse]
    I --> J{Command Type?}

    J -->|login / register| K[Auth Handler]
    J -->|logout| L[Logout + Stop Poller]
    J -->|review add| M[Review Add Handler]
    J -->|review list| N[Review List Handler]
    J -->|review show| O[Review Detail Handler]
    J -->|trending| P[Trending Handler]
    J -->|recommend| Q[Recommendation Handler]
    J -->|export| R[Export Handler]
    J -->|notifications| S[Notification Handler]
    J -->|subscribe / unsubscribe| T[Subscription Handler]
    J -->|import| U[Bulk Import Handler]
    J -->|profile| V[Profile Handler]
    J -->|menu / help| W[Show Menu]
    J -->|unknown| X[Print Error]

    K --> K1{Success?}
    K1 -->|yes| K2[Start NotificationPoller]
    K1 -->|no| K3[Print Error]
    K2 --> H
    K3 --> H

    L --> H
    M --> H
    N --> H
    O --> H
    P --> H
    Q --> H
    R --> H
    S --> H
    T --> H
    U --> H
    V --> H
    W --> H
    X --> H

    Z --> Z1[Stop Poller]
    Z1 --> Z2[Close Database]
    Z2 --> Z3([End])
```

---

## 19. Activity Diagram — Review Creation Validation

```mermaid
flowchart TD
    A([create_review called]) --> B{Media exists?}
    B -->|No| B1[Raise EntityNotFoundError]
    B1 --> Z([End - Error])

    B -->|Yes| C[Call ReviewFactory.create]
    C --> D{user_id empty?}
    D -->|Yes| E[Add error: user_id required]
    D -->|No| F{media_id empty?}
    F -->|Yes| G[Add error: media_id required]
    F -->|No| H{rating valid 1-5?}
    H -->|No| I[Add error: invalid rating]
    H -->|Yes| J{vote = like or dislike?}
    J -->|No| K[Add error: invalid vote]
    J -->|Yes| L{body non-empty?}
    L -->|No| M[Add error: body required]
    L -->|Yes| N{body length ≤ 2000?}
    N -->|No| O[Add error: body too long]
    N -->|Yes| P{Any errors?}

    E --> P
    G --> P
    I --> P
    K --> P
    M --> P
    O --> P

    P -->|Yes| Q[Raise ValidationError with all errors]
    Q --> Z

    P -->|No| R[Create Review entity]
    R --> S[Build review_dict]
    S --> T[Call review_repo.create]
    T --> U{Duplicate?}
    U -->|Yes __skipped__| V[Raise DuplicateEntityError]
    V --> Z
    U -->|No| W[Log action]
    W --> X[Return result dict]
    X --> Y([End - Success])
```

---

## 20. State Diagram — User Session Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Unauthenticated

    Unauthenticated --> Authenticating : login / register command
    Authenticating --> Authenticated : credentials valid
    Authenticating --> Unauthenticated : credentials invalid

    Authenticated --> Unauthenticated : logout command
    Authenticated --> Unauthenticated : SIGINT / exit

    state Authenticated {
        [*] --> SessionActive
        SessionActive --> PollerRunning : NotificationPoller.start()
        PollerRunning --> PollerRunning : poll every 5s
        PollerRunning --> SessionActive : poller error (recovers)
    }

    state Unauthenticated {
        [*] --> REPLWaiting
        REPLWaiting --> REPLWaiting : public commands (menu, help)
        REPLWaiting --> Blocked : auth-required command
        Blocked --> REPLWaiting : "Please sign in first"
    }
```

---

## 21. State Diagram — Notification Poller Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Idle : init

    Idle --> Running : start(user_id)
    Running --> Running : poll tick (count_unread)
    Running --> Idle : stop() / CancelledError
    Running --> Running : poll error (warning logged, continues)

    Idle --> [*] : app shutdown
    Running --> [*] : app shutdown

    state Running {
        [*] --> Sleeping
        Sleeping --> Polling : interval elapsed
        Polling --> Updating : query returns count
        Updating --> Sleeping : unread_count updated
        Polling --> Sleeping : error (logged)
    }
```

---

## 22. Component Diagram — System Architecture

```mermaid
graph LR
    subgraph User Interface
        CLI_REPL["CLI REPL<br/>(app.py)"]
        Menus["Menu Handlers<br/>(auth, review, export,<br/>notifications, ...)"]
        DisplayHelpers["Display Helpers<br/>(display.py, pagination.py,<br/>prompts.py)"]
    end

    subgraph Business Logic
        ReviewService
        MediaService
        UserService
        NotificationService
        RecommendationService
        ExportService
    end

    subgraph Factories
        ServiceFactory
        MediaFactory
        ReviewFactory
    end

    subgraph Data Access
        BaseRepository
        MediaRepo["MediaRepository"]
        ReviewRepo["ReviewRepository"]
        UserRepo["UserRepository"]
        NotifRepo["NotificationRepository"]
        GenreSubRepo["GenreSubscriptionRepository"]
    end

    subgraph Database
        DBManager["DatabaseManager"]
        SQLite["SQLite DB<br/>(WAL mode)"]
        Triggers["Triggers<br/>(auto-subscribe,<br/>notify, trending-mv)"]
        Views["Views<br/>(vw_trending,<br/>vw_genre_rankings)"]
    end

    subgraph Concurrency
        WorkerPool["WorkerPool<br/>(ThreadPoolExecutor)"]
        TaskRunner
        NotifPoller["NotificationPoller<br/>(asyncio Task)"]
    end

    subgraph Cross Cutting
        Decorators["@require_auth<br/>@log_action<br/>@validate_input<br/>@track_performance"]
        Settings["Settings (Singleton)"]
        Logger
        Hashing["Password Hashing<br/>(bcrypt)"]
    end

    CLI_REPL --> Menus
    Menus --> DisplayHelpers
    Menus --> Business Logic
    ServiceFactory --> Business Logic
    ServiceFactory --> Data Access
    Business Logic --> Data Access
    Data Access --> DBManager
    DBManager --> SQLite
    SQLite --- Triggers
    SQLite --- Views
    TaskRunner --> WorkerPool
    NotifPoller --> NotifRepo
    Decorators -.-> Menus
    Settings -.-> Business Logic
    Logger -.-> Business Logic
    Hashing -.-> UserService
```

---

## 23. Deployment Diagram

```mermaid
graph TB
    subgraph "Local Machine"
        subgraph "Python Process (asyncio event loop)"
            CLI["CLI REPL<br/>(Main Thread)"]
            AsyncLoop["asyncio Event Loop"]
            Poller["NotificationPoller<br/>(asyncio.Task)"]
            TP["ThreadPoolExecutor<br/>(4 worker threads)"]
        end

        subgraph "File System"
            DB["media_reviews.db<br/>(SQLite + WAL)"]
            Exports["exports/<br/>(JSON/CSV files)"]
            ImportFiles["import files<br/>(CSV/JSON)"]
            LogFile["app.log"]
        end

        CLI --> AsyncLoop
        AsyncLoop --> Poller
        AsyncLoop --> TP
        AsyncLoop -->|aiosqlite| DB
        CLI -->|export| Exports
        CLI -->|import| ImportFiles
        CLI -->|logging| LogFile
    end

    subgraph "Environment"
        ENV["Environment Variables<br/>MRS_DB_PATH<br/>MRS_THREAD_POOL_SIZE<br/>MRS_PAGE_SIZE<br/>MRS_POLL_INTERVAL"]
    end

    ENV -.->|Settings singleton| CLI
```

---

## Summary

| # | Diagram | Type | Scope |
|---|---------|------|-------|
| 1 | Domain Entities | Class | Entity hierarchy & relationships |
| 2 | Enums & Value Objects | Class | Domain primitives |
| 3 | Exception Hierarchy | Class | Error types |
| 4 | Repository Layer | Class | Interfaces + SQLite implementations |
| 5 | Service Layer | Class | Interfaces + business logic |
| 6 | Factories | Class | DI wiring + entity creation |
| 7 | Threading | Class | Worker pool, task runner, poller |
| 8 | Decorators | Class | Cross-cutting concerns |
| 9 | Shared Infrastructure | Class | Config, DB manager, constants |
| 10 | Package Diagram | Package | Layered architecture overview |
| 11 | ERD | ER | Database schema & relationships |
| 12 | Registration Flow | Sequence | User signup → session creation |
| 13 | Create Review Flow | Sequence | Review add → triggers fire |
| 14 | Bulk Import Flow | Sequence | File parse → concurrent inserts |
| 15 | Notification Polling | Sequence | Background polling cycle |
| 16 | Recommendations Flow | Sequence | Genre-based recommendation |
| 17 | Export Flow | Sequence | Reviews → JSON/CSV file |
| 18 | REPL Command Loop | Activity | Main application loop |
| 19 | Review Validation | Activity | Full validation pipeline |
| 20 | Session Lifecycle | State | Auth state transitions |
| 21 | Poller Lifecycle | State | Notification poller states |
| 22 | System Architecture | Component | Full component wiring |
| 23 | Deployment | Deployment | Runtime environment layout |
