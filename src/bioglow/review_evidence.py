"""Per-record content-review and rights-clearance evidence.

Content review changes review state only. Rights clearance changes rights state
only. Each record has its own evidence, newer versions supersede older ones, and
no wildcard or bulk entry is accepted.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_PATH = ROOT / "data" / "review" / "record-review-evidence.json"
MIGRATION_PATH = ROOT / "data" / "review" / "migration-report.json"
LEGACY_EVIDENCE = ROOT / "data" / "ontology" / "complementary-review-evidence.json"
COMPLEMENTARY_REGISTER = (
    ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
COMPLEMENTARY_UNITS = ROOT / "data" / "ontology" / "complementary-semantic-units.json"
SCHEMA_VERSION = "1.0"
EVIDENCE_ID = "record-review-evidence"
WILDCARD_PATTERN = re.compile(r"[*?]|\ball\b", re.IGNORECASE)


class ReviewEvidenceError(ValueError):
    """Raised when review evidence is incomplete, bulk, or inconsistent."""


@dataclass(frozen=True)
class ReviewRecord:
    review_id: str
    record_id: str
    record_kind: str
    decision: str
    reviewer: str
    reviewer_role: str
    date: str
    version: int
    statement: str
    evidence: dict[str, Any]
    supersedes: str | None = None
    review_state: str | None = None
    approval_state: str | None = None
    rights_status: str | None = None
    redistribution: str | None = None


@dataclass(frozen=True)
class ReviewBatch:
    schema_version: str
    evidence_id: str
    content_reviews: tuple[ReviewRecord, ...]
    rights_clearances: tuple[ReviewRecord, ...]


def _record(raw: dict[str, Any], *, role: str) -> ReviewRecord:
    return ReviewRecord(
        review_id=str(raw.get("review_id", "")),
        record_id=str(raw.get("record_id", "")),
        record_kind=str(raw.get("record_kind", "")),
        decision=str(raw.get("decision", "")),
        reviewer=str(raw.get("reviewer", "")),
        reviewer_role=str(raw.get("reviewer_role", role)),
        date=str(raw.get("date", "")),
        version=int(raw.get("version", 0)),
        statement=str(raw.get("statement", "")),
        evidence=dict(raw.get("evidence") or {}),
        supersedes=(
            str(raw["supersedes"]) if raw.get("supersedes") is not None else None
        ),
        review_state=(
            str(raw["review_state"]) if raw.get("review_state") is not None else None
        ),
        approval_state=(
            str(raw["approval_state"])
            if raw.get("approval_state") is not None
            else None
        ),
        rights_status=(
            str(raw["rights_status"]) if raw.get("rights_status") is not None else None
        ),
        redistribution=(
            str(raw["redistribution"]) if raw.get("redistribution") is not None else None
        ),
    )


def _validate_records(
    records: tuple[ReviewRecord, ...],
    *,
    label: str,
    role: str,
) -> list[str]:
    problems: list[str] = []
    seen_review_ids: set[str] = set()
    seen_versions: set[tuple[str, int]] = set()
    for record in records:
        if not record.review_id:
            problems.append(f"{label}: missing review_id")
        if record.review_id in seen_review_ids:
            problems.append(f"{label}: duplicate review_id {record.review_id!r}")
        seen_review_ids.add(record.review_id)
        if not record.record_id:
            problems.append(f"{label}: missing record_id")
        if WILDCARD_PATTERN.search(record.record_id):
            problems.append(
                f"{label}: wildcard or bulk record_id {record.record_id!r}"
            )
        if not record.record_kind:
            problems.append(f"{label}: missing record_kind")
        if record.version < 1:
            problems.append(f"{label}: version must be >= 1")
        key = (record.record_id, record.version)
        if key in seen_versions:
            problems.append(
                f"{label}: duplicate record/version {record.record_id!r} v{record.version}"
            )
        seen_versions.add(key)
        if not record.reviewer or not record.date or not record.statement:
            problems.append(f"{label}: {record.record_id!r} lacks reviewer/date/statement")
        if record.reviewer_role != role:
            problems.append(
                f"{label}: {record.record_id!r} reviewer_role {record.reviewer_role!r} "
                f"must be {role!r}"
            )
        if role == "content":
            if record.rights_status is not None or record.redistribution is not None:
                problems.append(
                    f"{label}: content review {record.record_id!r} must not touch rights"
                )
            if record.decision not in {"reviewed", "needs_review", "unresolved"}:
                problems.append(
                    f"{label}: invalid content decision {record.decision!r}"
                )
        else:
            if (
                record.review_state is not None
                or record.approval_state is not None
            ):
                problems.append(
                    f"{label}: rights clearance {record.record_id!r} must not touch review"
                )
            if record.decision not in {"pending", "cleared", "denied"}:
                problems.append(
                    f"{label}: invalid rights decision {record.decision!r}"
                )
    return problems


def validate_coverage(
    batch: ReviewBatch,
    *,
    expected_content_ids: set[str],
    expected_rights_ids: set[str],
) -> list[str]:
    problems: list[str] = []
    for label, records, expected in (
        ("content", batch.content_reviews, expected_content_ids),
        ("rights", batch.rights_clearances, expected_rights_ids),
    ):
        seen = {record.record_id for record in records}
        missing = sorted(expected - seen)
        extra = sorted(seen - expected)
        if missing:
            problems.append(f"{label}: missing records {missing}")
        if extra:
            problems.append(f"{label}: extra records {extra}")
    return problems


def load_evidence(
    path: Path = EVIDENCE_PATH,
    *,
    expected_content_ids: set[str] | None = None,
    expected_rights_ids: set[str] | None = None,
) -> ReviewBatch:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if str(raw.get("schema_version")) != SCHEMA_VERSION:
        raise ReviewEvidenceError("unexpected schema_version")
    if str(raw.get("evidence_id")) != EVIDENCE_ID:
        raise ReviewEvidenceError("unexpected evidence_id")
    content = tuple(
        _record(item, role="content")
        for item in raw.get("content_reviews") or []
        if isinstance(item, dict)
    )
    rights = tuple(
        _record(item, role="rights")
        for item in raw.get("rights_clearances") or []
        if isinstance(item, dict)
    )
    problems = [
        *_validate_records(content, label="content", role="content"),
        *_validate_records(rights, label="rights", role="rights"),
    ]
    batch = ReviewBatch(
        schema_version=SCHEMA_VERSION,
        evidence_id=EVIDENCE_ID,
        content_reviews=content,
        rights_clearances=rights,
    )
    if expected_content_ids is not None or expected_rights_ids is not None:
        problems.extend(
            validate_coverage(
                batch,
                expected_content_ids=expected_content_ids or set(),
                expected_rights_ids=expected_rights_ids or set(),
            )
        )
    if problems:
        raise ReviewEvidenceError("; ".join(problems))
    return batch


def latest_by_record(records: tuple[ReviewRecord, ...]) -> dict[str, ReviewRecord]:
    """Pick the highest version per record; equal versions must agree."""
    grouped: dict[str, list[ReviewRecord]] = defaultdict(list)
    for record in records:
        grouped[record.record_id].append(record)
    latest: dict[str, ReviewRecord] = {}
    for record_id, items in grouped.items():
        versions = {item.version for item in items}
        if len(versions) != len(items):
            raise ReviewEvidenceError(
                f"{record_id}: duplicate version for the same record"
            )
        chosen = max(items, key=lambda item: item.version)
        latest[record_id] = chosen
    return latest


def apply_content(
    records: list[dict[str, Any]], batch: ReviewBatch
) -> list[dict[str, Any]]:
    latest = latest_by_record(batch.content_reviews)
    updated = []
    for record in records:
        record_id = str(record.get("record_id") or record.get("unit_id") or "")
        decision = latest.get(record_id)
        if decision is None:
            updated.append(dict(record))
            continue
        next_record = dict(record)
        next_record["review_state"] = decision.review_state or decision.decision
        if decision.approval_state is not None:
            next_record["approval_state"] = decision.approval_state
        updated.append(next_record)
    return updated


def apply_rights(
    records: list[dict[str, Any]], batch: ReviewBatch
) -> list[dict[str, Any]]:
    latest = latest_by_record(batch.rights_clearances)
    updated = []
    for record in records:
        record_id = str(record.get("record_id") or record.get("unit_id") or "")
        decision = latest.get(record_id)
        if decision is None:
            updated.append(dict(record))
            continue
        next_record = dict(record)
        next_record["rights_status"] = decision.rights_status or decision.decision
        if decision.redistribution is not None:
            next_record["redistribution"] = decision.redistribution
        updated.append(next_record)
    return updated


def migrate_complementary_evidence(
    *,
    legacy_path: Path = LEGACY_EVIDENCE,
    register_path: Path = COMPLEMENTARY_REGISTER,
    units_path: Path = COMPLEMENTARY_UNITS,
) -> tuple[ReviewBatch, dict[str, Any]]:
    legacy = json.loads(Path(legacy_path).read_text(encoding="utf-8"))
    register = json.loads(Path(register_path).read_text(encoding="utf-8"))
    units = json.loads(Path(units_path).read_text(encoding="utf-8"))
    families = {str(item["source_id"]) for item in register["source_families"]}
    snapshots = {str(item["snapshot_id"]) for item in register["snapshots"]}
    unit_ids = {str(item["unit_id"]) for item in units["units"]}
    legacy_families = {str(item["source_id"]) for item in legacy["families"]}
    legacy_snapshots = {str(item["snapshot_id"]) for item in legacy["snapshots"]}
    legacy_units = {str(item["unit_id"]) for item in legacy["units"]}
    if families != legacy_families:
        raise ReviewEvidenceError("family coverage does not match the register")
    if snapshots != legacy_snapshots:
        raise ReviewEvidenceError("snapshot coverage does not match the register")
    if unit_ids != legacy_units:
        raise ReviewEvidenceError("unit coverage does not match the units batch")

    reviewer = str(legacy["reviewer"])
    date = str(legacy["date"])
    statement = str(legacy["statement"])
    rights_policy = legacy.get("rights_policy") or {}
    rights_status = str(rights_policy.get("rights_state", "pending"))
    redistribution = str(rights_policy.get("redistribution", "not_allowed"))

    content: list[ReviewRecord] = []
    rights: list[ReviewRecord] = []
    for kind, ids in (
        ("source", sorted(families)),
        ("snapshot", sorted(snapshots)),
        ("unit", sorted(unit_ids)),
    ):
        for record_id in ids:
            content.append(
                ReviewRecord(
                    review_id=f"content-{record_id.lower()}-v1",
                    record_id=record_id,
                    record_kind=kind,
                    decision="reviewed",
                    reviewer=reviewer,
                    reviewer_role="content",
                    date=date,
                    version=1,
                    statement=statement,
                    evidence={
                        "legacy_review_id": legacy.get("review_id"),
                        "scope": kind,
                    },
                    review_state="reviewed",
                    approval_state="approved",
                )
            )
            rights.append(
                ReviewRecord(
                    review_id=f"rights-{record_id.lower()}-v1",
                    record_id=record_id,
                    record_kind=kind,
                    decision="pending" if rights_status == "pending" else rights_status,
                    reviewer=reviewer,
                    reviewer_role="rights",
                    date=date,
                    version=1,
                    statement=(
                        "Rights reviewed; clearance remains pending and "
                        "redistribution is not allowed."
                    ),
                    evidence={
                        "legacy_review_id": legacy.get("review_id"),
                        "scope": kind,
                        "rights_policy": rights_policy,
                    },
                    rights_status=rights_status,
                    redistribution=redistribution,
                )
            )
    batch = ReviewBatch(
        schema_version=SCHEMA_VERSION,
        evidence_id=EVIDENCE_ID,
        content_reviews=tuple(content),
        rights_clearances=tuple(rights),
    )
    report = {
        "legacy_review_id": legacy.get("review_id"),
        "reviewer": reviewer,
        "date": date,
        "families": len(families),
        "snapshots": len(snapshots),
        "units": len(unit_ids),
        "content_records": len(content),
        "rights_records": len(rights),
        "missing": [],
        "extra": [],
        "duplicates": [],
        "rights_status": rights_status,
        "redistribution": redistribution,
    }
    return batch, report


def to_dict(batch: ReviewBatch) -> dict[str, Any]:
    def record_dict(record: ReviewRecord, role: str) -> dict[str, Any]:
        data: dict[str, Any] = {
            "review_id": record.review_id,
            "record_id": record.record_id,
            "record_kind": record.record_kind,
            "decision": record.decision,
            "reviewer": record.reviewer,
            "reviewer_role": record.reviewer_role,
            "date": record.date,
            "version": record.version,
            "statement": record.statement,
            "evidence": record.evidence,
        }
        if record.supersedes is not None:
            data["supersedes"] = record.supersedes
        if role == "content":
            data["review_state"] = record.review_state
            data["approval_state"] = record.approval_state
        else:
            data["rights_status"] = record.rights_status
            data["redistribution"] = record.redistribution
        return data

    return {
        "schema_version": batch.schema_version,
        "evidence_id": batch.evidence_id,
        "content_reviews": [
            record_dict(record, "content") for record in batch.content_reviews
        ],
        "rights_clearances": [
            record_dict(record, "rights") for record in batch.rights_clearances
        ],
    }


def write_evidence(batch: ReviewBatch, path: Path = EVIDENCE_PATH) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    data = to_dict(batch)
    data["content_reviews"].sort(key=lambda item: item["review_id"])
    data["rights_clearances"].sort(key=lambda item: item["review_id"])
    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_migration_report(report: dict[str, Any], path: Path = MIGRATION_PATH) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
