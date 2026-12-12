"""Coach-owned assistance capture settings.

Implements ADR-0021. Environment values are defaults; ``app_settings`` rows in
the always-open auth database override them per field in both directions.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from bioglow.config import Settings

logger = logging.getLogger(__name__)

CONTENT_MODES = frozenset({"none", "redacted"})
ENABLED_KEY = "assistance_trace_enabled"
CONTENT_KEY = "assistance_trace_content"

APP_SETTINGS_DDL = """
CREATE TABLE IF NOT EXISTS app_settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""

Source = Literal["env", "coach"]


class AppSettingsError(RuntimeError):
    """The coach settings store could not be read or written."""


@dataclass(frozen=True)
class CaptureState:
    enabled: bool
    content_mode: str
    enabled_source: Source
    content_source: Source
    settings_ok: bool


def _valid_content(value: str) -> bool:
    return value in CONTENT_MODES


def _valid_enabled(value: str) -> bool:
    return value in {"on", "off"}


class AppSettingsStore:
    """Small typed wrapper over the ``app_settings`` table."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.db_path), timeout=2.0)
        connection.execute("PRAGMA busy_timeout=2000")
        return connection

    def read(self) -> dict[str, str]:
        try:
            connection = self._connect()
            try:
                connection.executescript(APP_SETTINGS_DDL)
                rows = connection.execute(
                    "SELECT key, value FROM app_settings"
                ).fetchall()
            finally:
                connection.close()
        except sqlite3.Error as error:
            raise AppSettingsError(str(error)) from error
        return {str(row[0]): str(row[1]) for row in rows}

    def write(self, values: dict[str, str]) -> None:
        if not values:
            return
        now = datetime.now(UTC).isoformat(timespec="seconds")
        try:
            connection = self._connect()
            try:
                connection.executescript(APP_SETTINGS_DDL)
                with connection:
                    for key, value in values.items():
                        connection.execute(
                            "INSERT INTO app_settings (key, value, updated_at) "
                            "VALUES (?, ?, ?) "
                            "ON CONFLICT(key) DO UPDATE SET "
                            "value=excluded.value, "
                            "updated_at=excluded.updated_at",
                            (key, value, now),
                        )
            finally:
                connection.close()
        except sqlite3.Error as error:
            raise AppSettingsError(str(error)) from error

    def clear(self) -> None:
        try:
            connection = self._connect()
            try:
                connection.executescript(APP_SETTINGS_DDL)
                with connection:
                    connection.execute(
                        "DELETE FROM app_settings WHERE key IN (?, ?)",
                        (ENABLED_KEY, CONTENT_KEY),
                    )
            finally:
                connection.close()
        except sqlite3.Error as error:
            raise AppSettingsError(str(error)) from error


def env_capture_defaults(settings: Settings) -> tuple[bool, str, bool]:
    """Resolve the environment defaults; return ``(enabled, content, ok)``."""
    content = settings.assistance_trace_content.strip().lower() or "none"
    ok = True
    if not _valid_content(content):
        logger.warning(
            "invalid BIOGLOW_ASSISTANCE_TRACE_CONTENT %r; using none",
            settings.assistance_trace_content,
        )
        content = "none"
        ok = False
    return settings.assistance_trace, content, ok


def resolve_capture(
    settings: Settings,
    overrides: dict[str, str] | None,
    *,
    overrides_ok: bool = True,
) -> CaptureState:
    """Resolve each field independently and report its source."""
    env_enabled, env_content, env_ok = env_capture_defaults(settings)
    enabled = env_enabled
    content = env_content
    enabled_source: Source = "env"
    content_source: Source = "env"
    settings_ok = env_ok and overrides_ok

    data = overrides or {}
    raw_enabled = data.get(ENABLED_KEY)
    if raw_enabled is not None:
        if _valid_enabled(raw_enabled):
            enabled = raw_enabled == "on"
            enabled_source = "coach"
        else:
            settings_ok = False
    raw_content = data.get(CONTENT_KEY)
    if raw_content is not None:
        if _valid_content(raw_content):
            content = raw_content
            content_source = "coach"
        else:
            settings_ok = False

    return CaptureState(
        enabled=enabled,
        content_mode=content,
        enabled_source=enabled_source,
        content_source=content_source,
        settings_ok=settings_ok,
    )


def read_capture_state(settings: Settings) -> CaptureState:
    """Read coach overrides and resolve them, degrading safely."""
    store = AppSettingsStore(settings.db_path)
    try:
        overrides = store.read()
    except AppSettingsError:
        logger.warning("coach capture settings are unreadable; using env")
        return resolve_capture(settings, None, overrides_ok=False)
    return resolve_capture(settings, overrides)


def apply_capture_state(
    runtime: object, state: CaptureState
) -> None:
    """Apply a resolved state to the running capture runtime."""
    configure = getattr(runtime, "configure", None)
    if configure is None:
        return
    configure(
        enabled=state.enabled, content_mode=state.content_mode
    )
