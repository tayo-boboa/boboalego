"""Coach queries, reviews, and deletion for assistance traces.

Implements ADR-0023 (queue, rubric) and ADR-0024 (visibility and deletion).
All reads enforce the retention window; deletion works with capture off.
"""

from __future__ import annotations

import base64
import binascii
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

PAGE_SIZE = 50
QUEUE_WEEKLY_CAP = 40
CANDIDATE_FLOOR = 0.45
RUBRIC_VERSION = 1
REASONS = frozenset(
    {
        "grounding",
        "citation",
        "scope",
        "tone",
        "verbosity",
        "stale-content",
        "other",
    }
)
REVIEW_STATES = frozenset({"none", "queued", "reviewed", "skipped"})
STATUSES = frozenset({"answered", "candidates", "refused", "error"})
THUMB_FILTERS = frozenset({"all", "up", "down", "none"})
FALLBACK_FLAGS = ("provider_error", "timeout", "validation_failed")


class TraceStoreError(RuntimeError):
    """The trace store could not be read or written."""


class TraceStoreBusy(TraceStoreError):
    """SQLite was locked or otherwise temporarily unavailable."""


class TraceCursorError(ValueError):
    """The pagination cursor could not be decoded."""


@dataclass(frozen=True)
class TraceFilters:
    harness: str | None = None
    phase: str | None = None
    status: str | None = None
    thumbs: str | None = None
    review: str | None = None
    from_ms: int | None = None
    before_ms: int | None = None


def _connect(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.is_file():
        return None
    try:
        connection = sqlite3.connect(str(db_path), timeout=2.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=2000")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error


def encode_cursor(created_at_ms: int, run_id: str) -> str:
    raw = f"{created_at_ms}:{run_id}".encode()
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str) -> tuple[int, str]:
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii")).decode(
            "utf-8"
        )
        created, _, run_id = raw.partition(":")
        return int(created), run_id
    except (ValueError, binascii.Error, UnicodeDecodeError) as error:
        raise TraceCursorError("bad cursor") from error


def _window(filters: TraceFilters, retention_days: int) -> tuple[str, list[Any]]:
    now_ms = int(time.time() * 1000)
    clauses = ["r.created_at_ms >= ?"]
    params: list[Any] = [
        now_ms - max(retention_days, 1) * 86400000
    ]
    if filters.harness:
        clauses.append("r.harness_id = ?")
        params.append(filters.harness)
    if filters.phase:
        clauses.append("r.harness_phase = ?")
        params.append(filters.phase)
    if filters.status:
        clauses.append("r.status = ?")
        params.append(filters.status)
    if filters.review:
        clauses.append("COALESCE(r.review_state, 'none') = ?")
        params.append(filters.review)
    if filters.from_ms is not None:
        clauses.append("r.created_at_ms >= ?")
        params.append(filters.from_ms)
    if filters.before_ms is not None:
        clauses.append("r.created_at_ms < ?")
        params.append(filters.before_ms)
    if filters.thumbs == "up":
        clauses.append(
            "EXISTS (SELECT 1 FROM assistance_feedback f "
            "WHERE f.run_id = r.run_id AND f.source = 'child' AND f.value = 1)"
        )
    elif filters.thumbs == "down":
        clauses.append(
            "EXISTS (SELECT 1 FROM assistance_feedback f "
            "WHERE f.run_id = r.run_id AND f.source = 'child' AND f.value = 0)"
        )
    elif filters.thumbs == "none":
        clauses.append(
            "NOT EXISTS (SELECT 1 FROM assistance_feedback f "
            "WHERE f.run_id = r.run_id AND f.source = 'child')"
        )
    return " AND ".join(clauses), params


_THUMB_COLUMN = (
    "(SELECT f.value FROM assistance_feedback f "
    "WHERE f.run_id = r.run_id AND f.source = 'child' LIMIT 1)"
)

_LIST_COLUMNS = (
    "r.run_id, r.created_at_ms, r.harness_id, r.harness_phase, "
    "r.harness_version, r.status, r.generation_mode, r.content_mode, "
    "r.latency_ms, r.fallback_reason, r.review_state, r.confidence, "
    "r.safety_category, r.plan_id, r.plan_version, "
    f"{_THUMB_COLUMN} AS thumb"
)


