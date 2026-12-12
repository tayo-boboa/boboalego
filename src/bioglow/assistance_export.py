"""Assistance dataset export and deterministic replay.

Implements ADR-0025. The export is a canonical JSONL snapshot keyed by response
fingerprint; replay is offline and structural, and it never calls a provider.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from bioglow.assistance_trace import redact_text
from bioglow.coach_traces import TraceFilters, TraceStoreBusy, _window

SCHEMA_VERSION = 1
RECORD_VERSION = 1
DATASET_VERSION = "1.0.0"
RUBRIC_VERSION = 1
CASE_DIR = Path("tests/eval/assistance")
DATASET_ROOT = Path("data/datasets")

_FORBIDDEN_KEYS = frozenset(
    {
        "team_key",
        "member_key",
        "session_key",
        "salt",
        "api_key",
        "prompt",
        "provider_payload",
    }
)


class ExportError(RuntimeError):
    """An export or replay could not be completed."""


def _sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _canonical(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).isoformat(
        timespec="seconds"
    )


def _record_fingerprint(row: dict[str, Any]) -> str:
    payload = _canonical(
        [
            row["harness_id"],
            row["harness_phase"],
            row["harness_version"],
            row["input_hash"],
            row["output_hash"],
        ]
    ).encode("utf-8")
    return _sha256(payload)


def _load_cases(case_dir: Path) -> dict[str, list[str]]:
    """Map a case input fingerprint to case ids when case files exist."""
    mapping: dict[str, list[str]] = {}
    if not case_dir.is_dir():
        return mapping
    for path in sorted(case_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cases = payload.get("cases") if isinstance(payload, dict) else None
        if not isinstance(cases, list):
            continue
        for case in cases:
            if not isinstance(case, dict):
                continue
            case_id = case.get("case_id")
            text = case.get("input")
            if isinstance(case_id, str) and isinstance(text, str):
                digest = hashlib.sha256(
                    " ".join(text.split()).encode("utf-8")
                ).hexdigest()
                mapping.setdefault(digest, []).append(case_id)
    return mapping


@dataclass(frozen=True)
class ExportResult:
    directory: Path
    manifest: dict[str, Any]


def _connect(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path), timeout=3.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=3000")
    return connection


def _run_rows(
    connection: sqlite3.Connection,
    where: str,
    params: list[Any],
) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM assistance_runs r "
        f"WHERE {where} ORDER BY r.created_at_ms ASC, r.run_id ASC",
        params,
    ).fetchall()
    return [dict(row) for row in rows]


def _content(
    connection: sqlite3.Connection, run_id: str
) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT input_redacted, output_redacted FROM run_content "
        "WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "input_redacted": row["input_redacted"],
        "output_redacted": row["output_redacted"],
    }


def _feedback(
    connection: sqlite3.Connection, run_ids: list[str]
) -> dict[str, int]:
    counts = {"up": 0, "down": 0, "none": 0}
    if not run_ids:
        return counts
    placeholders = ",".join("?" for _ in run_ids)
    for row in connection.execute(
        "SELECT value, COUNT(*) FROM assistance_feedback "
        f"WHERE source = 'child' AND run_id IN ({placeholders}) "
        "GROUP BY value",
        run_ids,
    ):
        counts["up" if int(row[0]) == 1 else "down"] += int(row[1])
    return counts


def _reviews(
    connection: sqlite3.Connection, run_ids: list[str]
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not run_ids:
        return result
    placeholders = ",".join("?" for _ in run_ids)
    rows = connection.execute(
        "SELECT run_id, reviewer_kind, rubric_version, accuracy, "
        "relevancy, reason, judge_model, judge_manifest "
        "FROM run_reviews "
        f"WHERE run_id IN ({placeholders}) "
        "ORDER BY updated_at_ms ASC",
        run_ids,
    ).fetchall()
    for row in rows:
        kind = row["reviewer_kind"]
        if kind == "coach":
            result["coach"] = {
                "accuracy": row["accuracy"],
                "relevancy": row["relevancy"],
                "reason": row["reason"],
                "rubric_version": row["rubric_version"],
            }
        elif kind == "judge":
            result["judge"] = {
                "accuracy": row["accuracy"],
                "relevancy": row["relevancy"],
                "reason": row["reason"],
                "model": row["judge_model"],
                "manifest": row["judge_manifest"],
                "advisory": True,
            }
    return result


def _record(
    connection: sqlite3.Connection,
    group: list[dict[str, Any]],
    cases: dict[str, list[str]],
) -> dict[str, Any]:
    newest = group[-1]
    representative = next(
        (
            row
            for row in reversed(group)
            if _content(connection, str(row["run_id"])) is not None
        ),
        newest,
    )
    run_ids = [str(row["run_id"]) for row in group]
    fingerprint = _record_fingerprint(newest)
    content = _content(connection, str(representative["run_id"]))
    feedback = _feedback(connection, run_ids)
    reviewed = feedback["up"] + feedback["down"]
    feedback["none"] = max(0, len(group) - reviewed)
    review = _reviews(connection, run_ids)
    matching_cases = cases.get(str(newest["input_hash"]), [])
    if matching_cases:
        partition = "regression"
    elif "coach" in review:
        partition = "reviewed"
    else:
        partition = "unreviewed"

    return {
        "record_version": RECORD_VERSION,
        "dataset_version": DATASET_VERSION,
        "fingerprint": fingerprint,
        "partition": partition,
        "replayable": content is not None or bool(matching_cases),
        "harness": {
            "id": newest["harness_id"],
            "phase": newest["harness_phase"],
            "version": newest["harness_version"],
        },
        "identity": {
            "request_id": representative["run_id"],
            "created_at": _iso(int(newest["created_at_ms"])),
            "app_version": newest["app_version"],
            "code_revision": newest["code_revision"],
            "content_version": newest["content_version"],
        },
        "request": {
            "route": newest["route"],
            "method": newest["http_method"],
            "audience": newest["audience"],
            "age_mode": newest["age_mode"],
            "hint_level": newest["hint_level"],
            "modality": newest["modality"],
            "intent": newest["intent"],
            "intent_source": newest["intent_source"],
        },
        "outcome": {
            "status": newest["status"],
            "generation_mode": newest["generation_mode"],
            "fallback_used": (
                None
                if newest["fallback_used"] is None
                else bool(newest["fallback_used"])
            ),
            "fallback_reason": newest["fallback_reason"],
            "safety_category": newest["safety_category"],
            "error_class": newest["error_class"],
            "citations": json.loads(newest["citations_json"] or "[]"),
            "evidence": json.loads(newest["evidence_json"] or "{}"),
            "plan_id": newest["plan_id"],
            "plan_version": newest["plan_version"],
        },
        "performance": {
            "latency_ms": newest["latency_ms"],
            "deterministic_ms": newest["deterministic_ms"],
            "model_ms": newest["model_ms"],
            "attempts": json.loads(newest["attempts_json"] or "[]"),
            "input_length": newest["input_length"],
            "output_length": newest["output_length"],
        },
        "content": content,
        "feedback": feedback,
        "notes": _notes(connection, run_ids),
        "review": review,
        "occurrence": {
            "count": len(group),
            "first_seen": _iso(int(group[0]["created_at_ms"])),
            "last_seen": _iso(int(newest["created_at_ms"])),
        },
        "case_ids": matching_cases,
    }


def _assert_no_forbidden_keys(record: dict[str, Any]) -> None:
    def walk(value: object) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in _FORBIDDEN_KEYS:
                    raise ExportError(f"forbidden field in export: {key}")
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(record)


def build_dataset(
    db_path: Path,
    *,
    output_root: Path = DATASET_ROOT,
    filters: TraceFilters | None = None,
    retention_days: int = 30,
    case_dir: Path = CASE_DIR,
    now_ms: int | None = None,
) -> ExportResult:
    """Write one immutable dataset directory and return its manifest."""
    db_path = Path(db_path)
    if not db_path.is_file():
        raise ExportError("the trace store does not exist")
    filters = filters or TraceFilters()
    now_ms = now_ms or int(time.time() * 1000)
    window_from = now_ms - max(retention_days, 1) * 86400000

    try:
        connection = _connect(db_path)
    except sqlite3.Error as error:
        raise TraceStoreBusy(str(error)) from error
    try:
        where, params = _window(filters, retention_days)
        rows = _run_rows(connection, where, params)
        if not rows:
            raise ExportError("no runs match this export")
        groups: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            groups.setdefault(_record_fingerprint(row), []).append(row)
        cases = _load_cases(Path(case_dir))
        records = [
            _record(connection, group, cases)
            for group in groups.values()
        ]
    finally:
        connection.close()

    for record in records:
        _assert_no_forbidden_keys(record)

    records.sort(key=lambda item: item["fingerprint"])
    lines = [_canonical(record) for record in records]
    body = ("\n".join(lines) + "\n").encode("utf-8")
    per_record_hashes = [
        _sha256(line.encode("utf-8")) for line in lines
    ]
    hash_root = _sha256("".join(per_record_hashes).encode("utf-8"))

    harness_versions: dict[str, str] = {}
    partitions = {"regression": 0, "reviewed": 0, "unreviewed": 0}
    feedback_counts = {"up": 0, "down": 0, "none": 0}
    replayable = 0
    contains_content = "none"
    for record in records:
        key = f"{record['harness']['id']}:{record['harness']['phase']}"
        harness_versions[key] = record["harness"]["version"]
        partitions[record["partition"]] += 1
        for thumb in ("up", "down", "none"):
            feedback_counts[thumb] += record["feedback"][thumb]
        if record["replayable"]:
            replayable += 1
        if record["content"] or any(record["notes"].values()):
            contains_content = "redacted"

    created_at = _iso(now_ms)
    stamp = datetime.fromtimestamp(now_ms / 1000, tz=UTC).strftime(
        "%Y%m%dT%H%M%SZ"
    )
    short = hash_root.removeprefix("sha256:")[:12]
    manifest = {
        "dataset_version": DATASET_VERSION,
        "schema_version": SCHEMA_VERSION,
        "trace_schema_version": 1,
        "rubric_version": RUBRIC_VERSION,
        "created_at": created_at,
        "app_version": records[0]["identity"]["app_version"],
        "code_revision": records[0]["identity"]["code_revision"],
        "content_version": records[0]["identity"]["content_version"],
        "filters": {
            "harness": filters.harness,
            "phase": filters.phase,
            "status": filters.status,
            "thumbs": filters.thumbs,
            "review": filters.review,
            "from_ms": filters.from_ms,
            "before_ms": filters.before_ms,
        },
        "window": {
            "from": _iso(int(window_from)),
            "to": created_at,
            "retention_days": retention_days,
        },
        "record_count": len(records),
        "replayable_count": replayable,
        "partitions": partitions,
        "harness_versions": harness_versions,
        "contains_content": contains_content,
        "feedback_counts": feedback_counts,
        "files": {"runs.jsonl": _sha256(body)},
        "record_hash_root": hash_root,
    }

    output_root = Path(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    target = output_root / f"assistance-{stamp}-{short}"
    if target.exists():
        raise ExportError(f"dataset already exists: {target.name}")
    temp_dir = Path(
        tempfile.mkdtemp(prefix=".export-", dir=str(output_root))
    )
    try:
        runs_path = temp_dir / "runs.jsonl"
        runs_path.write_bytes(body)
        (temp_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        _harden(temp_dir)
        os.replace(temp_dir, target)
    except OSError as error:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise ExportError(str(error)) from error
    return ExportResult(directory=target, manifest=manifest)


def _harden(directory: Path) -> None:
    with contextlib.suppress(OSError):
        directory.chmod(0o700)
    for path in directory.iterdir():
        with contextlib.suppress(OSError):
            path.chmod(0o600)


def _notes(
    connection: sqlite3.Connection, run_ids: list[str]
) -> dict[str, str | None]:
    """Redacted child and coach notes; the only free text in an export."""
    result: dict[str, str | None] = {"child": None, "coach": None}
    if not run_ids:
        return result
    placeholders = ",".join("?" for _ in run_ids)
    child = connection.execute(
        "SELECT note FROM assistance_feedback "
        f"WHERE source = 'child' AND run_id IN ({placeholders}) "
        "AND note IS NOT NULL AND note != '' "
        "ORDER BY created_at_ms DESC LIMIT 1",
        run_ids,
    ).fetchone()
    if child is not None and child["note"]:
        # Notes are redacted at write, and again at export for old rows.
        result["child"] = redact_text(str(child["note"])).text.strip()
    coach = connection.execute(
        "SELECT note FROM run_reviews "
        f"WHERE reviewer_kind = 'coach' AND run_id IN ({placeholders}) "
        "AND note IS NOT NULL AND note != '' "
        "ORDER BY updated_at_ms DESC LIMIT 1",
        run_ids,
    ).fetchone()
    if coach is not None and coach["note"]:
        result["coach"] = redact_text(str(coach["note"])).text.strip()
    return result


# --- replay --------------------------------------------------------------

ReplayOutcome = Literal["pass", "fail", "needs_review", "error"]


def verify_dataset(directory: Path) -> dict[str, Any]:
    """Verify hashes and ordering before any replay reads records."""
    directory = Path(directory)
    manifest_path = directory / "manifest.json"
    runs_path = directory / "runs.jsonl"
    if not manifest_path.is_file() or not runs_path.is_file():
        raise ExportError("dataset is missing its manifest or records")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    body = runs_path.read_bytes()
    if _sha256(body) != manifest["files"]["runs.jsonl"]:
        raise ExportError("runs.jsonl hash does not match the manifest")

    lines = body.decode("utf-8").splitlines()
    per_record = [
        _sha256(line.encode("utf-8")) for line in lines if line.strip()
    ]
    root = _sha256("".join(per_record).encode("utf-8"))
    if root != manifest["record_hash_root"]:
        raise ExportError("record hash root does not match the manifest")
    if len(per_record) != manifest["record_count"]:
        raise ExportError("record count does not match the manifest")
    records = [
        json.loads(line.encode("utf-8")) for line in lines if line.strip()
    ]
    expected_order = sorted(
        records, key=lambda item: item["fingerprint"]
    )
    if [item["fingerprint"] for item in records] != [
        item["fingerprint"] for item in expected_order
    ]:
        raise ExportError("records are not in canonical order")
    return {"manifest": manifest, "records": records}


def _structural_checks(record: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    harness = record.get("harness") or {}
    if not isinstance(harness.get("id"), str):
        problems.append("missing harness id")
    if not isinstance(harness.get("phase"), str):
        problems.append("missing harness phase")
    version = harness.get("version")
    if not isinstance(version, str) or not version.startswith("sha256:"):
        problems.append("bad harness version")
    outcome = record.get("outcome") or {}
    if outcome.get("status") not in {
        "answered",
        "candidates",
        "refused",
        "error",
    }:
        problems.append("bad status")
    if not isinstance(outcome.get("citations"), list):
        problems.append("citations is not a list")
    if not isinstance(outcome.get("evidence"), dict):
        problems.append("evidence is not an object")
    if outcome.get("plan_id") is not None and not isinstance(
        outcome.get("plan_version"), int
    ):
        problems.append("plan id without a plan version")
    if record.get("partition") not in {
        "regression",
        "reviewed",
        "unreviewed",
    }:
        problems.append("bad partition")
    return problems


def replay_dataset(
    directory: Path,
    *,
    tested_versions: dict[str, str] | None = None,
    report_root: Path = Path("data/reports"),
    write: bool = True,
) -> dict[str, Any]:
    """Offline structural replay; never calls a provider."""
    verified = verify_dataset(Path(directory))
    manifest = verified["manifest"]
    records = verified["records"]
    tested_versions = tested_versions or {}
    results: list[dict[str, Any]] = []
    counts = {
        "pass": 0,
        "fail": 0,
        "needs_review": 0,
        "error": 0,
    }

    for record in records:
        key = f"{record['harness']['id']}:{record['harness']['phase']}"
        tested = tested_versions.get(key)
        drift = tested is not None and tested != record["harness"]["version"]
        problems = _structural_checks(record)
        if problems:
            outcome: ReplayOutcome = "fail"
            detail = "; ".join(problems)
        elif drift:
            outcome = "needs_review"
            detail = "version drift"
        elif not record.get("replayable"):
            outcome = "needs_review"
            detail = "no replay input (text not captured)"
        else:
            outcome = "needs_review"
            detail = "structure passed; accuracy needs a coach"
        counts[outcome] += 1
        results.append(
            {
                "fingerprint": record["fingerprint"],
                "harness": key,
                "source_version": record["harness"]["version"],
                "tested_version": tested,
                "version_drift": drift,
                "outcome": outcome,
                "detail": detail,
            }
        )

    report = {
        "dataset": str(Path(directory)),
        "dataset_hash": manifest["record_hash_root"],
        "created_at": _iso(int(time.time() * 1000)),
        "record_count": len(records),
        "counts": counts,
        "results": results,
    }
    if write:
        report_root = Path(report_root)
        report_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = report_root / f"assistance-replay-{stamp}.json"
        path.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        report["report_path"] = str(path)
    return report


def list_datasets(root: Path = DATASET_ROOT) -> list[dict[str, Any]]:
    root = Path(root)
    if not root.is_dir():
        return []
    entries: list[dict[str, Any]] = []
    for directory in sorted(root.glob("assistance-*")):
        manifest_path = directory / "manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(
                manifest_path.read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        entries.append(
            {
                "path": str(directory),
                "created_at": manifest.get("created_at"),
                "record_count": manifest.get("record_count"),
                "contains_content": manifest.get("contains_content"),
                "dataset_version": manifest.get("dataset_version"),
            }
        )
    return entries


def prune_datasets(
    root: Path,
    *,
    older_than_days: int,
    confirm: bool,
) -> list[str]:
    if not confirm:
        raise ExportError("pruning requires explicit confirmation")
    root = Path(root)
    if not root.is_dir():
        return []
    cutoff = time.time() - older_than_days * 86400
    removed: list[str] = []
    for directory in root.glob("assistance-*"):
        try:
            if directory.stat().st_mtime >= cutoff:
                continue
        except OSError:
            continue
        shutil.rmtree(directory)
        removed.append(str(directory))
    return removed
