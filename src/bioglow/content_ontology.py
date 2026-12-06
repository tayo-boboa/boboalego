"""Versioned curriculum content ontology contract and JSON loader."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeGuard

if TYPE_CHECKING:
    from bioglow.coach_archive_annotations import (
        AnnotatedSourceUnit,
        CoachArchiveAnnotationBatch,
    )
    from bioglow.crosswalks import CrosswalkRegister
    from bioglow.source_register import SourceFamily, SourceRegister
    from bioglow.vocabulary.registry import VocabularyRegistry

JsonObject = dict[str, Any]

PEDAGOGICAL_INTENTS = frozenset(
    {
        "orient_recall",
        "define_explain",
        "prompt_discussion",
        "demonstrate",
        "build_code",
        "practice_apply",
        "design_create",
        "reflect_share",
        "logistics_safety_cleanup",
    }
)
ASSISTANT_INTENTS = frozenset(
    {
        "explain",
        "locate",
        "guide_procedure",
        "summarize",
        "prompt_reflection",
        "brainstorm",
        "compare",
    }
)
GOVERNANCE_PRINCIPLES = frozenset(
    {
        "autonomy",
        "beneficence",
        "transparency/explainability",
        "accountability",
        "privacy/data protection",
    }
)
REVIEW_STATES = frozenset(
    {
        "source_stated",
        "extracted",
        "reviewed",
        "needs_review",
        "unresolved",
        "unknown",
        "uncategorized",
    }
)
SESSIONLESS_REASONS = frozenset(
    {"supplemental", "program_intro", "cross_session", "unassigned"}
)
ACTIVITY_KINDS = frozenset({"curriculum_task", "supplemental_activity"})
ACTIVITY_ROLES = frozenset({"activity", "challenge"})
DIAGRAM_TYPES = frozenset(
    {"build_step", "part_callout", "activity_visual", "process", "reference"}
)
PARTS_UNKNOWN_REASONS = frozenset(
    {"not_applicable", "not_extractable", "unreviewed"}
)
OCR_QUALITIES = frozenset({"clean", "flagged"})
DESCRIPTION_METHODS = frozenset({"human", "vision_assisted"})
SOURCE_STATUSES = frozenset(
    {"explicit_tasks", "video_reference", "lesson_reference", "inferred_candidate"}
)
TRANSCRIPT_STATUSES = frozenset({"not_needed", "needs_transcript", "available"})
NOTEBOOK_LOCATOR_STATUSES = frozenset(
    {"present", "absent_in_source", "not_extracted"}
)
AUDIENCES = frozenset({"coach", "learner", "mixed", "caregiver"})
UNKNOWN_AUDIENCE = "unknown"
CONSUMER_USES = frozenset(
    {"course_authoring", "family_engagement", "child_game_suggestion"}
)
SOURCE_TYPES = frozenset({"local_file", "web", "api"})
RIGHTS_BASES = frozenset(
    {
        "open_license",
        "free_access",
        "official_program",
        "api_terms",
        "permission",
        "unknown",
    }
)
REDISTRIBUTION_STATES = frozenset(
    {"allowed", "allowed_with_conditions", "not_allowed", "unknown"}
)
ADAPTATION_STATES = frozenset(
    {"allowed", "allowed_with_conditions", "permission_required", "unknown"}
)
STORAGE_MODES = frozenset({"metadata_only", "private_cache", "tracked"})
APPROVAL_STATES = frozenset({"candidate", "approved", "retired"})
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
EXCLUSION_REASON_CODES = frozenset(
    {
        "source_not_approved",
        "audience_unknown",
        "audience_disallowed",
        "claim_not_approved",
        "endpoint_not_eligible",
        "lane_not_eligible",
        "source_use_not_allowed",
        "rights_not_cleared",
        "approval_missing",
        "material_not_inventory",
        "safety_not_reviewed",
        "scoring_not_allowed",
        "snapshot_unavailable",
        "crosswalk_not_approved",
    }
)
APPROVED_SOURCE_STATES = frozenset({"approved"})
APPROVED_REVIEW_STATES = frozenset({"source_stated", "reviewed"})
CHILD_FACING_AUDIENCES = frozenset({"learner", "mixed"})
CHILD_FACING_CLAIM_TYPES = frozenset({"source_stated", "reviewed"})
VISUAL_CONTEXT_KINDS = frozenset({"instruction_derived", "visual_reviewed"})
VISUAL_UNIT_TYPES = frozenset({"region", "diagram", "page"})
EVIDENCE_SOURCE_KEYS = ("source_id", "doc_id", "source_hash")
EVIDENCE_LOCATOR_KEYS = ("page", "step", "chunk_id", "span", "locator", "bbox")
VISUAL_ROLES = frozenset(
    {"process", "example", "map", "callout", "finished_result", "decorative"}
)
REGION_UNIT_TYPES = frozenset({"region", "diagram"})
FACILITATION_STANCES = frozenset({"facilitator"})
FACILITATION_MOVES = frozenset(
    {
        "ask_open_ended_question",
        "guide_not_tell",
        "let_team_lead",
        "provide_resources_when_needed",
        "encourage_collaboration",
        "model_core_values",
        "celebrate_progress",
        "keep_team_focused",
        "step_in_when_needed",
        "prompt_reflection",
        "encourage_sharing",
    }
)
FACILITATION_AVOID = frozenset({"give_answer", "take_over", "solve_for_child"})
COVERAGE_STATUSES = frozenset(
    {"covered", "not_applicable", "unavailable", "needs_review"}
)
UNIT_TYPES = frozenset(
    {
        "slide",
        "page",
        "build_step",
        "transcript_window",
        "link_section",
        "region",
        "diagram",
        "lesson",
        "activity",
        "game",
        "challenge",
        "practice",
        "story",
        "template",
        "reference",
        "family_prompt",
    }
)
SOURCE_KINDS = frozenset(
    {
        "guide",
        "slides",
        "notebook",
        "transcript",
        "build",
        "link",
        "vision",
        "supplemental",
    }
)
AUTHORITY_ROLES = frozenset(
    {
        "curriculum_authority",
        "instructional_delivery",
        "student_task_source",
        "build_authority",
        "supplemental",
        "program_purpose",
    }
)


class ContentOntologyError(ValueError):
    """Raised when a content ontology JSON document fails validation."""


def validate_exclusion_reason(code: str) -> str:
    """Return a known exclusion reason code or raise."""
    if code not in EXCLUSION_REASON_CODES:
        raise ContentOntologyError(f"unknown exclusion reason {code!r}")
    return code


@dataclass(frozen=True)
class Source:
    source_id: str
    kind: str
    authority_role: str
    label: str
    source_hash: str
    rights_status: str
    approval_state: str
    audience: str = UNKNOWN_AUDIENCE
    source_type: str = "local_file"
    snapshot_id: str | None = None
    rights_basis: str = "unknown"
    license_id: str | None = None
    attribution: str | None = None
    redistribution: str = "unknown"
    adaptation: str = "unknown"
    storage: str | None = None


@dataclass(frozen=True)
class Session:
    session_id: str
    number: int
    title: str
    outcome_ids: tuple[str, ...]
    session_arc: tuple[JsonObject, ...] = ()


@dataclass(frozen=True)
class Outcome:
    outcome_id: str
    text: str
    source_id: str
    review_state: str
    locator: JsonObject


@dataclass(frozen=True)
class PedagogicalIntent:
    primary: str
    secondary: tuple[str, ...]
    what: str
    how: str
    sequence_role: str
    learner_action: str
    outcome_ids: tuple[str, ...]
    no_direct_outcome: bool
    no_direct_outcome_rationale: str | None


@dataclass(frozen=True)
class ContentUnit:
    unit_id: str
    unit_type: str
    source_id: str
    parent_id: str | None
    locator: JsonObject
    pedagogical_intent: PedagogicalIntent | None
    assistant_intents: tuple[str, ...]
    facilitation_moves: tuple[str, ...]
    timing: JsonObject
    review_state: str | None
    visual_role: str | None
    visual_message: str | None
    bounds: JsonObject | None
    audience: str = UNKNOWN_AUDIENCE
    approval_state: str = "candidate"
    snapshot_id: str | None = None
    material_profile: JsonObject | None = None
    time_profile: JsonObject | None = None
    age_profile: JsonObject | None = None
    safety_profile: JsonObject | None = None
    adaptation_profile: JsonObject | None = None
    game_profile: JsonObject | None = None
    source_use: tuple[str, ...] = ()
    delivery_lane: tuple[str, ...] = ()
    session_id: str | None = None
    sessionless_reason: str | None = None
    sessionless_note: str | None = None
    activity_kind: str | None = None
    activity_role: str | None = None
    title: str | None = None
    sequence: int | None = None
    source_unit_ids: tuple[str, ...] = ()
    tasks: tuple[JsonObject, ...] = ()
    required_build_steps: tuple[str, ...] = ()
    related_build_steps: tuple[str, ...] = ()
    required_visual_ids: tuple[str, ...] = ()
    what_it_shows: str | None = None
    diagram_type: str | None = None
    part_ids: tuple[str, ...] = ()
    part_labels: tuple[str, ...] = ()
    source_page: str | int | None = None
    crop_path: str | None = None
    learning_goal_id: str | None = None
    parts_unknown_reason: str | None = None
    rights_status: str | None = None
    ocr_text: str | None = None
    ocr_quality: str | None = None
    description_method: str | None = None
    bag_references: tuple[JsonObject, ...] = ()
    uses: tuple[JsonObject, ...] = ()
    source_status: str | None = None
    transcript_status: str | None = None
    notebook_locator_status: str | None = None
    notebook_locator_note: str | None = None


@dataclass(frozen=True)
class FacilitationPolicy:
    stance: str
    moves: tuple[str, ...]
    avoid: tuple[str, ...]
    evidence: JsonObject
    review_state: str


@dataclass(frozen=True)
class GovernanceMapping:
    principle: str
    concern: str
    safeguard: str
    owner: str
    review_state: str


@dataclass(frozen=True)
class CoverageEntry:
    source_kind: str
    status: str
    reason: str
    unit_ids: tuple[str, ...]


@dataclass(frozen=True)
class VisualContextLink:
    visual_unit_id: str
    build_step_id: str
    visual_locator: JsonObject
    build_locator: JsonObject
    context_kind: str
    review_state: str
    evidence: JsonObject


@dataclass(frozen=True)
class SupplementalRegistryReference:
    registry_id: str
    schema_version: str
    semantic_units_annotation_id: str
    semantic_units_schema_version: str
    page_annotations_id: str
    page_annotations_schema_version: str
    coverage_id: str
    coverage_schema_version: str
    source_family_ids: tuple[str, ...]
    snapshot_ids: tuple[str, ...]


@dataclass(frozen=True)
class EligibleRecord:
    record_id: str
    record_type: str
    source_id: str
    authority_role: str
    locator: JsonObject
    audience: str
    review_state: str
    claim_type: str | None
    context_kind: str | None
    session_ids: tuple[str, ...]
    provenance: JsonObject
    source_kind: str = ""
    supplemental: bool = False
    unit_type: str = ""
    title: str = ""
    snapshot_id: str | None = None
    source_use: tuple[str, ...] = ()
    delivery_lane: tuple[str, ...] = ()
    alignment_status: str = ""
    crosswalk_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExcludedRecord:
    record_id: str
    record_type: str
    reason_code: str
    reason: str
    source_id: str = ""


@dataclass(frozen=True)
class ContentBatch:
    consumer: str
    source_ids: tuple[str, ...]
    eligible: tuple[EligibleRecord, ...]
    excluded: tuple[ExcludedRecord, ...]
    coverage: tuple[CoverageEntry, ...]


@dataclass(frozen=True)
class TopicAlignment:
    activity_unit_id: str
    build_step_unit_id: str
    evidence: JsonObject
    confidence: float
    review_state: str


@dataclass(frozen=True)
class ContentOntology:
    schema_version: str
    program_purpose: str
    sources: tuple[Source, ...]
    sessions: tuple[Session, ...]
    outcomes: tuple[Outcome, ...]
    units: tuple[ContentUnit, ...]
    governance: tuple[GovernanceMapping, ...]
    facilitation: FacilitationPolicy | None
    coverage: tuple[CoverageEntry, ...]
    visual_context_links: tuple[VisualContextLink, ...] = ()
    supplemental_registry_refs: tuple[SupplementalRegistryReference, ...] = ()
    topic_alignment: tuple[TopicAlignment, ...] = ()

    def audience_for_source(self, source_id: str) -> str:
        """Return a source's declared default audience, or unknown."""
        for source in self.sources:
            if source.source_id == source_id:
                return source.audience
        return UNKNOWN_AUDIENCE

    def effective_audience(self, unit_id: str) -> str:
        """Resolve a unit override, then its source default, then unknown."""
        for unit in self.units:
            if unit.unit_id == unit_id:
                if unit.audience != UNKNOWN_AUDIENCE:
                    return unit.audience
                return self.audience_for_source(unit.source_id)
        raise KeyError(unit_id)


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _audience_value(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return UNKNOWN_AUDIENCE
    return str(value)


def _version_tuple(value: str) -> tuple[int, int]:
    match = re.match(r"^(\d+)\.(\d+)", value.strip())
    if match is None:
        return (0, 0)
    return (int(match.group(1)), int(match.group(2)))


def _supports_1_2(schema_version: str) -> bool:
    return _version_tuple(schema_version) >= (1, 2)


def _supports_1_3(schema_version: str) -> bool:
    return _version_tuple(schema_version) >= (1, 3)


def _supports_1_4(schema_version: str) -> bool:
    return _version_tuple(schema_version) >= (1, 4)


def _append_duplicate_problems(problems: list[str], label: str, values: list[str]) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            problems.append(f"duplicate {label} {value!r}")
        seen.add(value)


def _bounds_problems(unit_id: str, bounds: JsonObject) -> list[str]:
    """Validate normalized slide-relative bounds in the inclusive range 0..1."""
    problems: list[str] = []
    for key in ("x", "y", "width", "height"):
        value = bounds.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            problems.append(f"unit {unit_id!r}: bounds missing numeric {key}")
    if problems:
        return problems
    x = float(bounds["x"])
    y = float(bounds["y"])
    width = float(bounds["width"])
    height = float(bounds["height"])
    for key, value in (("x", x), ("y", y), ("width", width), ("height", height)):
        if not 0 <= value <= 1:
            problems.append(f"unit {unit_id!r}: bounds {key} out of range")
    if width <= 0:
        problems.append(f"unit {unit_id!r}: bounds width must be positive")
    if height <= 0:
        problems.append(f"unit {unit_id!r}: bounds height must be positive")
    if x + width > 1 + 1e-9:
        problems.append(f"unit {unit_id!r}: bounds exceed slide horizontally")
    if y + height > 1 + 1e-9:
        problems.append(f"unit {unit_id!r}: bounds exceed slide vertically")
    return problems


def _as_dict(value: Any) -> JsonObject:
    return value if isinstance(value, dict) else {}


def _optional_dict(value: Any) -> JsonObject | None:
    return value if isinstance(value, dict) else None


def _is_number(value: Any) -> TypeGuard[int | float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _locator_problems(
    unit_id: str, unit_type: str, locator: JsonObject
) -> list[str]:
    """Validate the source locator keys required by a unit type."""
    problems: list[str] = []
    if unit_type == "slide" and not _is_number(locator.get("slide")):
        problems.append(f"unit {unit_id!r}: locator missing numeric slide")
    if unit_type in {"region", "diagram"} and not (
        _is_number(locator.get("slide")) or _is_number(locator.get("page"))
    ):
        problems.append(
            f"unit {unit_id!r}: locator missing numeric slide or page"
        )
    if unit_type in {"page", "build_step"} and not _is_number(locator.get("page")):
        problems.append(f"unit {unit_id!r}: locator missing numeric page")
    if unit_type == "build_step":
        step = locator.get("step")
        if step is None or (isinstance(step, str) and not step.strip()):
            problems.append(f"unit {unit_id!r}: locator missing step")
    if unit_type == "transcript_window":
        start = locator.get("start")
        end = locator.get("end")
        if not _is_number(start):
            problems.append(f"unit {unit_id!r}: locator missing numeric start")
        if not _is_number(end):
            problems.append(f"unit {unit_id!r}: locator missing numeric end")
        if _is_number(start) and _is_number(end):
            if float(start) < 0:
                problems.append(f"unit {unit_id!r}: locator start must be non-negative")
            if float(start) >= float(end):
                problems.append(
                    f"unit {unit_id!r}: locator start must precede end"
                )
    return problems


def _load_intent(value: Any) -> PedagogicalIntent | None:
    raw = _as_dict(value)
    if not raw:
        return None
    secondary = raw.get("secondary")
    outcome_ids = raw.get("outcome_ids")
    return PedagogicalIntent(
        primary=str(raw.get("primary", "")),
        secondary=tuple(str(item) for item in _as_list(secondary)),
        what=str(raw.get("what", "")),
        how=str(raw.get("how", "")),
        sequence_role=str(raw.get("sequence_role", "")),
        learner_action=str(raw.get("learner_action", "")),
        outcome_ids=tuple(str(item) for item in _as_list(outcome_ids)),
        no_direct_outcome=bool(raw.get("no_direct_outcome", False)),
        no_direct_outcome_rationale=(
            str(raw["no_direct_outcome_rationale"])
            if raw.get("no_direct_outcome_rationale") is not None
            else None
        ),
    )


def _load_facilitation(value: Any) -> FacilitationPolicy | None:
    raw = _as_dict(value)
    if not raw:
        return None
    return FacilitationPolicy(
        stance=str(raw.get("stance", "")),
        moves=tuple(str(item) for item in _as_list(raw.get("moves"))),
        avoid=tuple(str(item) for item in _as_list(raw.get("avoid"))),
        evidence=_as_dict(raw.get("evidence")),
        review_state=str(raw.get("review_state", "")),
    )


def _enum_list_problems(
    label: str, values: Any, allowed: frozenset[str]
) -> list[str]:
    problems: list[str] = []
    if values is None:
        return problems
    if not isinstance(values, list):
        return [f"{label} must be a list"]
    for value in values:
        if value not in allowed:
            problems.append(f"invalid {label} {value!r}")
    return problems


def _material_profile_problems(
    unit_id: str, profile: JsonObject
) -> list[str]:
    problems = [
        f"unit {unit_id!r}: {problem}"
        for problem in _enum_list_problems(
            "material_class",
            profile.get("material_class"),
            MATERIAL_CLASSES,
        )
    ]
    if not profile.get("material_class"):
        problems.append(
            f"unit {unit_id!r}: material_profile.material_class is required"
        )
    return problems


def _time_profile_problems(unit_id: str, profile: JsonObject) -> list[str]:
    problems: list[str] = []
    for key in ("source_stated_minutes", "estimate_minutes"):
        value = profile.get(key)
        if value is None:
            continue
        if not _is_number(value) or value < 0:
            problems.append(
                f"unit {unit_id!r}: invalid time_profile.{key}"
            )
    band = profile.get("time_band")
    if band is not None and band not in TIME_BANDS:
        problems.append(f"unit {unit_id!r}: invalid time_band {band!r}")
    return problems


def _safety_profile_problems(
    unit_id: str, profile: JsonObject
) -> list[str]:
    problems: list[str] = []
    supervision = profile.get("supervision")
    if supervision is not None and supervision not in SUPERVISION_LEVELS:
        problems.append(
            f"unit {unit_id!r}: invalid supervision {supervision!r}"
        )
    review_state = profile.get("review_state")
    if review_state is not None and review_state not in REVIEW_STATES:
        problems.append(
            f"unit {unit_id!r}: invalid safety review_state {review_state!r}"
        )
    return problems


def _game_profile_problems(unit_id: str, profile: JsonObject) -> list[str]:
    problems: list[str] = []
    for key, allowed in (
        ("structure", GAME_STRUCTURES),
        ("mechanic", GAME_MECHANICS),
        ("scoring_policy", SCORING_POLICIES),
        ("players", PLAYER_PATTERNS),
        ("end_condition", END_CONDITIONS),
    ):
        value = profile.get(key)
        if value is not None and value not in allowed:
            problems.append(
                f"unit {unit_id!r}: invalid game_profile.{key} {value!r}"
            )
    return problems


def _adaptation_profile_problems(
    unit_id: str, profile: JsonObject
) -> list[str]:
    return [
        f"unit {unit_id!r}: {problem}"
        for problem in _enum_list_problems(
            "adaptation tag",
            profile.get("tags"),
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
        )
    ]


def _load_units(value: Any) -> tuple[ContentUnit, ...]:
    units: list[ContentUnit] = []
    for item in _as_list(value):
        raw = _as_dict(item)
        assistant_intents = raw.get("assistant_intents")
        facilitation_moves = raw.get("facilitation_moves")
        bounds = raw.get("bounds")
        units.append(
            ContentUnit(
                unit_id=str(raw.get("unit_id", "")),
                unit_type=str(raw.get("unit_type", "")),
                source_id=str(raw.get("source_id", "")),
                parent_id=str(raw["parent_id"]) if raw.get("parent_id") is not None else None,
                locator=_as_dict(raw.get("locator")),
                pedagogical_intent=_load_intent(raw.get("pedagogical_intent")),
                assistant_intents=tuple(str(i) for i in _as_list(assistant_intents)),
                facilitation_moves=tuple(str(i) for i in _as_list(facilitation_moves)),
                timing=_as_dict(raw.get("timing")),
                review_state=(
                    str(raw["review_state"]) if raw.get("review_state") is not None else None
                ),
                visual_role=str(raw["visual_role"]) if raw.get("visual_role") else None,
                visual_message=str(raw["visual_message"]) if raw.get("visual_message") else None,
                bounds=_as_dict(bounds) if isinstance(bounds, dict) else None,
                audience=_audience_value(raw.get("audience")),
                approval_state=str(raw.get("approval_state", "candidate")),
                snapshot_id=(
                    str(raw["snapshot_id"])
                    if raw.get("snapshot_id") is not None
                    else None
                ),
                material_profile=_optional_dict(raw.get("material_profile")),
                time_profile=_optional_dict(raw.get("time_profile")),
                age_profile=_optional_dict(raw.get("age_profile")),
                safety_profile=_optional_dict(raw.get("safety_profile")),
                adaptation_profile=_optional_dict(raw.get("adaptation_profile")),
                game_profile=_optional_dict(raw.get("game_profile")),
                source_use=tuple(
                    str(item) for item in _as_list(raw.get("source_use"))
                ),
                delivery_lane=tuple(
                    str(item) for item in _as_list(raw.get("delivery_lane"))
                ),
                session_id=(
                    str(raw["session_id"])
                    if raw.get("session_id") is not None
                    else None
                ),
                sessionless_reason=(
                    str(raw["sessionless_reason"])
                    if raw.get("sessionless_reason") is not None
                    else None
                ),
                sessionless_note=(
                    str(raw["sessionless_note"])
                    if raw.get("sessionless_note") is not None
                    else None
                ),
                activity_kind=(
                    str(raw["activity_kind"])
                    if raw.get("activity_kind") is not None
                    else None
                ),
                activity_role=(
                    str(raw["activity_role"])
                    if raw.get("activity_role") is not None
                    else None
                ),
                title=(
                    str(raw["title"]) if raw.get("title") is not None else None
                ),
                sequence=(
                    int(raw["sequence"])
                    if raw.get("sequence") is not None
                    else None
                ),
                source_unit_ids=tuple(
                    str(item) for item in _as_list(raw.get("source_unit_ids"))
                ),
                tasks=tuple(
                    _as_dict(item)
                    for item in _as_list(raw.get("tasks"))
                    if isinstance(item, dict)
                ),
                required_build_steps=tuple(
                    str(item) for item in _as_list(raw.get("required_build_steps"))
                ),
                related_build_steps=tuple(
                    str(item) for item in _as_list(raw.get("related_build_steps"))
                ),
                required_visual_ids=tuple(
                    str(item) for item in _as_list(raw.get("required_visual_ids"))
                ),
                what_it_shows=(
                    str(raw["what_it_shows"])
                    if raw.get("what_it_shows") is not None
                    else None
                ),
                diagram_type=(
                    str(raw["diagram_type"])
                    if raw.get("diagram_type") is not None
                    else None
                ),
                part_ids=tuple(
                    str(item) for item in _as_list(raw.get("part_ids"))
                ),
                part_labels=tuple(
                    str(item) for item in _as_list(raw.get("part_labels"))
                ),
                source_page=raw.get("source_page"),
                crop_path=(
                    str(raw["crop_path"])
                    if raw.get("crop_path") is not None
                    else None
                ),
                learning_goal_id=(
                    str(raw["learning_goal_id"])
                    if raw.get("learning_goal_id") is not None
                    else None
                ),
                parts_unknown_reason=(
                    str(raw["parts_unknown_reason"])
                    if raw.get("parts_unknown_reason") is not None
                    else None
                ),
                rights_status=(
                    str(raw["rights_status"])
                    if raw.get("rights_status") is not None
                    else None
                ),
                ocr_text=(
                    str(raw["ocr_text"])
                    if raw.get("ocr_text") is not None
                    else None
                ),
                ocr_quality=(
                    str(raw["ocr_quality"])
                    if raw.get("ocr_quality") is not None
                    else None
                ),
                description_method=(
                    str(raw["description_method"])
                    if raw.get("description_method") is not None
                    else None
                ),
                bag_references=tuple(
                    _as_dict(item)
                    for item in _as_list(raw.get("bag_references"))
                    if isinstance(item, dict)
                ),
                uses=tuple(
                    _as_dict(item)
                    for item in _as_list(raw.get("uses"))
                    if isinstance(item, dict)
                ),
                source_status=(
                    str(raw["source_status"])
                    if raw.get("source_status") is not None
                    else None
                ),
                transcript_status=(
                    str(raw["transcript_status"])
                    if raw.get("transcript_status") is not None
                    else None
                ),
                notebook_locator_status=(
                    str(raw["notebook_locator_status"])
                    if raw.get("notebook_locator_status") is not None
                    else None
                ),
                notebook_locator_note=(
                    str(raw["notebook_locator_note"])
                    if raw.get("notebook_locator_note") is not None
                    else None
                ),
            )
        )
    return tuple(units)


def _load_visual_context_links(value: Any) -> tuple[VisualContextLink, ...]:
    links: list[VisualContextLink] = []
    for item in _as_list(value):
        raw = _as_dict(item)
        links.append(
            VisualContextLink(
                visual_unit_id=str(raw.get("visual_unit_id", "")),
                build_step_id=str(raw.get("build_step_id", "")),
                visual_locator=_as_dict(raw.get("visual_locator")),
                build_locator=_as_dict(raw.get("build_locator")),
                context_kind=str(raw.get("context_kind", "")),
                review_state=str(raw.get("review_state", "")),
                evidence=_as_dict(raw.get("evidence")),
            )
        )
    return tuple(links)


def _load_topic_alignment(value: Any) -> tuple[TopicAlignment, ...]:
    edges: list[TopicAlignment] = []
    for item in _as_list(value):
        raw = _as_dict(item)
        try:
            confidence = float(raw.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = -1.0
        edges.append(
            TopicAlignment(
                activity_unit_id=str(raw.get("activity_unit_id", "")),
                build_step_unit_id=str(raw.get("build_step_unit_id", "")),
                evidence=_as_dict(raw.get("evidence")),
                confidence=confidence,
                review_state=str(raw.get("review_state", "")),
            )
        )
    return tuple(edges)


def _load_supplemental_registry_refs(
    value: Any,
) -> tuple[SupplementalRegistryReference, ...]:
    references: list[SupplementalRegistryReference] = []
    for item in _as_list(value):
        raw = _as_dict(item)
        references.append(
            SupplementalRegistryReference(
                registry_id=str(raw.get("registry_id", "")),
                schema_version=str(raw.get("schema_version", "")),
                semantic_units_annotation_id=str(
                    raw.get("semantic_units_annotation_id", "")
                ),
                semantic_units_schema_version=str(
                    raw.get("semantic_units_schema_version", "")
                ),
                page_annotations_id=str(raw.get("page_annotations_id", "")),
                page_annotations_schema_version=str(
                    raw.get("page_annotations_schema_version", "")
                ),
                coverage_id=str(raw.get("coverage_id", "")),
                coverage_schema_version=str(
                    raw.get("coverage_schema_version", "")
                ),
                source_family_ids=tuple(
                    str(source_id)
                    for source_id in _as_list(raw.get("source_family_ids"))
                ),
                snapshot_ids=tuple(
                    str(snapshot_id)
                    for snapshot_id in _as_list(raw.get("snapshot_ids"))
                ),
            )
        )
    return tuple(references)


def _evidence_problems(label: str, evidence: JsonObject) -> list[str]:
    problems: list[str] = []
    if not evidence:
        return [f"{label}: missing evidence"]
    if not any(evidence.get(key) for key in EVIDENCE_SOURCE_KEYS):
        problems.append(
            f"{label}: evidence must identify a source via one of "
            f"{list(EVIDENCE_SOURCE_KEYS)}"
        )
    if not any(evidence.get(key) for key in EVIDENCE_LOCATOR_KEYS):
        problems.append(
            f"{label}: evidence must include a locator via one of "
            f"{list(EVIDENCE_LOCATOR_KEYS)}"
        )
    return problems


def _schema_1_4_problems(
    *,
    units: Sequence[ContentUnit],
    sessions: Sequence[Session],
    outcomes: Sequence[Outcome],
    topic_alignment: Sequence[TopicAlignment],
) -> list[str]:
    problems: list[str] = []
    unit_by_id = {unit.unit_id: unit for unit in units}
    outcome_ids = {outcome.outcome_id for outcome in outcomes}
    session_ids = {session.session_id for session in sessions}
    outcome_sessions: dict[str, set[str]] = {}
    for session in sessions:
        for outcome_id in session.outcome_ids:
            outcome_sessions.setdefault(outcome_id, set()).add(session.session_id)
    sequences: dict[str | None, set[int]] = {}

    for unit in units:
        if unit.session_id is None:
            if unit.sessionless_reason not in SESSIONLESS_REASONS:
                problems.append(
                    f"unit {unit.unit_id!r}: null session_id requires a valid "
                    f"sessionless_reason, got {unit.sessionless_reason!r}"
                )
        else:
            if unit.session_id not in session_ids:
                problems.append(
                    f"unit {unit.unit_id!r}: dangling session_id {unit.session_id!r}"
                )
            if unit.pedagogical_intent is not None:
                expected: set[str] = set()
                for outcome_id in unit.pedagogical_intent.outcome_ids:
                    expected.update(outcome_sessions.get(outcome_id, set()))
                if expected and unit.session_id not in expected:
                    problems.append(
                        f"unit {unit.unit_id!r}: session_id {unit.session_id!r} "
                        f"does not match its outcomes {sorted(expected)}"
                    )

        if (
            unit.source_status is not None
            and unit.source_status not in SOURCE_STATUSES
        ):
            problems.append(
                f"unit {unit.unit_id!r}: invalid source_status "
                f"{unit.source_status!r}"
            )
        if (
            unit.transcript_status is not None
            and unit.transcript_status not in TRANSCRIPT_STATUSES
        ):
            problems.append(
                f"unit {unit.unit_id!r}: invalid transcript_status "
                f"{unit.transcript_status!r}"
            )
        if (
            unit.notebook_locator_status is not None
            and unit.notebook_locator_status not in NOTEBOOK_LOCATOR_STATUSES
        ):
            problems.append(
                f"unit {unit.unit_id!r}: invalid notebook_locator_status "
                f"{unit.notebook_locator_status!r}"
            )

        if unit.unit_type == "activity":
            if unit.activity_kind not in ACTIVITY_KINDS:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid or missing activity_kind "
                    f"{unit.activity_kind!r}"
                )
            elif unit.activity_kind == "curriculum_task":
                if unit.activity_role not in ACTIVITY_ROLES:
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires "
                        "activity_role activity or challenge"
                    )
                if unit.sequence is None:
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires sequence"
                    )
                else:
                    seen = sequences.setdefault(unit.session_id, set())
                    if unit.sequence in seen:
                        problems.append(
                            f"unit {unit.unit_id!r}: duplicate sequence "
                            f"{unit.sequence} in session {unit.session_id!r}"
                        )
                    seen.add(unit.sequence)
                if not (unit.title or "").strip():
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires title"
                    )
                if not unit.source_unit_ids:
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires source_unit_ids"
                    )
                if not any(
                    unit_by_id.get(source_id) is not None
                    and unit_by_id[source_id].unit_type == "slide"
                    for source_id in unit.source_unit_ids
                ):
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires at least "
                        "one slide source"
                    )
                if not unit.tasks:
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires tasks"
                    )
                for task in unit.tasks:
                    if not str(task.get("task_id", "")).strip():
                        problems.append(
                            f"unit {unit.unit_id!r}: task missing task_id"
                        )
                    if not str(task.get("text", "")).strip():
                        problems.append(
                            f"unit {unit.unit_id!r}: task missing text"
                        )
                if unit.pedagogical_intent is None:
                    problems.append(
                        f"unit {unit.unit_id!r}: curriculum_task requires "
                        "pedagogical_intent"
                    )
            elif unit.activity_kind == "supplemental_activity":
                for field_name, value in (
                    ("activity_role", unit.activity_role),
                    ("sequence", unit.sequence),
                    ("tasks", unit.tasks),
                    ("required_build_steps", unit.required_build_steps),
                    ("related_build_steps", unit.related_build_steps),
                    ("required_visual_ids", unit.required_visual_ids),
                ):
                    if value:
                        problems.append(
                            f"unit {unit.unit_id!r}: supplemental_activity must "
                            f"not carry {field_name}"
                        )

        for field_name, references, expected_type in (
            ("source_unit_ids", unit.source_unit_ids, None),
            ("required_build_steps", unit.required_build_steps, "build_step"),
            ("related_build_steps", unit.related_build_steps, "build_step"),
            ("required_visual_ids", unit.required_visual_ids, None),
        ):
            for reference in references:
                target = unit_by_id.get(reference)
                if target is None:
                    problems.append(
                        f"unit {unit.unit_id!r}: dangling {field_name} reference "
                        f"{reference!r}"
                    )
                elif expected_type is not None and target.unit_type != expected_type:
                    problems.append(
                        f"unit {unit.unit_id!r}: {field_name} must reference a "
                        f"{expected_type} unit"
                    )

        if unit.unit_type in REGION_UNIT_TYPES:
            if unit.diagram_type is not None and unit.diagram_type not in DIAGRAM_TYPES:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid diagram_type {unit.diagram_type!r}"
                )
            if unit.ocr_quality is not None and unit.ocr_quality not in OCR_QUALITIES:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid ocr_quality {unit.ocr_quality!r}"
                )
            if (
                unit.description_method is not None
                and unit.description_method not in DESCRIPTION_METHODS
            ):
                problems.append(
                    f"unit {unit.unit_id!r}: invalid description_method "
                    f"{unit.description_method!r}"
                )
            if (
                unit.parts_unknown_reason is not None
                and unit.parts_unknown_reason not in PARTS_UNKNOWN_REASONS
            ):
                problems.append(
                    f"unit {unit.unit_id!r}: invalid parts_unknown_reason "
                    f"{unit.parts_unknown_reason!r}"
                )
            if (
                unit.learning_goal_id is not None
                and unit.learning_goal_id not in outcome_ids
            ):
                problems.append(
                    f"unit {unit.unit_id!r}: dangling learning_goal_id "
                    f"{unit.learning_goal_id!r}"
                )
            if unit.review_state == "reviewed" and unit.visual_role != "decorative":
                if not (unit.what_it_shows or "").strip():
                    problems.append(
                        f"unit {unit.unit_id!r}: reviewed non-decorative visual "
                        "requires what_it_shows"
                    )
                if not unit.part_ids and not unit.parts_unknown_reason:
                    problems.append(
                        f"unit {unit.unit_id!r}: reviewed visual requires part_ids "
                        "or parts_unknown_reason"
                    )
            for use in unit.uses:
                if not str(use.get("source_id", "")).strip():
                    problems.append(
                        f"unit {unit.unit_id!r}: use missing source_id"
                    )
                if not str(use.get("surrounding_description", "")).strip():
                    problems.append(
                        f"unit {unit.unit_id!r}: use missing surrounding_description"
                    )

    for session in sessions:
        if not session.session_arc:
            problems.append(
                f"session {session.session_id!r}: schema 1.4 requires session_arc"
            )
            continue
        for entry in session.session_arc:
            unit_id = str(entry.get("unit_id", ""))
            role = str(entry.get("sequence_role", ""))
            unit = unit_by_id.get(unit_id)
            if unit is None:
                problems.append(
                    f"session {session.session_id!r}: session_arc dangling unit "
                    f"{unit_id!r}"
                )
                continue
            if unit.session_id != session.session_id:
                problems.append(
                    f"session {session.session_id!r}: session_arc unit {unit_id!r} "
                    "does not belong to the session"
                )
            intent = unit.pedagogical_intent
            if intent is not None and role and intent.sequence_role != role:
                problems.append(
                    f"session {session.session_id!r}: session_arc role {role!r} "
                    f"does not match unit role {intent.sequence_role!r}"
                )

    for edge in topic_alignment:
        label = (
            f"topic alignment {edge.activity_unit_id!r}"
            f"->{edge.build_step_unit_id!r}"
        )
        activity = unit_by_id.get(edge.activity_unit_id)
        build_step = unit_by_id.get(edge.build_step_unit_id)
        if activity is None:
            problems.append(f"{label}: dangling activity")
        elif activity.unit_type != "activity":
            problems.append(f"{label}: activity must have unit_type activity")
        if build_step is None:
            problems.append(f"{label}: dangling build step")
        elif build_step.unit_type != "build_step":
            problems.append(f"{label}: build step must have unit_type build_step")
        if not edge.evidence:
            problems.append(f"{label}: missing evidence")
        if not 0.0 <= edge.confidence <= 1.0:
            problems.append(f"{label}: confidence must be between 0 and 1")
        if edge.review_state not in REVIEW_STATES:
            problems.append(f"{label}: invalid review_state {edge.review_state!r}")

    return problems