def _row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    if "thumb" in data:
        value = data["thumb"]
        data["thumb"] = (
            None if value is None else ("up" if int(value) == 1 else "down")
        )
    return data


def _summary(
    connection: sqlite3.Connection, where: str, params: list[Any]
) -> dict[str, Any]:
    row = connection.execute(
        "SELECT COUNT(*) AS runs, "
        "SUM(CASE WHEN r.status = 'error' THEN 1 ELSE 0 END) AS errors, "
        "SUM(CASE WHEN r.fallback_reason IN "
        "('provider_error','timeout','validation_failed') "
        "THEN 1 ELSE 0 END) AS fallbacks, "
        "SUM(CASE WHEN EXISTS (SELECT 1 FROM assistance_feedback f "
        "WHERE f.run_id = r.run_id AND f.source='child' AND f.value=1) "
        "THEN 1 ELSE 0 END) AS thumbs_up, "
        "SUM(CASE WHEN EXISTS (SELECT 1 FROM assistance_feedback f "
        "WHERE f.run_id = r.run_id AND f.source='child' AND f.value=0) "
        "THEN 1 ELSE 0 END) AS thumbs_down "
        f"FROM assistance_runs r WHERE {where}",
        params,
    ).fetchone()
    latencies = [
        int(item[0])
        for item in connection.execute(
            "SELECT r.latency_ms FROM assistance_runs r "
            f"WHERE {where} ORDER BY r.latency_ms",
            params,
        )
    ]

    def percentile(fraction: float) -> int | None:
        if not latencies:
            return None
        index = min(len(latencies) - 1, int(len(latencies) * fraction))
        return latencies[index]

    return {
        "runs": int(row["runs"] or 0),
        "errors": int(row["errors"] or 0),
        "fallbacks": int(row["fallbacks"] or 0),
        "thumbs_up": int(row["thumbs_up"] or 0),
        "thumbs_down": int(row["thumbs_down"] or 0),
        "latency_ms": {
            "p50": percentile(0.50),
            "p95": percentile(0.95),
            "p99": percentile(0.99),
        },
    }


def _reviews_this_week(connection: sqlite3.Connection) -> int:
    cutoff = int(time.time() * 1000) - 7 * 86400000
    row = connection.execute(
        "SELECT COUNT(*) FROM run_reviews "
        "WHERE reviewer_kind = 'coach' AND updated_at_ms >= ?",
        (cutoff,),
    ).fetchone()
    return int(row[0] or 0)


