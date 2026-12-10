"""Data-driven game-family routing.

Families live in ``data/ontology/game-families.json``. A family supplies
phrases, words, capabilities, preferred builds, and preferred seeds. Routing
scores the request against those values; a preferred build or seed is a boost,
not a hard override, so capability and text evidence can still win.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from bioglow.build_lab.build_case import composition_for_build, resolve_composition
from bioglow.build_lab.capabilities import (
    CAPABILITY_WORDS,
    MIN_AVAILABILITY,
    MIN_SCORE,
    authored_composition_for_build,
    best_build_match,
    build_index,
    capabilities_for_text,
    is_passenger_pickup,
    is_passenger_ride,
    rank_builds,
    specific_build_match,
)
from bioglow.build_lab.content import (
    Composition,
    ContentPack,
    default_content_pack,
)
from bioglow.build_lab.types import InventorySnapshot
from bioglow.build_lab.words import normalise, singular, tokens

FAMILIES_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "ontology"
    / "game-families.json"
)

# A single shared capability is weak evidence: "pick up trash" is a hold game,
# not automatically a crane. Two capability hits, a phrase, or a word clear the
# bar; the threshold is intentionally data-tunable through the weights.
MIN_FAMILY_SCORE = 0.5


@dataclass(frozen=True)
class FamilyWeights:
    phrase: float
    word: float
    capability: float
    build_boost: float
    seed_boost: float


@dataclass(frozen=True)
class GameFamily:
    family_id: str
    title: str
    phrases: tuple[str, ...]
    words: tuple[str, ...]
    capabilities: frozenset[str]
    builds: tuple[str, ...]
    candidate_builds: tuple[str, ...]
    seeds: tuple[str, ...]
    priority: int = 0
    passenger_pickup: bool = False
    passenger_ride: bool = False
    whole_build: bool = False


@dataclass(frozen=True)
class FamilyMatch:
    family_id: str
    title: str
    seed_id: str
    composition_title: str
    matched: tuple[str, ...]
    score: float = 0.0


def _strings(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise ValueError(f"family {field} must be a list of non-empty strings")
    return tuple(value)


@cache
def load_family_data() -> tuple[tuple[GameFamily, ...], FamilyWeights]:
    """Load and validate the reviewed family table."""
    try:
        raw = json.loads(FAMILIES_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"missing family data: {FAMILIES_PATH}") from error
    if not isinstance(raw, dict):
        raise ValueError("family data must be a JSON object")

    weights_raw = raw.get("weights") or {}
    weights = FamilyWeights(
        phrase=float(weights_raw.get("phrase", 1.0)),
        word=float(weights_raw.get("word", 0.6)),
        capability=float(weights_raw.get("capability", 0.35)),
        build_boost=float(weights_raw.get("build_boost", 0.16)),
        seed_boost=float(weights_raw.get("seed_boost", 0.25)),
    )
    known_builds = {profile.build_id for profile in build_index().builds}
    known_capabilities = set(CAPABILITY_WORDS)
    pack = default_content_pack()
    families: list[GameFamily] = []
    seen: set[str] = set()
    rows = raw.get("families")
    if not isinstance(rows, list) or not rows:
        raise ValueError("family data needs at least one family")
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each family must be an object")
        family_id = str(row.get("family_id") or "")
        title = str(row.get("title") or "")
        if not family_id or not title:
            raise ValueError("each family needs a family_id and title")
        if family_id in seen:
            raise ValueError(f"duplicate family_id {family_id!r}")
        seen.add(family_id)
        phrases = _strings(row.get("phrases", []), f"{family_id}.phrases")
        words = _strings(row.get("words", []), f"{family_id}.words")
        if not phrases and not words:
            raise ValueError(f"family {family_id!r} needs a phrase or word")
        capabilities = frozenset(
            _strings(row.get("capabilities", []), f"{family_id}.capabilities")
        )
        unknown_capabilities = capabilities - known_capabilities
        if unknown_capabilities:
            raise ValueError(
                f"family {family_id!r} has unknown capabilities "
                f"{sorted(unknown_capabilities)}"
            )
        builds = _strings(row.get("builds", []), f"{family_id}.builds")
        candidate_builds = _strings(
            row.get("candidate_builds", []),
            f"{family_id}.candidate_builds",
        )
        unknown_builds = (set(builds) | set(candidate_builds)) - known_builds
        if unknown_builds:
            raise ValueError(
                f"family {family_id!r} has unknown builds {sorted(unknown_builds)}"
            )
        seeds = _strings(row.get("seeds", []), f"{family_id}.seeds")
        for seed_id in seeds:
            if resolve_composition(pack, seed_id, 5) is None:
                raise ValueError(
                    f"family {family_id!r} has unknown seed {seed_id!r}"
                )
        priority = row.get("priority", 0)
        if not isinstance(priority, int):
            raise ValueError(f"family {family_id!r} priority must be an integer")
        passenger_pickup = row.get("passenger_pickup", False)
        if not isinstance(passenger_pickup, bool):
            raise ValueError(
                f"family {family_id!r} passenger_pickup must be a boolean"
            )
        passenger_ride = row.get("passenger_ride", False)
        if not isinstance(passenger_ride, bool):
            raise ValueError(
                f"family {family_id!r} passenger_ride must be a boolean"
            )
        whole_build = row.get("whole_build", False)
        if not isinstance(whole_build, bool):
            raise ValueError(
                f"family {family_id!r} whole_build must be a boolean"
            )
        families.append(
            GameFamily(
                family_id=family_id,
                title=title,
                phrases=phrases,
                words=words,
                capabilities=capabilities,
                builds=builds,
                candidate_builds=candidate_builds,
                seeds=seeds,
                priority=priority,
                passenger_pickup=passenger_pickup,
                passenger_ride=passenger_ride,
                whole_build=whole_build,
            )
        )
    families.sort(key=lambda family: (family.priority, family.family_id))
    return tuple(families), weights


def _family_score(
    family: GameFamily,
    text: str,
    weights: FamilyWeights,
    text_capabilities: frozenset[str] | None = None,
) -> tuple[float, tuple[str, ...]]:
    normalised = f" {normalise(text)} "
    words = tokens(text)
    score = 0.0
    matched: list[str] = []
    for phrase in family.phrases:
        alias = normalise(phrase)
        if alias and f" {alias} " in normalised:
            score += weights.phrase
            matched.append(phrase)
    for word in family.words:
        alias = normalise(word)
        if alias and singular(alias) in words:
            score += weights.word
            matched.append(word)
    capabilities = (
        text_capabilities
        if text_capabilities is not None
        else capabilities_for_text(text)
    )
    for capability in sorted(family.capabilities & capabilities):
        score += weights.capability
        matched.append(f"capability:{capability}")
    if family.passenger_pickup and is_passenger_pickup(text):
        score += weights.phrase
        matched.append("passenger_pickup")
    if family.passenger_ride and is_passenger_ride(text):
        score += weights.phrase
        matched.append("passenger_ride")
    return score, tuple(matched)


def matching_families_for_text(
    text: str,
    inventory: InventorySnapshot | None = None,
) -> tuple[GameFamily, ...]:
    """Return all threshold-clearing families as evidence, not a winner."""
    families, weights = load_family_data()
    capabilities = capabilities_for_text(text)
    scored = [
        (_family_score(family, text, weights, capabilities)[0], family)
        for family in families
    ]
    positive = [
        (score, family)
        for score, family in scored
        if score >= MIN_FAMILY_SCORE
    ]
    if not positive:
        return ()
    positive.sort(
        key=lambda item: (-item[0], item[1].priority, item[1].family_id)
    )
    if inventory is not None:
        named = specific_build_match(
            text, inventory=inventory
        ) or best_build_match(text, inventory=inventory)
        if (
            named is not None
            and named.matched_aliases
        ):
            # A reviewed alias such as "pick up trash" names a build directly.
            # Exclude families that only share the verb; keep any family that
            # explicitly owns the named build.
            positive = [
                (score, family)
                for score, family in positive
                if named.build_id in family.builds
            ]
    return tuple(family for _score, family in positive)


def family_for_text(
    text: str,
    inventory: InventorySnapshot | None = None,
) -> GameFamily | None:
    """Return the strongest family for legacy single-family session flows."""
    matches = matching_families_for_text(text, inventory=inventory)
    return matches[0] if matches else None


def capabilities_for_family(
    text: str,
    inventory: InventorySnapshot | None = None,
) -> frozenset[str]:
    """Capability evidence from every matching family."""
    return frozenset(
        capability
        for family in matching_families_for_text(text, inventory=inventory)
        for capability in family.capabilities
    )


def match_family(
    text: str,
    pack: ContentPack,
    inventory: InventorySnapshot,
    session_number: int,
    *,
    viable_build: Callable[[str], bool] | None = None,
) -> FamilyMatch | None:
    """Route a request through the family's capabilities, builds, and seeds.

    ``viable_build`` lets the caller reject a build that the grounding layer
    cannot turn into steps, so the routed seed and the grounded segment agree.
    """
    family = family_for_text(text, inventory=inventory)
    if family is None:
        return None
    _, weights = load_family_data()
    matched = _family_score(family, text, weights)[1]
    query_capabilities = capabilities_for_text(text) | family.capabilities
    ranked = rank_builds(
        text, inventory=inventory, capabilities=query_capabilities
    )
    best: tuple[float, Composition] | None = None
    for match in ranked:
        if match.score < MIN_SCORE or match.availability < MIN_AVAILABILITY:
            continue
        if viable_build is not None and not viable_build(match.build_id):
            continue
        if not (
            match.matched_capabilities
            or match.matched_aliases
            or match.text_score > 0
        ):
            continue
        composition = authored_composition_for_build(pack, match.build_id)
        if composition is None:
            composition = composition_for_build(match.build_id, session_number)
        if composition is None:
            continue
        score = match.score
        if match.build_id in family.builds:
            score += weights.build_boost
        if composition.composition_id in family.seeds:
            score += weights.seed_boost
        if best is None or score > best[0]:
            best = (score, composition)
    if best is not None:
        score, composition = best
        return FamilyMatch(
            family_id=family.family_id,
            title=family.title,
            seed_id=composition.composition_id,
            composition_title=composition.title,
            matched=matched,
            score=score,
        )
    # A seed whose source build is not ranked still gets a reviewed fallback.
    family_score = _family_score(family, text, weights)[0]
    for seed_id in family.seeds:
        composition = resolve_composition(pack, seed_id, session_number)
        if composition is not None:
            return FamilyMatch(
                family_id=family.family_id,
                title=family.title,
                seed_id=composition.composition_id,
                composition_title=composition.title,
                matched=matched,
                score=family_score + weights.seed_boost,
            )
    return None
