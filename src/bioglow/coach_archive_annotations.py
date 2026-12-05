"""Source-located coach-practice and archived-FIRST annotations (T-065)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from bioglow.content_ontology import PEDAGOGICAL_INTENTS
from bioglow.source_register import SourceRegister

SCHEMA_VERSION = "1.0"
ANNOTATION_ID = "coach-archive-semantic-units"
ARCHIVED_SOURCE_IDS = frozenset(f"ELR-{number:03d}" for number in range(3, 17))
TARGET_SOURCE_IDS = frozenset(
    [*ARCHIVED_SOURCE_IDS, "ELR-053", "ELR-057", "ELR-017"]
)
ALIGNMENTS = frozenset({"comparative_only", "not_established"})


class CoachArchiveAnnotationError(ValueError):
    """Raised when a coach/archive annotation batch fails validation."""


@dataclass(frozen=True)
class AnnotationAudience:
    controlled_value: str | None
    inferred_audience: str
    confidence: str
    review_state: str


@dataclass(frozen=True)
class AnnotationEvidence:
    text_or_paraphrase: str
    exact_locator: str
    review_state: str


@dataclass(frozen=True)
class AnnotatedSourceUnit:
    unit_id: str
    source_id: str
    source_path: str
    sha256: str
    unit_type: str
    title: str
    source_locator: str
    audience: AnnotationAudience
    source_intent: str
    source_intent_evidence: str
    inference: str
    inference_review_state: str
    what: str
    how: str
    sequence_role: str
    learner_action: str | None
    coach_action: str | None
    action_evidence: str
    controlled_intent_values: tuple[str, ...]
    controlled_intent_review_state: str
    assistant_intents: tuple[str, ...]
    evidence: AnnotationEvidence
    bioglow_alignment: str
    proposed_application: str
    review_state: str
    visual_review_status: str
    disposition: str
    extraction_method: str
    materials: str | None = None
    time: str | None = None
    age: str | None = None
    safety: str | None = None
    accessibility: str | None = None


@dataclass(frozen=True)
class SourceAnnotationCoverage:
    source_id: str
    meaningful_unit_count: int
    unit_ids: tuple[str, ...]
    disposition: str
    review_state: str


@dataclass(frozen=True)
class CoachArchiveAnnotationBatch:
    schema_version: str
    annotation_id: str
    source_register_id: str
    scope: str
    sources: tuple[SourceAnnotationCoverage, ...]
    units: tuple[AnnotatedSourceUnit, ...]
    summary: dict[str, Any]

    @property
    def coverage(self) -> tuple[SourceAnnotationCoverage, ...]:
        return self.sources


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _field_value(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("value", ""))
    return str(value) if value is not None else ""


def _optional_str(value: Any) -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return str(value)


def _audience(raw: Any) -> AnnotationAudience:
    data = _dict(raw)
    controlled = data.get("controlled_value")
    if controlled == "unknown":
        controlled = None
    return AnnotationAudience(
        controlled_value=None if controlled is None else str(controlled),
        inferred_audience=str(data.get("inferred_audience", "unknown")),
        confidence=str(data.get("confidence", "unknown")),
        review_state=str(data.get("review_state", "inferred_needs_owner_review")),
    )


def _summary(
    sources: tuple[SourceAnnotationCoverage, ...],
    units: tuple[AnnotatedSourceUnit, ...],
) -> dict[str, Any]:
    by_type: dict[str, int] = {}
    for unit in units:
        by_type[unit.unit_type] = by_type.get(unit.unit_type, 0) + 1
    return {
        "source_count": len(sources),
        "unit_count": len(units),
        "by_type": dict(sorted(by_type.items())),
        "comparative_only_units": sum(
            1 for unit in units if unit.bioglow_alignment == "comparative_only"
        ),
        "coach_units": sum(
            1 for unit in units if unit.audience.controlled_value == "coach"
        ),
        "approved_units": sum(1 for unit in units if unit.review_state == "reviewed"),
        "needs_review_units": sum(
            1 for unit in units if unit.review_state == "needs_review"
        ),
    }


def _unit_from_research(
    raw: dict[str, Any],
    register: SourceRegister,
    archived_source_ids: frozenset[str] = ARCHIVED_SOURCE_IDS,
) -> AnnotatedSourceUnit:
    source_id = str(raw.get("resource_id", ""))
    source = next(
        item for item in register.sources if item.source_id == source_id
    )
    alignment = (
        "comparative_only"
        if source_id in archived_source_ids
        else "not_established"
    )
    evidence = _dict(raw.get("evidence"))
    action = _dict(raw.get("learner_or_coach_action"))
    mapping = _dict(raw.get("controlled_intent_mapping"))
    source_intent = _dict(_dict(raw.get("source_intent_vs_inference")).get("source_intent"))
    inference = _dict(_dict(raw.get("source_intent_vs_inference")).get("inference"))
    return AnnotatedSourceUnit(
        unit_id=str(raw.get("id", "")),
        source_id=source_id,
        source_path=source.path,
        sha256=source.sha256,
        unit_type=str(raw.get("unit_type", "")),
        title=str(raw.get("title", "")),
        source_locator=str(raw.get("source_locator", "")),
        audience=_audience(raw.get("audience")),
        source_intent=str(source_intent.get("statement", "")),
        source_intent_evidence=str(source_intent.get("evidence_state", "")),
        inference=str(inference.get("statement", "")),
        inference_review_state=str(inference.get("review_state", "")),
        what=_field_value(raw.get("what")),
        how=_field_value(raw.get("how")),
        sequence_role=_field_value(raw.get("sequence_role")),
        learner_action=(
            str(action["learner"]) if action.get("learner") is not None else None
        ),
        coach_action=(
            str(action["coach"]) if action.get("coach") is not None else None
        ),
        action_evidence=str(action.get("evidence_state", "")),
        controlled_intent_values=tuple(
            str(value) for value in _list(mapping.get("values"))
        ),
        controlled_intent_review_state=str(mapping.get("review_state", "")),
        assistant_intents=tuple(
            str(value) for value in _list(raw.get("assistant_intents"))
        ),
        evidence=AnnotationEvidence(
            text_or_paraphrase=str(evidence.get("text_or_paraphrase", "")),
            exact_locator=str(raw.get("source_locator", "")),
            review_state=str(evidence.get("review_state", "needs_review")),
        ),
        bioglow_alignment=alignment,
        proposed_application=str(raw.get("proposed_application", "")),
        review_state="needs_review",
        visual_review_status=source.visual_review_status,
        disposition=source.disposition,
        extraction_method=source.extraction_method,
        materials=_optional_str(raw.get("materials")),
        time=_optional_str(raw.get("time")),
        age=_optional_str(raw.get("age")),
        safety=_optional_str(raw.get("safety")),
        accessibility=_optional_str(raw.get("accessibility")),
    )


def build_source_annotations(
    root: Path,
    research_register_path: Path,
    register: SourceRegister,
    *,
    annotation_id: str,
    target_source_ids: frozenset[str],
    archived_source_ids: frozenset[str],
    scope: str,
) -> CoachArchiveAnnotationBatch:
    """Build a deterministic source-annotation batch from research units."""
    _ = Path(root)  # source bytes are validated by the register seam
    research = json.loads(Path(research_register_path).read_text(encoding="utf-8"))
    raw_units = [
        unit
        for unit in _list(research.get("semantic_units"))
        if isinstance(unit, dict)
        and unit.get("resource_id") in target_source_ids
        and unit.get("unit_type") != "unit_group"
    ]
    units = tuple(
        sorted(
            (
                _unit_from_research(unit, register, archived_source_ids)
                for unit in raw_units
            ),
            key=lambda unit: unit.unit_id,
        )
    )
    by_source: dict[str, list[str]] = {}
    for unit in units:
        by_source.setdefault(unit.source_id, []).append(unit.unit_id)
    sources = tuple(
        SourceAnnotationCoverage(
            source_id=source.source_id,
            meaningful_unit_count=len(by_source.get(source.source_id, [])),
            unit_ids=tuple(by_source.get(source.source_id, [])),
            disposition=source.disposition,
            review_state="needs_review",
        )
        for source in sorted(register.sources, key=lambda item: item.source_id)
        if source.source_id in target_source_ids
    )
    return CoachArchiveAnnotationBatch(
        schema_version=SCHEMA_VERSION,
        annotation_id=annotation_id,
        source_register_id=register.register_id,
        scope=scope,
        sources=sources,
        units=units,
        summary=_summary(sources, units),
    )


def build_coach_archive_annotations(
    root: Path,
    research_register_path: Path,
    register: SourceRegister,
) -> CoachArchiveAnnotationBatch:
    """Build deterministic coach/archive annotations from research units."""
    return build_source_annotations(
        root,
        research_register_path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=TARGET_SOURCE_IDS,
        archived_source_ids=ARCHIVED_SOURCE_IDS,
        scope="coach practices and archived FIRST comparisons",
    )


def load_source_annotations(
    path: Path,
    register: SourceRegister,
    *,
    annotation_id: str,
    target_source_ids: frozenset[str],
    archived_source_ids: frozenset[str],
) -> CoachArchiveAnnotationBatch:
    """Load and validate a source-annotation batch against a register."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise CoachArchiveAnnotationError("Annotation batch must be an object.")
    problems: list[str] = []
    if not str(raw.get("schema_version", "")).strip():
        problems.append("missing schema_version")
    if str(raw.get("annotation_id", "")) != annotation_id:
        problems.append("unexpected annotation_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    register_sources = {source.source_id: source for source in register.sources}
    units: list[AnnotatedSourceUnit] = []
    for item in _list(raw.get("units")):
        unit = _dict(item)
        unit_id = str(unit.get("unit_id", ""))
        source_id = str(unit.get("source_id", ""))
        if not unit_id:
            problems.append("unit: missing unit_id")
        if source_id not in register_sources:
            problems.append(f"unit {unit_id!r}: unknown source_id {source_id!r}")
            continue
        source = register_sources[source_id]
        if str(unit.get("source_path", "")) != source.path:
            problems.append(f"unit {unit_id!r}: source path mismatch")
        if str(unit.get("sha256", "")) != source.sha256:
            problems.append(f"unit {unit_id!r}: source hash mismatch")
        locator = str(unit.get("source_locator", ""))
        if not locator:
            problems.append(f"unit {unit_id!r}: missing source_locator")
        evidence = _dict(unit.get("evidence"))
        if not str(evidence.get("text_or_paraphrase", "")).strip():
            problems.append(f"unit {unit_id!r}: missing evidence")
        if str(evidence.get("exact_locator", "")) != locator:
            problems.append(f"unit {unit_id!r}: evidence locator mismatch")
        audience = _dict(unit.get("audience"))
        controlled = audience.get("controlled_value")
        if controlled not in {None, "coach", "learner", "mixed", "caregiver"}:
            problems.append(f"unit {unit_id!r}: invalid audience")
        alignment = str(unit.get("bioglow_alignment", ""))
        if alignment not in ALIGNMENTS:
            problems.append(f"unit {unit_id!r}: invalid alignment")
        if source_id in archived_source_ids and alignment != "comparative_only":
            problems.append(
                f"unit {unit_id!r}: archived source must be comparative_only"
            )
        if source_id not in archived_source_ids and alignment == "comparative_only":
            problems.append(
                f"unit {unit_id!r}: non-archive source cannot be comparative_only"
            )
        if str(unit.get("review_state", "")) != "needs_review":
            problems.append(f"unit {unit_id!r}: must remain needs_review")
        controlled = _list(unit.get("controlled_intent_values"))
        if not controlled:
            controlled = _list(
                _dict(unit.get("controlled_intent_mapping")).get("values")
            )
        controlled_review = str(
            unit.get("controlled_intent_review_state")
            or _dict(unit.get("controlled_intent_mapping")).get("review_state", "")
        )
        for value in controlled:
            if value not in PEDAGOGICAL_INTENTS:
                problems.append(
                    f"unit {unit_id!r}: invalid controlled intent {value!r}"
                )
        if str(unit.get("visual_review_status", "")) != source.visual_review_status:
            problems.append(f"unit {unit_id!r}: visual review status mismatch")
        if any(key in unit for key in ("outcome_ids", "session_ids")):
            problems.append(f"unit {unit_id!r}: BIOGLOW alignment fields present")
        if any(
            key in unit
            for key in ("regions", "image_layers", "ocr_blocks", "crop_layers")
        ):
            problems.append(
                f"unit {unit_id!r}: OCR/image-layer annotation is out of scope"
            )
        units.append(
            AnnotatedSourceUnit(
                unit_id=unit_id,
                source_id=source_id,
                source_path=str(unit.get("source_path", "")),
                sha256=str(unit.get("sha256", "")),
                unit_type=str(unit.get("unit_type", "")),
                title=str(unit.get("title", "")),
                source_locator=locator,
                audience=_audience(audience),
                source_intent=str(unit.get("source_intent", "")),
                source_intent_evidence=str(
                    unit.get("source_intent_evidence", "")
                ),
                inference=str(unit.get("inference", "")),
                inference_review_state=str(
                    unit.get("inference_review_state", "")
                ),
                what=str(unit.get("what", "")),
                how=str(unit.get("how", "")),
                sequence_role=str(unit.get("sequence_role", "")),
                learner_action=(
                    str(unit["learner_action"])
                    if unit.get("learner_action") is not None
                    else None
                ),
                coach_action=(
                    str(unit["coach_action"])
                    if unit.get("coach_action") is not None
                    else None
                ),
                action_evidence=str(unit.get("action_evidence", "")),
                controlled_intent_values=tuple(
                    str(value) for value in controlled
                ),
                controlled_intent_review_state=controlled_review,
                assistant_intents=tuple(
                    str(value) for value in _list(unit.get("assistant_intents"))
                ),
                evidence=AnnotationEvidence(
                    text_or_paraphrase=str(
                        evidence.get("text_or_paraphrase", "")
                    ),
                    exact_locator=str(evidence.get("exact_locator", "")),
                    review_state=str(evidence.get("review_state", "")),
                ),
                bioglow_alignment=alignment,
                proposed_application=str(unit.get("proposed_application", "")),
                review_state=str(unit.get("review_state", "")),
                visual_review_status=str(
                    unit.get("visual_review_status", "")
                ),
                disposition=str(unit.get("disposition", "")),
                extraction_method=str(unit.get("extraction_method", "")),
                materials=_optional_str(unit.get("materials")),
                time=_optional_str(unit.get("time")),
                age=_optional_str(unit.get("age")),
                safety=_optional_str(unit.get("safety")),
                accessibility=_optional_str(unit.get("accessibility")),
            )
        )
    if not units:
        problems.append("missing units")
    seen: set[str] = set()
    for annotated in units:
        if annotated.unit_id in seen:
            problems.append(f"duplicate unit_id {annotated.unit_id!r}")
        seen.add(annotated.unit_id)
    coverage_items = [
        _dict(item) for item in _list(raw.get("coverage"))
    ]
    coverage_ids = [str(item.get("source_id", "")) for item in coverage_items]
    if len(set(coverage_ids)) != len(coverage_ids):
        problems.append("duplicate coverage source_id")
    covered = set(coverage_ids)
    expected = {
        source.source_id
        for source in register.sources
        if source.source_id in target_source_ids
    }
    if covered != expected:
        missing = sorted(expected - covered)
        extra = sorted(covered - expected)
        problems.append(f"coverage mismatch missing={missing} extra={extra}")
    unit_ids = {unit.unit_id for unit in units}
    coverage: list[SourceAnnotationCoverage] = []
    for item in coverage_items:
        source_id = str(item.get("source_id", ""))
        referenced = tuple(str(value) for value in _list(item.get("unit_ids")))
        for unit_id in referenced:
            if unit_id not in unit_ids:
                problems.append(
                    f"coverage {source_id!r}: dangling unit {unit_id!r}"
                )
        coverage.append(
            SourceAnnotationCoverage(
                source_id=source_id,
                meaningful_unit_count=int(
                    item.get("meaningful_unit_count") or 0
                ),
                unit_ids=referenced,
                disposition=str(item.get("disposition", "")),
                review_state=str(item.get("review_state", "")),
            )
        )
    if problems:
        raise CoachArchiveAnnotationError("; ".join(problems))
    units_tuple = tuple(sorted(units, key=lambda unit: unit.unit_id))
    coverage_tuple = tuple(
        sorted(coverage, key=lambda item: item.source_id)
    )
    return CoachArchiveAnnotationBatch(
        schema_version=str(raw.get("schema_version", "")),
        annotation_id=str(raw.get("annotation_id", "")),
        source_register_id=str(raw.get("source_register_id", "")),
        scope=str(raw.get("scope", "")),
        sources=coverage_tuple,
        units=units_tuple,
        summary=_summary(coverage_tuple, units_tuple),
    )


def load_coach_archive_annotations(
    path: Path, register: SourceRegister
) -> CoachArchiveAnnotationBatch:
    """Load a coach/archive annotation batch and validate it against a register."""
    return load_source_annotations(
        path,
        register,
        annotation_id=ANNOTATION_ID,
        target_source_ids=TARGET_SOURCE_IDS,
        archived_source_ids=ARCHIVED_SOURCE_IDS,
    )


def annotation_to_dict(batch: CoachArchiveAnnotationBatch) -> dict[str, Any]:
    return {
        "schema_version": batch.schema_version,
        "annotation_id": batch.annotation_id,
        "source_register_id": batch.source_register_id,
        "scope": batch.scope,
        "coverage": [asdict(source) for source in batch.sources],
        "units": [asdict(unit) for unit in batch.units],
        "summary": batch.summary,
    }


def write_coach_archive_annotations(
    batch: CoachArchiveAnnotationBatch, path: Path
) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            annotation_to_dict(batch),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