def list_traces(
    db_path: Path,
    filters: TraceFilters,
    *,
    retention_days: int,
    queue: bool = False,
    cursor: str | None = None,
) -> dict[str, Any]:
    connection = _connect(db_path)
    where, params = _window(filters, retention_days)
    if connection is None:
        return {
            "runs": [],
            "next_cursor": None,
            "summary": _summary_empty(),
            "queue_depth": 0,
            "weekly_cap": {"limit": QUEUE_WEEKLY_CAP, "reviewed": 0, "remaining": QUEUE_WEEKLY_CAP},
        }
    try:
        base_where = where
        base_params = list(params)
        if queue:
            where = f"{where} AND COALESCE(r.review_state, 'none') = 'queued'"

        page_params = list(params)
        cursor_clause = ""
        if cursor:
            created, run_id = decode_cursor(cursor)
            if queue:
                # Queue pages ascend in time.
                cursor_clause = (
                    " AND (r.created_at_ms > ? OR "
                    "(r.created_at_ms = ? AND r.run_id > ?))"
                )
            else:
                cursor_clause = (
                    " AND (r.created_at_ms < ? OR "
                    "(r.created_at_ms = ? AND r.run_id < ?))"
                )
            page_params.extend([created, created, run_id])

        if queue:
            order = "r.created_at_ms ASC, r.run_id ASC"
            severity = (
                "CASE "
                "WHEN r.status = 'error' THEN 1 "
                "WHEN r.fallback_reason IN "
                "('provider_error','timeout','validation_failed') THEN 2 "
                "WHEN EXISTS (SELECT 1 FROM assistance_feedback f "
                "WHERE f.run_id = r.run_id AND f.source='child' "
                "AND f.value = 0) THEN 3 "
                "WHEN r.confidence IS NOT NULL "
                "AND r.confidence < 0.45 THEN 4 "
                "ELSE 5 END AS severity"
            )
            rows = connection.execute(
                f"SELECT {_LIST_COLUMNS}, {severity} "
                f"FROM assistance_runs r WHERE {where}{cursor_clause} "
                f"ORDER BY severity ASC, {order} LIMIT {PAGE_SIZE + 1}",
                page_params,
            ).fetchall()
        else:
            rows = connection.execute(
                f"SELECT {_LIST_COLUMNS} FROM assistance_runs r "
                f"WHERE {where}{cursor_clause} "
                f"ORDER BY r.created_at_ms DESC, r.run_id DESC "
                f"LIMIT {PAGE_SIZE + 1}",
                page_params,
            ).fetchall()

        has_more = len(rows) > PAGE_SIZE
        page = rows[:PAGE_SIZE]
        next_cursor = None
        if has_more and page:
            last = page[-1]
            next_cursor = encode_cursor(
                int(last["created_at_ms"]), str(last["run_id"])
            )

        summary = _summary(connection, base_where, base_params)
        queue_row = connection.execute(
            "SELECT COUNT(*) FROM assistance_runs r "
            "WHERE r.created_at_ms >= ? "
            "AND COALESCE(r.review_state, 'none') = 'queued'",
            (
                int(time.time() * 1000)
                - max(retention_days, 1) * 86400000,
            ),
        ).fetchone()
        reviewed = _reviews_this_week(connection)
        return {
            "runs": [_row(item) for item in page],
            "next_cursor": next_cursor,
            "summary": summary,
            "queue_depth": int(queue_row[0] or 0),
            "weekly_cap": {
                "limit": QUEUE_WEEKLY_CAP,
                "reviewed": reviewed,
                "remaining": max(0, QUEUE_WEEKLY_CAP - reviewed),
            },
        }
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    finally:
        connection.close()


def _summary_empty() -> dict[str, Any]:
    return {
        "runs": 0,
        "errors": 0,
        "fallbacks": 0,
        "thumbs_up": 0,
        "thumbs_down": 0,
        "latency_ms": {"p50": None, "p95": None, "p99": None},
    }


def _parse_json(value: str | None) -> Any:
    if not value:
        return None
    try:
        return json.loads(value)
    except ValueError:
        return None


