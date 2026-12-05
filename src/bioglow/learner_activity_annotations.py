"""Optional learner-activity and resource-variant annotations (T-066)."""

from __future__ import annotations

from pathlib import Path

from bioglow.coach_archive_annotations import (
    CoachArchiveAnnotationBatch,
    CoachArchiveAnnotationError,
    build_source_annotations,
    load_source_annotations,
    write_coach_archive_annotations,
)
from bioglow.source_register import SourceRegister

SCHEMA_VERSION = "1.0"
ANNOTATION_ID = "learner-activity-semantic-units"
LEARNER_ACTIVITY_SOURCE_IDS = frozenset(
    [
        "ELR-001",
        *[f"ELR-{number:03d}" for number in range(19, 53)],
        "ELR-054",
        "ELR-055",
        "ELR-056",
    ]
)
LearnerActivityAnnotationError = CoachArchiveAnnotationError


def build_learner_activity_annotations(
    root: Path,
    research_register_path: Path,
    register: SourceRegister,
) -> CoachArchiveAnnotationBatch:
    """Build deterministic learner-activity annotations from research units."""
    return build_source_annotations(
        root,
        research_register_path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=LEARNER_ACTIVITY_SOURCE_IDS,
        archived_source_ids=frozenset(),
        scope="optional learner activities and resource variants",
    )


def load_learner_activity_annotations(
    path: Path, register: SourceRegister
) -> CoachArchiveAnnotationBatch:
    """Load and validate the learner-activity annotation batch."""
    return load_source_annotations(
        path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=LEARNER_ACTIVITY_SOURCE_IDS,
        archived_source_ids=frozenset(),
    )


def write_learner_activity_annotations(
    batch: CoachArchiveAnnotationBatch, path: Path
) -> None:
    write_coach_archive_annotations(batch, path)
