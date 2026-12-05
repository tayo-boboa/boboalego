"""Shared supplemental-registry references for curriculum ontology batches."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from bioglow.coach_archive_annotations import CoachArchiveAnnotationBatch
from bioglow.complementary_annotations import ComplementaryAnnotationBatch
from bioglow.complementary_coverage import ComplementaryCoverage
from bioglow.source_register import SourceRegister


def build_complementary_registry_reference(
    register: SourceRegister,
    semantic_units: CoachArchiveAnnotationBatch,
    annotations: ComplementaryAnnotationBatch,
    coverage: ComplementaryCoverage,
) -> dict[str, Any]:
    """Return a path-free reference to the canonical complementary artifacts."""
    expected_register_id = register.register_id
    if semantic_units.source_register_id != expected_register_id:
        raise ValueError("semantic units refer to a different source register")
    if annotations.source_register_id != expected_register_id:
        raise ValueError("page annotations refer to a different source register")
    if coverage.source_register_id != expected_register_id:
        raise ValueError("coverage refers to a different source register")
    if semantic_units.annotation_id != coverage.semantic_units_annotation_id:
        raise ValueError("coverage refers to a different semantic-unit register")
    if annotations.annotation_id != "complementary-source-page-annotations":
        raise ValueError("unexpected page-annotation register")
    return {
        "registry_id": register.register_id,
        "schema_version": register.schema_version,
        "semantic_units_annotation_id": semantic_units.annotation_id,
        "semantic_units_schema_version": semantic_units.schema_version,
        "page_annotations_id": annotations.annotation_id,
        "page_annotations_schema_version": annotations.schema_version,
        "coverage_id": coverage.coverage_id,
        "coverage_schema_version": coverage.schema_version,
        "source_family_ids": sorted(
            family.source_id for family in register.source_families
        ),
        "snapshot_ids": sorted(
            snapshot.snapshot_id for snapshot in register.snapshots
        ),
    }


def attach_complementary_registry_reference(
    ontology: dict[str, Any],
    reference: dict[str, Any],
) -> dict[str, Any]:
    """Create an additive 1.3 batch with a reference, not copied registry data."""
    result = deepcopy(ontology)
    if not isinstance(result, dict):
        raise ValueError("content ontology must be an object")
    if not str(reference.get("registry_id", "")).strip():
        raise ValueError("registry reference requires registry_id")
    result["schema_version"] = "1.3"
    references = [
        item
        for item in result.get("supplemental_registry_refs", [])
        if isinstance(item, dict)
        and item.get("registry_id") != reference["registry_id"]
    ]
    references.append(deepcopy(reference))
    result["supplemental_registry_refs"] = sorted(
        references,
        key=lambda item: str(item.get("registry_id", "")),
    )
    coverage = list(result.get("coverage", []))
    if not any(
        isinstance(entry, dict)
        and entry.get("source_kind") == "supplemental"
        for entry in coverage
    ):
        coverage.append(
            {
                "source_kind": "supplemental",
                "status": "needs_review",
                "reason": (
                    "Shared complementary registry is referenced for "
                    "course/family discovery; no per-slide crosswalk is claimed."
                ),
                "unit_ids": [],
            }
        )
    result["coverage"] = coverage
    return result
