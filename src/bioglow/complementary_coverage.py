"""Deterministic coverage report for the complementary-source integration (T-077).

The report accounts for every source family, snapshot, and candidate semantic
unit. It records coverage status, the reason for that status, and crosswalk
coverage without adding timestamps or volatile HTTP headers to canonical output.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import CoachArchiveAnnotationBatch
from bioglow.crosswalks import CrosswalkRegister
from bioglow.source_register import SourceRegister

SCHEMA_VERSION = "1.0"
COVERAGE_ID = "complementary-source-coverage"
STATUSES = ("covered", "not_applicable", "unavailable", "needs_review")
STATUS_SET = frozenset(STATUSES)
APPROVED_REVIEW_STATES = frozenset({"source_stated", "reviewed"})


class ComplementaryCoverageError(ValueError):
    """Raised when the complementary coverage report fails validation."""


@dataclass(frozen=True)
class CoverageFamily:
    source_id: str
    status: str
    reason: str
    approval_state: str
    review_state: str
    rights_state: str
    snapshot_ids: tuple[str, ...]
    unit_ids: tuple[str, ...]


@dataclass(frozen=True)
class CoverageSnapshot:
    snapshot_id: str
    source_id: str
    status: str
    reason: str
    approval_state: str
    review_state: str
    http_status: int
    storage: str
    unit_ids: tuple[str, ...]


@dataclass(frozen=True)
class CoverageUnit:
    unit_id: str
    source_id: str
    snapshot_id: str | None
    unit_type: str
    status: str
    reason: str
    disposition: str
    approval_state: str
    review_state: str
    crosswalk_status: str
    crosswalk_ids: tuple[str, ...]


@dataclass(frozen=True)
class ComplementaryCoverage:
    schema_version: str
    coverage_id: str
    source_register_id: str
    semantic_units_annotation_id: str
    crosswalk_register_id: str | None
    families: tuple[CoverageFamily, ...]
    snapshots: tuple[CoverageSnapshot, ...]
    units: tuple[CoverageUnit, ...]
    summary: dict[str, Any]


def _status_counts(items: Sequence[Any], attribute: str) -> dict[str, int]:
    counts = {status: 0 for status in STATUSES}
    for item in items:
        status = str(getattr(item, attribute))
        counts[status] = counts.get(status, 0) + 1
    return counts


def _summary(
    families: Sequence[CoverageFamily],
    snapshots: Sequence[CoverageSnapshot],
    units: Sequence[CoverageUnit],
) -> dict[str, Any]:
    by_source: dict[str, int] = {}
    for unit in units:
        by_source[unit.source_id] = by_source.get(unit.source_id, 0) + 1
    approved_crosswalk_ids = {crosswalk_id for unit in units for crosswalk_id in unit.crosswalk_ids}
    return {
        "family_count": len(families),
        "snapshot_count": len(snapshots),
        "unit_count": len(units),
        "family_status_counts": _status_counts(families, "status"),
        "snapshot_status_counts": _status_counts(snapshots, "status"),
        "unit_status_counts": _status_counts(units, "status"),
        "crosswalk_status_counts": _status_counts(units, "crosswalk_status"),
        "unit_count_by_source": dict(sorted(by_source.items())),
        "crosswalk_count": len(approved_crosswalk_ids),
        "units_with_approved_crosswalk": sum(
            1 for unit in units if unit.crosswalk_status == "covered"
        ),
    }


def _family_status(
    family: Any,
    snapshots: Sequence[Any],
) -> tuple[str, str]:
    family_snapshots = [
        snapshot for snapshot in snapshots if snapshot.source_id == family.source_id
    ]
    if not family.snapshot_ids or not family_snapshots:
        return ("unavailable", "family has no registered snapshots")
    if all(
        snapshot.http_status < 200 or snapshot.http_status >= 300 for snapshot in family_snapshots
    ):
        return ("unavailable", "all family snapshots are unavailable")
    if family.approval_state != "approved" or family.review_state != "reviewed":
        return (
            "needs_review",
            f"family approval_state={family.approval_state!r} review_state={family.review_state!r}",
        )
    return ("covered", "family is approved and reviewed")


def _snapshot_status(
    snapshot: Any,
    unit_ids: Sequence[str],
) -> tuple[str, str]:
    if snapshot.http_status < 200 or snapshot.http_status >= 300:
        return (
            "unavailable",
            f"snapshot http_status={snapshot.http_status}",
        )
    if not snapshot.content_hash:
        return ("unavailable", "snapshot has no content hash")
    if not unit_ids:
        return ("not_applicable", "snapshot has no semantic units")
    if snapshot.approval_state != "approved" or snapshot.review_state != "reviewed":
        return (
            "needs_review",
            f"snapshot approval_state={snapshot.approval_state!r} "
            f"review_state={snapshot.review_state!r}",
        )
    return ("covered", "snapshot is approved and reviewed")


def _unit_status(
    unit: Any,
    family: Any,
    snapshot: Any,
) -> tuple[str, str]:
    if snapshot is None:
        return ("unavailable", "unit has no registered snapshot")
    if snapshot.http_status < 200 or snapshot.http_status >= 300:
        return (
            "unavailable",
            f"snapshot {snapshot.snapshot_id!r} is unavailable",
        )
    if family is None:
        return ("unavailable", "unit has no registered source family")
    if (
        unit.approval_state == "approved"
        and unit.review_state in APPROVED_REVIEW_STATES
        and family.approval_state == "approved"
        and family.review_state == "reviewed"
        and snapshot.approval_state == "approved"
        and snapshot.review_state == "reviewed"
    ):
        return ("covered", "unit, family, and snapshot are approved")
    return (
        "needs_review",
        f"unit approval_state={unit.approval_state!r} review_state={unit.review_state!r}",
    )


def _crosswalk_status(
    unit_id: str,
    crosswalks: CrosswalkRegister | None,
) -> tuple[str, tuple[str, ...]]:
    if crosswalks is None:
        return ("not_applicable", ())
    unit_crosswalks = [
        crosswalk for crosswalk in crosswalks.crosswalks if crosswalk.unit_id == unit_id
    ]
    if not unit_crosswalks:
        return ("not_applicable", ())
    approved = tuple(
        sorted(
            crosswalk.crosswalk_id
            for crosswalk in unit_crosswalks
            if crosswalk.approval_state == "approved" and crosswalk.review_state == "reviewed"
        )
    )
    if approved:
        return ("covered", approved)
    return (
        "needs_review",
        tuple(sorted(crosswalk.crosswalk_id for crosswalk in unit_crosswalks)),
    )


def build_complementary_coverage(
    register: SourceRegister,
    semantic_units: CoachArchiveAnnotationBatch,
    *,
    crosswalks: CrosswalkRegister | None = None,
) -> ComplementaryCoverage:
    """Build a deterministic coverage report for every registered record."""
    if (
        crosswalks is not None
        and crosswalks.semantic_units_annotation_id != semantic_units.annotation_id
    ):
        raise ComplementaryCoverageError(
            "crosswalk register does not belong to these semantic units"
        )
    families_by_id = {family.source_id: family for family in register.source_families}
    snapshots_by_id = {snapshot.snapshot_id: snapshot for snapshot in register.snapshots}
    units_by_snapshot: dict[str, list[str]] = {}
    for unit in semantic_units.units:
        if unit.snapshot_id is not None:
            units_by_snapshot.setdefault(unit.snapshot_id, []).append(unit.unit_id)
    snapshots: list[CoverageSnapshot] = []
    for snapshot in register.snapshots:
        unit_ids = tuple(sorted(units_by_snapshot.get(snapshot.snapshot_id, ())))
        status, reason = _snapshot_status(snapshot, unit_ids)
        snapshots.append(
            CoverageSnapshot(
                snapshot_id=snapshot.snapshot_id,
                source_id=snapshot.source_id,
                status=status,
                reason=reason,
                approval_state=snapshot.approval_state,
                review_state=snapshot.review_state,
                http_status=snapshot.http_status,
                storage=snapshot.storage,
                unit_ids=unit_ids,
            )
        )
    families: list[CoverageFamily] = []
    for family in register.source_families:
        family_units = tuple(
            sorted(
                unit.unit_id for unit in semantic_units.units if unit.source_id == family.source_id
            )
        )
        status, reason = _family_status(family, register.snapshots)
        families.append(
            CoverageFamily(
                source_id=family.source_id,
                status=status,
                reason=reason,
                approval_state=family.approval_state,
                review_state=family.review_state,
                rights_state=family.rights_state,
                snapshot_ids=family.snapshot_ids,
                unit_ids=family_units,
            )
        )
    units: list[CoverageUnit] = []
    for unit in semantic_units.units:
        unit_family = families_by_id.get(unit.source_id)
        unit_snapshot = snapshots_by_id.get(unit.snapshot_id or "")
        status, reason = _unit_status(unit, unit_family, unit_snapshot)
        crosswalk_status, crosswalk_ids = _crosswalk_status(unit.unit_id, crosswalks)
        units.append(
            CoverageUnit(
                unit_id=unit.unit_id,
                source_id=unit.source_id,
                snapshot_id=unit.snapshot_id,
                unit_type=unit.unit_type,
                status=status,
                reason=reason,
                disposition=unit.disposition,
                approval_state=unit.approval_state,
                review_state=unit.review_state,
                crosswalk_status=crosswalk_status,
                crosswalk_ids=crosswalk_ids,
            )
        )
    families_tuple = tuple(sorted(families, key=lambda item: item.source_id))
    snapshots_tuple = tuple(sorted(snapshots, key=lambda item: item.snapshot_id))
    units_tuple = tuple(sorted(units, key=lambda item: item.unit_id))
    return ComplementaryCoverage(
        schema_version=SCHEMA_VERSION,
        coverage_id=COVERAGE_ID,
        source_register_id=register.register_id,
        semantic_units_annotation_id=semantic_units.annotation_id,
        crosswalk_register_id=(
            crosswalks.crosswalk_register_id if crosswalks is not None else None
        ),
        families=families_tuple,
        snapshots=snapshots_tuple,
        units=units_tuple,
        summary=_summary(families_tuple, snapshots_tuple, units_tuple),
    )


def _parse_text_tuple(item: Mapping[str, Any], key: str) -> tuple[str, ...]:
    return tuple(str(value) for value in item.get(key, ()))


def _parse_family(raw: Mapping[str, Any]) -> CoverageFamily:
    return CoverageFamily(
        source_id=str(raw.get("source_id", "")),
        status=str(raw.get("status", "")),
        reason=str(raw.get("reason", "")),
        approval_state=str(raw.get("approval_state", "")),
        review_state=str(raw.get("review_state", "")),
        rights_state=str(raw.get("rights_state", "")),
        snapshot_ids=_parse_text_tuple(raw, "snapshot_ids"),
        unit_ids=_parse_text_tuple(raw, "unit_ids"),
    )


def _parse_snapshot(raw: Mapping[str, Any]) -> CoverageSnapshot:
    return CoverageSnapshot(
        snapshot_id=str(raw.get("snapshot_id", "")),
        source_id=str(raw.get("source_id", "")),
        status=str(raw.get("status", "")),
        reason=str(raw.get("reason", "")),
        approval_state=str(raw.get("approval_state", "")),
        review_state=str(raw.get("review_state", "")),
        http_status=int(raw.get("http_status") or 0),
        storage=str(raw.get("storage", "")),
        unit_ids=_parse_text_tuple(raw, "unit_ids"),
    )


def _parse_unit(raw: Mapping[str, Any]) -> CoverageUnit:
    snapshot_id = raw.get("snapshot_id")
    return CoverageUnit(
        unit_id=str(raw.get("unit_id", "")),
        source_id=str(raw.get("source_id", "")),
        snapshot_id=str(snapshot_id) if snapshot_id is not None else None,
        unit_type=str(raw.get("unit_type", "")),
        status=str(raw.get("status", "")),
        reason=str(raw.get("reason", "")),
        disposition=str(raw.get("disposition", "")),
        approval_state=str(raw.get("approval_state", "")),
        review_state=str(raw.get("review_state", "")),
        crosswalk_status=str(raw.get("crosswalk_status", "")),
        crosswalk_ids=_parse_text_tuple(raw, "crosswalk_ids"),
    )


def load_complementary_coverage(
    path: Path,
    register: SourceRegister,
    semantic_units: CoachArchiveAnnotationBatch,
    *,
    crosswalks: CrosswalkRegister | None = None,
) -> ComplementaryCoverage:
    """Load and validate a committed coverage report."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ComplementaryCoverageError("Coverage report must be an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("unexpected schema_version")
    if str(raw.get("coverage_id", "")) != COVERAGE_ID:
        problems.append("unexpected coverage_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    if str(raw.get("semantic_units_annotation_id", "")) != semantic_units.annotation_id:
        problems.append("semantic_units_annotation_id does not match")
    crosswalk_register_id = raw.get("crosswalk_register_id")
    if (
        crosswalks is not None
        and str(crosswalk_register_id or "") != crosswalks.crosswalk_register_id
    ):
        problems.append("crosswalk_register_id does not match")
    families = tuple(
        _parse_family(item) for item in raw.get("families", ()) if isinstance(item, Mapping)
    )
    snapshots = tuple(
        _parse_snapshot(item) for item in raw.get("snapshots", ()) if isinstance(item, Mapping)
    )
    units = tuple(_parse_unit(item) for item in raw.get("units", ()) if isinstance(item, Mapping))
    expected_families = {family.source_id for family in register.source_families}
    expected_snapshots = {snapshot.snapshot_id for snapshot in register.snapshots}
    expected_units = {unit.unit_id for unit in semantic_units.units}
    family_ids = {family.source_id for family in families}
    snapshot_ids = {snapshot.snapshot_id for snapshot in snapshots}
    unit_ids = {unit.unit_id for unit in units}
    if family_ids != expected_families:
        problems.append(
            f"family coverage mismatch missing="
            f"{sorted(expected_families - family_ids)} "
            f"extra={sorted(family_ids - expected_families)}"
        )
    if snapshot_ids != expected_snapshots:
        problems.append(
            f"snapshot coverage mismatch missing="
            f"{sorted(expected_snapshots - snapshot_ids)} "
            f"extra={sorted(snapshot_ids - expected_snapshots)}"
        )
    if unit_ids != expected_units:
        problems.append(
            f"unit coverage mismatch missing="
            f"{sorted(expected_units - unit_ids)} "
            f"extra={sorted(unit_ids - expected_units)}"
        )
    records: tuple[CoverageFamily | CoverageSnapshot | CoverageUnit, ...] = (
        *families,
        *snapshots,
        *units,
    )
    for record in records:
        if record.status not in STATUS_SET:
            problems.append(
                f"invalid status {record.status!r} on {getattr(record, 'source_id', '')!r}"
            )
    for unit in units:
        if unit.crosswalk_status not in STATUS_SET:
            problems.append(
                f"unit {unit.unit_id!r}: invalid crosswalk status {unit.crosswalk_status!r}"
            )
    if problems:
        raise ComplementaryCoverageError("; ".join(problems))
    families_tuple = tuple(sorted(families, key=lambda item: item.source_id))
    snapshots_tuple = tuple(sorted(snapshots, key=lambda item: item.snapshot_id))
    units_tuple = tuple(sorted(units, key=lambda item: item.unit_id))
    return ComplementaryCoverage(
        schema_version=str(raw.get("schema_version", "")),
        coverage_id=str(raw.get("coverage_id", "")),
        source_register_id=str(raw.get("source_register_id", "")),
        semantic_units_annotation_id=str(raw.get("semantic_units_annotation_id", "")),
        crosswalk_register_id=(
            str(crosswalk_register_id) if crosswalk_register_id is not None else None
        ),
        families=families_tuple,
        snapshots=snapshots_tuple,
        units=units_tuple,
        summary=_summary(families_tuple, snapshots_tuple, units_tuple),
    )


def coverage_to_dict(coverage: ComplementaryCoverage) -> dict[str, Any]:
    return asdict(coverage)


def write_complementary_coverage(coverage: ComplementaryCoverage, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            coverage_to_dict(coverage),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
