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
SEMANTIC_UNIT_SCHEMA_VERSION = "1.1"
SEMANTIC_UNIT_ANNOTATION_ID = "complementary-source-semantic-units"
ARCHIVED_SOURCE_IDS = frozenset(f"ELR-{number:03d}" for number in range(3, 17))
TARGET_SOURCE_IDS = frozenset(
    [*ARCHIVED_SOURCE_IDS, "ELR-053", "ELR-057", "ELR-017"]
)
ALIGNMENTS = frozenset({"comparative_only", "not_established"})
SEMANTIC_APPROVAL_STATES = frozenset({"candidate", "approved", "retired"})
SEMANTIC_REVIEW_STATES = frozenset(
    {"needs_review", "source_stated", "reviewed", "unresolved", "unknown"}
)
MATERIAL_CLASSES = frozenset(
    {
        "team_inventory",
        "household_reusable",
        "household_consumable",
        "natural_found",
        "printed_paper",
        "digital",
        "purchased_kit",
        "dangerous_tool",
    }
)
TIME_BANDS = frozenset({"under_5", "5_10", "10_20", "20_40", "40_plus", "NS"})
SUPERVISION_LEVELS = frozenset(
    {"independent", "coach_nearby", "adult_required", "outdoor_supervision"}
)
GAME_STRUCTURES = frozenset(
    {
        "cooperative_mission",
        "solo_challenge",
        "turn_based",
        "free_play",
        "story_game",
        "puzzle",
        "build_challenge",
        "matching",
        "sorting",
        "relay",
    }
)
GAME_MECHANICS = frozenset(
    {
        "build_to_constraint",
        "memory",
        "matching",
        "sorting",
        "sequencing",
        "balancing",
        "hide_and_find",
        "describe_and_build",
        "storytelling",
        "role_play",
        "pattern_making",
        "cause_and_effect",
        "mystery_identification",
        "relay",
    }
)
SCORING_POLICIES = frozenset(
    {"no_score", "source_scored_reference_only"}
)
PLAYER_PATTERNS = frozenset({"solo", "pair", "small_group", "whole_team", "family"})
END_CONDITIONS = frozenset(
    {"cooperative", "time_end", "stop_when", "source_defined"}
)
SOURCE_USES = frozenset(
    {
        "curriculum_subject",
        "coach_practice",
        "optional_learner_activity",
        "family_engagement",
        "game_inspiration",
        "part_ontology_reference",
        "visual_support",
        "reference_only",
    }
)
DELIVERY_LANES = frozenset(
    {"course", "coach_challenge", "family", "game_design", "reference"}
)
EXTENDED_UNIT_FIELDS = (
    "snapshot_id",
    "approval_state",
    "reviewer",
    "material_profile",
    "time_profile",
    "age_profile",
    "safety_profile",
    "adaptation_profile",
    "game_profile",
    "source_use",
    "delivery_lane",
)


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
    snapshot_id: str | None = None
    approval_state: str = "candidate"
    reviewer: str | None = None
    material_profile: dict[str, Any] | None = None
    time_profile: dict[str, Any] | None = None
    age_profile: dict[str, Any] | None = None
    safety_profile: dict[str, Any] | None = None
    adaptation_profile: dict[str, Any] | None = None
    game_profile: dict[str, Any] | None = None
    source_use: tuple[str, ...] = ()
    delivery_lane: tuple[str, ...] = ()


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


def _enum_list(
    value: Any,
    allowed: frozenset[str],
    label: str,
    unit_id: str,
    problems: list[str],
) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        problems.append(f"unit {unit_id!r}: {label} must be a list")
        return ()
    result: list[str] = []
    for item in value:
        text = str(item)
        if text not in allowed:
            problems.append(
                f"unit {unit_id!r}: invalid {label} {text!r}"
            )
        result.append(text)
    return tuple(result)


def _optional_number(
    value: Any, label: str, unit_id: str, problems: list[str]
) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        problems.append(f"unit {unit_id!r}: {label} must be numeric")
    elif value < 0:
        problems.append(f"unit {unit_id!r}: {label} must be non-negative")


