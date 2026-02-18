# Plan: Switch to Pure Password-Based Login (Remove Session/PID Layer)

## Current State

Authentication currently has **two layers**:

1. **Password layer** (keep) — bcrypt hash on register, bcrypt verify on login  
2. **Session/PID layer** (remove) — `sessions` table, `os.getpid()`, stale-PID cleanup  

The session/PID layer writes a row to the `sessions` table on every login with the OS process ID, and deletes it on logout. On startup, it scans for sessions whose PIDs are no longer alive and removes them. **However**, no part of the app actually reads from the `sessions` table to restore auth state — authentication is purely tracked via in-memory variables (`is_authenticated`, `current_user_id`, etc.) on `UserService`.

## Goal

Remove the entire session/PID mechanism so that login is purely:  
1. User types `login` → enters username + password  
2. `UserService.login()` checks bcrypt hash → sets in-memory state  
3. Logout just clears the in-memory state  

No database table, no PID tracking, no stale-session cleanup.

---

## Files to Change

### Layer 1 — Database Schema

| File | Change |
|------|--------|
| `src/repositories/sqlite/schema.py` | Remove the `sessions` table DDL, remove `idx_sessions_pid` and `idx_sessions_user` indexes |

### Layer 2 — Repository Interface

| File | Change |
|------|--------|
| `src/domain/interfaces/repositories.py` | Remove 4 session methods from `IUserRepository`: `create_session`, `get_session_by_pid`, `delete_session`, `cleanup_stale_pids` |

### Layer 3 — Repository Implementation

| File | Change |
|------|--------|
| `src/repositories/sqlite/user_repository.py` | Remove implementations of `create_session`, `get_session_by_pid`, `delete_session`, `cleanup_stale_pids` |

### Layer 4 — Service

| File | Change |
|------|--------|
| `src/services/user_service.py` | Remove `_create_session()` private method, remove `cleanup_stale_sessions()` method, remove `session_id` attribute. Simplify `login()` to just set in-memory state after bcrypt verify. Simplify `logout()` to just clear in-memory state (no DB call). Remove `import os`. |
| `src/domain/interfaces/services.py` | Update `IUserService.logout` docstring to remove mention of PID/sessions |

### Layer 5 — CLI App (startup + REPL)

| File | Change |
|------|--------|
| `src/cli/app.py` | Remove `await user_svc.cleanup_stale_sessions()` call from `run()`. Everything else stays the same — `user_svc.is_authenticated` and `user_svc.current_user_id` already work purely in-memory. |

### Layer 6 — Tests

| File | Change |
|------|--------|
| `tests/unit/services/test_user_service.py` | Remove `user_repo.delete_session` / `create_session` mock setups from `TestRegister` and `TestLogin`. Remove `service.session_id = "s1"` from `TestLogout`. Remove `delete_session.assert_not_called` check. |
| `tests/integration/test_sqlite_repos.py` | Remove `test_session_lifecycle` and `test_cleanup_stale_pids` test cases |

---

## Detailed Change Specifications

### 1. `src/repositories/sqlite/schema.py`

**Remove** from `_TABLES_SQL`:
```sql
CREATE TABLE IF NOT EXISTS sessions (
    session_id  TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    pid         INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
```

**Remove** from `_INDEXES_SQL`:
```sql
CREATE INDEX IF NOT EXISTS idx_sessions_pid      ON sessions(pid);
CREATE INDEX IF NOT EXISTS idx_sessions_user     ON sessions(user_id);
```

### 2. `src/domain/interfaces/repositories.py`

**Remove** from `IUserRepository` these 4 abstract methods:
- `create_session(self, session: dict[str, Any]) -> dict[str, Any]`
- `get_session_by_pid(self, pid: int) -> dict[str, Any] | None`
- `delete_session(self, pid: int) -> None`
- `cleanup_stale_pids(self, active_pids: list[int]) -> int`

Update the class docstring from "Interface for user persistence and session management" to "Interface for user persistence".

### 3. `src/repositories/sqlite/user_repository.py`

**Remove** these 4 methods:
- `create_session(...)`
- `get_session_by_pid(...)`
- `delete_session(...)`
- `cleanup_stale_pids(...)`

