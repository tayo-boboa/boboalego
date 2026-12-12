"""Local-first assistance run capture.

Implements ADR-0019 (record and redaction) and ADR-0020 (seam, writer, and
failure behavior). Capture never raises into a route, never calls a model, and
starts only when the coach switch is on.
"""

from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import logging
import os
import queue
import re
import sqlite3
import subprocess
import threading
import time
import unicodedata
import uuid
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any, Literal

from bioglow.assistance_registry import (
    REGISTRY_SCHEMA_VERSION,
    HarnessEntry,
    canonical_json,
    entry_for,
    identity,
    sha256_hex,
)
from bioglow.assistant_safety import EMAIL_PATTERN, URL_PATTERN
from bioglow.config import Settings
from bioglow.safety_log import event_db_path, record_event, severity_for

logger = logging.getLogger(__name__)

APP_VERSION = "0.1.0"
TRACE_SCHEMA_VERSION = 1
CONTENT_MODES = frozenset({"none", "redacted"})
QUEUE_MAXSIZE = 1024
BATCH_SIZE = 100
QUEUE_TIMEOUT_SECONDS = 0.25
SHUTDOWN_SECONDS = 2.0
_SENTINEL = object()

TRACE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS assistance_runs (
  run_id TEXT PRIMARY KEY,
  created_at_ms INTEGER NOT NULL,
  harness_id TEXT NOT NULL,
  harness_phase TEXT NOT NULL,
  harness_version TEXT NOT NULL,
  registry_schema_version INTEGER NOT NULL,
  trace_schema_version INTEGER NOT NULL,
  code_revision TEXT NOT NULL,
  content_version TEXT NOT NULL,
  app_version TEXT NOT NULL,
  route TEXT NOT NULL,
  http_method TEXT NOT NULL,
  status TEXT NOT NULL,
  generation_mode TEXT NOT NULL,
  content_mode TEXT NOT NULL,
  intent TEXT,
  intent_source TEXT,
  audience TEXT,
  age_mode TEXT,
  hint_level INTEGER,
  modality TEXT,
  conversation_id TEXT NOT NULL,
  team_key TEXT NOT NULL,
  member_key TEXT,
  session_key TEXT NOT NULL,
  provider TEXT,
  model TEXT,
  fallback_used INTEGER,
  fallback_reason TEXT,
  safety_category TEXT,
  error_class TEXT,
  latency_ms INTEGER NOT NULL,
  deterministic_ms INTEGER,
  model_ms INTEGER,
  input_length INTEGER NOT NULL,
  output_length INTEGER NOT NULL,
  input_hash TEXT NOT NULL,
  output_hash TEXT NOT NULL,
  confidence REAL,
  candidate_count INTEGER,
  plan_id TEXT,
  plan_version INTEGER,
  review_state TEXT,
  manifest_json TEXT NOT NULL,
  attempts_json TEXT NOT NULL,
  citations_json TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  policy_overrides_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS run_content (
  run_id TEXT PRIMARY KEY
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  created_at_ms INTEGER NOT NULL,
  input_redacted TEXT,
  output_redacted TEXT,
  redactions_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assistance_feedback (
  run_id TEXT NOT NULL
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  source TEXT NOT NULL,
  value INTEGER NOT NULL,
  note TEXT,
  created_at_ms INTEGER NOT NULL,
  PRIMARY KEY (run_id, source)
);

CREATE TABLE IF NOT EXISTS run_reviews (
  run_id TEXT NOT NULL
    REFERENCES assistance_runs(run_id) ON DELETE CASCADE,
  reviewer_kind TEXT NOT NULL,
  rubric_version INTEGER NOT NULL,
  accuracy INTEGER,
  relevancy INTEGER,
  reason TEXT,
  note TEXT,
  judge_model TEXT,
  judge_manifest TEXT,
  created_at_ms INTEGER NOT NULL,
  updated_at_ms INTEGER NOT NULL,
  PRIMARY KEY (run_id, reviewer_kind)
);

CREATE INDEX IF NOT EXISTS idx_assistance_runs_created
  ON assistance_runs(created_at_ms);
CREATE INDEX IF NOT EXISTS idx_assistance_runs_harness
  ON assistance_runs(harness_id, harness_phase);
CREATE INDEX IF NOT EXISTS idx_assistance_runs_status
  ON assistance_runs(status);
CREATE INDEX IF NOT EXISTS idx_assistance_runs_conversation
  ON assistance_runs(conversation_id);
CREATE INDEX IF NOT EXISTS idx_assistance_runs_member
  ON assistance_runs(member_key);
CREATE INDEX IF NOT EXISTS idx_assistance_runs_plan
  ON assistance_runs(plan_id, plan_version);
"""

_POSTCODE_PATTERN = re.compile(
    r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.IGNORECASE
)
_PHONE_PATTERN = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_NAME_PHRASE_PATTERN = re.compile(
    r"\b(my name is|i am called|i'm called|call me)\s+"
    r"[A-Z][\w'-]*(?:\s+[A-Z][\w'-]*)?",
    re.IGNORECASE,
)
_TITLE_NAME_PATTERN = re.compile(
    r"\b(?:Mr|Mrs|Ms|Miss|Dr|Mx)\.?\s+[A-Z][\w'-]*",
    re.IGNORECASE,
)
_WHITESPACE = re.compile(r"\s+")


class _SchemaTooNew(RuntimeError):
    pass


def new_run_id() -> str:
    """Return a UUIDv7 string."""
    timestamp_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    rand_a = int.from_bytes(os.urandom(2), "big") & 0x0FFF
    rand_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
    value = (
        (timestamp_ms << 80)
        | (0x7 << 76)
        | (rand_a << 64)
        | (0b10 << 62)
        | rand_b
    )
    return str(uuid.UUID(int=value))


def new_conversation_id() -> str:
    return f"conv_{uuid.uuid4().hex}"


def normalized_text(text: str) -> str:
    return _WHITESPACE.sub(" ", unicodedata.normalize("NFC", text).strip())


def text_digest(text: str) -> str:
    return sha256_hex(normalized_text(text).encode("utf-8"))


@dataclass(frozen=True)
class RedactionResult:
    text: str
    counts: dict[str, int]


def redact_text(text: str, known_names: tuple[str, ...] = ()) -> RedactionResult:
    """Best-effort redaction for opted-in content (ADR-0019)."""
    counts: dict[str, int] = {}

    def _count(label: str, amount: int) -> None:
        if amount:
            counts[label] = counts.get(label, 0) + amount

    value = text
    value, amount = URL_PATTERN.subn("[link]", value)
    _count("link", amount)
    value, amount = EMAIL_PATTERN.subn("[email]", value)
    _count("email", amount)
    value, amount = _POSTCODE_PATTERN.subn("[postcode]", value)
    _count("postcode", amount)
    value, amount = _PHONE_PATTERN.subn("[phone]", value)
    _count("phone", amount)
    value, amount = _NAME_PHRASE_PATTERN.subn(
        lambda match: f"{match.group(1)} [name]", value
    )
    _count("name", amount)
    value, amount = _TITLE_NAME_PATTERN.subn("[name]", value)
    _count("name", amount)
    for name in known_names:
        cleaned = name.strip()
        if len(cleaned) < 2:
            continue
        pattern = re.compile(
            rf"\b{re.escape(cleaned)}\b", re.IGNORECASE
        )
        value, amount = pattern.subn("[name]", value)
        _count("name", amount)
    return RedactionResult(text=normalized_text(value), counts=counts)


@cache
def code_revision(root: str) -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    value = completed.stdout.strip()
    return value if completed.returncode == 0 and value else "unknown"


@cache
def content_version(data_dir: str) -> str:
    """Hash the startup static content manifest (ADR-0019)."""
    base = Path(data_dir)
    parts: dict[str, object] = {}
    packs = sorted((base / "packs").glob("*.json"))
    if packs:
        versions: dict[str, object] = {}
        for pack in packs:
            try:
                payload = json.loads(
                    pack.read_text(encoding="utf-8")
                )
            except (OSError, ValueError):
                versions[pack.name] = "unknown"
                continue
            versions[pack.name] = payload.get("content_version", "unknown")
        parts["packs"] = versions
    manifest = base / "manifest.json"
    if manifest.is_file():
        try:
            parts["manifest"] = sha256_hex(manifest.read_bytes())
        except OSError:
            parts["manifest"] = "unknown"
    ontology = base / "ontology"
    for name in (
        "book1-build-ontology.json",
        "book2-build-ontology.json",
        "game-families.json",
    ):
        path = ontology / name
        if path.is_file():
            try:
                parts[f"ontology/{name}"] = sha256_hex(path.read_bytes())
            except OSError:
                parts[f"ontology/{name}"] = "unknown"
    if not parts:
        return "unknown"
    return sha256_hex(canonical_json(parts).encode("utf-8"))


_LOW_CONFIDENCE_HARNESSES = frozenset({"ask", "project-recall"})
_FALLBACK_FLAGS = frozenset(
    {"provider_error", "timeout", "validation_failed"}
)


def _ensure_note_columns(connection: sqlite3.Connection) -> None:
    """Additive note columns for stores created before feedback notes."""
    for table in ("assistance_feedback", "run_reviews"):
        columns = {
            str(row[1])
            for row in connection.execute(f"PRAGMA table_info({table})")
        }
        if "note" not in columns:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN note TEXT")


def initial_review_state(
    entry: HarnessEntry,
    *,
    run_id: str,
    status: str,
    generation_mode: str,
    fallback_reason: str | None,
    confidence: float | None,
    citations: list[str] | tuple[str, ...],
) -> str:
    """Apply the ADR-0023 queue rules at insert time."""
    if status == "refused":
        return "none"
    if status == "error":
        return "queued"
    if fallback_reason in _FALLBACK_FLAGS:
        return "queued"
    if (
        confidence is not None
        and entry.harness_id in _LOW_CONFIDENCE_HARNESSES
        and confidence < 0.45
    ):
        return "queued"
    if generation_mode == "auto" and not citations:
        return "queued"
    # Deterministic ~10% control sample of otherwise unflagged answers.
    if status == "answered" and run_id and ord(run_id[-1]) % 10 == 0:
        return "queued"
    return "none"


def _override_snapshot() -> dict[str, str]:
    mapping = {
        "provider": "BIOGLOW_ASSISTANT_PROVIDER",
        "model": "BIOGLOW_ASSISTANT_MODEL",
        "groq_model": "BIOGLOW_GROQ_MODEL",
        "openrouter_model": "BIOGLOW_OPENROUTER_MODEL",
        "gemini_model": "BIOGLOW_GEMINI_MODEL",
        "openai_model": "BIOGLOW_OPENAI_MODEL",
    }
    snapshot: dict[str, str] = {}
    for key, env_name in mapping.items():
        value = os.environ.get(env_name)
        if value:
            snapshot[key] = value
    return snapshot


def _load_or_create_salt(path: Path) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        value = path.read_bytes()
        if len(value) == 32:
            return value
        logger.warning("trace salt was unreadable; rotating it")
    value = os.urandom(32)
    path.write_bytes(value)
    with contextlib.suppress(OSError):
        path.chmod(0o600)
    return value


def _classify_sqlite_error(error: BaseException) -> str:
    message = str(error).lower()
    if "disk" in message and "full" in message:
        return "disk_full"
    if "readonly" in message or "unable to open" in message or "permission" in message:
        return "permission"
    if "malformed" in message or "not a database" in message:
        return "corrupt"
    if "locked" in message or "busy" in message:
        return "busy"
    return "unknown"


def _classify_exception(error: BaseException) -> str:
    name = type(error).__name__.lower()
    if "timeout" in name:
        return "timeout"
    if isinstance(error, ValueError):
        return "validation"
    if isinstance(error, sqlite3.Error):
        return _classify_sqlite_error(error)
    return "internal"


@dataclass
class AssistanceRuntime:
    settings: Settings
    enabled: bool
    content_mode: str
    db_path: Path
    salt_path: Path
    _queue: queue.Queue[object] = field(
        default_factory=lambda: queue.Queue(maxsize=QUEUE_MAXSIZE)
    )
    _thread: threading.Thread | None = None
    _stop: threading.Event = field(default_factory=threading.Event)
    _ready: threading.Event = field(default_factory=threading.Event)
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _running: bool = False
    _healthy: bool = False
    _circuit_open: bool = False
    _last_error_class: str | None = None
    _salt: bytes | None = None
    _counters: dict[str, int] = field(
        default_factory=lambda: {
            "written": 0,
            "dropped": 0,
            "write_errors": 0,
            "redaction_errors": 0,
        }
    )
    _warned_drop: bool = False
    _registry_ok: bool = True
    _content_ok: bool = True

    @classmethod
    def from_settings(cls, settings: Settings) -> AssistanceRuntime:
        mode = settings.assistance_trace_content
        if mode not in CONTENT_MODES:
            mode = "none"
        return cls(
            settings=settings,
            enabled=settings.assistance_trace,
            content_mode=mode,
            db_path=settings.data_dir / "assistance-traces.sqlite3",
            salt_path=settings.data_dir / "trace-salt.bin",
        )

    @property
    def active(self) -> bool:
        return (
            self._running
            and self._healthy
            and not self._circuit_open
        )

    def start(self) -> bool:
        if not self.enabled:
            return False
        with self._lock:
            if self._running:
                return True
            if self._circuit_open:
                return False
            self._ready.clear()
            self._stop.clear()
            self._queue = queue.Queue(maxsize=QUEUE_MAXSIZE)
            try:
                self._salt = _load_or_create_salt(self.salt_path)
                self._registry_ok = all(
                    entry.full_version() for entry in _registry_entries()
                )
                self._content_ok = (
                    content_version(str(self.settings.data_dir)) != "unknown"
                )
            except Exception as error:  # noqa: BLE001 - never break startup
                self._open_circuit(_classify_exception(error))
                return False
            thread = threading.Thread(
                target=self._run_writer,
                name="assistance-trace-writer",
                daemon=True,
            )
            self._thread = thread
        thread.start()
        if not self._ready.wait(timeout=5.0) or not self._healthy:
            with self._lock:
                self._circuit_open = True
                self._running = False
            return False
        with self._lock:
            self._running = True
        return True

    def stop(self) -> None:
        with self._lock:
            thread = self._thread
            if thread is None:
                self._running = False
                return
            self._running = False
            self._stop.set()
        try:
            self._queue.put_nowait(_SENTINEL)
        except queue.Full:
            self._drain_inline()
        thread.join(timeout=SHUTDOWN_SECONDS)
        with self._lock:
            self._thread = None
            self._healthy = False

    def health(self) -> dict[str, object]:
        with self._lock:
            if not self.enabled:
                return {
                    "enabled": False,
                    "healthy": True,
                    "content_mode": self.content_mode,
                    "queued": 0,
                    "written": 0,
                    "dropped": 0,
                    "write_errors": 0,
                    "redaction_errors": 0,
                    "last_error_class": None,
                    "registry_ok": self._registry_ok,
                    "content_ok": self._content_ok,
                }
            return {
                "enabled": True,
                "healthy": bool(
                    self._healthy and not self._circuit_open
                ),
                "content_mode": self.content_mode,
                "queued": self._queue.qsize(),
                "written": self._counters["written"],
                "dropped": self._counters["dropped"],
                "write_errors": self._counters["write_errors"],
                "redaction_errors": self._counters["redaction_errors"],
                "last_error_class": self._last_error_class,
                "registry_ok": self._registry_ok,
                "content_ok": self._content_ok,
            }

    def configure(self, *, enabled: bool, content_mode: str) -> None:
        """Apply a coach setting at runtime (ADR-0021)."""
        if content_mode not in CONTENT_MODES:
            content_mode = "none"
        with self._lock:
            was_enabled = self.enabled
            self.content_mode = content_mode
        if enabled:
            with self._lock:
                self.enabled = True
                if not was_enabled:
                    # Off then on is the documented circuit reset.
                    self._circuit_open = False
            if not self._running:
                self.start()
        else:
            if self._running:
                self.stop()
            with self._lock:
                self.enabled = False

    def begin(
        self,
        *,
        principal: Any,
        harness_id: str,
        phase: str,
        route: str,
        method: str,
        input_text: str = "",
        conversation_id: str | None = None,
        audience: str | None = None,
        age_mode: str | None = None,
        hint_level: int | None = None,
        modality: str | None = None,
    ) -> AssistanceRun:
        return AssistanceRun(
            runtime=self,
            principal=principal,
            harness_id=harness_id,
            phase=phase,
            route=route,
            method=method,
            input_text=input_text,
            conversation_id=conversation_id,
            audience=audience,
            age_mode=age_mode,
            hint_level=hint_level,
            modality=modality,
        )

    def enqueue(self, record: dict[str, object]) -> bool:
        if not self.active:
            return False
        try:
            self._queue.put_nowait(record)
            return True
        except queue.Full:
            with self._lock:
                self._counters["dropped"] += 1
                warned = self._warned_drop
                self._warned_drop = True
            if not warned:
                logger.warning(
                    "assistance trace queue is full; dropping new records"
                )
            return False

    def sweep(self, retention_days: int) -> int:
        """Delete runs older than the retention window (ADR-0019)."""
        if retention_days <= 0:
            return 0
        if not self.db_path.exists():
            return 0
        cutoff_ms = int(
            (time.time() - retention_days * 86400) * 1000
        )
        try:
            connection = sqlite3.connect(
                str(self.db_path), timeout=2.0
            )
            try:
                connection.execute("PRAGMA busy_timeout=2000")
                connection.execute("PRAGMA foreign_keys=ON")
                cursor = connection.execute(
                    "DELETE FROM assistance_runs WHERE created_at_ms < ?",
                    (cutoff_ms,),
                )
                connection.commit()
                return cursor.rowcount or 0
            finally:
                connection.close()
        except sqlite3.Error as error:
            with self._lock:
                self._last_error_class = _classify_sqlite_error(error)
            logger.warning("assistance trace retention sweep failed")
            return 0

    def _feedback_connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self.db_path), timeout=1.0)
        connection.execute("PRAGMA busy_timeout=1000")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def set_feedback(
        self,
        *,
        run_id: str,
        source: str,
        value: int,
        session_key: str,
        member_key: str | None,
        note: str | None = None,
    ) -> str:
        """Upsert one vote; return ok, missing, foreign, unavailable, error.

        ``note=None`` leaves any stored note untouched; an empty string clears
        it. Notes are redacted by the caller before they reach this store.
        """
        if not self.active:
            return "unavailable"
        try:
            connection = self._feedback_connection()
            try:
                row = connection.execute(
                    "SELECT session_key, member_key FROM assistance_runs "
                    "WHERE run_id = ?",
                    (run_id,),
                ).fetchone()
                if row is None:
                    return "missing"
                if row[0] != session_key or row[1] != member_key:
                    return "foreign"
                connection.execute(
                    "INSERT INTO assistance_feedback "
                    "(run_id, source, value, note, created_at_ms) "
                    "VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(run_id, source) DO UPDATE SET "
                    "value=excluded.value, "
                    "note=COALESCE(excluded.note, note), "
                    "created_at_ms=excluded.created_at_ms",
                    (run_id, source, value, note, int(time.time() * 1000)),
                )
                if value == 0:
                    connection.execute(
                        "UPDATE assistance_runs SET review_state = 'queued' "
                        "WHERE run_id = ? AND "
                        "COALESCE(review_state, 'none') IN "
                        "('none', 'queued')",
                        (run_id,),
                    )
                connection.commit()
                return "ok"
            finally:
                connection.close()
        except sqlite3.Error:
            with self._lock:
                self._counters["write_errors"] += 1
                self._last_error_class = "busy"
            return "error"

    def feedback_note(self, *, run_id: str, source: str) -> str | None:
        """Return the stored note so the UI can echo the effective value."""
        if not self.active:
            return None
        try:
            connection = self._feedback_connection()
            try:
                row = connection.execute(
                    "SELECT note FROM assistance_feedback "
                    "WHERE run_id = ? AND source = ?",
                    (run_id, source),
                ).fetchone()
            finally:
                connection.close()
        except sqlite3.Error:
            return None
        return None if row is None else row[0]

    def clear_feedback(
        self,
        *,
        run_id: str,
        source: str,
        session_key: str,
        member_key: str | None,
    ) -> str:
        """Delete one vote; return ok, missing, foreign, unavailable, error."""
        if not self.active:
            return "unavailable"
        try:
            connection = self._feedback_connection()
            try:
                row = connection.execute(
                    "SELECT session_key, member_key FROM assistance_runs "
                    "WHERE run_id = ?",
                    (run_id,),
                ).fetchone()
                if row is None:
                    return "missing"
                if row[0] != session_key or row[1] != member_key:
                    return "foreign"
                connection.execute(
                    "DELETE FROM assistance_feedback "
                    "WHERE run_id = ? AND source = ?",
                    (run_id, source),
                )
                connection.commit()
                return "ok"
            finally:
                connection.close()
        except sqlite3.Error:
            with self._lock:
                self._counters["write_errors"] += 1
                self._last_error_class = "busy"
            return "error"

    def _open_circuit(self, error_class: str) -> None:
        with self._lock:
            self._circuit_open = True
            self._healthy = False
            self._running = False
            self._last_error_class = error_class
        logger.warning(
            "assistance trace capture stopped: %s", error_class
        )

    def _drain_inline(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                return

    def _run_writer(self) -> None:
        connection: sqlite3.Connection | None = None
        try:
            connection = sqlite3.connect(
                str(self.db_path), check_same_thread=True
            )
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=NORMAL")
            connection.execute("PRAGMA busy_timeout=1000")
            connection.execute("PRAGMA foreign_keys=ON")
            current = connection.execute(
                "PRAGMA user_version"
            ).fetchone()[0]
            if current > TRACE_SCHEMA_VERSION:
                raise _SchemaTooNew(
                    f"trace schema {current} is newer than supported"
                )
            # Additive tables are created idempotently, so an existing
            # store picks them up without a schema-version bump.
            connection.executescript(TRACE_SCHEMA_SQL)
            _ensure_note_columns(connection)
            if current < TRACE_SCHEMA_VERSION:
                connection.execute(
                    f"PRAGMA user_version={TRACE_SCHEMA_VERSION}"
                )
            connection.commit()
        except _SchemaTooNew:
            self._open_circuit("schema")
            self._ready.set()
            if connection is not None:
                connection.close()
            return
        except Exception as error:  # noqa: BLE001 - degrade, do not crash
            self._open_circuit(_classify_sqlite_error(error))
            self._ready.set()
            if connection is not None:
                connection.close()
            return

        with self._lock:
            self._healthy = True
        self._ready.set()

        draining = False
        while True:
            if not draining:
                try:
                    item = self._queue.get(timeout=QUEUE_TIMEOUT_SECONDS)
                except queue.Empty:
                    if self._stop.is_set():
                        break
                    continue
            else:
                try:
                    item = self._queue.get_nowait()
                except queue.Empty:
                    break

            batch: list[dict[str, object]] = []
            if item is _SENTINEL:
                draining = True
            else:
                batch.append(item)  # type: ignore[arg-type]

            while len(batch) < BATCH_SIZE:
                try:
                    following = self._queue.get_nowait()
                except queue.Empty:
                    break
                if following is _SENTINEL:
                    draining = True
                    break
                batch.append(following)  # type: ignore[arg-type]

            if batch:
                try:
                    for record in batch:
                        self._insert(connection, record)
                    connection.commit()
                    with self._lock:
                        self._counters["written"] += len(batch)
                except Exception as error:  # noqa: BLE001
                    with contextlib.suppress(sqlite3.Error):
                        connection.rollback()
                    error_class = _classify_sqlite_error(error)
                    with self._lock:
                        self._counters["write_errors"] += 1
                        self._last_error_class = error_class
                    if error_class in {
                        "disk_full",
                        "permission",
                        "corrupt",
                        "unknown",
                    }:
                        self._open_circuit(error_class)
                        break
                    if self._stop.is_set():
                        break
                    continue
            if draining:
                continue

        with contextlib.suppress(sqlite3.Error):
            connection.close()

    @staticmethod
    def _insert(
        connection: sqlite3.Connection, record: dict[str, object]
    ) -> None:
        run = record["run"]
        assert isinstance(run, dict)
        columns = ", ".join(run)
        placeholders = ", ".join("?" for _ in run)
        connection.execute(
            f"INSERT INTO assistance_runs ({columns}) VALUES ({placeholders})",
            tuple(run.values()),
        )
        content = record.get("content")
        if content:
            assert isinstance(content, dict)
            content_columns = ", ".join(content)
            content_placeholders = ", ".join("?" for _ in content)
            connection.execute(
                "INSERT INTO run_content "
                f"({content_columns}) VALUES ({content_placeholders})",
                tuple(content.values()),
            )


def principal_keys(
    runtime: AssistanceRuntime, principal: Any
) -> tuple[str, str | None, str]:
    """HMAC the opaque team, member, and session ids (ADR-0019)."""
    salt = runtime._salt or b""
    team_id = getattr(getattr(principal, "team", None), "id", "")
    session_id = getattr(principal, "session_id", "")
    member = getattr(principal, "member", None)
    member_id = getattr(member, "id", None)

    def digest(value: str) -> str:
        return hmac.new(
            salt, value.encode("utf-8"), hashlib.sha256
        ).hexdigest()

    return (
        digest(team_id),
        digest(member_id) if member_id else None,
        digest(session_id),
    )


def _registry_entries() -> list[HarnessEntry]:
    from bioglow.assistance_registry import REGISTRY

    return list(REGISTRY.values())


@dataclass
class AssistanceRun:
    runtime: AssistanceRuntime
    principal: Any
    harness_id: str
    phase: str
    route: str
    method: str
    input_text: str
    conversation_id: str | None
    audience: str | None
    age_mode: str | None
    hint_level: int | None
    modality: str | None
    created_at_ms: int = field(
        default_factory=lambda: int(time.time() * 1000)
    )
    started: float = field(default_factory=time.perf_counter)
    finished: bool = False
    _entry: HarnessEntry | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._entry = self._lookup(self.harness_id, self.phase)

    @staticmethod
    def _lookup(harness_id: str, phase: str) -> HarnessEntry | None:
        try:
            return entry_for(harness_id, phase)
        except KeyError:
            logger.warning(
                "assistance run has no registry entry: %s:%s",
                harness_id,
                phase,
            )
            return None

    def set_harness(self, harness_id: str, phase: str) -> None:
        """Switch the owning harness before finishing (Ask vs recall)."""
        if self.finished:
            return
        entry = self._lookup(harness_id, phase)
        if entry is not None:
            self.harness_id = harness_id
            self.phase = phase
            self._entry = entry

    def finish(
        self,
        payload: dict[str, object],
        response: Any,
        *,
        status: str = "answered",
        generation_mode: str = "deterministic",
        input_text: str | None = None,
        output_text: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        fallback_used: bool | None = None,
        fallback_reason: str | None = None,
        error_class: str | None = None,
        safety_category: str | None = None,
        intent: str | None = None,
        intent_source: str | None = None,
        confidence: float | None = None,
        candidate_count: int | None = None,
        plan_id: str | None = None,
        plan_version: int | None = None,
        evidence: dict[str, object] | None = None,
        citations: list[str] | tuple[str, ...] | None = None,
        attempts: list[dict[str, object]] | None = None,
        deterministic_ms: int | None = None,
        model_ms: int | None = None,
    ) -> dict[str, object]:
        self.finished = True
        entry = self._entry
        identity_payload = (
            identity(self.harness_id, self.phase)
            if entry is not None
            else {
                "id": self.harness_id,
                "phase": self.phase,
                "version": "unknown",
            }
        )
        payload["harness"] = identity_payload
        with contextlib.suppress(AttributeError):
            response.headers["X-Bioglow-Harness"] = str(
                identity_payload["version"]
            )

        recorded_run_id: str | None = None
        if self.runtime.active and entry is not None:
            run_id = new_run_id()
            conversation_id = self.conversation_id or new_conversation_id()
            payload["request_id"] = run_id
            recorded_run_id = run_id
            payload["conversation_id"] = conversation_id
            with contextlib.suppress(AttributeError):
                response.headers["X-Request-Id"] = run_id
            record = self._build_record(
                entry=entry,
                run_id=run_id,
                conversation_id=conversation_id,
                status=status,
                generation_mode=generation_mode,
                input_text=(
                    self.input_text if input_text is None else input_text
                ),
                output_text=output_text or "",
                provider=provider,
                model=model,
                fallback_used=fallback_used,
                fallback_reason=fallback_reason,
                error_class=error_class,
                safety_category=safety_category,
                intent=intent,
                intent_source=intent_source,
                confidence=confidence,
                candidate_count=candidate_count,
                plan_id=plan_id,
                plan_version=plan_version,
                evidence=evidence or {},
                citations=citations or [],
                attempts=attempts or [],
                deterministic_ms=deterministic_ms,
                model_ms=model_ms,
            )
            self.runtime.enqueue(record)

        if safety_category:
            # The safety log is independent of capture: it stores only the
            # category, severity, harness, route, and optional trace id.
            try:
                record_event(
                    event_db_path(self.runtime.settings.data_dir),
                    severity=severity_for(safety_category),
                    category=safety_category,
                    harness_id=self.harness_id,
                    route=self.route,
                    run_id=recorded_run_id,
                )
            except Exception:  # noqa: BLE001 - never break a refusal
                logger.warning("safety event was not recorded")
        return payload

    def __enter__(self) -> AssistanceRun:
        return self

    def __exit__(
        self, exc_type: Any, exc: Any, tb: Any
    ) -> Literal[False]:
        if self.finished:
            return False
        if exc is None:
            return False
        self.finished = True
        entry = self._entry
        if self.runtime.active and entry is not None:
            run_id = new_run_id()
            record = self._build_record(
                entry=entry,
                run_id=run_id,
                conversation_id=self.conversation_id or new_conversation_id(),
                status="error",
                generation_mode="deterministic",
                input_text=self.input_text,
                output_text="",
                provider=None,
                model=None,
                fallback_used=None,
                fallback_reason=None,
                error_class=_classify_exception(exc),
                safety_category=None,
                intent=None,
                intent_source=None,
                confidence=None,
                candidate_count=None,
                plan_id=None,
                plan_version=None,
                evidence={},
                citations=[],
                attempts=[],
                deterministic_ms=None,
                model_ms=None,
            )
            self.runtime.enqueue(record)
        return False

    def _keys(self) -> tuple[str, str | None, str]:
        return principal_keys(self.runtime, self.principal)

    def _content_row(
        self,
        *,
        run_id: str,
        status: str,
        safety_category: str | None,
        input_text: str,
        output_text: str,
    ) -> dict[str, object] | None:
        if self.runtime.content_mode != "redacted":
            return None
        if status == "refused":
            return None
        if safety_category in {"pii", "link", "unsafe"}:
            return None
        try:
            redacted_input = redact_text(input_text)
            redacted_output = redact_text(output_text)
            counts = dict(redacted_input.counts)
            for label, amount in redacted_output.counts.items():
                counts[label] = counts.get(label, 0) + amount
            return {
                "run_id": run_id,
                "created_at_ms": self.created_at_ms,
                "input_redacted": redacted_input.text,
                "output_redacted": redacted_output.text,
                "redactions_json": canonical_json(counts),
            }
        except Exception:  # noqa: BLE001 - drop text, keep the run
            with self.runtime._lock:
                self.runtime._counters["redaction_errors"] += 1
                self.runtime._last_error_class = "redaction"
            return None

    def _build_record(
        self,
        *,
        entry: HarnessEntry,
        run_id: str,
        conversation_id: str,
        status: str,
        generation_mode: str,
        input_text: str,
        output_text: str,
        provider: str | None,
        model: str | None,
        fallback_used: bool | None,
        fallback_reason: str | None,
        error_class: str | None,
        safety_category: str | None,
        intent: str | None,
        intent_source: str | None,
        confidence: float | None,
        candidate_count: int | None,
        plan_id: str | None,
        plan_version: int | None,
        evidence: dict[str, object],
        citations: list[str] | tuple[str, ...],
        attempts: list[dict[str, object]],
        deterministic_ms: int | None,
        model_ms: int | None,
    ) -> dict[str, object]:
        team_key, member_key, session_key = self._keys()
        latency_ms = int((time.perf_counter() - self.started) * 1000)
        run = {
            "run_id": run_id,
            "created_at_ms": self.created_at_ms,
            "harness_id": self.harness_id,
            "harness_phase": self.phase,
            "harness_version": entry.full_version(),
            "registry_schema_version": REGISTRY_SCHEMA_VERSION,
            "trace_schema_version": TRACE_SCHEMA_VERSION,
            "code_revision": code_revision(
                str(self.runtime.settings.root)
            ),
            "content_version": content_version(
                str(self.runtime.settings.data_dir)
            ),
            "app_version": APP_VERSION,
            "route": self.route,
            "http_method": self.method,
            "status": status,
            "generation_mode": generation_mode,
            "content_mode": self.runtime.content_mode,
            "intent": intent,
            "intent_source": intent_source,
            "audience": self.audience,
            "age_mode": self.age_mode,
            "hint_level": self.hint_level,
            "modality": self.modality,
            "conversation_id": conversation_id,
            "team_key": team_key,
            "member_key": member_key,
            "session_key": session_key,
            "provider": provider,
            "model": model,
            "fallback_used": (
                None if fallback_used is None else int(fallback_used)
            ),
            "fallback_reason": fallback_reason,
            "safety_category": safety_category,
            "error_class": error_class,
            "latency_ms": latency_ms,
            "deterministic_ms": deterministic_ms,
            "model_ms": model_ms,
            "input_length": len(input_text),
            "output_length": len(output_text),
            "input_hash": text_digest(input_text),
            "output_hash": text_digest(output_text),
            "confidence": confidence,
            "candidate_count": candidate_count,
            "plan_id": plan_id,
            "plan_version": plan_version,
            "review_state": initial_review_state(
                entry,
                run_id=run_id,
                status=status,
                generation_mode=generation_mode,
                fallback_reason=fallback_reason,
                confidence=confidence,
                citations=citations,
            ),
            "manifest_json": canonical_json(entry.manifest()),
            "attempts_json": canonical_json(attempts),
            "citations_json": canonical_json(list(citations)),
            "evidence_json": canonical_json(evidence),
            "policy_overrides_json": canonical_json(
                _override_snapshot()
            ),
        }
        content = self._content_row(
            run_id=run_id,
            status=status,
            safety_category=safety_category,
            input_text=input_text,
            output_text=output_text,
        )
        return {"run": run, "content": content}
