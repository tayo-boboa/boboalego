"""Metadata-only retrieval chunks for approved complementary units (T-081)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bioglow.coach_archive_annotations import CoachArchiveAnnotationBatch
from bioglow.complementary_review import ReviewEvidence
from bioglow.source_register import SourceRegister

AGE_ALL = frozenset({"5-12", "6-12", "7-12"})


class ComplementaryChunkError(ValueError):
    """Raised when a supplemental chunk cannot be built safely."""


def _text(unit: Any) -> str:
    parts = [
        str(unit.title or "").strip(),
        str(unit.what or "").strip(),
        str(unit.how or "").strip(),
        f"Materials: {unit.materials}" if unit.materials else "",
        f"Age: {unit.age}" if unit.age else "",
        f"Time: {unit.time}" if unit.time else "",
        f"Source: {unit.source_locator}" if unit.source_locator else "",
    ]
    unique: list[str] = []
    for part in parts:
        if part and (not unique or unique[-1] != part):
            unique.append(part)
    return "\n".join(unique)


def build_complementary_chunks(
    register: SourceRegister,
    units: CoachArchiveAnnotationBatch,
    evidence: ReviewEvidence,
) -> list[dict[str, Any]]:
    snapshots = {
        snapshot.snapshot_id: snapshot for snapshot in register.snapshots
    }
    approved_ids = evidence.unit_ids
    chunks: list[dict[str, Any]] = []
    for unit in units.units:
        if (
            unit.unit_id not in approved_ids
            or unit.approval_state != "approved"
            or unit.review_state != "reviewed"
            or unit.reviewer != evidence.reviewer
        ):
            raise ComplementaryChunkError(
                f"unit {unit.unit_id!r} is not approved for indexing"
            )
        snapshot = snapshots.get(unit.snapshot_id or "")
        if snapshot is None:
            raise ComplementaryChunkError(
                f"unit {unit.unit_id!r}: unknown snapshot"
            )
        visibility = (
            "coach"
            if unit.audience.controlled_value == "coach"
            else "kid"
        )
        age = str(unit.age or "unknown")
        chunks.append(
            {
                "chunk_id": f"{unit.unit_id}#c01",
                "doc_id": unit.unit_id,
                "source_path": "",
                "source_url": snapshot.url,
                "doc_type": "web",
                "title": unit.title,
                "session": None,
                "page": None,
                "slide": None,
                "step": None,
                "row": None,
                "sheet": None,
                "bbox": None,
                "crop_path": None,
                "text": _text(unit),
                "age_band": "all" if age in AGE_ALL else age,
                "source_age": age,
                "visibility": visibility,
                "rights_status": "pending",
                "approved": True,
                "retrieved_at": None,
                "sha256": unit.sha256,
                "embedding_model": "bge-small-en-v1.5",
                "chunker_version": "1",
                "source_id": unit.source_id,
                "snapshot_id": unit.snapshot_id,
                "unit_id": unit.unit_id,
                "source_kind": "supplemental",
                "authority_role": "supplemental",
                "approval_state": unit.approval_state,
                "review_state": unit.review_state,
                "source_use": list(unit.source_use),
                "delivery_lane": list(unit.delivery_lane),
            }
        )
    return sorted(chunks, key=lambda chunk: str(chunk["chunk_id"]))


def write_complementary_chunks(
    chunks: list[dict[str, Any]], path: Path
) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(chunk, sort_keys=True, ensure_ascii=False)
        for chunk in chunks
    ]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