def _profile_dict(
    value: Any, label: str, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        problems.append(f"unit {unit_id!r}: {label} must be an object")
        return None
    return value


def _validate_material_profile(
    value: Any, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    profile = _profile_dict(value, "material_profile", unit_id, problems)
    if profile is None:
        return None
    classes = profile.get("material_class")
    if not isinstance(classes, list) or not classes:
        problems.append(
            f"unit {unit_id!r}: material_profile.material_class is required"
        )
    else:
        for material_class in classes:
            if material_class not in MATERIAL_CLASSES:
                problems.append(
                    f"unit {unit_id!r}: invalid material_class "
                    f"{material_class!r}"
                )
    for key in ("items", "substitutions"):
        if key in profile and not isinstance(profile[key], list):
            problems.append(
                f"unit {unit_id!r}: material_profile.{key} must be a list"
            )
    return profile


def _validate_time_profile(
    value: Any, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    profile = _profile_dict(value, "time_profile", unit_id, problems)
    if profile is None:
        return None
    _optional_number(
        profile.get("source_stated_minutes"),
        "time_profile.source_stated_minutes",
        unit_id,
        problems,
    )
    _optional_number(
        profile.get("estimate_minutes"),
        "time_profile.estimate_minutes",
        unit_id,
        problems,
    )
    time_band = profile.get("time_band")
    if time_band is not None and time_band not in TIME_BANDS:
        problems.append(
            f"unit {unit_id!r}: invalid time_band {time_band!r}"
        )
    return profile


def _validate_safety_profile(
    value: Any, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    profile = _profile_dict(value, "safety_profile", unit_id, problems)
    if profile is None:
        return None
    supervision = profile.get("supervision")
    if supervision is not None and supervision not in SUPERVISION_LEVELS:
        problems.append(
            f"unit {unit_id!r}: invalid supervision {supervision!r}"
        )
    review_state = profile.get("review_state")
    if review_state is not None and review_state not in SEMANTIC_REVIEW_STATES:
        problems.append(
            f"unit {unit_id!r}: invalid safety review_state {review_state!r}"
        )
    if "hazards" in profile and not isinstance(profile["hazards"], list):
        problems.append(
            f"unit {unit_id!r}: safety_profile.hazards must be a list"
        )
    return profile


def _validate_adaptation_profile(
    value: Any, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    profile = _profile_dict(value, "adaptation_profile", unit_id, problems)
    if profile is None:
        return None
    tags = profile.get("tags")
    if tags is not None:
        _enum_list(
            tags,
            frozenset(
                {
                    "visual",
                    "auditory",
                    "motor",
                    "sensory",
                    "language",
                    "cognitive",
                    "attention",
                    "social",
                }
            ),
            "adaptation_profile.tags",
            unit_id,
            problems,
        )
    return profile


def _validate_game_profile(
    value: Any, unit_id: str, problems: list[str]
) -> dict[str, Any] | None:
    profile = _profile_dict(value, "game_profile", unit_id, problems)
    if profile is None:
        return None
    for key, allowed in (
        ("structure", GAME_STRUCTURES),
        ("mechanic", GAME_MECHANICS),
        ("scoring_policy", SCORING_POLICIES),
        ("players", PLAYER_PATTERNS),
        ("end_condition", END_CONDITIONS),
    ):
        item = profile.get(key)
        if item is not None and item not in allowed:
            problems.append(
                f"unit {unit_id!r}: invalid game_profile.{key} {item!r}"
            )
    return profile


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


def load_semantic_units(
    path: Path, register: SourceRegister
) -> CoachArchiveAnnotationBatch:
    """Load and validate a 1.1 complementary-source semantic-unit batch."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise CoachArchiveAnnotationError("Annotation batch must be an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SEMANTIC_UNIT_SCHEMA_VERSION:
        problems.append("semantic-unit batch requires schema_version 1.1")
    if str(raw.get("annotation_id", "")) != SEMANTIC_UNIT_ANNOTATION_ID:
        problems.append("unexpected annotation_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    local_sources = {source.source_id: source for source in register.sources}
    families = {
        family.source_id: family for family in register.source_families
    }
    snapshots = {
        snapshot.snapshot_id: snapshot for snapshot in register.snapshots
    }
    known_ids = set(local_sources) | set(families)
    units: list[AnnotatedSourceUnit] = []
    forbidden = {
        "outcome_ids",
        "session_ids",
        "scoring",
        "score",
        "points",
        "game_points",
        "t041_eligible",
    }
    for item in _list(raw.get("units")):
        unit = _dict(item)
        unit_id = str(unit.get("unit_id", ""))
        source_id = str(unit.get("source_id", ""))
        if not unit_id:
            problems.append("unit: missing unit_id")
        present_forbidden = sorted(forbidden & set(unit))
        if present_forbidden:
            problems.append(
                f"unit {unit_id!r}: forbidden fields {present_forbidden}"
            )
        if source_id not in known_ids:
            problems.append(
                f"unit {unit_id!r}: unknown source_id {source_id!r}"
            )
            continue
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
        review_state = str(unit.get("review_state", "needs_review"))
        if review_state not in SEMANTIC_REVIEW_STATES:
            problems.append(
                f"unit {unit_id!r}: invalid review_state {review_state!r}"
            )
        approval_state = str(unit.get("approval_state", "candidate"))
        if approval_state not in SEMANTIC_APPROVAL_STATES:
            problems.append(
                f"unit {unit_id!r}: invalid approval_state {approval_state!r}"
            )
        reviewer = _optional_str(unit.get("reviewer"))
        if approval_state == "approved":
            if review_state not in {"source_stated", "reviewed"}:
                problems.append(
                    f"unit {unit_id!r}: approved unit requires reviewed or "
                    "source_stated evidence"
                )
            if not reviewer:
                problems.append(
                    f"unit {unit_id!r}: approved unit requires a reviewer"
                )
        controlled_values = _list(unit.get("controlled_intent_values"))
        for value in controlled_values:
            if value not in PEDAGOGICAL_INTENTS:
                problems.append(
                    f"unit {unit_id!r}: invalid controlled intent {value!r}"
                )
        source_use = _enum_list(
            unit.get("source_use"),
            SOURCE_USES,
            "source_use",
            unit_id,
            problems,
        )
        delivery_lane = _enum_list(
            unit.get("delivery_lane"),
            DELIVERY_LANES,
            "delivery_lane",
            unit_id,
            problems,
        )
        material_profile = _validate_material_profile(
            unit.get("material_profile"), unit_id, problems
        )
        time_profile = _validate_time_profile(
            unit.get("time_profile"), unit_id, problems
        )
        age_profile = _profile_dict(
            unit.get("age_profile"), "age_profile", unit_id, problems
        )
        safety_profile = _validate_safety_profile(
            unit.get("safety_profile"), unit_id, problems
        )
        adaptation_profile = _validate_adaptation_profile(
            unit.get("adaptation_profile"), unit_id, problems
        )
        game_profile = _validate_game_profile(
            unit.get("game_profile"), unit_id, problems
        )

        snapshot_id_value: str | None = None
        if source_id in families:
            snapshot_id_value = str(unit.get("snapshot_id", ""))
            if not snapshot_id_value:
                problems.append(
                    f"unit {unit_id!r}: missing snapshot_id for source family"
                )
            snapshot = snapshots.get(snapshot_id_value)
            if snapshot is None:
                problems.append(
                    f"unit {unit_id!r}: unknown snapshot_id "
                    f"{snapshot_id_value!r}"
                )
                source_path = ""
                source_hash = ""
                visual_review_status = "not_visually_reviewed"
                disposition = "needs_review"
                extraction_method = "unknown"
            else:
                if snapshot.source_id != source_id:
                    problems.append(
                        f"unit {unit_id!r}: snapshot {snapshot_id_value!r} "
                        f"belongs to {snapshot.source_id!r}"
                    )
                if str(unit.get("source_path", "")):
                    problems.append(
                        f"unit {unit_id!r}: web source must not declare "
                        "source_path"
                    )
                source_path = ""
                source_hash = str(unit.get("sha256", "")) or snapshot.content_hash
                if source_hash != snapshot.content_hash:
                    problems.append(f"unit {unit_id!r}: source hash mismatch")
                visual_review_status = (
                    str(unit.get("visual_review_status", "")).strip()
                    or "not_visually_reviewed"
                )
                disposition = (
                    str(unit.get("disposition", "")).strip() or "needs_review"
                )
                extraction_method = (
                    str(unit.get("extraction_method", "")).strip() or "unknown"
                )
        else:
            source = local_sources[source_id]
            if unit.get("snapshot_id"):
                problems.append(
                    f"unit {unit_id!r}: local source must not declare "
                    "snapshot_id"
                )
            source_path = str(unit.get("source_path", ""))
            source_hash = str(unit.get("sha256", ""))
            if source_path != source.path:
                problems.append(f"unit {unit_id!r}: source path mismatch")
            if source_hash != source.sha256:
                problems.append(f"unit {unit_id!r}: source hash mismatch")
            visual_review_status = str(
                unit.get("visual_review_status", "")
            )
            if visual_review_status != source.visual_review_status:
                problems.append(
                    f"unit {unit_id!r}: visual review status mismatch"
                )
            disposition = str(unit.get("disposition", ""))
            extraction_method = str(unit.get("extraction_method", ""))

        units.append(
            AnnotatedSourceUnit(
                unit_id=unit_id,
                source_id=source_id,
                source_path=source_path,
                sha256=source_hash,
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
                learner_action=_optional_str(unit.get("learner_action")),
                coach_action=_optional_str(unit.get("coach_action")),
                action_evidence=str(unit.get("action_evidence", "")),
                controlled_intent_values=tuple(
                    str(value) for value in controlled_values
                ),
                controlled_intent_review_state=str(
                    unit.get("controlled_intent_review_state", "")
                ),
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
                review_state=review_state,
                visual_review_status=visual_review_status,
                disposition=disposition,
                extraction_method=extraction_method,
                materials=_optional_str(unit.get("materials")),
                time=_optional_str(unit.get("time")),
                age=_optional_str(unit.get("age")),
                safety=_optional_str(unit.get("safety")),
                accessibility=_optional_str(unit.get("accessibility")),
                snapshot_id=snapshot_id_value,
                approval_state=approval_state,
                reviewer=reviewer,
                material_profile=material_profile,
                time_profile=time_profile,
                age_profile=age_profile,
                safety_profile=safety_profile,
                adaptation_profile=adaptation_profile,
                game_profile=game_profile,
                source_use=source_use,
                delivery_lane=delivery_lane,
            )
        )
    if not units:
        problems.append("missing units")
    seen: set[str] = set()
    for annotated in units:
        if annotated.unit_id in seen:
            problems.append(f"duplicate unit_id {annotated.unit_id!r}")
        seen.add(annotated.unit_id)
    coverage_items = [_dict(item) for item in _list(raw.get("coverage"))]
    coverage_ids = [str(item.get("source_id", "")) for item in coverage_items]
    if len(set(coverage_ids)) != len(coverage_ids):
        problems.append("duplicate coverage source_id")
    covered = set(coverage_ids)
    if covered != known_ids:
        missing = sorted(known_ids - covered)
        extra = sorted(covered - known_ids)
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
    coverage_tuple = tuple(sorted(coverage, key=lambda item: item.source_id))
    return CoachArchiveAnnotationBatch(
        schema_version=SEMANTIC_UNIT_SCHEMA_VERSION,
        annotation_id=SEMANTIC_UNIT_ANNOTATION_ID,
        source_register_id=str(raw.get("source_register_id", "")),
        scope=str(raw.get("scope", "")),
        sources=coverage_tuple,
        units=units_tuple,
        summary=_summary(coverage_tuple, units_tuple),
    )


def semantic_units_to_dict(batch: CoachArchiveAnnotationBatch) -> dict[str, Any]:
    return annotation_to_dict(batch)


def write_semantic_units(
    batch: CoachArchiveAnnotationBatch, path: Path
) -> None:
    write_coach_archive_annotations(batch, path)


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


def _unit_to_dict(unit: AnnotatedSourceUnit, extended: bool) -> dict[str, Any]:
    data = asdict(unit)
    if not extended:
        for field in EXTENDED_UNIT_FIELDS:
            data.pop(field, None)
    return data


def annotation_to_dict(batch: CoachArchiveAnnotationBatch) -> dict[str, Any]:
    extended = batch.schema_version == SEMANTIC_UNIT_SCHEMA_VERSION
    return {
        "schema_version": batch.schema_version,
        "annotation_id": batch.annotation_id,
        "source_register_id": batch.source_register_id,
        "scope": batch.scope,
        "coverage": [asdict(source) for source in batch.sources],
        "units": [_unit_to_dict(unit, extended) for unit in batch.units],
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
