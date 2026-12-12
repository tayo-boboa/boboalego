"""Coach session tokens and credential storage.

Replaces the old fixed ``bioglow_coach=coach`` cookie with an HMAC-signed,
expiring token, and adds coach-only rotation of the coach PIN and the team
code. The PIN override is stored as a PBKDF2 hash; the environment PIN remains
the default until a coach rotates it.
"""

from __future__ import annotations

import contextlib
import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from bioglow.api.auth import hash_secret, verify_secret
from bioglow.app_settings import APP_SETTINGS_DDL
from bioglow.config import Settings

TOKEN_VERSION = "v1"
# Sliding idle window: every coach request reissues the cookie.
COACH_TOKEN_TTL_SECONDS = 15 * 60
COACH_TOKEN_MAX_AGE = COACH_TOKEN_TTL_SECONDS

PIN_MIN_LENGTH = 6
PIN_MAX_LENGTH = 32
TEAM_CODE_MIN_LENGTH = 6
TEAM_CODE_MAX_LENGTH = 32

DEFAULT_PINS = frozenset({"coach-me", "change-me"})
PIN_HASH_KEY = "coach_pin_hash"
TOKEN_EPOCH_KEY = "coach_token_epoch"
TEAM_CODE_ROTATED_KEY = "team_code_rotated"

MAX_FAILURES = 5
FAILURE_WINDOW_SECONDS = 60

SECRET_BYTES = 32


class CoachAuthError(RuntimeError):
    """The coach credential store or token secret is unavailable."""