Update class docstring from "Async SQLite user repository with PID-based session management" to "Async SQLite user repository".

### 4. `src/services/user_service.py`

**Remove:**
- `import os` at the top
- `self.session_id: str | None = None` from `__init__`
- Entire `_create_session()` method
- Entire `cleanup_stale_sessions()` method

**Modify `register()`:**
```python
async def register(self, username: str, password: str) -> dict[str, Any]:
    self._validate_credentials(username, password)
    now = datetime.now(timezone.utc).isoformat()
    user = {
        "id": str(uuid.uuid4()),
        "username": username,
        "password_hash": hash_password(password),
        "created_at": now,
        "last_login": now,
    }
    created = await self._user_repo.create(user)

    # Auto-login: set in-memory state
    self.current_user_id = created["id"]
    self.current_username = username
    self.is_authenticated = True

    self._log_action("register", username=username)
    return created
```

**Modify `login()`:**
```python
async def login(self, username: str, password: str) -> dict[str, Any]:
    user = await self._user_repo.get_by_username(username)
    if user is None:
        raise AuthenticationError("Invalid username or password.")
    if not verify_password(password, user["password_hash"]):
        raise AuthenticationError("Invalid username or password.")

    now = datetime.now(timezone.utc).isoformat()
    await self._user_repo.update_last_login(user["id"], now)

    # Set in-memory auth state
    self.current_user_id = user["id"]
    self.current_username = username
    self.is_authenticated = True

    self._log_action("login", username=username)
    return user
```

**Modify `logout()`:**
```python
async def logout(self) -> None:
    if not self.is_authenticated:
        return
    self._log_action("logout", username=self.current_username)
    self.current_user_id = None
    self.current_username = None
    self.is_authenticated = False
```

### 5. `src/cli/app.py`

**Remove** this line from `run()`:
```python
await user_svc.cleanup_stale_sessions()
```

### 6. `tests/unit/services/test_user_service.py`

**Remove** from `test_register_success`:
```python
user_repo.delete_session.return_value = None
user_repo.create_session.return_value = {"session_id": "s1"}
```

**Remove** from `test_login_success`:
```python
user_repo.delete_session.return_value = None
user_repo.create_session.return_value = {"session_id": "s1"}
```

**Remove** from `test_logout_clears_state`:
```python
service.session_id = "s1"
user_repo.delete_session.return_value = None
```

**Remove** `test_logout_when_not_authenticated` assertion:
```python
user_repo.delete_session.assert_not_called()
```

### 7. `tests/integration/test_sqlite_repos.py`

**Remove** entire `test_session_lifecycle` and `test_cleanup_stale_pids` test methods.

---

## What Stays the Same (No Changes Needed)

| Component | Why |
|-----------|-----|
| `src/shared/hashing.py` | bcrypt hash/verify — core of password auth, stays as-is |
| `src/cli/menus/auth_menu.py` | Already uses `user_svc.login(username, password)` — no session references |
| All other menu handlers | Already check `user_svc.is_authenticated` (in-memory bool) — no session references |
| `@require_auth` decorator | Checks `obj.session` attribute — this decorator is not currently used by the CLI menus (they check `user_svc.is_authenticated` inline). No change needed. |
| `NotificationPoller` | Uses `user_svc.current_user_id` — no session references |
| `src/domain/entities/user.py` | No session fields — stays as-is |

---

## Migration Safety

- **No data loss**: The `sessions` table holds only transient PID data, not user data  
- **Backwards compatible**: If the DB already has a `sessions` table, it simply won't be used anymore. Can optionally `DROP TABLE IF EXISTS sessions` in a migration, but it's harmless to leave.  
- **All auth-protected commands continue to work**: They all gate on `user_svc.is_authenticated` which is set by the simplified `login()`/`register()`  

## Task Order

1. Schema (remove table + indexes)  
2. Interface (remove 4 abstract methods)  
3. Repository impl (remove 4 methods)  
4. Service (simplify login/register/logout, remove session helpers)  
5. CLI app (remove stale session cleanup call)  
6. Tests (remove session-related mocks and test cases)  
7. Run full test suite to verify  
