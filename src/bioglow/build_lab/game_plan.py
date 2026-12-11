"""Reasoning layer for multi-component game plans.

The deterministic Build Lab owns the grounded facts: reviewed build pages,
parts, substitutions, and household records.  This module is the layer above
that: it parses a child's game idea into component needs, chooses an explicit
retrieval query for each need, and composes the grounded results into a plan.

It never invents a part, a design ID, or a source step.  Where two grounded
builds have to meet, it writes a *proposal* and marks it for coach review.
That distinction is the important one: a child can see the thinking, try the
idea, and switch to an alternative when the first combination does not work.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote

from bioglow.build_lab.blueprint import blueprint_draft, compose_blueprint
from bioglow.build_lab.capabilities import (
    BUILD_ALIASES,
    CAPABILITY_WORDS,
    build_index,
    capabilities_for_text,
    is_passenger_pickup,
    is_passenger_ride,
    rank_builds,
    specific_build_match,
)
from bioglow.build_lab.content import (
    HouseholdRecord,
    household_records,
    inventory_from_availability,
    known_design_ids,
)
from bioglow.build_lab.families import (
    capabilities_for_family,
    matching_families_for_text,
)
from bioglow.build_lab.resolver import canonical_hash
from bioglow.build_lab.segments import SegmentMatch, rank_segments
from bioglow.build_lab.types import (
    AGE_BAND_ORDER,
    AgeBand,
    BuildPlan,
    Candidate,
    InventorySnapshot,
    LearnerProfile,
    Requirement,
)
from bioglow.build_lab.words import normalise, singular, tokens
from bioglow.part_image_index import resolve_part_image

PlanStrategy = Literal["core", "split", "simple", "bigger"]
ReviewState = Literal[
    "grounded", "needs_coach_review", "needs_clarification", "approved"
]
PartState = Literal["ready", "check", "missing", "household"]
QuestionKind = Literal[
    "strategy", "household", "load", "goal", "connection", "scale"
]

ROLE_ORDER: tuple[str, ...] = (
    "lift",
    "hold",
    "roll",
    "route",
    "support",
    "aim",
    "launch",
    "spin",
    "gear",
    "sense",
    "pulley",
)

ROLE_LABELS: Mapping[str, str] = {
    "lift": "Lift",
    "hold": "Grab and hold",
    "roll": "Move on wheels",
    "route": "Guide the path",
    "support": "Strong base",
    "aim": "Aim and score",
    "launch": "Launch",
    "spin": "Spin",
    "gear": "Gears",
    "sense": "Sense and react",
    "pulley": "Pulley",
}

ROLE_CAPABILITY: Mapping[str, str] = {
    "lift": "lift",
    "hold": "hold",
    "roll": "roll",
    "route": "route",
    "support": "support",
    "aim": "aim",
    "launch": "launch",
    "spin": "spin",
    "gear": "gear",
    "sense": "sense",
    "pulley": "lift",
}

# These are the canonical terms sent to retrieval.  Each list deliberately
# mixes the function words that the reviewed corpus uses.  The goal is not to
# repeat the child's sentence; it is to reach the right build pages.
ROLE_QUERY_TERMS: Mapping[str, tuple[str, ...]] = {
    "lift": ("lift", "raise", "hoist", "crane"),
    "hold": ("grab", "grip", "claw", "grabber", "hold"),
    "roll": ("cart", "wheels", "axle", "roll", "transport"),
    "route": ("maze", "path", "route", "track"),
    "support": ("strong", "base", "tower", "platform"),
    "aim": ("target", "aim", "throw", "score"),
    "launch": ("catapult", "launch", "fling", "spring"),
    "spin": ("spin", "carousel", "turntable", "rotate"),
    "gear": ("gears", "gear train", "cog", "mechanism"),
    "sense": ("sensor", "alarm", "motion", "detect"),
    "pulley": ("pulley", "rope", "winch", "belt"),
}

CAPABILITY_ROLES: Mapping[str, tuple[str, ...]] = {
    "lift": ("lift", "hold"),
    "hold": ("hold",),
    "roll": ("roll",),
    "ride": ("roll",),
    "route": ("route",),
    "support": ("support",),
    "aim": ("aim",),
    "launch": ("launch",),
    "spin": ("spin",),
    "gear": ("gear",),
    "sense": ("sense",),
    # A pulley is one way to do lift.  Treat it as a lift hint, not a second
    # lift component, so a plan does not end up with two lifting mechanisms.
    "pulley": ("lift",),
}

TRANSPORT_WORDS = frozenset(
    {
        "bring",
        "carry",
        "collect",
        "deliver",
        "dispose",
        "disposal",
        "drop",
        "finish",
        "home",
        "move",
        "place",
        "rescue",
        "school",
        "station",
        "stop",
        "take",
        "transport",
        "travel",
        "truck",
        "vet",
    }
)
GAME_BEAT_WORDS = frozenset(
    {
        "goal",
        "line",
        "player",
        "point",
        "score",
        "start",
        "station",
        "stop",
        "turn",
    }
)
_LOAD_PATTERN = re.compile(
    r"\b(?:pick up|picks up|picking up|carry|carries|carrying|lift|lifts|"
    r"lifting|move|moves|moving|rescue|rescues|collect|collects|collecting|"
    r"grab|grabs|grabbing|scoop|scoops|scooping)\s+"
    r"(?:the|a|an|some|my|our)?\s*([a-z0-9][a-z0-9 \-]{1,42})",
    re.IGNORECASE,
)
_LOAD_STOP = re.compile(
    r"\b(?:to|from|for|at|on|in|into|onto|with|and|then|so|that|which)\b",
    re.IGNORECASE,
)
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "build",
        "by",
        "can",
        "could",
        "create",
        "do",
        "does",
        "for",
        "from",
        "game",
        "games",
        "give",
        "i",
        "in",
        "into",
        "is",
        "it",
        "make",
        "me",
        "my",
        "need",
        "of",
        "on",
        "our",
        "please",
        "should",
        "that",
        "the",
        "then",
        "this",
        "to",
        "want",
        "we",
        "where",
        "will",
        "with",
        "would",
        "you",
    }
)


@dataclass(frozen=True)
class RetrievalQuery:
    """The exact query the planner sends to the grounded retriever."""

    query_id: str
    role: str
    capability: str
    text: str
    why: str
    expected_builds: tuple[str, ...] = ()


@dataclass(frozen=True)
class GameIntent:
    idea: str
    normalised: str
    capabilities: tuple[str, ...]
    families: tuple[str, ...]
    roles: tuple[str, ...]
    optional_roles: tuple[str, ...]
    queries: tuple[RetrievalQuery, ...]
    explicit_builds: tuple[str, ...]
    load: str | None
    transport: bool
    passenger: bool
    notes: tuple[str, ...]


@dataclass(frozen=True)
class BuildAlternative:
    build_id: str
    title: str
    pages: tuple[int, ...]
    score: float
    missing_parts: int
    why: str


@dataclass(frozen=True)
class PlanPart:
    part_id: str | None
    name: str
    quantity: int
    color: str | None
    state: PartState
    chosen_label: str
    household_id: str | None
    household_label: str | None
    alternatives: tuple[str, ...]
    image_url: str | None = None
    image_source: str | None = None


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    order: int
    instruction: str
    verification: str
    pages: tuple[int, ...]
    source: Literal["build", "integration"]
    review_state: Literal["grounded", "needs_coach_review"]
    image_url: str | None = None


@dataclass(frozen=True)
class HouseholdConversion:
    household_id: str
    label: str
    for_part: str
    needed: bool
    steps: tuple[str, ...]
    tools: tuple[str, ...]
    age_floor: AgeBand
    hazards: tuple[str, ...]
    limits: tuple[str, ...]
    cleanup: tuple[str, ...]
    review_state: Literal["authored", "needs_review"]


@dataclass(frozen=True)
class PlanComponent:
    component_id: str
    role: str
    role_label: str
    capabilities: tuple[str, ...]
    build_id: str
    title: str
    pages: tuple[int, ...]
    score: float
    why: str
    steps: tuple[PlanStep, ...]
    parts: tuple[PlanPart, ...]
    household: tuple[HouseholdConversion, ...]
    safety: tuple[str, ...]
    tools: tuple[str, ...]
    alternatives: tuple[BuildAlternative, ...]
    review_state: Literal["grounded", "needs_coach_review"]


@dataclass(frozen=True)
class IntegrationStep:
    step_id: str
    instruction: str
    verification: str
    connects: tuple[str, ...]
    why: str
    review_state: Literal["needs_coach_review"]


@dataclass(frozen=True)
class PlanChoice:
    choice_id: str
    label: str
    value: str
    description: str


@dataclass(frozen=True)
class PlanQuestion:
    question_id: str
    kind: QuestionKind
    prompt: str
    choices: tuple[PlanChoice, ...]
    why: str
    answer: str | None = None


@dataclass(frozen=True)
class AlternativeApproach:
    approach_id: str
    title: str
    summary: str
    strategy: PlanStrategy
    when_to_use: str


@dataclass(frozen=True)
class GameBuildPlan:
    schema_version: str
    plan_id: str
    plan_version: int
    idea: str
    title: str
    summary: str
    goal: str
    age_band: AgeBand
    strategy: PlanStrategy
    intent: GameIntent
    components: tuple[PlanComponent, ...]
    integration_steps: tuple[IntegrationStep, ...]
    questions: tuple[PlanQuestion, ...]
    next_question: PlanQuestion | None
    alternatives: tuple[AlternativeApproach, ...]
    household: tuple[HouseholdConversion, ...]
    safety: tuple[str, ...]
    caveats: tuple[str, ...]
    reasoning: tuple[str, ...]
    answers: Mapping[str, str]
    review_state: ReviewState
    can_approve: bool
    approved: bool
    citations: tuple[str, ...]


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(token for token in tokens(text) if token not in _STOPWORDS)


def _title_case(text: str) -> str:
    cleaned = " ".join(text.strip().rstrip(".!?").split())
    cleaned = re.sub(
        r"^(?:a|an|the)?\s*(?:game|build)\s+(?:to|that|where|for)\s+",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+for\s+(?:disposal|the bin)$", "", cleaned)
    if not cleaned:
        return "My Game"
    if len(cleaned) > 72:
        cleaned = cleaned[:69].rsplit(" ", 1)[0] + "…"
    return cleaned[0].upper() + cleaned[1:]


def _load_from_text(text: str) -> str | None:
    match = _LOAD_PATTERN.search(text)
    if match is None:
        return None
    value = match.group(1)
    stop = _LOAD_STOP.search(value)
    if stop is not None:
        value = value[: stop.start()]
    value = " ".join(value.split()).strip(" .,!?:;")
    if not value or value.lower() in _STOPWORDS:
        return None
    return value


def _profile_capabilities() -> dict[str, frozenset[str]]:
    return {
        profile.build_id: profile.capabilities
        for profile in build_index().builds
    }


def _explicit_builds(text: str, inventory: InventorySnapshot) -> tuple[str, ...]:
    found: list[str] = []
    named = specific_build_match(text, inventory=inventory)
    if named is not None:
        found.append(named.build_id)
    normalised = f" {normalise(text)} "
    for build_id, aliases in BUILD_ALIASES.items():
        for alias in aliases:
            if f" {normalise(alias)} " in normalised:
                found.append(build_id)
                break
    # A title token such as "grabber" or "pulley" is a strong signal even when
    # the whole title is not present.
    words = {singular(token) for token in tokens(text)}
    for profile in build_index().builds:
        title_words = {
            singular(token) for token in tokens(profile.title)
        } - _STOPWORDS
        if title_words and title_words <= words:
            found.append(profile.build_id)
    return tuple(dict.fromkeys(found))


def _roles_for_capabilities(
    capabilities: tuple[str, ...],
    *,
    transport: bool,
    passenger: bool,
    age_band: AgeBand,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if passenger:
        # "Pick up friends" is a ride, not a crane.  Keep the passenger
        # reading clean so the plan starts from the bus/vehicle guide. A
        # bigger version gets a route so the bus has somewhere to go.
        return ("roll",), ("route",)
    roles: list[str] = []
    for capability in capabilities:
        for role in CAPABILITY_ROLES.get(capability, ()):
            if role not in roles:
                roles.append(role)
    # A lift needs something to hold the load.  Keep the hold component as a
    # real part of the plan rather than assuming a crane can grab by itself.
    if "lift" in roles and "hold" not in roles:
        roles.append("hold")
    if transport and "roll" not in roles:
        roles.append("roll")
    if passenger and "roll" not in roles:
        roles.append("roll")
    required = tuple(role for role in ROLE_ORDER if role in roles)
    max_roles = 2 if age_band == "sprout" else 4
    visible_required = required[:max_roles]
    optional_roles: list[str] = []
    if transport and "roll" not in visible_required:
        # "For disposal" or "take it to the vet" implies moving the load. Keep
        # the cart available as a bigger-game add-on even when the age band
        # limits the default component count.
        optional_roles.append("roll")
    if len(visible_required) >= 2 and "support" not in visible_required:
        # A base is often useful, but it is not a hard requirement.  Showing it
        # as optional lets the child choose the simpler build first.
        optional_roles.append("support")
    if not optional_roles and "route" not in visible_required:
        # A one-job plan still needs a visible change when the child asks for
        # a path and a goal. Without this, "bigger" could return the same
        # components and look like the button did nothing.
        optional_roles.append("route")
    return visible_required, tuple(optional_roles)


def _query_for_role(
    role: str,
    text: str,
    inventory: InventorySnapshot,
    explicit_builds: tuple[str, ...],
) -> RetrievalQuery:
    capability = ROLE_CAPABILITY[role]
    terms = list(ROLE_QUERY_TERMS[role])
    # If the child named a build, put that name first.  The retriever still
    # filters by capability, so a false friend cannot take over.
    for build_id in explicit_builds:
        profile = next(
            (item for item in build_index().builds if item.build_id == build_id),
            None,
        )
        if profile is not None and capability in profile.capabilities:
            terms.insert(0, profile.title)
    lowered = normalise(text)
    for term in ROLE_QUERY_TERMS[role]:
        if re.search(rf"\b{re.escape(term)}\b", lowered):
            terms.insert(0, term)
    # Keep the child's own mechanism word when it is already in the reviewed
    # capability vocabulary. "Ramp" becomes a roll query term; "crane" becomes
    # a lift term. This is how the idea steers retrieval without letting a
    # random noun take over.
    aliases = {
        singular(normalise(alias))
        for alias in CAPABILITY_WORDS.get(capability, ())
        if " " not in normalise(alias)
    }
    for token in tokens(text):
        if singular(token) in aliases and token not in terms:
            terms.append(token)
    unique = tuple(dict.fromkeys(term for term in terms if term.strip()))
    query_text = " ".join(unique)
    matches = rank_builds(
        query_text,
        inventory=inventory,
        capabilities=frozenset({capability}),
        limit=3,
    )
    return RetrievalQuery(
        query_id=f"q-{role}",
        role=role,
        capability=capability,
        text=query_text,
        why=(
            f"Send the {role} function to the reviewed corpus, not the whole "
            "sentence, so unrelated nouns do not win."
        ),
        expected_builds=tuple(
            f"{match.build_id} ({match.score:.2f})" for match in matches
        ),
    )


def parse_game_request(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    age_band: AgeBand = "builder",
) -> GameIntent:
    """Turn a free-form game idea into retrieval-ready component needs."""
    inventory = inventory or inventory_from_availability()
    text_capabilities = capabilities_for_text(text)
    family_capabilities = capabilities_for_family(
        text, inventory=inventory
    )
    capability_set = set(text_capabilities) | set(family_capabilities)
    families = matching_families_for_text(text, inventory=inventory)
    explicit = _explicit_builds(text, inventory)
    lowered = normalise(text)
    transport = any(
        re.search(rf"\b{re.escape(word)}\b", lowered)
        for word in TRANSPORT_WORDS
    )
    passenger = is_passenger_pickup(text) or is_passenger_ride(text)
    # "Pull it up" is a lift even when the word "lift" is missing.
    if "lift" not in capability_set and re.search(
        r"\b(?:up|raise|hoist)\b", lowered
    ):
        capability_set.add("lift")
    capabilities = tuple(sorted(capability_set))
    roles, optional_roles = _roles_for_capabilities(
        capabilities,
        transport=transport,
        passenger=passenger,
        age_band=age_band,
    )
    queries: tuple[RetrievalQuery, ...]
    if passenger:
        queries = (
            RetrievalQuery(
                query_id="q-roll",
                role="roll",
                capability="ride",
                text="passenger bus ride school",
                why=(
                    "Passenger words point to the vehicle guides, not the "
                    "cargo-lift guides."
                ),
                expected_builds=tuple(
                    f"{match.build_id} ({match.score:.2f})"
                    for match in rank_builds(
                        "passenger bus ride school",
                        inventory=inventory,
                        capabilities=frozenset({"ride"}),
                        limit=3,
                    )
                ),
            ),
        )
    else:
        queries = tuple(
            _query_for_role(role, text, inventory, explicit) for role in roles
        )
    notes: list[str] = []
    if text_capabilities:
        notes.append(
            "Words in the idea signal: "
            + ", ".join(sorted(text_capabilities))
            + "."
        )
    if family_capabilities - text_capabilities:
        notes.append(
            "Reviewed family context adds: "
            + ", ".join(
                sorted(family_capabilities - text_capabilities)
            )
            + "."
        )
    if len(capabilities) > 1:
        notes.append(
            "The idea needs more than one function: "
            + ", ".join(capabilities)
            + "."
        )
    if families:
        notes.append(
            "Closest reviewed family: "
            + ", ".join(family.title for family in families)
            + "."
        )
    if explicit:
        notes.append(
            "The request names a reviewed build: " + ", ".join(explicit) + "."
        )
    if not capabilities:
        notes.append(
            "No reviewed function words matched. I will use the closest "
            "reviewed build and ask before combining it."
        )
    if transport and "roll" not in roles and "route" not in roles:
        notes.append(
            "The game mentions moving something, so a transport component "
            "is a possible add-on."
        )
    return GameIntent(
        idea=text,
        normalised=lowered,
        capabilities=tuple(sorted(capabilities)),
        families=tuple(family.family_id for family in families),
        roles=roles,
        optional_roles=optional_roles,
        queries=queries,
        explicit_builds=explicit,
        load=_load_from_text(text),
        transport=transport,
        passenger=passenger,
        notes=tuple(notes),
    )


def _segment_for_build(
    text: str,
    build_id: str,
    inventory: InventorySnapshot,
    *,
    capability: str | None = None,
    session_number: int = 5,
    max_pages: int | None | Literal["auto"] = "auto",
) -> SegmentMatch | None:
    capabilities = (
        frozenset({capability}) if capability is not None else None
    )
    segments = rank_segments(
        text,
        inventory,
        session_number=session_number,
        max_pages=max_pages,
        limit=8,
        capabilities=capabilities,
    )
    return next(
        (segment for segment in segments if segment.build_id == build_id),
        None,
    )


def _component_from_segment(
    segment: SegmentMatch,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    role: str,
    roles_covered: tuple[str, ...],
    query: RetrievalQuery | None,
    alternative_segments: tuple[SegmentMatch, ...],
    include_household: bool,
    session_number: int = 5,
) -> PlanComponent:
    plan = compose_blueprint(
        segment.blueprint,
        inventory,
        child,
        draft=blueprint_draft(segment.blueprint, inventory),
    )
    parts = _plan_parts(plan, build_id=segment.build_id)
    household = (
        _plan_household(plan, age_band=child.effective_age_band)
        if include_household
        else ()
    )
    safety, tools = _plan_safety(plan)
    alternatives = tuple(
        BuildAlternative(
            build_id=item.build_id,
            title=item.build_title,
            pages=item.pages,
            score=item.score,
            missing_parts=_missing_count(item.build_id, inventory),
            why=(
                "Another reviewed build that covers "
                + ", ".join(item.matched_capabilities or (role,))
                + "."
            ),
        )
        for item in alternative_segments
        if item.build_id != segment.build_id
    )
    capability_text = ", ".join(roles_covered) or role
    return PlanComponent(
        component_id=f"{role}-{segment.build_id}",
        role=role,
        role_label=" and ".join(ROLE_LABELS[item] for item in roles_covered),
        capabilities=tuple(roles_covered),
        build_id=segment.build_id,
        title=segment.build_title,
        pages=segment.pages,
        score=segment.score,
        why=(
            f"Reviewed {capability_text} component: {segment.build_title}, "
            f"pages {', '.join(str(page) for page in segment.pages)}."
            + (f" Query: {query.text}." if query is not None else "")
        ),
        steps=_plan_steps(plan, build_id=segment.build_id),
        parts=parts,
        household=household,
        safety=safety,
        tools=tools,
        alternatives=alternatives,
        review_state=(
            "needs_coach_review"
            if any(part.state == "missing" for part in parts)
            else "grounded"
        ),
    )


def _missing_count(build_id: str, inventory: InventorySnapshot) -> int:
    matches = rank_builds(
        build_id,
        inventory=inventory,
        capabilities=frozenset(),
    )
    match = next(
        (item for item in matches if item.build_id == build_id), None
    )
    return 0 if match is None else len(match.missing_parts)


def _chosen(requirement: Requirement) -> Candidate | None:
    return next(
        (
            candidate
            for candidate in requirement.candidates
            if candidate.candidate_id == requirement.chosen_candidate_id
        ),
        None,
    )


def _plan_parts(
    plan: BuildPlan,
    *,
    build_id: str | None = None,
) -> tuple[PlanPart, ...]:
    parts: list[PlanPart] = []
    for requirement in plan.requirements:
        chosen = _chosen(requirement)
        household_candidate = next(
            (
                candidate
                for candidate in requirement.candidates
                if candidate.household_id is not None
            ),
            None,
        )
        state: PartState
        if chosen is not None and chosen.household_id is not None:
            state = "household"
        elif chosen is None or (
            requirement.missing is not None and requirement.missing > 0
        ):
            state = "missing"
        elif (
            requirement.missing is None
            or chosen.quantity_available is None
        ):
            state = "check"
        else:
            state = "ready"
        alternatives = tuple(
            candidate.label
            for candidate in requirement.candidates
            if candidate.candidate_id != requirement.chosen_candidate_id
            and candidate.blocked_reason is None
        )[:4]
        image_part_id = (
            chosen.part_id
            if chosen is not None and chosen.part_id is not None
            else requirement.part_id
        )
        image = resolve_part_image(
            image_part_id, requirement.color, build_id=build_id
        )
        parts.append(
            PlanPart(
                part_id=requirement.part_id,
                name=requirement.part_name or requirement.label,
                quantity=requirement.quantity,
                color=requirement.color,
                state=state,
                chosen_label=(
                    chosen.label if chosen is not None else requirement.label
                ),
                household_id=(
                    chosen.household_id
                    if chosen is not None
                    else (
                        household_candidate.household_id
                        if household_candidate is not None
                        else None
                    )
                ),
                household_label=(
                    chosen.label
                    if chosen is not None and chosen.household_id is not None
                    else (
                        household_candidate.label
                        if household_candidate is not None
                        else None
                    )
                ),
                alternatives=alternatives,
                image_url=image.image_url if image is not None else None,
                image_source=image.source if image is not None else None,
            )
        )
    return tuple(parts)


def _household_lookup() -> dict[str, HouseholdRecord]:
    return {
        record.household_id: record for record in household_records()
    }


def _household_for_requirement(
    requirement: Requirement,
    records: Mapping[str, HouseholdRecord],
    *,
    age_band: AgeBand,
) -> HouseholdConversion | None:
    candidates = [
        candidate
        for candidate in requirement.candidates
        if candidate.household_id is not None
    ]
    chosen = _chosen(requirement)
    if chosen is not None and chosen.household_id is not None:
        candidates.insert(0, chosen)
    for candidate in candidates:
        record = records.get(candidate.household_id or "")
        if record is None:
            continue
        if AGE_BAND_ORDER[record.age_floor] > AGE_BAND_ORDER[age_band]:
            # The resolver enforces the age floor for missing parts. Keep the
            # same rule for optional household swaps shown in the plan.
            continue
        steps = record.conversion_steps or (record.text_recipe,)
        hazards: list[str] = []
        if record.choking_hazard:
            hazards.append("choking hazard")
        if record.allergens:
            hazards.append("allergens: " + ", ".join(record.allergens))
        needed = (
            chosen is not None and chosen.household_id is not None
        ) or (requirement.missing is not None and requirement.missing > 0)
        return HouseholdConversion(
            household_id=record.household_id,
            label=record.label,
            for_part=requirement.label,
            needed=needed,
            steps=steps,
            tools=record.tools,
            age_floor=record.age_floor,
            hazards=tuple(hazards),
            limits=record.limits,
            cleanup=record.cleanup,
            review_state=(
                "authored" if record.conversion_steps else "needs_review"
            ),
        )
    return None


def _plan_household(
    plan: BuildPlan,
    *,
    age_band: AgeBand,
) -> tuple[HouseholdConversion, ...]:
    records = _household_lookup()
    rows: list[HouseholdConversion] = []
    seen: set[tuple[str, str]] = set()
    for requirement in plan.requirements:
        conversion = _household_for_requirement(
            requirement, records, age_band=age_band
        )
        if conversion is None:
            continue
        key = (conversion.household_id, conversion.for_part)
        if key in seen:
            continue
        seen.add(key)
        rows.append(conversion)
    return tuple(rows)


def _plan_safety(plan: BuildPlan) -> tuple[tuple[str, ...], tuple[str, ...]]:
    safety: list[str] = []
    tools: list[str] = []
    for profile in plan.safety:
        safety.extend(profile.hazards)
        safety.extend(profile.mitigations)
        tools.extend(profile.tools)
        if profile.supervision:
            safety.append(f"supervision: {profile.supervision}")
        if profile.allergens:
            safety.append("allergens: " + ", ".join(profile.allergens))
        if profile.age_floor:
            safety.append(f"age floor: {profile.age_floor}")
    for requirement in plan.requirements:
        for candidate in requirement.candidates:
            tools.extend(candidate.tools)
            if candidate.allergens:
                safety.append("allergens: " + ", ".join(candidate.allergens))
    return (
        tuple(dict.fromkeys(item for item in safety if item)),
        tuple(dict.fromkeys(item for item in tools if item)),
    )


def _step_page(step_id: str) -> int | None:
    match = re.search(r"#p(\d+)", step_id)
    return int(match.group(1)) if match else None


def _plan_steps(
    plan: BuildPlan,
    *,
    build_id: str | None = None,
) -> tuple[PlanStep, ...]:
    encoded = quote(build_id, safe="") if build_id else None
    rows: list[PlanStep] = []
    for step in plan.steps:
        page = (
            step.source_pages[0]
            if step.source_pages
            else _step_page(step.step_id)
        )
        pages = step.source_pages or ((page,) if page is not None else ())
        rows.append(
            PlanStep(
                step_id=step.step_id,
                order=step.order,
                instruction=step.instruction,
                verification=step.verification,
                pages=pages,
                source="build",
                review_state="grounded",
                image_url=(
                    f"/api/builds/{encoded}/pages/{page}/image?dpi=72"
                    if encoded and page is not None
                    else None
                ),
            )
        )
    return tuple(rows)


def _retrieval_components(
    intent: GameIntent,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    session_number: int,
    max_pages: int | None | Literal["auto"],
    selected_builds: Mapping[str, str],
    include_household: bool,
    used_build_ids: set[str],
    role: str,
    roles_covered: tuple[str, ...],
) -> PlanComponent | None:
    query = next(
        (item for item in intent.queries if item.role == role),
        None,
    )
    if query is None:
        # Optional roles (for example the base in the "bigger" strategy) are
        # queried only when the child asks for them.
        query = _query_for_role(
            role, intent.idea, inventory, intent.explicit_builds
        )
    capability = query.capability
    requested = selected_builds.get(role)
    if requested is not None:
        segment = _segment_for_build(
            query.text,
            requested,
            inventory,
            capability=capability,
            session_number=session_number,
            max_pages=max_pages,
        )
        if segment is not None:
            return _component_from_segment(
                segment,
                inventory,
                child,
                role=role,
                roles_covered=roles_covered,
                query=query,
                alternative_segments=(),
                include_household=include_household,
                session_number=session_number,
            )
    candidates = rank_segments(
        query.text,
        inventory,
        session_number=session_number,
        max_pages=max_pages,
        limit=6,
        capabilities=frozenset({capability}),
    )
    profiles = _profile_capabilities()
    candidates = tuple(
        item
        for item in candidates
        if item.build_id not in used_build_ids
        and capability in profiles.get(item.build_id, ())
    )
    role_capabilities = {
        ROLE_CAPABILITY[item] for item in intent.roles
    }

    def _carries_another_role(build_id: str) -> bool:
        covered = profiles.get(build_id, frozenset()) & role_capabilities
        return bool(covered - {capability})
    if capability == "ride":
        # A passenger game wants the bus/vehicle guides, not an amusement
        # ride that happens to score nearby.
        candidates = tuple(
            sorted(
                candidates,
                key=lambda item: (
                    item.build_id != "big-bus",
                    -item.score,
                ),
            )
        )
    else:
        # A slightly lower-scoring build that is actually buildable is a
        # better first component than a high-scoring build with ten missing
        # parts.
        candidates = tuple(
            sorted(
                candidates,
                key=lambda item: (
                    _carries_another_role(item.build_id),
                    _missing_count(item.build_id, inventory) > 2,
                    _missing_count(item.build_id, inventory),
                    -item.score,
                ),
            )
        )
    if not candidates:
        return None
    return _component_from_segment(
        candidates[0],
        inventory,
        child,
        role=role,
        roles_covered=roles_covered,
        query=query,
        alternative_segments=candidates[1:4],
        include_household=include_household,
        session_number=session_number,
    )


def _core_component(
    intent: GameIntent,
    inventory: InventorySnapshot,
    child: LearnerProfile,
    *,
    session_number: int,
    max_pages: int | None | Literal["auto"],
    selected_builds: Mapping[str, str],
    include_household: bool,
) -> tuple[PlanComponent | None, tuple[str, ...]]:
    if intent.passenger:
        query_text = "passenger bus ride school"
        query = RetrievalQuery(
            query_id="q-core",
            role="core",
            capability="ride",
            text=query_text,
            why="Passenger words point to a ride, not a cargo lift.",
        )
        candidates = rank_segments(
            query_text,
            inventory,
            session_number=session_number,
            max_pages=max_pages,
            limit=5,
            capabilities=frozenset({"ride"}),
        )
    else:
        query = RetrievalQuery(
            query_id="q-core",
            role="core",
            capability=",".join(intent.capabilities),
            text=intent.idea,
            why="Find one reviewed build that already covers several needs.",
        )
        candidates = rank_segments(
            intent.idea,
            inventory,
            session_number=session_number,
            max_pages=max_pages,
            limit=5,
        )
    profiles = _profile_capabilities()
    selected = selected_builds.get("core")
    if selected is not None:
        segment = next(
            (item for item in candidates if item.build_id == selected),
            None,
        )
        if segment is None:
            segment = _segment_for_build(
                intent.idea,
                selected,
                inventory,
                session_number=session_number,
                max_pages=max_pages,
            )
        if segment is not None:
            covered = tuple(
                role
                for role in intent.roles
                if ROLE_CAPABILITY[role]
                in profiles.get(segment.build_id, ())
            )
            if covered:
                return (
                    _component_from_segment(
                        segment,
                        inventory,
                        child,
                        role="core",
                        roles_covered=covered,
                        query=query,
                        alternative_segments=tuple(
                            item
                            for item in candidates
                            if item.build_id != selected
                        )[:3],
                        include_household=include_household,
                        session_number=session_number,
                    ),
                    covered,
                )
    # If the child named a reviewed build, honour that name before the
    # generic score.  The build still has to cover one of the parsed roles.
    if intent.explicit_builds:
        for column, segment in enumerate(candidates):
            if segment.build_id not in intent.explicit_builds:
                continue
            covered = tuple(
                role
                for role in intent.roles
                if ROLE_CAPABILITY[role]
                in profiles.get(segment.build_id, ())
            )
            if covered:
                return (
                    _component_from_segment(
                        segment,
                        inventory,
                        child,
                        role="core",
                        roles_covered=covered,
                        query=query,
                        alternative_segments=candidates[
                            column + 1 : column + 4
                        ],
                        include_household=include_household,
                        session_number=session_number,
                    ),
                    covered,
                )
    for column, segment in enumerate(candidates):
        covered = tuple(
            role
            for role in intent.roles
            if ROLE_CAPABILITY[role] in profiles.get(segment.build_id, ())
        )
        if len(covered) >= 2:
            return (
                _component_from_segment(
                    segment,
                    inventory,
                    child,
                    role="core",
                    roles_covered=covered,
                    query=query,
                    alternative_segments=candidates[column + 1 : column + 4],
                    include_household=include_household,
                    session_number=session_number,
                ),
                covered,
            )
    return None, ()


def _integration_steps(
    components: tuple[PlanComponent, ...],
    *,
    strategy: PlanStrategy,
) -> tuple[IntegrationStep, ...]:
    by_role: dict[str, PlanComponent] = {}
    for component in components:
        for role in component.capabilities:
            by_role.setdefault(role, component)
    steps: list[IntegrationStep] = []
    lift = by_role.get("lift")
    hold = by_role.get("hold")
    roll = by_role.get("roll")
    route = by_role.get("route")
    support = by_role.get("support")
    if lift is not None and hold is not None and lift.component_id != hold.component_id:
        steps.append(
            IntegrationStep(
                step_id="integration-lift-hold",
                instruction=(
                    f"Attach the {hold.title} to the moving end of the "
                    f"{lift.title}. Test that it opens and closes before you "
                    "add the load."
                ),
                verification=(
                    "The grabber opens and closes and the lift still moves "
                    "freely."
                ),
                connects=(lift.component_id, hold.component_id),
                why=(
                    "The two build guides show the parts separately; the join "
                    "is a proposal, not a source step."
                ),
                review_state="needs_coach_review",
            )
        )
    carrying = lift or hold
    if carrying is not None and roll is not None:
        steps.append(
            IntegrationStep(
                step_id="integration-load-cart",
                instruction=(
                    f"Place the {carrying.title} on the {roll.title}, or set "
                    "them side by side if the cart tips. Load the game object "
                    "and try one slow move."
                ),
                verification=(
                    "The model stays upright and the load reaches the next "
                    "place without falling."
                ),
                connects=(carrying.component_id, roll.component_id),
                why=(
                    "This connection is not in either guide. Try it, then ask "
                    "a coach to check the balance."
                ),
                review_state="needs_coach_review",
            )
        )
    if route is not None and components:
        other = next(
            (component for component in components if component is not route),
            None,
        )
        if other is not None:
            steps.append(
                IntegrationStep(
                    step_id="integration-route",
                    instruction=(
                        f"Lay the {route.title} path on the floor and put the "
                        f"{other.title} at the start. Move it to the goal."
                    ),
                    verification="The path is clear from start to finish.",
                    connects=(route.component_id, other.component_id),
                    why=(
                        "The path and the moving build come from different "
                        "guides; the game layout is a proposal."
                    ),
                    review_state="needs_coach_review",
                )
            )
    if support is not None and components:
        other = next(
            (component for component in components if component is not support),
            None,
        )
        if other is not None:
            steps.append(
                IntegrationStep(
                    step_id="integration-support",
                    instruction=(
                        f"Put the {other.title} on the {support.title} base. "
                        "If the base is too small, try a wider one."
                    ),
                    verification="The build does not wobble when you play.",
                    connects=(support.component_id, other.component_id),
                    why=(
                        "The base is an optional add-on; the connection is a "
                        "proposal for the child to test."
                    ),
                    review_state="needs_coach_review",
                )
            )
    if not steps and len(components) >= 2 and strategy != "simple":
        first, second = components[0], components[1]
        steps.append(
            IntegrationStep(
                step_id="integration-generic",
                instruction=(
                    f"Put the {first.title} and the {second.title} side by "
                    "side. Try the game before you connect anything."
                ),
                verification="You can play one round without the parts falling apart.",
                connects=(first.component_id, second.component_id),
                why=(
                    "No guide shows a direct connection. Side-by-side play is "
                    "the safest first test."
                ),
                review_state="needs_coach_review",
            )
        )
    return tuple(steps)


def _all_parts(components: tuple[PlanComponent, ...]) -> tuple[PlanPart, ...]:
    seen: set[tuple[str | None, str | None]] = set()
    rows: list[PlanPart] = []
    for component in components:
        for part in component.parts:
            key = (part.part_id, part.color)
            if key in seen:
                continue
            seen.add(key)
            rows.append(part)
    return tuple(rows)


def _all_household(
    components: tuple[PlanComponent, ...],
) -> tuple[HouseholdConversion, ...]:
    seen: set[tuple[str, str]] = set()
    rows: list[HouseholdConversion] = []
    for component in components:
        for conversion in component.household:
            key = (conversion.household_id, conversion.for_part)
            if key in seen:
                continue
            seen.add(key)
            rows.append(conversion)
    return tuple(rows)


def _strategy_question(
    intent: GameIntent,
    components: tuple[PlanComponent, ...],
    core: PlanComponent | None,
    answer: str | None,
) -> PlanQuestion:
    choices: list[PlanChoice] = []
    if core is not None and len(intent.roles) > len(core.capabilities):
        choices.append(
            PlanChoice(
                choice_id="strategy-core",
                label=f"Use {core.title} and add what is missing",
                value="core",
                description=(
                    "Start from the closest single guide, then add only the "
                    "components the game still needs."
                ),
            )
        )
    choices.append(
        PlanChoice(
            choice_id="strategy-split",
            label="Split it into parts",
            value="split",
            description=(
                "Use a separate reviewed build for each job: "
                + ", ".join(ROLE_LABELS[role] for role in intent.roles)
                + "."
            ),
        )
    )
    choices.append(
        PlanChoice(
            choice_id="strategy-simple",
            label="Keep it simple",
            value="simple",
            description="Use one reviewed build and skip the extra add-ons.",
        )
    )
    return PlanQuestion(
        question_id="strategy",
        kind="strategy",
        prompt="How should we put the game together?",
        choices=tuple(choices),
        why=(
            "There is more than one reviewed path. The child should choose "
            "the one that matches the game they imagine."
        ),
        answer=answer,
    )


def _household_question(
    household: tuple[HouseholdConversion, ...],
    parts: tuple[PlanPart, ...],
    answer: str | None,
) -> PlanQuestion:
    missing = sum(1 for part in parts if part.state == "missing")
    needed = any(item.needed for item in household)
    prompt = (
        "A few parts are missing. Should I show household swaps?"
        if needed
        else "Should I show how to turn household items into parts?"
    )
    return PlanQuestion(
        question_id="household",
        kind="household",
        prompt=prompt,
        choices=(
            PlanChoice(
                choice_id="household-yes",
                label="Yes, show me how",
                value="yes",
                description=(
                    f"Use {len(household)} authored converter idea(s) for "
                    f"{missing} missing part(s)."
                ),
            ),
            PlanChoice(
                choice_id="household-no",
                label="No, LEGO parts only",
                value="no",
                description="Leave the missing rows for a coach to fill.",
            ),
        ),
        why=(
            "A household swap is a real build step, not a pretend part. The "
            "child can choose whether to use it."
        ),
        answer=answer,
    )


def _load_question(intent: GameIntent, answer: str | None) -> PlanQuestion:
    load = intent.load or "the game object"
    return PlanQuestion(
        question_id="load",
        kind="load",
        prompt="What should the game pick up or move?",
        choices=(
            PlanChoice(
                "load-soft",
                "A soft toy",
                "a soft toy",
                "Light and safe to grab.",
            ),
            PlanChoice(
                "load-brick",
                "A LEGO brick",
                "a LEGO brick",
                "Fits the grabber and is easy to see.",
            ),
            PlanChoice(
                "load-house",
                "A small household item",
                "a small household item",
                "Check with a coach first.",
            ),
            PlanChoice(
                "load-own",
                f"Something else: {load}",
                load,
                "Use the child's own load.",
            ),
        ),
        why=(
            "The load changes how strong the grabber and the lift must be."
        ),
        answer=answer,
    )


def _goal_question(intent: GameIntent, answer: str | None) -> PlanQuestion:
    return PlanQuestion(
        question_id="goal",
        kind="goal",
        prompt="Where does the game move the load?",
        choices=(
            PlanChoice(
                "goal-lift",
                "Lift it up and put it down",
                "lift and put down",
                "No path. The bigger approach keeps one build.",
            ),
            PlanChoice(
                "goal-line",
                "Carry it to a finish line",
                "finish line",
                "The bigger approach adds a path.",
            ),
            PlanChoice(
                "goal-target",
                "Drop it in a target",
                "target",
                "The bigger approach adds a target.",
            ),
            PlanChoice(
                "goal-side",
                "Keep the parts side by side",
                "side by side",
                "No path. The simplest first test.",
            ),
        ),
        why=(
            "A finish line or target adds a path or target in the bigger "
            "approach. Simple first try keeps one build."
        ),
        answer=answer,
    )


def _goal_extra_roles(
    intent: GameIntent,
    goal: str | None,
) -> tuple[str, ...]:
    """Optional components that the chosen play goal adds to a bigger plan."""
    if goal == "finish line":
        return ("route",)
    if goal == "target":
        return ("aim",)
    if goal in {"lift and put down", "side by side"}:
        # These goals do not need a path or target. Keep a base if one is
        # already the plan's optional add-on.
        return tuple(
            role for role in intent.optional_roles if role == "support"
        )
    return intent.optional_roles


def _questions(
    intent: GameIntent,
    components: tuple[PlanComponent, ...],
    integration_steps: tuple[IntegrationStep, ...],
    household: tuple[HouseholdConversion, ...],
    parts: tuple[PlanPart, ...],
    *,
    strategy: PlanStrategy,
    core: PlanComponent | None,
    answers: Mapping[str, str],
) -> tuple[PlanQuestion, ...]:
    rows: list[PlanQuestion] = []
    needs_strategy = (
        core is not None and len(intent.roles) > len(core.capabilities)
    ) or (len(intent.roles) > 1 and strategy == "split")
    if needs_strategy:
        rows.append(
            _strategy_question(
                intent, components, core, answers.get("strategy")
            )
        )
    if any(item.needed for item in household):
        rows.append(
            _household_question(
                household,
                parts,
                answers.get("household"),
            )
        )
    if any(role in {"lift", "hold"} for role in intent.roles):
        rows.append(_load_question(intent, answers.get("load")))
    if any(role in {"roll", "route", "aim"} for role in intent.roles):
        rows.append(_goal_question(intent, answers.get("goal")))
    if integration_steps and "connection" not in answers:
        rows.append(
            PlanQuestion(
                question_id="connection",
                kind="connection",
                prompt="The guides do not show how to join the parts. How should we try it?",
                choices=(
                    PlanChoice(
                        "connection-try",
                        "Try connecting them",
                        "try",
                        "Follow the proposed step and test the balance.",
                    ),
                    PlanChoice(
                        "connection-side",
                        "Keep them side by side",
                        "side by side",
                        "Play one round before joining anything.",
                    ),
                    PlanChoice(
                        "connection-coach",
                        "Ask a coach to help",
                        "coach",
                        "A coach checks the join before play.",
                    ),
                ),
                why=(
                    "A join that is not in a build guide is a proposal. The "
                    "child should decide how much help to ask for."
                ),
                answer=answers.get("connection"),
            )
        )
    return tuple(rows)


def _next_question(
    questions: tuple[PlanQuestion, ...],
    answers: Mapping[str, str],
) -> PlanQuestion | None:
    for question in questions:
        if question.question_id not in answers:
            return question
    return None


def _alternatives(
    intent: GameIntent,
    strategy: PlanStrategy,
    core: PlanComponent | None,
) -> tuple[AlternativeApproach, ...]:
    rows: list[AlternativeApproach] = []
    if core is not None and len(intent.roles) > len(core.capabilities):
        rows.append(
            AlternativeApproach(
                approach_id="approach-core",
                title="Closest build plus add-ons",
                summary=(
                    f"Start with {core.title} and add only the missing "
                    "component."
                ),
                strategy="core",
                when_to_use="Use this when the closest build already looks right.",
            )
        )
    if len(intent.roles) > 1:
        rows.append(
            AlternativeApproach(
                approach_id="approach-split",
                title="Split into component builds",
                summary=(
                    "Build one reviewed component for each job: "
                    + ", ".join(ROLE_LABELS[role] for role in intent.roles)
                    + "."
                ),
                strategy="split",
                when_to_use=(
                    "Use this when the exact game is not in the guide, but the "
                    "parts are."
                ),
            )
        )
    rows.append(
        AlternativeApproach(
            approach_id="approach-simple",
            title="Simplest first try",
            summary="Use one reviewed build and skip the extra add-ons.",
            strategy="simple",
            when_to_use="Use this when the child wants a quick first win.",
        )
    )
    if "roll" not in intent.roles or "route" not in intent.roles:
        rows.append(
            AlternativeApproach(
                approach_id="approach-bigger",
                title="Add a path and a goal",
                summary=(
                    "Keep the current build and add the path or target the "
                    "goal needs. An unset goal becomes a finish line."
                ),
                strategy="bigger",
                when_to_use=(
                    "Use this when the mechanism works but the game needs a "
                    "win condition."
                ),
            )
        )
    return tuple(rows)


def _review_state(
    components: tuple[PlanComponent, ...],
    integration_steps: tuple[IntegrationStep, ...],
    household: tuple[HouseholdConversion, ...],
    parts: tuple[PlanPart, ...],
    next_question: PlanQuestion | None,
    *,
    approved: bool,
) -> ReviewState:
    if approved:
        return "approved"
    if not components:
        return "needs_clarification"
    if next_question is not None:
        return "needs_clarification"
    if (
        integration_steps
        or household
        or any(part.state == "missing" for part in parts)
    ):
        return "needs_coach_review"
    return "grounded"


def _caveats(
    components: tuple[PlanComponent, ...],
    integration_steps: tuple[IntegrationStep, ...],
    parts: tuple[PlanPart, ...],
) -> tuple[str, ...]:
    rows: list[str] = []
    if not components:
        rows.append(
            "I could not match a reviewed component yet. Name the main action "
            "(lift, grab, move, aim, or make a path) and try again."
        )
        return tuple(rows)
    if integration_steps:
        rows.append(
            "The joins between builds are proposals. Test them slowly and ask "
            "a coach to check the balance."
        )
    if any(part.state == "missing" for part in parts):
        rows.append(
            "Some parts are not in the counted inventory. Use a reviewed swap, "
            "a household conversion, or ask a coach."
        )
    if len(components) > 1:
        rows.append(
            "If the first combination does not work, switch to another "
            "approach. The plan is allowed to change."
        )
    if not rows:
        rows.append("Every step comes from a reviewed build guide.")
    return tuple(rows)


def _reasoning(
    intent: GameIntent,
    components: tuple[PlanComponent, ...],
    core: PlanComponent | None,
    strategy: PlanStrategy,
    integration_steps: tuple[IntegrationStep, ...],
) -> tuple[str, ...]:
    rows: list[str] = [
        "Parsed request: "
        + (", ".join(intent.capabilities) or "no reviewed function words")
        + (f"; load: {intent.load}" if intent.load else "")
        + "."
    ]
    for query in intent.queries:
        rows.append(
            f"Retrieval query for {query.role}: {query.text!r} -> "
            + (", ".join(query.expected_builds) or "no reviewed build")
            + "."
        )
    if core is not None:
        rows.append(
            f"Closest single guide is {core.title}; it covers "
            + ", ".join(core.capabilities)
            + "."
        )
    rows.append(
        f"Chosen strategy: {strategy}. Components: "
        + ", ".join(component.title for component in components)
        + "."
    )
    if integration_steps:
        rows.append(
            f"{len(integration_steps)} join(s) are proposals, not source "
            "steps, so they are marked for coach review."
        )
    return tuple(rows)


def _can_approve(
    components: tuple[PlanComponent, ...],
    household: tuple[HouseholdConversion, ...],
    answers: Mapping[str, str],
    next_question: PlanQuestion | None,
) -> bool:
    if not components:
        return False
    if next_question is not None and next_question.question_id in {
        "strategy",
        "household",
    }:
        return False
    needs_household_answer = any(item.needed for item in household)
    return not (
        needs_household_answer
        and answers.get("household") not in {"yes", "no"}
    )


def _plan_id(
    idea: str,
    strategy: PlanStrategy,
    answers: Mapping[str, str],
    components: tuple[PlanComponent, ...],
) -> str:
    return canonical_hash(
        {
            "schema": "game-build-plan-1",
            "idea": idea,
            "strategy": strategy,
            "answers": sorted(answers.items()),
            "builds": [component.build_id for component in components],
        }
    )[:16]


def build_game_plan(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    child: LearnerProfile | None = None,
    age_band: AgeBand = "builder",
    answers: Mapping[str, str] | None = None,
    strategy: PlanStrategy = "core",
    selected_builds: Mapping[str, str] | None = None,
    include_household: bool = True,
    approved: bool = False,
    session_number: int = 5,
) -> GameBuildPlan:
    """Parse an idea, retrieve component builds, and compose a plan.

    ``strategy`` is a hint, not a cage: when the request has no single build
    that covers enough of the idea, the planner falls back to ``split``.
    """
    inventory = inventory or inventory_from_availability()
    child = child or LearnerProfile(kind="child", age_band=age_band)
    answers = dict(answers or {})
    selected_builds = dict(selected_builds or {})
    if "strategy" in answers:
        candidate = answers["strategy"]
        if candidate in {"core", "split", "simple", "bigger"}:
            strategy = candidate  # type: ignore[assignment]
    if answers.get("household") == "no":
        include_household = False
    intent = parse_game_request(text, inventory=inventory, age_band=age_band)
    max_pages: int | None | Literal["auto"] = (
        3 if strategy == "simple" else "auto"
    )
    core, covered = (
        _core_component(
            intent,
            inventory,
            child,
            session_number=session_number,
            max_pages=max_pages,
            selected_builds=selected_builds,
            include_household=include_household,
        )
        if strategy in {"core", "split", "simple", "bigger"}
        else (None, ())
    )
    if strategy == "split":
        core = None
        covered = ()
    if (
        strategy == "bigger"
        and "core" not in selected_builds
        and any(role in selected_builds for role in intent.roles)
    ):
        # The child already has a split plan: keep those components and add
        # the path/goal layer instead of collapsing back to a new core.
        core = None
        covered = ()
    components: list[PlanComponent] = []
    used: set[str] = set()
    if core is not None:
        components.append(core)
        used.add(core.build_id)
    if strategy == "simple":
        if core is None:
            fallback = rank_segments(
                intent.idea,
                inventory,
                session_number=session_number,
                max_pages=max_pages,
                limit=4,
            )
            if fallback:
                core = _component_from_segment(
                    fallback[0],
                    inventory,
                    child,
                    role="core",
                    roles_covered=intent.roles or ("support",),
                    query=None,
                    alternative_segments=fallback[1:4],
                    include_household=include_household,
                    session_number=session_number,
                )
                components = [core]
                used.add(core.build_id)
    else:
        for role in intent.roles:
            if role in covered:
                continue
            component = _retrieval_components(
                intent,
                inventory,
                child,
                session_number=session_number,
                max_pages=max_pages,
                selected_builds=selected_builds,
                include_household=include_household,
                used_build_ids=used,
                role=role,
                roles_covered=(role,),
            )
            if component is not None:
                components.append(component)
                used.add(component.build_id)
        if strategy == "bigger":
            for role in _goal_extra_roles(intent, answers.get("goal")):
                if role in covered or any(
                    role in component.capabilities for component in components
                ):
                    continue
                component = _retrieval_components(
                    intent,
                    inventory,
                    child,
                    session_number=session_number,
                    max_pages=max_pages,
                    selected_builds=selected_builds,
                    include_household=include_household,
                    used_build_ids=used,
                    role=role,
                    roles_covered=(role,),
                )
                if component is not None:
                    components.append(component)
                    used.add(component.build_id)
    if not components:
        # Last resort: still show the closest grounded build rather than an
        # empty plan. The questions make the uncertainty visible.
        fallback = rank_segments(
            intent.idea,
            inventory,
            session_number=session_number,
            max_pages=max_pages,
            limit=1,
        )
        if fallback:
            components.append(
                _component_from_segment(
                    fallback[0],
                    inventory,
                    child,
                    role="core",
                    roles_covered=intent.roles or (),
                    query=None,
                    alternative_segments=(),
                    include_household=include_household,
                    session_number=session_number,
                )
            )
    component_tuple = tuple(components)
    integration = _integration_steps(component_tuple, strategy=strategy)
    parts = _all_parts(component_tuple)
    household = _all_household(component_tuple) if include_household else ()
    questions = _questions(
        intent,
        component_tuple,
        integration,
        household,
        parts,
        strategy=strategy,
        core=core,
        answers=answers,
    )
    next_question = _next_question(questions, answers)
    can_approve = _can_approve(
        component_tuple, household, answers, next_question
    )
    review_state = _review_state(
        component_tuple,
        integration,
        household,
        parts,
        next_question,
        approved=approved and can_approve,
    )
    title = _title_case(text)
    summary = (
        f"A game that {text.strip().rstrip('.')}."
        if text.strip()
        else "A game built from reviewed components."
    )
    goal = (
        "Build "
        + ", ".join(component.title for component in component_tuple)
        + " and test them together."
    )
    all_safety: list[str] = []
    all_tools: list[str] = []
    for component in component_tuple:
        all_safety.extend(component.safety)
        all_tools.extend(component.tools)
    for conversion in household:
        all_safety.extend(conversion.hazards)
        all_tools.extend(conversion.tools)
    safety = tuple(dict.fromkeys(item for item in all_safety if item))
    citations = tuple(
        dict.fromkeys(
            f"{component.build_id} pages "
            + ", ".join(str(page) for page in component.pages)
            for component in component_tuple
        )
    )
    plan = GameBuildPlan(
        schema_version="game-build-plan-1",
        plan_id=_plan_id(text, strategy, answers, component_tuple),
        plan_version=1,
        idea=text,
        title=title,
        summary=summary,
        goal=goal,
        age_band=age_band,
        strategy=strategy,
        intent=intent,
        components=component_tuple,
        integration_steps=integration,
        questions=questions,
        next_question=next_question,
        alternatives=_alternatives(intent, strategy, core),
        household=household,
        safety=safety,
        caveats=_caveats(component_tuple, integration, parts),
        reasoning=_reasoning(
            intent, component_tuple, core, strategy, integration
        ),
        answers=answers,
        review_state=review_state,
        can_approve=can_approve,
        approved=approved and can_approve,
        citations=citations,
    )
    return plan


def plan_reply(plan: GameBuildPlan) -> str:
    """A short, warm reply that names what the planner actually found."""
    if not plan.components:
        return (
            "I could not find a reviewed build for that idea yet. Can you "
            "describe the main action, such as lift, grab, roll, or aim?"
        )
    names = ", ".join(component.title for component in plan.components)
    if plan.next_question is not None:
        return (
            f"I found {names}. {plan.next_question.prompt} "
            "You can change the plan after you choose."
        )
    if plan.review_state == "needs_coach_review":
        return (
            f"The plan uses {names}. The joins and any household swaps are "
            "marked for a coach to check before you build."
        )
    if plan.approved:
        return f"Great. The approved plan uses {names}. Start with the first component."
    return f"The plan is ready. It uses {names}."


def known_plan_part_ids(plan: GameBuildPlan) -> frozenset[str]:
    """Every design ID in the plan that is a real reviewed catalog part."""
    known = known_design_ids()
    return frozenset(
        part.part_id
        for component in plan.components
        for part in component.parts
        if part.part_id in known
    )
