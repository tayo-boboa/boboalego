"""Optional family-engagement annotations (T-067)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import (
    ALIGNMENTS,
    CoachArchiveAnnotationBatch,
    CoachArchiveAnnotationError,
    build_source_annotations,
    load_source_annotations,
    write_coach_archive_annotations,
)
from bioglow.source_register import SourceRegister

SCHEMA_VERSION = "1.0"
ANNOTATION_ID = "family-engagement-semantic-units"
FAMILY_SOURCE_IDS = frozenset({"ELR-002", "ELR-018"})
NON_ACTIVITY_UNIT_TYPES = frozenset({"reference_or_navigation_section"})
FamilyEngagementAnnotationError = CoachArchiveAnnotationError


def _validate_family_raw(raw: dict[str, Any]) -> None:
    """Reject scoring or child-game fields that must not enter BIOGLOW."""
    problems: list[str] = []
    forbidden = {
        "t041_eligible",
        "scoring",
        "score",
        "points",
        "game_points",
        "outcome_ids",
        "session_ids",
    }
    for item in [raw, *raw.get("units", [])]:
        if not isinstance(item, dict):
            continue
        present = sorted(forbidden & set(item))
        if present:
            problems.append(f"forbidden scoring/alignment fields: {present}")
    if problems:
        raise FamilyEngagementAnnotationError("; ".join(problems))


def _validate_family_batch(batch: CoachArchiveAnnotationBatch) -> None:
    problems: list[str] = []
    covered = {item.source_id for item in batch.sources}
    if covered != FAMILY_SOURCE_IDS:
        problems.append(
            f"family coverage mismatch missing="
            f"{sorted(FAMILY_SOURCE_IDS - covered)} "
            f"extra={sorted(covered - FAMILY_SOURCE_IDS)}"
        )
    for item in batch.sources:
        if item.disposition != "optional_family_review":
            problems.append(f"source {item.source_id!r}: not optional_family_review")
    for unit in batch.units:
        if unit.source_id not in FAMILY_SOURCE_IDS:
            problems.append(f"unit {unit.unit_id!r}: non-family source")
        if unit.audience.controlled_value is not None:
            problems.append(
                f"unit {unit.unit_id!r}: caregiver audience must stay unknown"
            )
        if unit.bioglow_alignment not in ALIGNMENTS:
            problems.append(f"unit {unit.unit_id!r}: invalid alignment")
        if unit.review_state != "needs_review":
            problems.append(f"unit {unit.unit_id!r}: must remain needs_review")
        if unit.unit_type not in NON_ACTIVITY_UNIT_TYPES:
            application = unit.proposed_application.casefold()
            if "optional" not in application:
                problems.append(
                    f"unit {unit.unit_id!r}: family participation is not optional"
                )
            if "t-041" not in application:
                problems.append(
                    f"unit {unit.unit_id!r}: missing T-041 boundary"
                )
    if problems:
        raise FamilyEngagementAnnotationError("; ".join(problems))


def build_family_engagement_annotations(
    root: Path,
    research_register_path: Path,
    register: SourceRegister,
) -> CoachArchiveAnnotationBatch:
    """Build deterministic optional family-engagement annotations."""
    batch = build_source_annotations(
        root,
        research_register_path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=FAMILY_SOURCE_IDS,
        archived_source_ids=frozenset(),
        scope="optional family-engagement resources",
    )
    _validate_family_batch(batch)
    return batch


def load_family_engagement_annotations(
    path: Path, register: SourceRegister
) -> CoachArchiveAnnotationBatch:
    """Load and validate the family-engagement annotation batch."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise FamilyEngagementAnnotationError("Annotation batch must be an object.")
    if str(raw.get("annotation_id", "")) != ANNOTATION_ID:
        raise FamilyEngagementAnnotationError("unexpected annotation_id")
    _validate_family_raw(raw)
    batch = load_source_annotations(
        path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=FAMILY_SOURCE_IDS,
        archived_source_ids=frozenset(),
    )
    _validate_family_batch(batch)
    return batch


def write_family_engagement_annotations(
    batch: CoachArchiveAnnotationBatch, path: Path
) -> None:
    write_coach_archive_annotations(batch, path)