def get_trace(db_path: Path, run_id: str) -> dict[str, Any] | None:
    connection = _connect(db_path)
    if connection is None:
        return None
    try:
        row = connection.execute(
            "SELECT * FROM assistance_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if row is None:
            return None
        run = dict(row)
        for key in (
            "manifest_json",
            "attempts_json",
            "citations_json",
            "evidence_json",
            "policy_overrides_json",
        ):
            run[key.removesuffix("_json")] = _parse_json(run.pop(key))
        content = connection.execute(
            "SELECT input_redacted, output_redacted, redactions_json "
            "FROM run_content WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        run["content"] = (
            {
                "input": content["input_redacted"],
                "output": content["output_redacted"],
                "redactions": _parse_json(content["redactions_json"]),
            }
            if content is not None
            else None
        )
        feedback = connection.execute(
            "SELECT source, value, note, created_at_ms "
            "FROM assistance_feedback WHERE run_id = ?",
            (run_id,),
        ).fetchall()
        run["feedback"] = [
            {
                "source": item["source"],
                "value": "up" if int(item["value"]) == 1 else "down",
                "note": item["note"],
                "created_at_ms": item["created_at_ms"],
            }
            for item in feedback
        ]
        reviews = connection.execute(
            "SELECT reviewer_kind, rubric_version, accuracy, relevancy, "
            "reason, note, judge_model, updated_at_ms FROM run_reviews "
            "WHERE run_id = ?",
            (run_id,),
        ).fetchall()
        run["reviews"] = [dict(item) for item in reviews]
        return run
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    finally:
        connection.close()


def save_review(
    db_path: Path,
    run_id: str,
    *,
    action: Literal["save", "skip"],
    accuracy: int | None,
    relevancy: int | None,
    reason: str | None,
    note: str | None = None,
) -> dict[str, Any] | None:
    connection = _connect(db_path)
    if connection is None:
        return None
    try:
        exists = connection.execute(
            "SELECT 1 FROM assistance_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if exists is None:
            return None
        now = int(time.time() * 1000)
        state = "reviewed" if action == "save" else "skipped"
        with connection:
            connection.execute(
                "INSERT INTO run_reviews (run_id, reviewer_kind, "
                "rubric_version, accuracy, relevancy, reason, note, "
                "judge_model, judge_manifest, created_at_ms, updated_at_ms) "
                "VALUES (?, 'coach', ?, ?, ?, ?, ?, NULL, NULL, ?, ?) "
                "ON CONFLICT(run_id, reviewer_kind) DO UPDATE SET "
                "rubric_version=excluded.rubric_version, "
                "accuracy=excluded.accuracy, "
                "relevancy=excluded.relevancy, reason=excluded.reason, "
                "note=COALESCE(excluded.note, note), "
                "updated_at_ms=excluded.updated_at_ms",
                (
                    run_id,
                    RUBRIC_VERSION,
                    None if action == "skip" else accuracy,
                    None if action == "skip" else relevancy,
                    reason,
                    note,
                    now,
                    now,
                ),
            )
            connection.execute(
                "UPDATE assistance_runs SET review_state = ? "
                "WHERE run_id = ?",
                (state, run_id),
            )
        return {"run_id": run_id, "review_state": state}
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    finally:
        connection.close()


def _counts(
    connection: sqlite3.Connection, where: str, params: list[Any]
) -> dict[str, int]:
    row = connection.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM assistance_runs r WHERE "
        f"{where}) AS runs, "
        "(SELECT COUNT(*) FROM assistance_feedback f WHERE f.run_id IN "
        f"(SELECT r.run_id FROM assistance_runs r WHERE {where})) "
        "AS feedback, "
        "(SELECT COUNT(*) FROM run_reviews v WHERE v.run_id IN "
        f"(SELECT r.run_id FROM assistance_runs r WHERE {where})) "
        "AS reviews",
        params + params + params,
    ).fetchone()
    return {
        "runs": int(row["runs"] or 0),
        "feedback": int(row["feedback"] or 0),
        "reviews": int(row["reviews"] or 0),
    }


def delete_run(db_path: Path, run_id: str) -> dict[str, int] | None:
    connection = _connect(db_path)
    if connection is None:
        return None
    try:
        exists = connection.execute(
            "SELECT 1 FROM assistance_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if exists is None:
            return None
        with connection:
            feedback = connection.execute(
                "DELETE FROM assistance_feedback WHERE run_id = ?",
                (run_id,),
            ).rowcount or 0
            reviews = connection.execute(
                "DELETE FROM run_reviews WHERE run_id = ?",
                (run_id,),
            ).rowcount or 0
            connection.execute(
                "DELETE FROM assistance_runs WHERE run_id = ?",
                (run_id,),
            )
        return {"runs": 1, "feedback": feedback, "reviews": reviews}
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    finally:
        connection.close()


def delete_traces(
    db_path: Path,
    filters: TraceFilters,
    *,
    retention_days: int,
    scope: Literal["filter", "all"],
) -> dict[str, int] | None:
    connection = _connect(db_path)
    if connection is None:
        return {"runs": 0, "feedback": 0, "reviews": 0}
    try:
        if scope == "all":
            where = "1 = 1"
            params: list[Any] = []
        else:
            where, params = _window(filters, retention_days)
        counts = _counts(connection, where, list(params))
        with connection:
            connection.execute(
                "DELETE FROM assistance_runs WHERE rowid IN "
                f"(SELECT r.rowid FROM assistance_runs r WHERE {where})",
                params,
            )
        return counts
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    finally:
        connection.close()
