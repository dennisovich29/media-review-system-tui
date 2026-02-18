"""Auth screens — Login and Register modal dialogs."""

from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from src.domain.exceptions import (
    AuthenticationError,
    DuplicateEntityError,
    ValidationError,
)


# ── Login ───────────────────────────────────────────────


class LoginScreen(ModalScreen[bool]):
    """Modal dialog for user login."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-dialog"):
            yield Static("🔑 Login", classes="dialog-title")
            yield Input(placeholder="Username", id="login-username", classes="dialog-input")
            yield Input(
                placeholder="Password",
                password=True,
                id="login-password",
                classes="dialog-input",
            )
            with Horizontal(classes="action-bar"):
                yield Button("Login", variant="primary", id="btn-login")
                yield Button("Cancel", variant="default", id="btn-cancel-login")

    def on_mount(self) -> None:
        self.query_one("#login-username", Input).focus()

    @on(Button.Pressed, "#btn-login")
    @work(exclusive=True)
    async def handle_login(self) -> None:
        username = self.query_one("#login-username", Input).value.strip()
        password = self.query_one("#login-password", Input).value

        if not username or not password:
            self.app.notify("Please fill in both fields.", severity="warning")
            return

        user_svc = self.app.services.get("user")  # type: ignore[attr-defined]
        if not user_svc:
            self.app.notify("Services not ready.", severity="error")
            return

        try:
            user = await user_svc.login(username, password)

            # Update app reactive state
            self.app.is_authenticated = True  # type: ignore[attr-defined]
            self.app.current_username = user["username"]  # type: ignore[attr-defined]

            # Start notification poller
            poller = self.app.services.get("poller")  # type: ignore[attr-defined]
            if poller:
                poller.start(user_svc.current_user_id)

            self.app.notify(f"Welcome back, {user['username']}!", severity="information")
            self.dismiss(True)
        except AuthenticationError as exc:
            self.app.notify(str(exc), severity="error")
        except Exception as exc:
            self.app.notify(f"Login failed: {exc}", severity="error")

    @on(Button.Pressed, "#btn-cancel-login")
    def cancel_login(self) -> None:
        self.dismiss(False)

    def action_cancel(self) -> None:
        self.dismiss(False)

    @on(Input.Submitted, "#login-password")
    def submit_on_enter(self) -> None:
        """Allow pressing Enter in password field to submit."""
        self.handle_login()


# ── Register ────────────────────────────────────────────


class RegisterScreen(ModalScreen[bool]):
    """Modal dialog for new user registration."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-dialog"):
            yield Static("📝 Register", classes="dialog-title")
            yield Input(placeholder="Username", id="reg-username", classes="dialog-input")
            yield Input(
                placeholder="Password",
                password=True,
                id="reg-password",
                classes="dialog-input",
            )
            yield Input(
                placeholder="Confirm password",
                password=True,
                id="reg-confirm",
                classes="dialog-input",
            )
            with Horizontal(classes="action-bar"):
                yield Button("Register", variant="success", id="btn-register")
                yield Button("Cancel", variant="default", id="btn-cancel-register")

    def on_mount(self) -> None:
        self.query_one("#reg-username", Input).focus()

    @on(Button.Pressed, "#btn-register")
    @work(exclusive=True)
    async def handle_register(self) -> None:
        username = self.query_one("#reg-username", Input).value.strip()
        password = self.query_one("#reg-password", Input).value
        confirm = self.query_one("#reg-confirm", Input).value

        if not username or not password:
            self.app.notify("Please fill in all fields.", severity="warning")
            return

        if password != confirm:
            self.app.notify("Passwords do not match.", severity="error")
            return

        user_svc = self.app.services.get("user")  # type: ignore[attr-defined]
        if not user_svc:
            self.app.notify("Services not ready.", severity="error")
            return

        try:
            user = await user_svc.register(username, password)

            # Update app reactive state
            self.app.is_authenticated = True  # type: ignore[attr-defined]
            self.app.current_username = user["username"]  # type: ignore[attr-defined]

            # Start notification poller
            poller = self.app.services.get("poller")  # type: ignore[attr-defined]
            if poller:
                poller.start(user_svc.current_user_id)

            self.app.notify(
                f"Account created! Welcome, {user['username']}!",
                severity="information",
            )
            self.dismiss(True)
        except (ValidationError, DuplicateEntityError) as exc:
            self.app.notify(str(exc), severity="error")
        except Exception as exc:
            self.app.notify(f"Registration failed: {exc}", severity="error")

    @on(Button.Pressed, "#btn-cancel-register")
    def cancel_register(self) -> None:
        self.dismiss(False)

    def action_cancel(self) -> None:
        self.dismiss(False)

    @on(Input.Submitted, "#reg-confirm")
    def submit_on_enter(self) -> None:
        """Allow pressing Enter in confirm field to submit."""
        self.handle_register()
