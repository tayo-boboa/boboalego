"""Safety events: blocked occurrences and the urgent alert path (T-030).

Events store category, severity, harness, route, and an optional trace id.
They never store input or output text, so the log is safe while content
capture is off and never adds child PII.
"""

from __future__ import annotations

import contextlib
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Literal, cast

_SEVERITY: dict[str, str] = {
    "unsafe": "urgent",
    "pii": "warn",
    "link": "info",
    "injection": "warn",
    "off_topic": "info",
}

EventSeverity = Literal["info", "warn", "urgent"]
RETENTION_DAYS = 90
_SCHEMA = """
CREATE TABLE IF NOT EXISTS safety_events (
  event_id TEXT PRIMARY KEY,
  created_at_ms INTEGER NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('info', 'warn', 'urgent')),
  category TEXT NOT NULL,
  harness_id TEXT,
  route TEXT,
  run_id TEXT,
  acknowledged_at_ms INTEGER,
  acknowledged_by TEXT
);
CREATE INDEX IF NOT EXISTS idx_safety_events_created
  ON safety_events(created_at_ms);
CREATE INDEX IF NOT EXISTS idx_safety_events_open
  ON safety_events(severity, acknowledged_at_ms);
"""


def event_db_path(data_dir: Path) -> Path:
    return Path(data_dir) / "safety-events.sqlite3"


def severity_for(category: str | None) -> EventSeverity:
    value = _SEVERITY.get(category or "", "warn")
    if value in {"info", "warn", "urgent"}:
        return cast(EventSeverity, value)
    return "warn"


def _connect(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path), timeout=2.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=2000")
    connection.executescript(_SCHEMA)
    return connection


def record_event(
    db_path: Path,
    *,
    severity: EventSeverity,
    category: str,
    harness_id: str | None = None,
    route: str | None = None,
    run_id: str | None = None,
    now_ms: int | None = None,
) -> str:
    event_id = uuid.uuid4().hex
    with contextlib.closing(_connect(Path(db_path))) as connection, connection:
        connection.execute(
            "INSERT INTO safety_events (event_id, created_at_ms, severity, "
            "category, harness_id, route, run_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                event_id,
                int(time.time() * 1000) if now_ms is None else now_ms,
                severity,
                category,
                harness_id,
                route,
                run_id,
            ),
        )
    return event_id


def _event(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "event_id": str(row["event_id"]),
        "created_at_ms": int(row["created_at_ms"]),
        "severity": str(row["severity"]),
        "category": str(row["category"]),
        "harness_id": row["harness_id"],
        "route": row["route"],
        "run_id": row["run_id"],
        "acknowledged_at_ms": row["acknowledged_at_ms"],
        "acknowledged_by": row["acknowledged_by"],
    }


def list_events(
    db_path: Path,
    *,
    limit: int = 100,
    severity: EventSeverity | None = None,
    acknowledged: bool | None = None,
    retention_days: int = RETENTION_DAYS,
) -> dict[str, Any]:
    db_path = Path(db_path)
    if not db_path.is_file():
        return {
            "events": [],
            "counts": {
                "total": 0,
                "unacknowledged": 0,
                "urgent_unacknowledged": 0,
            },
        }
    cutoff = int(time.time() * 1000) - max(retention_days, 1) * 86400000
    clauses = ["created_at_ms >= ?"]
    parameters: list[Any] = [cutoff]
    if severity:
        clauses.append("severity = ?")
        parameters.append(severity)
    if acknowledged is True:
        clauses.append("acknowledged_at_ms IS NOT NULL")
    elif acknowledged is False:
        clauses.append("acknowledged_at_ms IS NULL")
    where = " AND ".join(clauses)
    with contextlib.closing(_connect(db_path)) as connection:
        rows = connection.execute(
            f"SELECT * FROM safety_events WHERE {where} "
            "ORDER BY created_at_ms DESC LIMIT ?",
            (*parameters, max(1, min(limit, 500))),
        ).fetchall()
        counts = connection.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN acknowledged_at_ms IS NULL THEN 1 ELSE 0 END) "
            "AS unacknowledged, "
            "SUM(CASE WHEN severity = 'urgent' AND acknowledged_at_ms IS NULL "
            "THEN 1 ELSE 0 END) AS urgent_unacknowledged "
            "FROM safety_events WHERE created_at_ms >= ?",
            (cutoff,),
        ).fetchone()
    return {
        "events": [_event(row) for row in rows],
        "counts": {
            "total": int(counts["total"] or 0),
            "unacknowledged": int(counts["unacknowledged"] or 0),
            "urgent_unacknowledged": int(
                counts["urgent_unacknowledged"] or 0
            ),
        },
    }


def acknowledge(
    db_path: Path, event_id: str, *, reviewer: str = "coach"
) -> bool:
    db_path = Path(db_path)
    if not db_path.is_file():
        return False
    with contextlib.closing(_connect(db_path)) as connection, connection:
        cursor = connection.execute(
            "UPDATE safety_events SET acknowledged_at_ms = ?, "
            "acknowledged_by = ? WHERE event_id = ? "
            "AND acknowledged_at_ms IS NULL",
            (int(time.time() * 1000), reviewer, event_id),
        )
        return bool(cursor.rowcount)


def acknowledge_all_urgent(db_path: Path, *, reviewer: str = "coach") -> int:
    db_path = Path(db_path)
    if not db_path.is_file():
        return 0
    with contextlib.closing(_connect(db_path)) as connection, connection:
        cursor = connection.execute(
            "UPDATE safety_events SET acknowledged_at_ms = ?, "
            "acknowledged_by = ? WHERE severity = 'urgent' "
            "AND acknowledged_at_ms IS NULL",
            (int(time.time() * 1000), reviewer),
        )
        return int(cursor.rowcount or 0)


def prune(db_path: Path, *, retention_days: int = RETENTION_DAYS) -> int:
    db_path = Path(db_path)
    if not db_path.is_file():
        return 0
    cutoff = int(time.time() * 1000) - max(retention_days, 1) * 86400000
    with contextlib.closing(_connect(db_path)) as connection, connection:
        cursor = connection.execute(
            "DELETE FROM safety_events WHERE created_at_ms < ?", (cutoff,)
        )
        return int(cursor.rowcount or 0)
