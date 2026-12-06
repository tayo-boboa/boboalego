"""Deterministic ontology-to-chunk projection and derived index status.

The ontology is canonical. Chunks are a projection: every ontology fact that
reaches the index must be copied from a unit record, and the status file is
derived from the live database rather than maintained by hand.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from bioglow.content_ontology import (
    ContentOntology,
    ContentUnit,
    load_content_ontology,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SESSION_MAP_PATH = ROOT / "data" / "ontology" / "build-session-map.json"
DEFAULT_ONTOLOGY_PATHS = (
    ROOT / "data" / "ontology" / "intro-sessions-1-3-v1.3.json",
    ROOT / "data" / "ontology" / "sessions-4-6-7-v1.3.json",
    ROOT / "data" / "ontology" / "sessions-8-10-v1.3.json",
    ROOT / "data" / "ontology" / "session-5-v1.4.json",
    ROOT / "data" / "ontology" / "book1-build-ontology.json",
    ROOT / "data" / "ontology" / "book2-build-ontology.json",
)

VISUAL_UNIT_TYPES = frozenset({"diagram", "region"})
PRIMARY_UNIT_ORDER = (
    "slide",
    "page",
    "lesson",
    "reference",
    "transcript_window",
    "activity",
    "challenge",
    "game",
    "practice",
    "build_step",
    "diagram",
    "region",
)
VISUAL_FIELDS = (
    "visual_role",
    "visual_message",
    "what_it_shows",
    "diagram_type",
    "part_ids",
    "part_labels",
    "parts_unknown_reason",
    "bounds",
    "source_page",
    "crop_path",
    "ocr_quality",
    "description_method",
    "learning_goal_id",
)
ACTIVITY_FIELDS = (
    "activity_kind",
    "activity_role",
    "required_build_steps",
    "related_build_steps",
    "required_visual_ids",
)
SESSIONLESS_UNMAPPED = "source_not_session_scoped"
SLIDE_DOC_PATTERN = re.compile(r"^slides-(\d{1,2})$")


@dataclass(frozen=True)
class BuildSessionMap:
    """Step and visual chunk IDs mapped to their canonical session."""

    step_sessions: Mapping[str, str]
    visual_sessions: Mapping[str, str]

    def session_for(self, chunk_id: str) -> str | None:
        return self.step_sessions.get(chunk_id) or self.visual_sessions.get(chunk_id)


@dataclass(frozen=True)
class ProjectionOntology:
    """Merged, canonical ontology records used by the index projection."""

    units: tuple[ContentUnit, ...]
    units_by_id: Mapping[str, ContentUnit]
    units_by_chunk_id: Mapping[str, tuple[ContentUnit, ...]]
    session_arc_roles: Mapping[str, str]
    topic_alignment_by_unit: Mapping[str, tuple[dict[str, Any], ...]]
    required_unit_ids: frozenset[str]
    session_ids: tuple[str, ...]


def load_build_session_map(
    path: Path = DEFAULT_SESSION_MAP_PATH,
) -> BuildSessionMap:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    step_sessions = {
        str(key): str(value["session_id"])
        for key, value in (data.get("steps") or {}).items()
    }
    step_sessions.update(
        {
            str(key): str(value["session_id"])
            for key, value in (data.get("planned_steps") or {}).items()
        }
    )
    visual_sessions = {
        str(key): str(value)
        for key, value in (data.get("visual_steps") or {}).items()
    }
    return BuildSessionMap(
        step_sessions=step_sessions,
        visual_sessions=visual_sessions,
    )


def _topic_alignment_records(
    ontology: ContentOntology,
) -> list[dict[str, Any]]:
    return [asdict(edge) for edge in ontology.topic_alignment]


def _is_build_batch(path: Path) -> bool:
    return path.name.startswith(("book1-", "book2-"))


def merge_ontologies(
    paths: Sequence[Path] = DEFAULT_ONTOLOGY_PATHS,
) -> ProjectionOntology:
    """Load and merge the canonical session and build batches."""
    units: list[ContentUnit] = []
    session_arc_roles: dict[str, str] = {}
    alignments: list[dict[str, Any]] = []
    required_unit_ids: set[str] = set()
    session_ids: set[str] = set()
    by_id: dict[str, ContentUnit] = {}
    by_chunk: dict[str, list[ContentUnit]] = defaultdict(list)

    for path in paths:
        ontology = load_content_ontology(Path(path))
        build_batch = _is_build_batch(Path(path))
        session_ids.update(session.session_id for session in ontology.sessions)
        alignments.extend(_topic_alignment_records(ontology))
        for session in ontology.sessions:
            for entry in session.session_arc:
                unit_id = str(entry.get("unit_id", "")).strip()
                role = str(entry.get("sequence_role", "")).strip()
                if unit_id and role:
                    session_arc_roles[unit_id] = role
        for unit in ontology.units:
            existing = by_id.get(unit.unit_id)
            if existing is not None:
                if (
                    existing.session_id != unit.session_id
                    or existing.locator.get("chunk_id")
                    != unit.locator.get("chunk_id")
                ):
                    raise ValueError(
                        "conflicting duplicate unit_id across batches: "
                        f"{unit.unit_id!r}"
                    )
            else:
                by_id[unit.unit_id] = unit
                units.append(unit)
                chunk_id = unit.locator.get("chunk_id")
                if isinstance(chunk_id, str) and chunk_id:
                    by_chunk[chunk_id].append(unit)
            if build_batch or unit.session_id is not None:
                required_unit_ids.add(unit.unit_id)

    alignment_by_unit: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in alignments:
        for key in ("activity_unit_id", "build_step_unit_id"):
            unit_id = str(edge.get(key, "")).strip()
            if unit_id:
                alignment_by_unit[unit_id].append(edge)

    return ProjectionOntology(
        units=tuple(units),
        units_by_id=by_id,
        units_by_chunk_id={
            chunk_id: tuple(sorted(records, key=lambda item: item.unit_id))
            for chunk_id, records in by_chunk.items()
        },
        session_arc_roles=session_arc_roles,
        topic_alignment_by_unit={
            unit_id: tuple(edges) for unit_id, edges in alignment_by_unit.items()
        },
        required_unit_ids=frozenset(required_unit_ids),
        session_ids=tuple(sorted(session_ids)),
    )


@lru_cache(maxsize=1)
def default_projection_ontology() -> ProjectionOntology:
    return merge_ontologies(DEFAULT_ONTOLOGY_PATHS)


@lru_cache(maxsize=1)
def default_build_session_map() -> BuildSessionMap:
    return load_build_session_map(DEFAULT_SESSION_MAP_PATH)


def _session_id_from_int(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if text.isdigit() and 1 <= int(text) <= 10:
        return f"session-{int(text)}"
    if text.startswith("session-"):
        return text
    return None


def _primary_unit(units: Sequence[ContentUnit]) -> ContentUnit:
    for unit_type in PRIMARY_UNIT_ORDER:
        for unit in units:
            if unit.unit_type == unit_type:
                return unit
    return units[0]


def _json_value(value: Any) -> Any:
    if isinstance(value, tuple):
        return list(value)
    return value


def _visual_record(unit: ContentUnit) -> dict[str, Any]:
    record: dict[str, Any] = {
        "unit_id": unit.unit_id,
        "unit_type": unit.unit_type,
        "parent_id": unit.parent_id,
        "session_id": unit.session_id,
        "review_state": unit.review_state,
        "rights_status": unit.rights_status,
        "locator": dict(unit.locator),
    }
    for field in VISUAL_FIELDS:
        value = _json_value(getattr(unit, field, None))
        if value is not None:
            record[field] = value
    return record


def _activity_fields(unit: ContentUnit) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for field in ACTIVITY_FIELDS:
        value = _json_value(getattr(unit, field, None))
        if value is not None:
            fields[field] = value
    return fields


def project_chunk(
    chunk: Mapping[str, Any],
    *,
    session_map: BuildSessionMap,
    ontology: ProjectionOntology,
) -> dict[str, Any]:
    """Project one chunk from the canonical units and build-to-session map."""
    record: dict[str, Any] = {
        key: list(value) if isinstance(value, tuple) else value
        for key, value in chunk.items()
    }
    chunk_id = str(record["chunk_id"])
    units = ontology.units_by_chunk_id.get(chunk_id, ())
    unit_ids = sorted(unit.unit_id for unit in units)

    if units:
        record["unit_ids"] = unit_ids
        primary = _primary_unit(units)
        record["unit_id"] = primary.unit_id
        record["unit_type"] = primary.unit_type
        if primary.session_id is not None:
            record["session_id"] = primary.session_id
        if primary.sessionless_reason is not None:
            record["sessionless_reason"] = primary.sessionless_reason

        visuals = [
            _visual_record(unit)
            for unit in units
            if unit.unit_type in VISUAL_UNIT_TYPES
        ]
        if visuals:
            record["visual_units"] = visuals
            for field in VISUAL_FIELDS:
                if field in visuals[0]:
                    record[field] = visuals[0][field]

        activities = [unit for unit in units if unit.unit_type == "activity"]
        if activities:
            record["activity_ids"] = sorted(unit.unit_id for unit in activities)
            record.update(_activity_fields(activities[0]))

        roles = [
            ontology.session_arc_roles[unit.unit_id]
            for unit in units
            if unit.unit_id in ontology.session_arc_roles
        ]
        if roles:
            record["session_arc_role"] = roles[0]

        alignments: list[dict[str, Any]] = []
        seen_alignments: set[str] = set()
        for unit_id in unit_ids:
            for edge in ontology.topic_alignment_by_unit.get(unit_id, ()):
                key = json.dumps(edge, sort_keys=True)
                if key not in seen_alignments:
                    seen_alignments.add(key)
                    alignments.append(edge)
        if alignments:
            record["topic_alignment"] = alignments
    else:
        record["unit_ids"] = []

    session_id = record.get("session_id")
    if not session_id:
        session_id = session_map.session_for(chunk_id)
    if not session_id:
        session_id = _session_id_from_int(record.get("session"))
    if not session_id:
        match = SLIDE_DOC_PATTERN.match(str(record.get("doc_id", "")))
        if match is not None:
            session_id = f"session-{int(match.group(1))}"
    record["session_id"] = str(session_id) if session_id else None
    if record["session_id"] is None and not record.get("sessionless_reason"):
        record["sessionless_reason"] = SESSIONLESS_UNMAPPED
    return record


def project_chunks(
    chunks: Iterable[Mapping[str, Any]],
    *,
    session_map: BuildSessionMap | None = None,
    ontology: ProjectionOntology | None = None,
) -> list[dict[str, Any]]:
    """Project and sort every chunk deterministically by ``chunk_id``."""
    active_map = session_map or default_build_session_map()
    active_ontology = ontology or default_projection_ontology()
    projected = [
        project_chunk(
            chunk,
            session_map=active_map,
            ontology=active_ontology,
        )
        for chunk in chunks
    ]
    projected.sort(key=lambda item: str(item["chunk_id"]))
    return projected


def validate_projection(
    chunks: Sequence[Mapping[str, Any]],
    *,
    ontology: ProjectionOntology | None = None,
) -> list[str]:
    """Return projection problems: missing, duplicate, or invented facts."""
    active_ontology = ontology or default_projection_ontology()
    problems: list[str] = []
    seen_chunk_ids: set[str] = set()
    owner: dict[str, str] = {}

    for chunk in chunks:
        chunk_id = str(chunk["chunk_id"])
        if chunk_id in seen_chunk_ids:
            problems.append(f"duplicate projected chunk_id {chunk_id!r}")
        seen_chunk_ids.add(chunk_id)

        for unit_id in chunk.get("unit_ids") or ():
            unit_id = str(unit_id)
            previous = owner.get(unit_id)
            if previous is not None and previous != chunk_id:
                problems.append(
                    f"unit {unit_id!r} is projected into multiple chunks: "
                    f"{previous!r} and {chunk_id!r}"
                )
            owner[unit_id] = chunk_id

        for visual in chunk.get("visual_units") or ():
            unit_id = str(visual.get("unit_id", ""))
            unit = active_ontology.units_by_id.get(unit_id)
            if unit is None:
                problems.append(f"chunk {chunk_id!r}: unknown visual unit {unit_id!r}")
                continue
            for field in VISUAL_FIELDS:
                if field in visual and _json_value(getattr(unit, field, None)) != visual[field]:
                    problems.append(
                        f"chunk {chunk_id!r}: visual unit {unit_id!r} has a "
                        f"projected {field} that does not match the ontology"
                    )

        primary_id = chunk.get("unit_id")
        if primary_id and chunk.get("source_kind") != "supplemental":
            unit = active_ontology.units_by_id.get(str(primary_id))
            if unit is None:
                problems.append(f"chunk {chunk_id!r}: unknown unit {primary_id!r}")
            elif unit.session_id and chunk.get("session_id") != unit.session_id:
                problems.append(
                    f"chunk {chunk_id!r}: session_id {chunk.get('session_id')!r} "
                    f"does not match unit {unit.unit_id!r} session {unit.session_id!r}"
                )

    for unit_id in sorted(active_ontology.required_unit_ids):
        unit = active_ontology.units_by_id[unit_id]
        if unit.unit_type == "transcript_window" and (
            unit.transcript_status != "available"
        ):
            continue
        if unit_id not in owner:
            problems.append(f"required unit {unit_id!r} is missing from the projection")
    return problems


def chunk_id_hash(chunk_ids: Iterable[str]) -> str:
    """Return a stable hash over the sorted, unique chunk IDs."""
    digest = hashlib.sha256()
    for chunk_id in sorted({str(item) for item in chunk_ids}):
        digest.update(chunk_id.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


STATUS_COMPARISON_FIELDS = (
    "chunk_id_hash",
    "chunks",
    "vector_count",
    "fts_count",
    "duplicate_vectors",
    "embedding_model",
)


def derive_index_status(index: Any) -> dict[str, Any]:
    """Derive the status document from the live index, never from a file."""
    ids = index.chunk_ids()
    stats = index.stats()
    return {
        "schema_version": "1",
        "chunk_id_hash": chunk_id_hash(ids),
        "embedding_model": stats.embedding_model,
        "chunks": stats.chunks,
        "vector_count": stats.vector_count,
        "fts_count": stats.fts_count,
        "duplicate_vectors": stats.duplicate_vectors,
        "ids": ids,
    }


def status_divergence(
    expected: Mapping[str, Any],
    actual: Mapping[str, Any],
) -> list[str]:
    """Compare a stored status document with a freshly derived one."""
    problems: list[str] = []
    for field in STATUS_COMPARISON_FIELDS:
        if expected.get(field) != actual.get(field):
            problems.append(
                f"{field}: stored {expected.get(field)!r} != live {actual.get(field)!r}"
            )
    return problems


def write_index_status(path: Path, status: Mapping[str, Any]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(status, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def load_index_status(path: Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