class CoachAuth:
    """Per-process coach token issuer plus its small settings store."""

    def __init__(self, db_path: Path, key_path: Path) -> None:
        self.db_path = Path(db_path)
        self.key_path = Path(key_path)
        self._lock = threading.Lock()
        self._secret: bytes | None = None
        self._failures: list[float] = []

    # --- settings store --------------------------------------------------

    def _read_settings(self) -> dict[str, str]:
        try:
            connection = sqlite3.connect(str(self.db_path), timeout=2.0)
            try:
                connection.execute("PRAGMA busy_timeout=2000")
                connection.executescript(APP_SETTINGS_DDL)
                rows = connection.execute(
                    "SELECT key, value FROM app_settings"
                ).fetchall()
            finally:
                connection.close()
        except sqlite3.Error as error:
            raise CoachAuthError(str(error)) from error
        return {str(row[0]): str(row[1]) for row in rows}

    def _write_setting(self, key: str, value: str) -> None:
        try:
            connection = sqlite3.connect(str(self.db_path), timeout=2.0)
            try:
                connection.execute("PRAGMA busy_timeout=2000")
                connection.executescript(APP_SETTINGS_DDL)
                with connection:
                    connection.execute(
                        "INSERT INTO app_settings (key, value, updated_at) "
                        "VALUES (?, ?, ?) "
                        "ON CONFLICT(key) DO UPDATE SET "
                        "value=excluded.value, updated_at=excluded.updated_at",
                        (key, value, time.strftime("%Y-%m-%dT%H:%M:%S+00:00")),
                    )
            finally:
                connection.close()
        except sqlite3.Error as error:
            raise CoachAuthError(str(error)) from error

    # --- secret ----------------------------------------------------------

    def secret(self) -> bytes:
        """Return the local signing key, creating it once with mode 0600."""
        with self._lock:
            if self._secret is not None:
                return self._secret
            try:
                data = self.key_path.read_bytes()
            except FileNotFoundError:
                data = b""
            except OSError as error:
                raise CoachAuthError(str(error)) from error
            if len(data) < SECRET_BYTES:
                data = secrets.token_bytes(SECRET_BYTES)
                try:
                    self.key_path.parent.mkdir(
                        parents=True, exist_ok=True
                    )
                    temp = self.key_path.with_name(
                        self.key_path.name + ".tmp"
                    )
                    temp.write_bytes(data)
                    with contextlib.suppress(OSError):
                        os.chmod(temp, 0o600)
                    os.replace(temp, self.key_path)
                except OSError as error:
                    raise CoachAuthError(str(error)) from error
            self._secret = data
            return data

    # --- epoch, PIN hash, team-code flag --------------------------------

    def epoch(self) -> int:
        try:
            value = self._read_settings().get(TOKEN_EPOCH_KEY, "0")
            return int(value)
        except (CoachAuthError, ValueError):
            return 0

    def bump_epoch(self) -> int:
        next_epoch = self.epoch() + 1
        self._write_setting(TOKEN_EPOCH_KEY, str(next_epoch))
        return next_epoch

    def pin_hash(self) -> str | None:
        try:
            return self._read_settings().get(PIN_HASH_KEY) or None
        except CoachAuthError:
            return None

    def set_pin_hash(self, encoded: str) -> None:
        self._write_setting(PIN_HASH_KEY, encoded)

    def team_code_rotated(self) -> bool:
        try:
            return self._read_settings().get(TEAM_CODE_ROTATED_KEY) == "1"
        except CoachAuthError:
            return False

    def mark_team_code_rotated(self) -> None:
        self._write_setting(TEAM_CODE_ROTATED_KEY, "1")

    # --- tokens ----------------------------------------------------------

    def issue_token(self, *, now: float | None = None) -> str:
        issued = int(time.time() if now is None else now)
        payload = ".".join(
            (
                TOKEN_VERSION,
                str(self.epoch()),
                str(issued + COACH_TOKEN_TTL_SECONDS),
                secrets.token_urlsafe(12),
            )
        )
        signature = hmac.new(
            self.secret(), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return f"{payload}.{signature}"

    def verify_token(self, token: str | None) -> bool:
        if not token:
            return False
        parts = token.split(".")
        if len(parts) != 5:
            return False
        version, epoch, expires, _nonce, signature = parts
        if version != TOKEN_VERSION:
            return False
        try:
            expires_at = int(expires)
            token_epoch = int(epoch)
        except ValueError:
            return False
        if expires_at <= int(time.time()):
            return False
        try:
            if token_epoch != self.epoch():
                return False
            expected = hmac.new(
                self.secret(),
                ".".join(parts[:4]).encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
        except CoachAuthError:
            return False
        return hmac.compare_digest(signature, expected)

    # --- login throttle --------------------------------------------------

    def locked_for(self) -> int:
        now = time.time()
        with self._lock:
            self._failures = [
                stamp
                for stamp in self._failures
                if now - stamp < FAILURE_WINDOW_SECONDS
            ]
            if len(self._failures) < MAX_FAILURES:
                return 0
            return max(
                1,
                int(self._failures[0] + FAILURE_WINDOW_SECONDS - now) + 1,
            )

    def record_failure(self) -> None:
        with self._lock:
            self._failures.append(time.time())

    def reset_failures(self) -> None:
        with self._lock:
            self._failures.clear()


def verify_coach_pin(settings: Settings, auth: CoachAuth, pin: str) -> bool:
    """Check a coach PIN against the stored hash, else the env default."""
    try:
        encoded = auth.pin_hash()
    except CoachAuthError:
        return False
    if encoded:
        return verify_secret(pin, encoded)
    return hmac.compare_digest(pin, settings.coach_pin)


def credential_state(settings: Settings, auth: CoachAuth) -> dict[str, object]:
    """Public, secret-free view of the coach credentials."""
    try:
        has_override = auth.pin_hash() is not None
    except CoachAuthError:
        has_override = False
    return {
        "coach_pin_source": "coach" if has_override else "env",
        "team_code_source": (
            "coach" if auth.team_code_rotated() else "env"
        ),
        "uses_default_pin": (
            not has_override and settings.coach_pin in DEFAULT_PINS
        ),
        "token_ttl_seconds": COACH_TOKEN_TTL_SECONDS,
    }


def validate_coach_pin(pin: str, *, current: str | None) -> str:
    if pin != pin.strip():
        raise ValueError("The PIN cannot start or end with a space.")
    if not PIN_MIN_LENGTH <= len(pin) <= PIN_MAX_LENGTH:
        raise ValueError(
            f"The PIN must be {PIN_MIN_LENGTH}-{PIN_MAX_LENGTH} characters."
        )
    if current is not None and pin == current:
        raise ValueError("Choose a PIN that is different from the current one.")
    return pin


def validate_team_code(code: str, *, current: str | None) -> str:
    code = code.strip()
    if any(character.isspace() for character in code):
        raise ValueError("The team code cannot contain spaces.")
    if not TEAM_CODE_MIN_LENGTH <= len(code) <= TEAM_CODE_MAX_LENGTH:
        raise ValueError(
            "The team code must be "
            f"{TEAM_CODE_MIN_LENGTH}-{TEAM_CODE_MAX_LENGTH} characters."
        )
    if current is not None and code == current:
        raise ValueError("Choose a code that is different from the current one.")
    return code


def hash_new_pin(pin: str) -> str:
    return hash_secret(pin)