def load_content_ontology(path: Path) -> ContentOntology:
    """Parse and validate a content ontology JSON document into a graph."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ContentOntologyError("Content ontology must contain a JSON object.")

    problems: list[str] = []
    schema_version = str(raw.get("schema_version", ""))
    if not schema_version.strip():
        problems.append("missing schema_version")
    supports_1_2 = _supports_1_2(schema_version)
    supports_1_4 = _supports_1_4(schema_version)

    sources = tuple(
        Source(
            source_id=str(item.get("source_id", "")),
            kind=str(item.get("kind", "")),
            authority_role=str(item.get("authority_role", "")),
            label=str(item.get("label", "")),
            source_hash=str(item.get("source_hash", "")),
            rights_status=str(item.get("rights_status", "")),
            approval_state=str(item.get("approval_state", "")),
            audience=_audience_value(item.get("audience")),
            source_type=str(item.get("source_type", "local_file")),
            snapshot_id=(
                str(item["snapshot_id"])
                if item.get("snapshot_id") is not None
                else None
            ),
            rights_basis=str(item.get("rights_basis", "unknown")),
            license_id=(
                str(item["license_id"])
                if item.get("license_id") is not None
                else None
            ),
            attribution=(
                str(item["attribution"])
                if item.get("attribution") is not None
                else None
            ),
            redistribution=str(item.get("redistribution", "unknown")),
            adaptation=str(item.get("adaptation", "unknown")),
            storage=(
                str(item["storage"])
                if item.get("storage") is not None
                else None
            ),
        )
        for item in _as_list(raw.get("sources"))
        if isinstance(item, dict)
    )
    sessions = tuple(
        Session(
            session_id=str(item.get("session_id", "")),
            number=int(item.get("number", 0)),
            title=str(item.get("title", "")),
            outcome_ids=tuple(str(o) for o in _as_list(item.get("outcome_ids"))),
            session_arc=tuple(
                _as_dict(entry)
                for entry in _as_list(item.get("session_arc"))
                if isinstance(entry, dict)
            ),
        )
        for item in _as_list(raw.get("sessions"))
        if isinstance(item, dict)
    )
    outcomes = tuple(
        Outcome(
            outcome_id=str(item.get("outcome_id", "")),
            text=str(item.get("text", "")),
            source_id=str(item.get("source_id", "")),
            review_state=str(item.get("review_state", "")),
            locator=_as_dict(item.get("locator")),
        )
        for item in _as_list(raw.get("outcomes"))
        if isinstance(item, dict)
    )
    governance = tuple(
        GovernanceMapping(
            principle=str(item.get("principle", "")),
            concern=str(item.get("concern", "")),
            safeguard=str(item.get("safeguard", "")),
            owner=str(item.get("owner", "")),
            review_state=str(item.get("review_state", "")),
        )
        for item in _as_list(raw.get("governance"))
        if isinstance(item, dict)
    )
    units = _load_units(raw.get("units"))
    facilitation = _load_facilitation(raw.get("facilitation"))
    visual_context_links = _load_visual_context_links(raw.get("visual_context_links"))
    topic_alignment = _load_topic_alignment(raw.get("topic_alignment"))
    supplemental_registry_refs = _load_supplemental_registry_refs(
        raw.get("supplemental_registry_refs")
    )
    registry_ref_fields = frozenset(
        {
            "registry_id",
            "schema_version",
            "semantic_units_annotation_id",
            "semantic_units_schema_version",
            "page_annotations_id",
            "page_annotations_schema_version",
            "coverage_id",
            "coverage_schema_version",
            "source_family_ids",
            "snapshot_ids",
        }
    )
    registry_ref_versions = (
        "schema_version",
        "semantic_units_schema_version",
        "page_annotations_schema_version",
        "coverage_schema_version",
    )
    raw_registry_refs = raw.get("supplemental_registry_refs", [])
    if not isinstance(raw_registry_refs, list):
        problems.append("supplemental_registry_refs must be an array")
    else:
        for index, raw_ref in enumerate(raw_registry_refs):
            if not isinstance(raw_ref, dict):
                problems.append(
                    f"supplemental registry reference {index}: must be an object"
                )
                continue
            ref_label = str(raw_ref.get("registry_id", index))
            unknown_fields = set(raw_ref) - registry_ref_fields
            if unknown_fields:
                problems.append(
                    f"supplemental registry {ref_label!r}: unknown fields "
                    f"{sorted(unknown_fields)}"
                )
            for version_field in registry_ref_versions:
                version = raw_ref.get(version_field)
                if not isinstance(version, str) or re.fullmatch(
                    r"\d+\.\d+", version
                ) is None:
                    problems.append(
                        f"supplemental registry {ref_label!r}: invalid "
                        f"{version_field} {version!r}"
                    )
            for ids_field in ("source_family_ids", "snapshot_ids"):
                ids = raw_ref.get(ids_field)
                if not isinstance(ids, list):
                    problems.append(
                        f"supplemental registry {ref_label!r}: "
                        f"{ids_field} must be an array"
                    )
                elif any(
                    not isinstance(value, str) or not value.strip()
                    for value in ids
                ):
                    problems.append(
                        f"supplemental registry {ref_label!r}: "
                        f"{ids_field} must contain non-empty strings"
                    )
    coverage = tuple(
        CoverageEntry(
            source_kind=str(item.get("source_kind", "")),
            status=str(item.get("status", "")),
            reason=str(item.get("reason", "")),
            unit_ids=tuple(str(u) for u in _as_list(item.get("unit_ids"))),
        )
        for item in _as_list(raw.get("coverage"))
        if isinstance(item, dict)
    )

    source_ids = [source.source_id for source in sources]
    outcome_ids = {outcome.outcome_id for outcome in outcomes}
    unit_ids = [unit.unit_id for unit in units]
    units_by_id = {unit.unit_id: unit for unit in units}

    if supplemental_registry_refs and not _supports_1_3(schema_version):
        problems.append("supplemental_registry_refs require ontology 1.3")
    _append_duplicate_problems(
        problems,
        "supplemental registry_id",
        [reference.registry_id for reference in supplemental_registry_refs],
    )
    for reference in supplemental_registry_refs:
        label = f"supplemental registry {reference.registry_id!r}"
        for field in (
            "registry_id",
            "schema_version",
            "semantic_units_annotation_id",
            "semantic_units_schema_version",
            "page_annotations_id",
            "page_annotations_schema_version",
            "coverage_id",
            "coverage_schema_version",
        ):
            if not getattr(reference, field).strip():
                problems.append(f"{label}: missing {field}")
        if not reference.source_family_ids:
            problems.append(f"{label}: source_family_ids must not be empty")
        if not reference.snapshot_ids:
            problems.append(f"{label}: snapshot_ids must not be empty")
        if any(not value.strip() for value in reference.source_family_ids):
            problems.append(f"{label}: source_family_ids contains an empty ID")
        if any(not value.strip() for value in reference.snapshot_ids):
            problems.append(f"{label}: snapshot_ids contains an empty ID")
        _append_duplicate_problems(
            problems,
            f"{reference.registry_id} source_family_id",
            list(reference.source_family_ids),
        )
        _append_duplicate_problems(
            problems,
            f"{reference.registry_id} snapshot_id",
            list(reference.snapshot_ids),
        )

    _append_duplicate_problems(problems, "source_id", source_ids)
    _append_duplicate_problems(problems, "unit_id", unit_ids)
    _append_duplicate_problems(problems, "outcome_id", [o.outcome_id for o in outcomes])
    _append_duplicate_problems(problems, "session_id", [s.session_id for s in sessions])
    for unit_id in unit_ids:
        if not unit_id:
            problems.append("unit: missing or empty unit_id")
    source_id_set = set(source_ids)

    for source in sources:
        if not source.source_id.strip():
            problems.append("source: missing or empty source_id")
        if not source.source_hash.strip():
            problems.append(
                f"source {source.source_id!r}: missing content hash"
            )
        if source.kind not in SOURCE_KINDS:
            problems.append(f"source {source.source_id!r}: invalid kind {source.kind!r}")
        if source.kind == "supplemental" and not supports_1_2:
            problems.append(
                f"source {source.source_id!r}: supplemental kind requires "
                "ontology 1.2"
            )
        if source.authority_role not in AUTHORITY_ROLES:
            problems.append(
                f"source {source.source_id!r}: invalid authority_role "
                f"{source.authority_role!r}"
            )
        if source.audience != UNKNOWN_AUDIENCE and source.audience not in AUDIENCES:
            problems.append(
                f"source {source.source_id!r}: invalid audience {source.audience!r}"
            )
        if source.audience == "caregiver" and not supports_1_2:
            problems.append(
                f"source {source.source_id!r}: caregiver audience requires "
                "ontology 1.2"
            )
        if source.source_type not in SOURCE_TYPES:
            problems.append(
                f"source {source.source_id!r}: invalid source_type "
                f"{source.source_type!r}"
            )
        if source.rights_basis not in RIGHTS_BASES:
            problems.append(
                f"source {source.source_id!r}: invalid rights_basis "
                f"{source.rights_basis!r}"
            )
        if source.redistribution not in REDISTRIBUTION_STATES:
            problems.append(
                f"source {source.source_id!r}: invalid redistribution "
                f"{source.redistribution!r}"
            )
        if source.adaptation not in ADAPTATION_STATES:
            problems.append(
                f"source {source.source_id!r}: invalid adaptation "
                f"{source.adaptation!r}"
            )
        if source.storage is not None and source.storage not in STORAGE_MODES:
            problems.append(
                f"source {source.source_id!r}: invalid storage "
                f"{source.storage!r}"
            )

    for unit in units:
        if unit.unit_type not in UNIT_TYPES:
            problems.append(
                f"unit {unit.unit_id!r}: invalid unit_type {unit.unit_type!r}"
            )
        if unit.audience != UNKNOWN_AUDIENCE and unit.audience not in AUDIENCES:
            problems.append(
                f"unit {unit.unit_id!r}: invalid audience {unit.audience!r}"
            )
        if unit.audience == "caregiver" and not supports_1_2:
            problems.append(
                f"unit {unit.unit_id!r}: caregiver audience requires "
                "ontology 1.2"
            )
        problems.extend(
            _locator_problems(unit.unit_id, unit.unit_type, unit.locator)
        )
        if unit.source_id and unit.source_id not in source_id_set:
            problems.append(
                f"unit {unit.unit_id!r}: dangling source reference {unit.source_id!r}"
            )
        if unit.parent_id is not None and unit.parent_id not in set(unit_ids):
            problems.append(
                f"unit {unit.unit_id!r}: dangling parent reference {unit.parent_id!r}"
            )
        parent = units_by_id.get(unit.parent_id) if unit.parent_id is not None else None
        if unit.unit_type == "region" and parent is not None:
            if parent.unit_type not in {"slide", "page"}:
                problems.append(
                    f"unit {unit.unit_id!r}: region parent must be a slide or page"
                )
            if parent.unit_type == "slide" and unit.locator.get(
                "slide"
            ) != parent.locator.get("slide"):
                problems.append(
                    f"unit {unit.unit_id!r}: region locator must match parent slide"
                )
            if parent.unit_type == "page" and unit.locator.get(
                "page"
            ) != parent.locator.get("page"):
                problems.append(
                    f"unit {unit.unit_id!r}: region locator must match parent page"
                )
        if unit.unit_type == "diagram" and parent is not None:
            if parent.unit_type not in {"region", "build_step", "slide"}:
                problems.append(
                    f"unit {unit.unit_id!r}: diagram parent must be a region, "
                    "build step, or slide"
                )
            if parent.unit_type in {"region", "slide"}:
                for key in ("slide", "page"):
                    if (
                        parent.locator.get(key) is not None
                        and unit.locator.get(key) != parent.locator.get(key)
                    ):
                        problems.append(
                            f"unit {unit.unit_id!r}: diagram locator must match "
                            f"parent {key}"
                        )
        intent = unit.pedagogical_intent
        if unit.unit_type == "slide" and (intent is None or not intent.primary):
            problems.append(f"unit {unit.unit_id!r}: slide missing primary intent")
        if intent is not None:
            for outcome_id in intent.outcome_ids:
                if outcome_id not in outcome_ids:
                    problems.append(
                        f"unit {unit.unit_id!r}: dangling outcome reference "
                        f"{outcome_id!r}"
                    )
    for session in sessions:
        for outcome_id in session.outcome_ids:
            if outcome_id not in outcome_ids:
                problems.append(
                    f"session {session.session_id!r}: dangling outcome reference "
                    f"{outcome_id!r}"
                )

    _append_duplicate_problems(
        problems,
        "visual context link",
        [
            f"{link.visual_unit_id}->{link.build_step_id}"
            for link in visual_context_links
        ],
    )
    for link in visual_context_links:
        label = f"visual context link {link.visual_unit_id!r}->{link.build_step_id!r}"
        visual_unit = units_by_id.get(link.visual_unit_id)
        if visual_unit is None:
            problems.append(
                f"{label}: dangling visual_unit_id {link.visual_unit_id!r}"
            )
        elif visual_unit.unit_type not in VISUAL_UNIT_TYPES:
            problems.append(
                f"{label}: visual unit must be one of {sorted(VISUAL_UNIT_TYPES)}"
            )
        build_step = units_by_id.get(link.build_step_id)
        if build_step is None:
            problems.append(
                f"{label}: dangling build_step_id {link.build_step_id!r}"
            )
        elif build_step.unit_type != "build_step":
            problems.append(f"{label}: build step unit must have unit_type 'build_step'")
        if not link.visual_locator:
            problems.append(f"{label}: missing visual locator")
        if not link.build_locator:
            problems.append(f"{label}: missing build locator")
        if link.context_kind not in VISUAL_CONTEXT_KINDS:
            problems.append(f"{label}: invalid context_kind {link.context_kind!r}")
        if link.review_state not in REVIEW_STATES:
            problems.append(
                f"{label}: invalid review_state {link.review_state!r}"
            )
        problems.extend(_evidence_problems(label, link.evidence))

    for outcome in outcomes:
        if outcome.source_id not in source_id_set:
            problems.append(
                f"outcome {outcome.outcome_id!r}: dangling source reference "
                f"{outcome.source_id!r}"
            )
        if outcome.review_state not in REVIEW_STATES:
            problems.append(
                f"outcome {outcome.outcome_id!r}: invalid review_state "
                f"{outcome.review_state!r}"
            )
    for unit in units:
        intent = unit.pedagogical_intent
        if intent is not None:
            if intent.primary not in PEDAGOGICAL_INTENTS:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid primary pedagogical intent "
                    f"{intent.primary!r}"
                )
            for secondary in intent.secondary:
                if secondary not in PEDAGOGICAL_INTENTS:
                    problems.append(
                        f"unit {unit.unit_id!r}: invalid secondary pedagogical intent "
                        f"{secondary!r}"
                    )
        for assistant_intent in unit.assistant_intents:
            if assistant_intent not in ASSISTANT_INTENTS:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid assistant intent "
                    f"{assistant_intent!r}"
                )
        for move in unit.facilitation_moves:
            if move not in FACILITATION_MOVES:
                problems.append(
                    f"unit {unit.unit_id!r}: invalid facilitation move {move!r}"
                )
        if unit.review_state is not None and unit.review_state not in REVIEW_STATES:
            problems.append(
                f"unit {unit.unit_id!r}: invalid review_state {unit.review_state!r}"
            )
        if unit.approval_state not in APPROVAL_STATES:
            problems.append(
                f"unit {unit.unit_id!r}: invalid approval_state "
                f"{unit.approval_state!r}"
            )
        problems.extend(
            f"unit {unit.unit_id!r}: {problem}"
            for problem in _enum_list_problems(
                "source_use", list(unit.source_use), SOURCE_USES
            )
        )
        problems.extend(
            f"unit {unit.unit_id!r}: {problem}"
            for problem in _enum_list_problems(
                "delivery_lane", list(unit.delivery_lane), DELIVERY_LANES
            )
        )
        if unit.material_profile is not None:
            problems.extend(
                _material_profile_problems(
                    unit.unit_id, unit.material_profile
                )
            )
        if unit.time_profile is not None:
            problems.extend(
                _time_profile_problems(unit.unit_id, unit.time_profile)
            )
        if unit.safety_profile is not None:
            problems.extend(
                _safety_profile_problems(unit.unit_id, unit.safety_profile)
            )
        if unit.game_profile is not None:
            problems.extend(
                _game_profile_problems(unit.unit_id, unit.game_profile)
            )
        if unit.adaptation_profile is not None:
            problems.extend(
                _adaptation_profile_problems(
                    unit.unit_id, unit.adaptation_profile
                )
            )
        if unit.unit_type in REGION_UNIT_TYPES and unit.parent_id is None:
            problems.append(f"unit {unit.unit_id!r}: {unit.unit_type} without parent")
        if unit.unit_type in REGION_UNIT_TYPES:
            if unit.visual_role is None:
                problems.append(
                    f"unit {unit.unit_id!r}: {unit.unit_type} missing visual_role"
                )
            if unit.bounds is None:
                problems.append(f"unit {unit.unit_id!r}: visual region missing bounds")
            if not (
                _is_number(unit.locator.get("slide"))
                or _is_number(unit.locator.get("page"))
            ):
                problems.append(
                    f"unit {unit.unit_id!r}: visual locator missing slide or page"
                )
            parent = (
                units_by_id.get(unit.parent_id)
                if unit.parent_id is not None
                else None
            )
            build_visual = (
                unit.unit_type == "diagram"
                and parent is not None
                and parent.unit_type in {"build_step", "slide"}
            )
            locator_fields = ("chunk_id", "bbox")
            if not build_visual:
                locator_fields = ("shape_name", *locator_fields)
            for locator_field in locator_fields:
                if locator_field not in unit.locator:
                    problems.append(
                        f"unit {unit.unit_id!r}: visual locator missing {locator_field}"
                    )
            source_bbox = unit.locator.get("bbox")
            if isinstance(source_bbox, dict):
                problems.extend(_bounds_problems(unit.unit_id, source_bbox))
        if unit.visual_role is not None and unit.visual_role not in VISUAL_ROLES:
            problems.append(
                f"unit {unit.unit_id!r}: invalid visual_role {unit.visual_role!r}"
            )
        if unit.unit_type in REGION_UNIT_TYPES:
            if unit.visual_role == "decorative":
                if unit.visual_message is not None:
                    problems.append(
                        f"unit {unit.unit_id!r}: decorative region must not carry a message"
                    )
                if unit.pedagogical_intent is not None:
                    problems.append(
                        f"unit {unit.unit_id!r}: decorative region must not carry an intent"
                    )
            elif unit.visual_role is not None:
                if not unit.visual_message or not unit.visual_message.strip():
                    problems.append(
                        f"unit {unit.unit_id!r}: meaningful visual missing message"
                    )
                if unit.pedagogical_intent is None:
                    problems.append(
                        f"unit {unit.unit_id!r}: meaningful visual missing outcome links"
                    )
                elif unit.pedagogical_intent.no_direct_outcome:
                    if unit.pedagogical_intent.outcome_ids:
                        problems.append(
                            f"unit {unit.unit_id!r}: no-direct-outcome visual "
                            "must not list outcome links"
                        )
                    if not (
                        unit.pedagogical_intent.no_direct_outcome_rationale or ""
                    ).strip():
                        problems.append(
                            f"unit {unit.unit_id!r}: no-direct-outcome visual "
                            "requires rationale"
                        )
                elif not unit.pedagogical_intent.outcome_ids:
                    problems.append(
                        f"unit {unit.unit_id!r}: meaningful visual needs an outcome link"
                    )
        if unit.bounds is not None:
            problems.extend(_bounds_problems(unit.unit_id, unit.bounds))
        for field in ("source_stated_seconds", "estimate_seconds"):
            value = unit.timing.get(field)
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                problems.append(f"unit {unit.unit_id!r}: invalid timing {field}")
    for mapping in governance:
        if mapping.principle not in GOVERNANCE_PRINCIPLES:
            problems.append(f"governance: unselected principle {mapping.principle!r}")
        for field in ("concern", "safeguard", "owner"):
            if not getattr(mapping, field).strip():
                problems.append(f"governance {mapping.principle!r}: missing {field}")
        if mapping.review_state not in REVIEW_STATES:
            problems.append(
                f"governance {mapping.principle!r}: invalid review_state "
                f"{mapping.review_state!r}"
            )

    if facilitation is not None:
        if facilitation.stance not in FACILITATION_STANCES:
            problems.append(f"facilitation: invalid stance {facilitation.stance!r}")
        for move in facilitation.moves:
            if move not in FACILITATION_MOVES:
                problems.append(f"facilitation: invalid move {move!r}")
        for behavior in facilitation.avoid:
            if behavior not in FACILITATION_AVOID:
                problems.append(f"facilitation: invalid avoid behavior {behavior!r}")
        if not facilitation.evidence:
            problems.append("facilitation: missing evidence")
        if facilitation.review_state not in REVIEW_STATES:
            problems.append(
                f"facilitation: invalid review_state {facilitation.review_state!r}"
            )

    _append_duplicate_problems(
        problems, "coverage source_kind", [entry.source_kind for entry in coverage]
    )
    for entry in coverage:
        if entry.source_kind not in SOURCE_KINDS:
            problems.append(f"coverage: invalid source_kind {entry.source_kind!r}")
        if entry.status not in COVERAGE_STATUSES:
            problems.append(
                f"coverage {entry.source_kind!r}: invalid status {entry.status!r}"
            )
        if not entry.reason.strip():
            problems.append(f"coverage {entry.source_kind!r}: missing reason")
        for unit_reference in entry.unit_ids:
            if unit_reference not in set(unit_ids):
                problems.append(
                    f"coverage {entry.source_kind!r}: dangling unit reference "
                    f"{unit_reference!r}"
                )

    if supports_1_4:
        problems.extend(
            _schema_1_4_problems(
                units=units,
                sessions=sessions,
                outcomes=outcomes,
                topic_alignment=topic_alignment,
            )
        )

    if problems:
        raise ContentOntologyError("; ".join(problems))

    return ContentOntology(
        schema_version=str(raw.get("schema_version", "")),
        program_purpose=str(raw.get("program_purpose", "")),
        sources=sources,
        sessions=sessions,
        outcomes=outcomes,
        units=units,
        governance=governance,
        facilitation=facilitation,
        coverage=coverage,
        visual_context_links=visual_context_links,
        supplemental_registry_refs=supplemental_registry_refs,
        topic_alignment=topic_alignment,
    )


def _is_supplemental(source: Source | None) -> bool:
    return bool(
        source is not None
        and (source.kind == "supplemental" or source.authority_role == "supplemental")
    )


def _record_eligibility(
    *,
    consumer: str,
    source: Source | None,
    audience: str,
    review_state: str,
    claim_type: str | None,
) -> tuple[str, str] | None:
    """Return ``(reason_code, reason)`` when a record is ineligible."""
    if source is None:
        return ("source_not_approved", "source record is missing")
    if source.approval_state not in APPROVED_SOURCE_STATES:
        return (
            "source_not_approved",
            f"source {source.source_id!r} approval_state is "
            f"{source.approval_state!r}",
        )
    if consumer == "child_game_suggestion":
        if audience == UNKNOWN_AUDIENCE:
            return (
                "audience_unknown",
                "unknown audience is not eligible for child-facing use",
            )
        if audience not in CHILD_FACING_AUDIENCES:
            return (
                "audience_disallowed",
                f"audience {audience!r} is not eligible for child-facing use",
            )
    if review_state not in APPROVED_REVIEW_STATES:
        return (
            "claim_not_approved",
            f"review_state {review_state!r} is not approved",
        )
    if claim_type is not None:
        if claim_type == "derived":
            if review_state != "reviewed":
                return (
                    "claim_not_approved",
                    "derived claim requires reviewed inputs",
                )
        elif claim_type not in CHILD_FACING_CLAIM_TYPES:
            return (
                "claim_not_approved",
                f"claim_type {claim_type!r} is not approved",
            )
    return None


def _evidence_source_id(value: JsonObject) -> str:
    for key in EVIDENCE_SOURCE_KEYS:
        if value.get(key):
            return str(value[key])
    return ""


COURSE_AUDIENCES = frozenset({"coach", "learner", "mixed"})
COURSE_SOURCE_USES = frozenset(
    {
        "curriculum_subject",
        "coach_practice",
        "optional_learner_activity",
        "game_inspiration",
    }
)
COURSE_LANES = frozenset({"course", "coach_challenge", "game_design"})
FAMILY_SOURCE_USES = frozenset({"family_engagement"})
FAMILY_LANES = frozenset({"family"})


def _consumer_suppression(consumer: str, unit: AnnotatedSourceUnit) -> tuple[str, str] | None:
    controlled = unit.audience.controlled_value
    if consumer == "course_authoring":
        if controlled is None:
            return (
                "audience_unknown",
                "course authoring requires a reviewed audience value",
            )
        if controlled not in COURSE_AUDIENCES:
            return (
                "audience_disallowed",
                f"audience {controlled!r} is not eligible for course authoring",
            )
        if not set(unit.source_use) & COURSE_SOURCE_USES:
            return (
                "source_use_not_allowed",
                f"source_use {unit.source_use!r} is not eligible for course authoring",
            )
        if not set(unit.delivery_lane) & COURSE_LANES:
            return (
                "lane_not_eligible",
                f"delivery_lane {unit.delivery_lane!r} is not eligible for course authoring",
            )
    elif consumer == "family_engagement":
        if controlled is None:
            return (
                "audience_unknown",
                "family engagement requires controlled_value=caregiver",
            )
        if controlled != "caregiver":
            return (
                "audience_disallowed",
                f"audience {controlled!r} is not eligible for family engagement",
            )
        if not set(unit.source_use) & FAMILY_SOURCE_USES:
            return (
                "source_use_not_allowed",
                f"source_use {unit.source_use!r} is not eligible for family engagement",
            )
        if not set(unit.delivery_lane) & FAMILY_LANES:
            return (
                "lane_not_eligible",
                f"delivery_lane {unit.delivery_lane!r} is not eligible for family engagement",
            )
    return None


def _material_safety_suppression(
    consumer: str, unit: AnnotatedSourceUnit
) -> tuple[str, str] | None:
    profile = unit.material_profile or {}
    if not profile:
        return (
            "material_not_inventory",
            "unit has no material profile",
        )
    material_classes = set(profile.get("material_class") or ())
    if consumer == "family_engagement" and "dangerous_tool" in material_classes:
        return (
            "material_not_inventory",
            "dangerous tools are not eligible for family engagement",
        )
    safety = unit.safety_profile or {}
    hazards = safety.get("hazards") or ()
    if (hazards or "dangerous_tool" in material_classes) and safety.get(
        "review_state"
    ) != "reviewed":
        return (
            "safety_not_reviewed",
            "unit has hazards but no reviewed safety profile",
        )
    if consumer == "family_engagement":
        game = unit.game_profile or {}
        if game.get("scoring_policy") == "source_scored_reference_only":
            return (
                "scoring_not_allowed",
                "source-scored games are not eligible for family engagement",
            )
    return None


def _semantic_audience(unit: AnnotatedSourceUnit) -> str:
    return unit.audience.controlled_value or unit.audience.inferred_audience or UNKNOWN_AUDIENCE


def _semantic_record(
    unit: AnnotatedSourceUnit,
    family: SourceFamily,
    *,
    alignment_status: str,
    crosswalk_ids: tuple[str, ...] = (),
    session_ids: tuple[str, ...] = (),
) -> EligibleRecord:
    return EligibleRecord(
        record_id=unit.unit_id,
        record_type="semantic_unit",
        source_id=unit.source_id,
        authority_role=family.authority_role,
        locator={
            "source_locator": unit.source_locator,
            "snapshot_id": unit.snapshot_id,
        },
        audience=_semantic_audience(unit),
        review_state=unit.review_state,
        claim_type=None,
        context_kind=None,
        session_ids=session_ids,
        provenance={
            "unit_id": unit.unit_id,
            "unit_type": unit.unit_type,
            "title": unit.title,
            "snapshot_id": unit.snapshot_id,
            "source_use": list(unit.source_use),
            "delivery_lane": list(unit.delivery_lane),
            "alignment_status": alignment_status,
            "crosswalk_ids": list(crosswalk_ids),
            "rights_basis": family.rights_basis,
            "license_id": family.license_id,
            "attribution": family.attribution,
            "material_profile": unit.material_profile,
            "safety_profile": unit.safety_profile,
            "game_profile": unit.game_profile,
        },
        source_kind=family.source_kind,
        supplemental=True,
        unit_type=unit.unit_type,
        title=unit.title,
        snapshot_id=unit.snapshot_id,
        source_use=unit.source_use,
        delivery_lane=unit.delivery_lane,
        alignment_status=alignment_status,
        crosswalk_ids=crosswalk_ids,
    )


def _append_semantic_units(
    *,
    consumer: str,
    semantic_units: CoachArchiveAnnotationBatch,
    source_register: SourceRegister,
    crosswalks: CrosswalkRegister | None,
    requested_sources: set[str] | None,
    eligible: list[EligibleRecord],
    excluded: list[ExcludedRecord],
) -> None:
    if (
        crosswalks is not None
        and crosswalks.semantic_units_annotation_id != semantic_units.annotation_id
    ):
        raise ValueError("crosswalk register does not belong to these semantic units")
    families = {family.source_id: family for family in source_register.source_families}
    snapshots = {snapshot.snapshot_id: snapshot for snapshot in source_register.snapshots}
    for unit in semantic_units.units:
        if requested_sources is not None and unit.source_id not in requested_sources:
            continue
        family = families.get(unit.source_id)
        if family is None:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="source_not_approved",
                    reason=f"source family {unit.source_id!r} is not registered",
                    source_id=unit.source_id,
                )
            )
            continue
        snapshot = snapshots.get(unit.snapshot_id or "")
        if snapshot is None:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="snapshot_unavailable",
                    reason=f"snapshot {unit.snapshot_id!r} is not registered",
                    source_id=unit.source_id,
                )
            )
            continue
        if consumer == "child_game_suggestion":
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="lane_not_eligible",
                    reason="complementary source units are not T-041 inventory",
                    source_id=unit.source_id,
                )
            )
            continue
        if snapshot.approval_state != "approved" or snapshot.review_state != "reviewed":
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="snapshot_unavailable",
                    reason=(
                        f"snapshot {snapshot.snapshot_id!r} is "
                        f"{snapshot.approval_state!r}/{snapshot.review_state!r}"
                    ),
                    source_id=unit.source_id,
                )
            )
            continue
        if family.approval_state != "approved":
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="approval_missing",
                    reason=(f"source family approval_state is {family.approval_state!r}"),
                    source_id=unit.source_id,
                )
            )
            continue
        if family.rights_state != "approved":
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="rights_not_cleared",
                    reason=(f"source family rights_state is {family.rights_state!r}"),
                    source_id=unit.source_id,
                )
            )
            continue
        if unit.approval_state != "approved":
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="approval_missing",
                    reason=f"unit approval_state is {unit.approval_state!r}",
                    source_id=unit.source_id,
                )
            )
            continue
        if unit.review_state not in APPROVED_REVIEW_STATES:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code="claim_not_approved",
                    reason=f"unit review_state is {unit.review_state!r}",
                    source_id=unit.source_id,
                )
            )
            continue
        suppression = _consumer_suppression(consumer, unit)
        if suppression is not None:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code=suppression[0],
                    reason=suppression[1],
                    source_id=unit.source_id,
                )
            )
            continue
        suppression = _material_safety_suppression(consumer, unit)
        if suppression is not None:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="semantic_unit",
                    reason_code=suppression[0],
                    reason=suppression[1],
                    source_id=unit.source_id,
                )
            )
            continue
        alignment_status = "supplemental"
        crosswalk_ids: tuple[str, ...] = ()
        session_ids: tuple[str, ...] = ()
        if consumer == "course_authoring" and crosswalks is not None:
            unit_crosswalks = [
                crosswalk
                for crosswalk in crosswalks.crosswalks
                if crosswalk.unit_id == unit.unit_id
            ]
            approved_crosswalks = [
                crosswalk
                for crosswalk in unit_crosswalks
                if crosswalk.approval_state == "approved" and crosswalk.review_state == "reviewed"
            ]
            if unit_crosswalks and not approved_crosswalks:
                excluded.append(
                    ExcludedRecord(
                        record_id=unit.unit_id,
                        record_type="semantic_unit",
                        reason_code="crosswalk_not_approved",
                        reason="unit has crosswalks but none is approved",
                        source_id=unit.source_id,
                    )
                )
                continue
            if approved_crosswalks:
                alignment_status = "crosswalk_approved"
                crosswalk_ids = tuple(
                    sorted(crosswalk.crosswalk_id for crosswalk in approved_crosswalks)
                )
                session_ids = tuple(
                    sorted(
                        {
                            crosswalk.session_id
                            for crosswalk in approved_crosswalks
                            if crosswalk.session_id
                        }
                    )
                )
        eligible.append(
            _semantic_record(
                unit,
                family,
                alignment_status=alignment_status,
                crosswalk_ids=crosswalk_ids,
                session_ids=session_ids,
            )
        )


def release_content_batch(
    ontology: ContentOntology,
    *,
    consumer: str,
    source_ids: Sequence[str] | None = None,
    vocabulary: VocabularyRegistry | None = None,
    semantic_units: CoachArchiveAnnotationBatch | None = None,
    source_register: SourceRegister | None = None,
    crosswalks: CrosswalkRegister | None = None,
) -> ContentBatch:
    """Release the eligible records of a source batch for one consumer use."""
    if consumer not in CONSUMER_USES:
        raise ValueError(
            f"Unsupported consumer {consumer!r}; expected one of "
            f"{sorted(CONSUMER_USES)}."
        )
    sources_by_id = {source.source_id: source for source in ontology.sources}
    requested = (
        tuple(dict.fromkeys(str(source_id) for source_id in source_ids))
        if source_ids is not None
        else tuple(sources_by_id)
    )
    batch_sources = set(requested)

    eligible: list[EligibleRecord] = []
    excluded: list[ExcludedRecord] = []

    for unit in ontology.units:
        if source_ids is not None and unit.source_id not in batch_sources:
            continue
        source = sources_by_id.get(unit.source_id)
        audience = ontology.effective_audience(unit.unit_id)
        review_state = unit.review_state or "unknown"
        suppression = _record_eligibility(
            consumer=consumer,
            source=source,
            audience=audience,
            review_state=review_state,
            claim_type=None,
        )
        if suppression is not None:
            excluded.append(
                ExcludedRecord(
                    record_id=unit.unit_id,
                    record_type="content_unit",
                    reason_code=suppression[0],
                    reason=suppression[1],
                )
            )
            continue
        eligible.append(
            EligibleRecord(
                record_id=unit.unit_id,
                record_type="content_unit",
                source_id=unit.source_id,
                authority_role=source.authority_role if source is not None else "",
                locator=dict(unit.locator),
                audience=audience,
                review_state=review_state,
                claim_type=None,
                context_kind=None,
                session_ids=(),
                provenance={
                    "source_id": unit.source_id,
                    "locator": dict(unit.locator),
                },
                source_kind=source.kind if source is not None else "",
                supplemental=_is_supplemental(source),
            )
        )

    units_by_id = {unit.unit_id: unit for unit in ontology.units}
    for link in ontology.visual_context_links:
        visual_unit = units_by_id[link.visual_unit_id]
        build_unit = units_by_id[link.build_step_id]
        if (
            source_ids is not None
            and (
                visual_unit.source_id not in batch_sources
                or build_unit.source_id not in batch_sources
            )
        ):
            continue
        record_id = f"{link.visual_unit_id}->{link.build_step_id}"
        endpoint_suppression: tuple[str, str] | None = None
        for endpoint in (visual_unit, build_unit):
            endpoint_suppression = _record_eligibility(
                consumer=consumer,
                source=sources_by_id.get(endpoint.source_id),
                audience=ontology.effective_audience(endpoint.unit_id),
                review_state=endpoint.review_state or "unknown",
                claim_type=None,
            )
            if endpoint_suppression is not None:
                break
        if endpoint_suppression is not None:
            excluded.append(
                ExcludedRecord(
                    record_id=record_id,
                    record_type="visual_context_link",
                    reason_code="endpoint_not_eligible",
                    reason=endpoint_suppression[1],
                )
            )
            continue
        visual_source = sources_by_id.get(visual_unit.source_id)
        visual_audience = ontology.effective_audience(visual_unit.unit_id)
        link_suppression = _record_eligibility(
            consumer=consumer,
            source=visual_source,
            audience=visual_audience,
            review_state=link.review_state,
            claim_type=None,
        )
        if link_suppression is not None:
            excluded.append(
                ExcludedRecord(
                    record_id=record_id,
                    record_type="visual_context_link",
                    reason_code=link_suppression[0],
                    reason=link_suppression[1],
                )
            )
            continue
        eligible.append(
            EligibleRecord(
                record_id=record_id,
                record_type="visual_context_link",
                source_id=visual_unit.source_id,
                authority_role=(
                    visual_source.authority_role if visual_source is not None else ""
                ),
                locator=dict(link.visual_locator),
                audience=visual_audience,
                review_state=link.review_state,
                claim_type=None,
                context_kind=link.context_kind,
                session_ids=(),
                provenance={
                    "visual_unit_id": link.visual_unit_id,
                    "build_step_id": link.build_step_id,
                    "visual_locator": dict(link.visual_locator),
                    "build_locator": dict(link.build_locator),
                    "evidence": dict(link.evidence),
                },
                source_kind=(
                    visual_source.kind if visual_source is not None else ""
                ),
                supplemental=_is_supplemental(visual_source),
            )
        )

    if vocabulary is not None:
        eligible_occurrence_ids: set[str] = set()
        for occurrence in vocabulary.occurrences:
            provenance = dict(occurrence.provenance)
            source_id = _evidence_source_id(provenance)
            if source_id not in batch_sources:
                continue
            source = sources_by_id.get(source_id)
            audience = ontology.audience_for_source(source_id)
            suppression = _record_eligibility(
                consumer=consumer,
                source=source,
                audience=audience,
                review_state=occurrence.review_state,
                claim_type=None,
            )
            if suppression is not None:
                excluded.append(
                    ExcludedRecord(
                        record_id=occurrence.occurrence_id,
                        record_type="part_occurrence",
                        reason_code=suppression[0],
                        reason=suppression[1],
                    )
                )
                continue
            session_ids = (
                vocabulary.session_ids_for_step(occurrence.step)
                if occurrence.step is not None
                else ()
            )
            eligible.append(
                EligibleRecord(
                    record_id=occurrence.occurrence_id,
                    record_type="part_occurrence",
                    source_id=source_id,
                    authority_role=(
                        source.authority_role if source is not None else ""
                    ),
                    locator=provenance,
                    audience=audience,
                    review_state=occurrence.review_state,
                    claim_type=None,
                    context_kind=None,
                    session_ids=session_ids,
                    provenance=provenance,
                    source_kind=source.kind if source is not None else "",
                    supplemental=_is_supplemental(source),
                )
            )
            eligible_occurrence_ids.add(occurrence.occurrence_id)

        for claim in vocabulary.function_claims:
            evidence = dict(claim.evidence)
            source_id = _evidence_source_id(evidence)
            if source_id not in batch_sources:
                continue
            source = sources_by_id.get(source_id)
            audience = ontology.audience_for_source(source_id)
            suppression = _record_eligibility(
                consumer=consumer,
                source=source,
                audience=audience,
                review_state=claim.review_state,
                claim_type=claim.claim_type,
            )
            if suppression is not None:
                excluded.append(
                    ExcludedRecord(
                        record_id=claim.claim_id,
                        record_type="function_claim",
                        reason_code=suppression[0],
                        reason=suppression[1],
                    )
                )
                continue
            if claim.occurrence_id not in eligible_occurrence_ids:
                excluded.append(
                    ExcludedRecord(
                        record_id=claim.claim_id,
                        record_type="function_claim",
                        reason_code="occurrence_not_eligible",
                        reason=(
                            f"occurrence {claim.occurrence_id!r} is not "
                            "eligible for this consumer"
                        ),
                    )
                )
                continue
            session_ids = (
                vocabulary.session_ids_for_step(claim.step)
                if claim.step is not None
                else ()
            )
            eligible.append(
                EligibleRecord(
                    record_id=claim.claim_id,
                    record_type="function_claim",
                    source_id=source_id,
                    authority_role=(
                        source.authority_role if source is not None else ""
                    ),
                    locator=evidence,
                    audience=audience,
                    review_state=claim.review_state,
                    claim_type=claim.claim_type,
                    context_kind=None,
                    session_ids=session_ids,
                    provenance={
                        "occurrence_id": claim.occurrence_id,
                        "step": claim.step,
                        "evidence": evidence,
                    },
                    source_kind=source.kind if source is not None else "",
                    supplemental=_is_supplemental(source),
                )
            )

        for rationale in vocabulary.selection_rationales:
            evidence = dict(rationale.evidence)
            source_id = _evidence_source_id(evidence)
            if source_id not in batch_sources:
                continue
            source = sources_by_id.get(source_id)
            audience = ontology.audience_for_source(source_id)
            suppression = _record_eligibility(
                consumer=consumer,
                source=source,
                audience=audience,
                review_state=rationale.review_state,
                claim_type=rationale.claim_type,
            )
            if suppression is not None:
                excluded.append(
                    ExcludedRecord(
                        record_id=rationale.rationale_id,
                        record_type="selection_rationale",
                        reason_code=suppression[0],
                        reason=suppression[1],
                    )
                )
                continue
            if rationale.occurrence_id not in eligible_occurrence_ids:
                excluded.append(
                    ExcludedRecord(
                        record_id=rationale.rationale_id,
                        record_type="selection_rationale",
                        reason_code="occurrence_not_eligible",
                        reason=(
                            f"occurrence {rationale.occurrence_id!r} is not "
                            "eligible for this consumer"
                        ),
                    )
                )
                continue
            eligible.append(
                EligibleRecord(
                    record_id=rationale.rationale_id,
                    record_type="selection_rationale",
                    source_id=source_id,
                    authority_role=(
                        source.authority_role if source is not None else ""
                    ),
                    locator=evidence,
                    audience=audience,
                    review_state=rationale.review_state,
                    claim_type=rationale.claim_type,
                    context_kind=None,
                    session_ids=vocabulary.session_ids_for_step(rationale.step_id),
                    provenance={
                        "step_id": rationale.step_id,
                        "evidence": evidence,
                    },
                    source_kind=source.kind if source is not None else "",
                    supplemental=_is_supplemental(source),
                )
            )

    if semantic_units is not None:
        if source_register is None:
            raise ValueError("source_register is required when semantic_units are released")
        _append_semantic_units(
            consumer=consumer,
            semantic_units=semantic_units,
            source_register=source_register,
            crosswalks=crosswalks,
            requested_sources=(batch_sources if source_ids is not None else None),
            eligible=eligible,
            excluded=excluded,
        )

    if source_ids is None:
        coverage = ontology.coverage
    else:
        batch_kinds = {
            sources_by_id[source_id].kind
            for source_id in requested
            if source_id in sources_by_id
        }
        coverage = tuple(
            entry for entry in ontology.coverage if entry.source_kind in batch_kinds
        )

    return ContentBatch(
        consumer=consumer,
        source_ids=requested,
        eligible=tuple(eligible),
        excluded=tuple(excluded),
        coverage=coverage,
    )
