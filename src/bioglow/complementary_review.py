"""Explicit review evidence for approved complementary-source retrieval (T-081)."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import (
    CoachArchiveAnnotationBatch,
)
from bioglow.source_register import SourceRegister

SCHEMA_VERSION = "1.0"
REVIEW_ID = "complementary-review-evidence"


class ComplementaryReviewError(ValueError):
    """Raised when review evidence is incomplete or inconsistent."""


@dataclass(frozen=True)
class ReviewDecision:
    record_id: str
    approval_state: str
    review_state: str
    reviewer: str | None = None


@dataclass(frozen=True)
class ReviewEvidence:
    schema_version: str
    review_id: str
    source_register_id: str
    reviewer: str
    reviewer_roles: tuple[str, ...]
    date: str
    statement: str
    retrieval_use_allowed: bool
    release_use_allowed: bool
    rights_state: str
    redistribution: str
    families: tuple[ReviewDecision, ...]
    snapshots: tuple[ReviewDecision, ...]
    units: tuple[ReviewDecision, ...]

    @property
    def unit_ids(self) -> frozenset[str]:
        return frozenset(item.record_id for item in self.units)


def _decision(raw: dict[str, Any], key: str) -> ReviewDecision:
    return ReviewDecision(
        record_id=str(raw.get(key, "")),
        approval_state=str(raw.get("approval_state", "")),
        review_state=str(raw.get("review_state", "")),
        reviewer=(
            str(raw["reviewer"]) if raw.get("reviewer") is not None else None
        ),
    )


def _decisions(raw: Any, key: str) -> tuple[ReviewDecision, ...]:
    if not isinstance(raw, list):
        raise ComplementaryReviewError(f"review evidence: {key} must be a list")
    return tuple(
        _decision(item, key) for item in raw if isinstance(item, dict)
    )


def load_review_evidence(
    path: Path,
    register: SourceRegister,
    units: CoachArchiveAnnotationBatch,
) -> ReviewEvidence:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ComplementaryReviewError("Review evidence must be an object.")
    problems: list[str] = []
    for field in (
        "schema_version",
        "review_id",
        "source_register_id",
        "reviewer",
        "date",
        "statement",
    ):
        if not str(raw.get(field, "")).strip():
            problems.append(f"missing {field}")
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("unexpected schema_version")
    if str(raw.get("review_id", "")) != REVIEW_ID:
        problems.append("unexpected review_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    if raw.get("retrieval_use_allowed") is not True:
        problems.append("retrieval_use_allowed must be true")
    if raw.get("release_use_allowed") is not False:
        problems.append("release_use_allowed must be false")
    rights = raw.get("rights_policy")
    if not isinstance(rights, dict):
        problems.append("missing rights_policy")
        rights = {}
    if str(rights.get("rights_state", "")) != "pending":
        problems.append("review evidence must keep rights_state pending")
    if str(rights.get("redistribution", "")) != "not_allowed":
        problems.append(
            "review evidence must record redistribution not_allowed"
        )

    families = _decisions(raw.get("families"), "source_id")
    snapshots = _decisions(raw.get("snapshots"), "snapshot_id")
    unit_decisions = _decisions(raw.get("units"), "unit_id")
    expected_families = {item.source_id for item in register.source_families}
    expected_snapshots = {item.snapshot_id for item in register.snapshots}
    expected_units = {item.unit_id for item in units.units}
    for label, decisions, expected in (
        ("families", families, expected_families),
        ("snapshots", snapshots, expected_snapshots),
        ("units", unit_decisions, expected_units),
    ):
        seen = {item.record_id for item in decisions}
        if len(seen) != len(decisions):
            problems.append(f"{label}: duplicate record_id")
        if seen != expected:
            problems.append(
                f"{label}: coverage mismatch "
                f"missing={sorted(expected - seen)} "
                f"extra={sorted(seen - expected)}"
            )
        for item in decisions:
            if item.approval_state != "approved":
                problems.append(f"{label} {item.record_id!r}: not approved")
            if item.review_state != "reviewed":
                problems.append(f"{label} {item.record_id!r}: not reviewed")
    reviewer = str(raw.get("reviewer", ""))
    for item in unit_decisions:
        if item.reviewer != reviewer:
            problems.append(
                f"unit {item.record_id!r}: reviewer does not match evidence"
            )
    if problems:
        raise ComplementaryReviewError("; ".join(problems))
    return ReviewEvidence(
        schema_version=SCHEMA_VERSION,
        review_id=REVIEW_ID,
        source_register_id=register.register_id,
        reviewer=reviewer,
        reviewer_roles=tuple(
            str(item) for item in raw.get("reviewer_roles", [])
        ),
        date=str(raw.get("date", "")),
        statement=str(raw.get("statement", "")),
        retrieval_use_allowed=True,
        release_use_allowed=False,
        rights_state="pending",
        redistribution="not_allowed",
        families=families,
        snapshots=snapshots,
        units=unit_decisions,
    )


def apply_review_evidence(
    register: SourceRegister,
    units: CoachArchiveAnnotationBatch,
    evidence: ReviewEvidence,
) -> tuple[SourceRegister, CoachArchiveAnnotationBatch]:
    family_map = {item.record_id: item for item in evidence.families}
    snapshot_map = {item.record_id: item for item in evidence.snapshots}
    unit_map = {item.record_id: item for item in evidence.units}
    families = tuple(
        replace(
            family,
            approval_state=family_map[family.source_id].approval_state,
            review_state=family_map[family.source_id].review_state,
        )
        for family in register.source_families
    )
    snapshots = tuple(
        replace(
            snapshot,
            approval_state=snapshot_map[snapshot.snapshot_id].approval_state,
            review_state=snapshot_map[snapshot.snapshot_id].review_state,
        )
        for snapshot in register.snapshots
    )
    updated_units = tuple(
        replace(
            unit,
            approval_state=unit_map[unit.unit_id].approval_state,
            review_state=unit_map[unit.unit_id].review_state,
            reviewer=unit_map[unit.unit_id].reviewer,
            evidence=replace(unit.evidence, review_state="reviewed"),
        )
        for unit in units.units
    )
    return (
        replace(register, source_families=families, snapshots=snapshots),
        replace(units, units=updated_units),
    )
