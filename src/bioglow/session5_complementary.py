"""Reworked Session 5 content-ontology pilot with complementary records (T-079).

The approved Session 5 1.0 pilot remains unchanged. This module builds a new
1.3 instance that keeps Session 5 as curriculum authority and adds the six
complementary source families, their snapshots, and their page/visual region
annotations as supplemental, source-only records.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import (
    AnnotatedSourceUnit,
    CoachArchiveAnnotationBatch,
)
from bioglow.complementary_annotations import (
    ComplementaryAnnotationBatch,
    VisualRegion,
)
from bioglow.source_register import SourceFamily, SourceRegister

SCHEMA_VERSION = "1.3"
SUPPLEMENTAL_REASON = (
    "Complementary page and visual units are source-only; no Session 5 crosswalks are approved."
)


def _family_hash(register: SourceRegister, family_id: str) -> str:
    hashes = sorted(
        snapshot.content_hash for snapshot in register.snapshots if snapshot.source_id == family_id
    )
    return hashlib.sha256("".join(hashes).encode("utf-8")).hexdigest()


def _family(register: SourceRegister, family_id: str) -> SourceFamily:
    for family in register.source_families:
        if family.source_id == family_id:
            return family
    raise ValueError(f"unknown source family {family_id!r}")


def _source(
    *,
    source_id: str,
    label: str,
    source_hash: str,
    rights_status: str,
    approval_state: str,
    audience: str,
    snapshot_id: str | None,
    rights_basis: str,
    license_id: str | None,
    attribution: str | None,
    redistribution: str,
    adaptation: str,
    storage: str,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "kind": "supplemental",
        "authority_role": "supplemental",
        "label": label,
        "source_hash": source_hash,
        "rights_status": rights_status,
        "approval_state": approval_state,
        "audience": audience,
        "source_type": "web",
        "snapshot_id": snapshot_id,
        "rights_basis": rights_basis,
        "license_id": license_id,
        "attribution": attribution,
        "redistribution": redistribution,
        "adaptation": adaptation,
        "storage": storage,
    }


def _page_unit(
    layer: Any,
    audience: str,
) -> dict[str, Any]:
    return {
        "unit_id": layer.layer_id,
        "unit_type": "page",
        "source_id": layer.snapshot_id,
        "parent_id": None,
        "locator": {
            "page": layer.page,
            "snapshot_id": layer.snapshot_id,
            "image_sha256": layer.image_sha256,
        },
        "pedagogical_intent": None,
        "assistant_intents": [],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
        "audience": audience,
        "approval_state": "candidate",
        "snapshot_id": layer.snapshot_id,
        "source_use": ["visual_support"],
        "delivery_lane": ["reference"],
    }


def _region_bounds(region: VisualRegion) -> dict[str, float]:
    x0, y0, x1, y1 = region.bbox_normalized
    return {
        "x": round(x0, 6),
        "y": round(y0, 6),
        "width": round(x1 - x0, 6),
        "height": round(y1 - y0, 6),
    }


def _region_unit(
    region: VisualRegion,
    audience: str,
) -> dict[str, Any]:
    bounds = _region_bounds(region)
    return {
        "unit_id": region.region_id,
        "unit_type": "region",
        "source_id": region.snapshot_id,
        "parent_id": region.layer_id,
        "locator": {
            "page": region.page,
            "shape_name": region.label,
            "chunk_id": region.layer_id,
            "bbox": bounds,
            "snapshot_id": region.snapshot_id,
            "asset_id": region.asset_id,
            "asset_sha256": region.asset_sha256,
        },
        "pedagogical_intent": {
            "primary": "demonstrate",
            "secondary": [],
            "what": region.label,
            "how": "Shown as a source visual.",
            "sequence_role": ("Supplemental source visual; not part of the Session 5 sequence."),
            "learner_action": "Observe the source visual.",
            "outcome_ids": [],
            "no_direct_outcome": True,
            "no_direct_outcome_rationale": (
                "Complementary source visual has no reviewed Session 5 outcome crosswalk."
            ),
        },
        "assistant_intents": [],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "visual_role": "example",
        "visual_message": region.label,
        "bounds": bounds,
        "audience": audience,
        "approval_state": "candidate",
        "snapshot_id": region.snapshot_id,
        "source_use": ["visual_support"],
        "delivery_lane": ["reference"],
    }


def _semantic_unit(unit: AnnotatedSourceUnit) -> dict[str, Any]:
    record: dict[str, Any] = {
        "unit_id": unit.unit_id,
        "unit_type": unit.unit_type,
        "source_id": unit.source_id,
        "parent_id": None,
        "locator": {
            "source_locator": unit.source_locator,
            "snapshot_id": unit.snapshot_id,
        },
        "pedagogical_intent": None,
        "assistant_intents": list(unit.assistant_intents),
        "facilitation_moves": [],
        "timing": {},
        "review_state": unit.review_state,
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
        "audience": (unit.audience.controlled_value or unit.audience.inferred_audience),
        "approval_state": unit.approval_state,
        "snapshot_id": unit.snapshot_id,
        "source_use": list(unit.source_use),
        "delivery_lane": list(unit.delivery_lane),
    }
    for field in (
        "material_profile",
        "time_profile",
        "age_profile",
        "safety_profile",
        "adaptation_profile",
        "game_profile",
    ):
        value = getattr(unit, field)
        if value is not None:
            record[field] = value
    return record


def build_session5_complementary_pilot(
    session5: dict[str, Any],
    register: SourceRegister,
    semantic_units: CoachArchiveAnnotationBatch,
    annotations: ComplementaryAnnotationBatch,
) -> dict[str, Any]:
    """Return the deterministic 1.3 pilot document."""
    pilot = copy.deepcopy(session5)
    pilot["schema_version"] = SCHEMA_VERSION
    existing_source_ids = {str(source.get("source_id", "")) for source in pilot["sources"]}
    families = {family.source_id: family for family in register.source_families}
    sources: list[dict[str, Any]] = []
    for family_id in sorted(families):
        family = families[family_id]
        if family_id in existing_source_ids:
            continue
        sources.append(
            _source(
                source_id=family_id,
                label=family.title,
                source_hash=_family_hash(register, family_id),
                rights_status=family.rights_state,
                approval_state=family.approval_state,
                audience=family.audience.inferred,
                snapshot_id=None,
                rights_basis=family.rights_basis,
                license_id=family.license_id,
                attribution=family.attribution,
                redistribution=family.redistribution,
                adaptation=family.adaptation,
                storage="metadata_only",
            )
        )
    for snapshot in sorted(register.snapshots, key=lambda item: item.snapshot_id):
        if snapshot.snapshot_id in existing_source_ids:
            continue
        family = families[snapshot.source_id]
        scope = str(snapshot.locator.get("scope", snapshot.snapshot_id))
        sources.append(
            _source(
                source_id=snapshot.snapshot_id,
                label=f"{family.title} — {scope}",
                source_hash=snapshot.content_hash,
                rights_status=snapshot.rights_state,
                approval_state=snapshot.approval_state,
                audience=family.audience.inferred,
                snapshot_id=snapshot.snapshot_id,
                rights_basis=family.rights_basis,
                license_id=family.license_id,
                attribution=family.attribution,
                redistribution=family.redistribution,
                adaptation=family.adaptation,
                storage=snapshot.storage,
            )
        )
    pilot["sources"].extend(sources)

    page_units: list[dict[str, Any]] = []
    region_units: list[dict[str, Any]] = []
    for layer in sorted(annotations.layers, key=lambda item: item.layer_id):
        family = families[layer.source_id]
        page_units.append(_page_unit(layer, family.audience.inferred))
    for region in sorted(annotations.regions, key=lambda item: item.region_id):
        family = families[region.source_id]
        region_units.append(_region_unit(region, family.audience.inferred))
    semantic_records = [
        _semantic_unit(unit) for unit in sorted(semantic_units.units, key=lambda item: item.unit_id)
    ]
    pilot["units"].extend(page_units)
    pilot["units"].extend(region_units)
    pilot["units"].extend(semantic_records)

    supplemental_ids = sorted(
        [unit["unit_id"] for unit in page_units]
        + [unit["unit_id"] for unit in region_units]
        + [unit["unit_id"] for unit in semantic_records]
    )
    pilot["coverage"].append(
        {
            "source_kind": "supplemental",
            "status": "needs_review",
            "reason": SUPPLEMENTAL_REASON,
            "unit_ids": supplemental_ids,
        }
    )
    return pilot


def write_session5_complementary_pilot(pilot: dict[str, Any], path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            pilot,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
