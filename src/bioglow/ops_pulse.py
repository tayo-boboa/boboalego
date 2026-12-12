"""Local operational pulse: one JSON view of the app's housekeeping health.

No child content, no outbound traffic. The pulse aggregates existing signals
(capture counters, storage, safety events, the last evaluation gate) so a coach
or engineer can see end-to-end health without reading several files.

History is a bounded JSONL file under ``data/status``; the API computes on
demand, while the hourly task records snapshots.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import sqlite3
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bioglow.config import Settings
from bioglow.safety_log import event_db_path, list_events

SCHEMA_VERSION = 1
PULSE_INTERVAL_SECONDS = 60 * 60
HISTORY_DAYS = 7
LOW_DISK_BYTES = 1024**3
STALE_WRITE_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class PulsePaths:
    status_dir: Path
    pulse: Path
    state: Path
    history: Path

    @classmethod
    def from_settings(cls, settings: Settings) -> PulsePaths:
        status = Path(settings.data_dir) / "status"
        return cls(
            status_dir=status,
            pulse=status / "pulse.json",
            state=status / "pulse-state.json",
            history=status / "pulse-history.jsonl",
        )


def _iso_ms(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).isoformat(
        timespec="seconds"
    )


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError):
        return {}


def _file_size(path: Path) -> int | None:
    try:
        return path.stat().st_size
    except OSError:
        return None


def _last_trace_write(db_path: Path) -> int | None:
    if not db_path.is_file():
        return None
    try:
        connection = sqlite3.connect(str(db_path), timeout=1.0)
        try:
            row = connection.execute(
                "SELECT MAX(created_at_ms) FROM assistance_runs"
            ).fetchone()
        finally:
            connection.close()
    except sqlite3.Error:
        return None
    return int(row[0]) if row and row[0] is not None else None


def _last_eval(reports_dir: Path) -> dict[str, Any] | None:
    if not reports_dir.is_dir():
        return None
    reports = sorted(reports_dir.glob("eval-*.json"))
    if not reports:
        return None
    newest = reports[-1]
    payload = _read_json(newest)
    gate = payload.get("gate") or {}
    return {
        "path": str(newest),
        "generated_at": payload.get("generated_at"),
        "passed": gate.get("passed"),
        "failures": gate.get("failures") or [],
        "pending": gate.get("pending") or [],
    }


def _ingest_status(settings: Settings) -> dict[str, Any] | None:
    payload = _read_json(Path(settings.data_dir) / "status" / "index.json")
    if not payload:
        return None
    return {
        key: payload.get(key)
        for key in ("updated_at", "chunks", "vectors", "status", "stage")
        if key in payload
    }


def _severity_counts(db_path: Path, since_ms: int) -> dict[str, int]:
    counts = {"info": 0, "warn": 0, "urgent": 0}
    if not db_path.is_file():
        return counts
    try:
        connection = sqlite3.connect(str(db_path), timeout=1.0)
        try:
            for severity, total in connection.execute(
                "SELECT severity, COUNT(*) FROM safety_events "
                "WHERE created_at_ms >= ? GROUP BY severity",
                (since_ms,),
            ):
                if severity in counts:
                    counts[str(severity)] = int(total)
        finally:
            connection.close()
    except sqlite3.Error:
        return counts
    return counts


def _deltas(
    paths: PulsePaths, counters: dict[str, int]
) -> dict[str, int | None]:
    previous = _read_json(paths.state)
    prior = previous.get("counters") or {}
    result: dict[str, int | None] = {}
    for key in ("written", "dropped", "write_errors", "redaction_errors"):
        current = int(counters.get(key, 0))
        before = prior.get(key)
        if isinstance(before, int) and current >= before:
            result[key] = current - before
        else:
            # Process restart or first run: a delta is not meaningful.
            result[key] = None
    return result


def compute_pulse(
    settings: Settings,
    runtime: Any,
    *,
    now_ms: int | None = None,
    record: bool = False,
) -> dict[str, Any]:
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    paths = PulsePaths.from_settings(settings)
    health = dict(runtime.health())
    db_path = Path(settings.data_dir) / "assistance-traces.sqlite3"
    last_write = _last_trace_write(db_path)
    age_s = None if last_write is None else max(0, (now_ms - last_write) // 1000)

    disk_free: int | None = None
    try:
        disk_free = shutil.disk_usage(Path(settings.data_dir)).free
    except OSError:
        disk_free = None

    try:
        usage = shutil.disk_usage(Path(settings.data_dir))
        disk_total = usage.total
    except OSError:
        disk_total = None

    safety = list_events(
        event_db_path(settings.data_dir),
        limit=1,
        retention_days=90,
    )["counts"]
    safety_24h = _severity_counts(event_db_path(settings.data_dir), now_ms - 86400000)
    evaluation = _last_eval(Path(settings.data_dir) / "reports")

    warnings: list[dict[str, str]] = []
    if health.get("enabled") and not health.get("healthy"):
        warnings.append(
            {
                "code": "writer_unhealthy",
                "severity": "urgent",
                "message": "Capture is on but the writer is unhealthy.",
            }
        )
    if health.get("enabled") and age_s is not None and age_s > STALE_WRITE_SECONDS:
        warnings.append(
            {
                "code": "stale_capture",
                "severity": "warn",
                "message": f"No trace has landed for {age_s // 3600} hours.",
            }
        )
    if health.get("enabled") and not db_path.exists():
        warnings.append(
            {
                "code": "store_missing",
                "severity": "warn",
                "message": "Capture is on but the trace store does not exist.",
            }
        )
    if int(safety.get("urgent_unacknowledged") or 0) > 0:
        warnings.append(
            {
                "code": "urgent_safety",
                "severity": "urgent",
                "message": (
                    f"{safety['urgent_unacknowledged']} urgent safety event(s) "
                    "await acknowledgement."
                ),
            }
        )
    if disk_free is not None and disk_free < LOW_DISK_BYTES:
        warnings.append(
            {
                "code": "low_disk",
                "severity": "urgent",
                "message": "Less than 1 GiB free on the data volume.",
            }
        )
    if evaluation is not None and evaluation.get("passed") is False:
        warnings.append(
            {
                "code": "eval_gate_red",
                "severity": "warn",
                "message": "The last evaluation gate run failed.",
            }
        )

    deltas = _deltas(paths, health)
    for key, label in (
        ("dropped", "dropped traces"),
        ("write_errors", "trace write errors"),
        ("redaction_errors", "redaction errors"),
    ):
        delta = deltas.get(key)
        if isinstance(delta, int) and delta > 0:
            warnings.append(
                {
                    "code": f"{key}_delta",
                    "severity": "warn" if key == "dropped" else "urgent",
                    "message": f"{delta} {label} since the last pulse.",
                }
            )

    pulse = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso_ms(now_ms),
        "app": {
            "version": getattr(settings, "app_version", None)
            or os.environ.get("BIOGLOW_VERSION", "0.1.0"),
            "python": platform.python_version(),
            "platform": sys.platform,
        },
        "capture": {
            **health,
            "last_write_ms": last_write,
            "last_write_age_seconds": age_s,
            "deltas": deltas,
        },
        "storage": {
            "data_dir": str(settings.data_dir),
            "disk_free_bytes": disk_free,
            "disk_total_bytes": disk_total,
            "trace_db_bytes": _file_size(db_path),
            "trace_wal_bytes": _file_size(
                Path(str(db_path) + "-wal")
            ),
            "safety_db_bytes": _file_size(event_db_path(settings.data_dir)),
            "datasets_bytes": _tree_size(Path(settings.data_dir) / "datasets"),
            "reports_bytes": _tree_size(Path(settings.data_dir) / "reports"),
        },
        "safety": {
            "counts": safety,
            "last_24h": safety_24h,
        },
        "evaluation": evaluation,
        "ingest": _ingest_status(settings),
        "warnings": warnings,
    }

    if record:
        _record(paths, pulse)
    return pulse


def _tree_size(path: Path) -> int | None:
    if not path.is_dir():
        return None
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total


def _record(paths: PulsePaths, pulse: dict[str, Any]) -> None:
    paths.status_dir.mkdir(parents=True, exist_ok=True)
    body = json.dumps(pulse, indent=2, sort_keys=True, ensure_ascii=False)
    temp = paths.pulse.with_suffix(".json.tmp")
    temp.write_text(body + "\n", encoding="utf-8")
    os.replace(temp, paths.pulse)
    paths.state.write_text(
        json.dumps(
            {
                "generated_at": pulse["generated_at"],
                "counters": {
                    key: pulse["capture"].get(key, 0)
                    for key in (
                        "written",
                        "dropped",
                        "write_errors",
                        "redaction_errors",
                    )
                },
            },
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    line = json.dumps(
        {
            "generated_at": pulse["generated_at"],
            "warnings": [item["code"] for item in pulse["warnings"]],
            "written": pulse["capture"].get("written"),
            "dropped": pulse["capture"].get("dropped"),
            "urgent_open": pulse["safety"]["counts"].get(
                "urgent_unacknowledged"
            ),
            "eval_passed": (pulse["evaluation"] or {}).get("passed"),
        },
        sort_keys=True,
    )
    cutoff = pulse["generated_at"]
    kept: list[str] = []
    if paths.history.is_file():
        cutoff_ms = _parse_ms(cutoff) - HISTORY_DAYS * 86400000
        for existing in paths.history.read_text(encoding="utf-8").splitlines():
            try:
                stamp = json.loads(existing).get("generated_at")
            except ValueError:
                continue
            if stamp and _parse_ms(stamp) >= cutoff_ms:
                kept.append(existing)
    kept.append(line)
    paths.history.write_text("\n".join(kept) + "\n", encoding="utf-8")


def _parse_ms(value: str) -> int:
    try:
        return int(
            datetime.fromisoformat(value).timestamp() * 1000
        )
    except (TypeError, ValueError):
        return 0


def history(paths: PulsePaths, *, days: int = HISTORY_DAYS) -> list[dict[str, Any]]:
    if not paths.history.is_file():
        return []
    cutoff_ms = int(time.time() * 1000) - days * 86400000
    entries: list[dict[str, Any]] = []
    for line in paths.history.read_text(encoding="utf-8").splitlines():
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if _parse_ms(str(payload.get("generated_at", ""))) >= cutoff_ms:
            entries.append(payload)
    return entries
