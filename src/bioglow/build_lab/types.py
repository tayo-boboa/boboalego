"""Typed values for the T-041 Build Lab engine.

The engine is pure: no clock, network, model, vision, database, or filesystem
write. Every public value in this module is frozen and serializable.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

AgeBand = Literal["sprout", "builder", "innovator"]
Purpose = Literal["game", "experiment"]
SessionState = Literal["suggesting", "shaping", "coach_needed", "ready"]
Tier = Literal[
    "main_inventory",
    "set_45345",
    "set_45401",
    "set_45833",
    "supplement",
    "household",
]
StockBasis = Literal["counted", "unverified", "household"]
CandidateKind = Literal["part", "substitute", "recipe"]
Relation = Literal["function_preserving", "function_approximating", "representation_only"]
QuantityUnit = Literal["parts", "sets"]
ProvenanceClass = Literal[
    "source_step", "substitution", "household_recipe", "child_extra"
]
SourceKind = Literal["build_guide", "content_pack", "slide", "lesson"]
EvidenceTier = Literal["build_backed", "lesson_backed", "slide_backed", "coach_only"]
Audience = Literal["child", "coach"]
ActionKind = Literal[
    "choose_suggestion", "describe_game", "answer_turn", "swap_material", "revise_turn"
]

AGE_BAND_TURNS: dict[AgeBand, int] = {"sprout": 3, "builder": 4, "innovator": 5}
AGE_BAND_CHOICES: dict[AgeBand, int] = {"sprout": 2, "builder": 3, "innovator": 3}
AGE_BAND_ORDER: dict[AgeBand, int] = {"sprout": 0, "builder": 1, "innovator": 2}


@dataclass(frozen=True)
class Footprint:
    width: int
    depth: int


@dataclass(frozen=True)
class InventorySnapshot:
    schema_version: str
    snapshot_id: str
    source: str
    tiers: Mapping[str, Mapping[str, int]]
    unreviewed_tiers: tuple[str, ...] = ()

    def quantity(self, part_id: str, tier: str) -> int:
        return int(self.tiers.get(tier, {}).get(part_id, 0))

    def total(self, part_id: str) -> int:
        return sum(self.quantity(part_id, tier) for tier in TIER_ORDER)


TIER_ORDER: tuple[str, ...] = (
    "main_inventory",
    "set_45345",
    "set_45401",
    "set_45833",
)


@dataclass(frozen=True)
class LearnerProfile:
    kind: Literal["child", "team"]
    age_band: AgeBand | None = None
    age_bands: tuple[AgeBand, ...] = ()
    allergens: tuple[str, ...] = ()

    @property
    def effective_age_band(self) -> AgeBand:
        if self.kind == "child":
            if self.age_band is None:
                raise BuildLabError("invalid_profile", "child profile has no age band")
            return self.age_band
        if not self.age_bands:
            raise BuildLabError("invalid_profile", "team profile has no age bands")
        return min(self.age_bands, key=lambda band: AGE_BAND_ORDER[band])

    @property
    def effective_allergens(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.allergens)))


@dataclass(frozen=True)
class ContentRef:
    pack_id: str
    version: str


@dataclass(frozen=True)
class BuildDraft:
    draft_id: str | None
    session_number: int
    purpose: Purpose
    pattern_id: str
    seed_id: str
    age_band: AgeBand
    choice_path: tuple[str, ...]
    material_choices: tuple[tuple[str, str], ...]
    plan_id: str | None
    plan_version: int
    plan_hash: str | None
    content_version: str
    inventory_snapshot_id: str


@dataclass(frozen=True)
class BuildLabRequest:
    session_id: str
    session_number: int
    purpose: Purpose
    learner: LearnerProfile
    content: ContentRef
    inventory: InventorySnapshot
    prior_draft: BuildDraft | None = None


@dataclass(frozen=True)
class Suggestion:
    suggestion_id: str
    kind: Literal["seed", "describe"]
    seed_id: str | None
    pattern_id: str | None
    title: str
    summary: str
    why: str
    materials_summary: str


@dataclass(frozen=True)
class Choice:
    choice_id: str
    label: str
    extra: bool = False


@dataclass(frozen=True)
class Question:
    turn_index: int
    slot: str
    prompt: str
    choices: tuple[Choice, ...]
    open_slot: bool


@dataclass(frozen=True)
class Provenance:
    klass: ProvenanceClass
    source_kind: SourceKind | None
    locator: Mapping[str, Any]
    review_state: str | None
    approval_state: str | None
    rights_status: str | None
    badge: str
    evidence_tier: EvidenceTier

    def with_tier(self, tier: EvidenceTier) -> Provenance:
        return Provenance(
            klass=self.klass,
            source_kind=self.source_kind,
            locator=self.locator,
            review_state=self.review_state,
            approval_state=self.approval_state,
            rights_status=self.rights_status,
            badge=self.badge,
            evidence_tier=tier,
        )


@dataclass(frozen=True)
class Rationale:
    rationale_id: str
    occurrence_id: str
    goal: str
    rationale_text: str
    claim_type: str
    review_state: str
    availability_independent: bool
    rationale_status: Literal["source_stated", "absent"]
    evidence: Mapping[str, Any]
    provenance: Provenance


@dataclass(frozen=True)
class SafetyProfile:
    hazards: tuple[str, ...] = ()
    supervision: str | None = None
    mitigations: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    allergens: tuple[str, ...] = ()
    age_floor: AgeBand | None = None


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    requirement_id: str
    kind: CandidateKind
    tier: Tier
    label: str
    part_id: str | None
    edge_id: str | None
    household_id: str | None
    quantity_required: int
    quantity_available: int | None
    quantity_unit: QuantityUnit | None
    parts_per_set: int | None
    stock_basis: StockBasis
    stock_tier: Tier | None
    relation: Relation | None
    constraint: str | None
    confidence_band: str | None
    age_floor: AgeBand | None
    tools: tuple[str, ...]
    allergens: tuple[str, ...]
    quantity_hint: str | None
    safety: SafetyProfile | None
    provenance: tuple[Provenance, ...]
    blocked_reason: str | None = None


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    role: str
    part_id: str | None
    part_name: str | None
    label: str
    quantity: int
    color: str | None
    color_critical: bool
    footprint: Footprint | None
    chosen_candidate_id: str | None
    chosen_by: Literal["default", "child"]
    chosen_from: Literal["direct", "alternatives"]
    draw_line: str
    missing: int | None
    candidates: tuple[Candidate, ...]
    provenance: tuple[Provenance, ...]
    rationale: Rationale | None = None


@dataclass(frozen=True)
class AllocationSegment:
    candidate_id: str
    kind: CandidateKind
    allocated: int
    missing: int
    unit: str
    parts_per_set: int | None
    contributions: tuple[Mapping[str, Any], ...]


@dataclass(frozen=True)
class Allocation:
    requirement_id: str
    candidate_id: str
    required: int
    allocated: int
    missing: int | None
    unit: str
    parts_per_set: int | None
    contributions: tuple[Mapping[str, Any], ...]
    segments: tuple[AllocationSegment, ...] = ()


@dataclass(frozen=True)
class Placement:
    x: int
    y: int
    width: int
    depth: int
    layer: int
    orientation: int
    connection: str
    overlap_rule: str | None


@dataclass(frozen=True)
class Step:
    step_id: str
    order: int
    phase: str
    sub_build: str | None
    instruction: str
    action: str
    placement: Placement | None
    placement_text: str | None
    requirement_ids: tuple[str, ...]
    verification: str
    source_pages: tuple[int, ...]
    image: str | None
    provenance: tuple[Provenance, ...]
    extra: bool = False
    rationale: Rationale | None = None


@dataclass(frozen=True)
class Diagnostic:
    symptom: str
    cause: str
    check: str


@dataclass(frozen=True)
class ExtendIdea:
    idea_id: str
    text: str
    extra: bool
    applies_to_step_id: str | None
    replaces: bool
    provenance: tuple[Provenance, ...]


@dataclass(frozen=True)
class SourcedText:
    text: str
    speech: str
    provenance: tuple[Provenance, ...] = ()


@dataclass(frozen=True)
class DiscussionPrompt:
    prompt_id: str
    turn: str
    text: SourcedText
    coach_note: str | None
    material: None = None
    placement: None = None
    verification: None = None
    safety: None = None


@dataclass(frozen=True)
class PlanSession:
    session_number: int
    title: str
    core_values: tuple[str, ...]


@dataclass(frozen=True)
class Resolution:
    requirement_id: str
    chosen_candidate_id: str | None
    chosen_by: Literal["default", "child"]
    chosen_from: Literal["direct", "alternatives"]
    offered_candidate_ids: tuple[str, ...]
    blocked: tuple[tuple[str, str], ...]
    reason_code: str | None
    color_source: str | None


@dataclass(frozen=True)
class Review:
    review_state: str
    approval_state: str
    rights_status: str
    resolutions: tuple[Resolution, ...] = ()
    suppressed_claims: tuple[Mapping[str, Any], ...] = ()
    source_tensions: tuple[Mapping[str, Any], ...] = ()
    rationale_coverage: tuple[Mapping[str, Any], ...] = ()
    text_generation: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class BuildPlan:
    schema_version: str
    plan_id: str
    plan_version: int
    content_version: str
    purpose: Purpose
    activity_pattern_id: str
    seed_id: str
    age_band: AgeBand
    title: str
    summary: SourcedText
    session: PlanSession
    goal: SourcedText
    rules: tuple[SourcedText, ...]
    requirements: tuple[Requirement, ...]
    steps: tuple[Step, ...]
    allocations: tuple[Allocation, ...]
    diagnostics: tuple[Diagnostic, ...]
    safety: tuple[SafetyProfile, ...]
    inventory_snapshot: Mapping[str, str]
    review: Review
    prompts: tuple[DiscussionPrompt, ...] = ()
    extend: tuple[ExtendIdea, ...] = ()
    evidence_tier: EvidenceTier = "build_backed"


@dataclass(frozen=True)
class BuildLabAction:
    kind: ActionKind
    seed_id: str | None = None
    pattern_id: str | None = None
    text: str | None = None
    choice_id: str | None = None
    open_text: str | None = None
    requirement_id: str | None = None
    candidate_id: str | None = None
    turn_index: int | None = None


@dataclass(frozen=True)
class BuildLabSession:
    session_id: str
    request: BuildLabRequest
    state: SessionState
    turn_index: int
    turn_total: int
    preview_after_turn: int
    suggestions: tuple[Suggestion, ...]
    question: Question | None
    choice_path: tuple[str, ...]
    material_choices: tuple[tuple[str, str], ...]
    describe: Mapping[str, Any] | None
    draft: BuildDraft
    plan: BuildPlan | None
    diagnostics: tuple[Diagnostic, ...] = ()
    extend_text: str | None = None


@dataclass(frozen=True)
class SpokenString:
    text: str
    speech: str


@dataclass(frozen=True)
class ChildAlternative:
    candidate_id: str
    label: SpokenString
    prefix: str | None
    draw_line: SpokenString
    ask_coach: SpokenString | None


@dataclass(frozen=True)
class ChildRequirement:
    requirement_id: str
    label: SpokenString
    quantity: int
    color: str | None
    color_critical: bool
    chosen_label: SpokenString
    prefix: str | None
    draw_line: SpokenString
    alternatives: tuple[ChildAlternative, ...]
    ask_coach: SpokenString | None


@dataclass(frozen=True)
class ChildStep:
    step_id: str
    order: int
    phase: str
    instruction: SpokenString
    verification: SpokenString
    images: tuple[str, ...]
    placement_text: SpokenString | None
    extra: bool


@dataclass(frozen=True)
class StepWindow:
    shown: int
    total: int


@dataclass(frozen=True)
class ChildSafety:
    icon: str
    text: SpokenString


@dataclass(frozen=True)
class PlanSummary:
    plan_id: str
    plan_version: int
    title: SpokenString
    summary: SpokenString
    purpose: Purpose
    age_band: AgeBand
    evidence_tier: EvidenceTier


@dataclass(frozen=True)
class ChildView:
    summary: PlanSummary
    turn: Question | None
    requirements: tuple[ChildRequirement, ...]
    steps: tuple[ChildStep, ...]
    step_window: StepWindow
    safety: tuple[ChildSafety, ...]
    extras: tuple[SpokenString, ...]
    audio_default_on: bool
    text_generation: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class CoachCandidate:
    candidate_id: str
    label: str
    kind: CandidateKind
    tier: Tier
    stock_basis: StockBasis
    stock_tier: Tier | None
    relation: Relation | None
    quantity_available: int | None
    quantity_unit: QuantityUnit | None
    parts_per_set: int | None
    constraint: str | None
    edge_id: str | None
    household_id: str | None
    provenance: tuple[Provenance, ...]
    blocked_reason: str | None


@dataclass(frozen=True)
class CoachRequirement:
    requirement_id: str
    role: str
    part_id: str | None
    part_name: str | None
    quantity: int
    color: str | None
    color_critical: bool
    color_source: str | None
    chosen_candidate_id: str | None
    chosen_by: Literal["default", "child"]
    chosen_from: Literal["direct", "alternatives"]
    allocation: Allocation | None
    candidates: tuple[CoachCandidate, ...]
    reason_code: str | None


@dataclass(frozen=True)
class CoachStep:
    step_id: str
    order: int
    phase: str
    instruction: str
    placement: Placement | None
    source_pages: tuple[int, ...]
    verification: str
    provenance: tuple[Provenance, ...]
    extra: bool


@dataclass(frozen=True)
class CoachView:
    summary: PlanSummary
    draft: BuildDraft | None
    requirements: tuple[CoachRequirement, ...]
    steps: tuple[CoachStep, ...]
    review: Review
    diagnostics: tuple[Diagnostic, ...]


@dataclass(frozen=True)
class Explanation:
    subject_id: str
    audience: Audience
    klass: ProvenanceClass
    phrase: str
    sentence: str
    reference: str
    locator: Mapping[str, Any] | None = None
    badge: str | None = None


@dataclass(frozen=True)
class SaveSummary:
    plan_id: str
    plan_version: int
    plan_hash: str
    title: str
    purpose: Purpose
    age_band: AgeBand
    session_number: int
    content_version: str
    inventory_snapshot_id: str
    requirement_count: int
    step_count: int
    chosen_material_count: int
    extra_count: int
    shortage_count: int
    ask_coach_count: int


@dataclass(frozen=True)
class SavePayload:
    plan: BuildPlan
    draft: BuildDraft
    summary: SaveSummary
    text_generation: Mapping[str, Any] | None


@dataclass(frozen=True)
class TextPolicy:
    enabled: bool = False
    adapter_id: str | None = None
    max_calls: int = 1
    max_cost_usd: float = 0.02
    timeout_seconds: float = 3.0
    monthly_cap_usd: float = 15.0


@dataclass(frozen=True)
class TextField:
    field_id: str
    kind: str
    authored_text: str
    authored_speech: str
    max_words: int | None
    claims: tuple[str, ...]
    allowed_facts: tuple[str, ...]
    context: str


@dataclass(frozen=True)
class TextRequest:
    plan_id: str
    plan_version: int
    age_band: AgeBand
    policy: TextPolicy
    fields: tuple[TextField, ...]


@dataclass(frozen=True)
class TextOverlay:
    text: str
    speech: str


@dataclass(frozen=True)
class TextCall:
    call_id: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    latency_ms: int
    status: str


@dataclass(frozen=True)
class TextGenerationUsage:
    adapter_id: str
    model: str
    calls: tuple[TextCall, ...]
    call_count: int
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    plan_cap_usd: float
    monthly_cap_usd: float
    budget_status: Literal["within", "exceeded"]


@dataclass(frozen=True)
class TextResult:
    status: Literal["ok", "fallback"]
    overlay: Mapping[str, TextOverlay]
    usage: TextGenerationUsage | None
    fallback_reason: str | None


@dataclass(frozen=True)
class TextGenerationSidecar:
    overlay: Mapping[str, TextOverlay]
    usage: TextGenerationUsage


class BuildLabError(Exception):
    """Stable engine error. The child never sees the code."""

    def __init__(self, code: str, message: str, subject_id: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.subject_id = subject_id
