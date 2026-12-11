"""Corpus index and capability ranking for authored builds.

The free-text matcher decides whether an idea is already one of the composed
games. When it is not, this module answers the next question: which authored
build is the closest and most buildable case?

The index is local and deterministic. Capabilities are a finite function
vocabulary (lift, route, spin, ride, ...), not a growing list of game nouns.
Each authored build gets one reviewed capability profile; the corpus itself
supplies the parts, pages, and availability.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from bioglow.build_lab.content import (
    Composition,
    ContentPack,
    edge_list,
    inventory_from_availability,
    load_pages,
    load_parts,
)
from bioglow.build_lab.kits import select_kit
from bioglow.build_lab.types import InventorySnapshot
from bioglow.build_lab.words import normalise, singular, tokens

# A finite function lexicon. These are the verbs and everyday phrases a
# grade 2-7 child might use for a mechanism, not the nouns for one particular
# model. Keep it rich: the same lift can be "pick up", "raise", "scoop", or
# "hoist". Capabilities are still a closed vocabulary; a new mechanism is a
# code review, not a model guess.
CAPABILITY_WORDS: Mapping[str, tuple[str, ...]] = {
    "lift": (
        "lift",
        "lifts",
        "lifting",
        "lifted",
        "lift up",
        "lifts up",
        "lifting up",
        "pick up",
        "picks up",
        "picking up",
        "picked up",
        "pickup",
        "scoop",
        "scoops",
        "scooping",
        "scoop up",
        "scoops up",
        "scooping up",
        "raise",
        "raises",
        "raising",
        "raised",
        "elevate",
        "elevates",
        "elevating",
        "elevator",
        "elevators",
        "hoist",
        "hoists",
        "hoisting",
        "crane",
        "cranes",
        "winch",
        "winches",
        "jack",
        "jacks",
        "jack up",
        "pry",
        "pries",
        "prying",
        "weightlifter",
        "weightlifters",
        "boost",
        "boosts",
        "boosting",
        "boost up",
        "pull up",
        "pulls up",
        "pulling up",
    ),
    "hold": (
        "hold",
        "holds",
        "holding",
        "held",
        "hold on",
        "hold up",
        "holds up",
        "holding up",
        "grab",
        "grabs",
        "grabbing",
        "grabber",
        "grabbers",
        "gripper",
        "grippers",
        "grip",
        "grips",
        "gripping",
        "grasp",
        "grasps",
        "grasping",
        "claw",
        "claws",
        "clamp",
        "clamps",
        "clamping",
        "hook",
        "hooks",
        "hooked",
        "catch",
        "catches",
        "catching",
        "pick up",
        "picks up",
        "picking up",
        "picked up",
        "pickup",
        "cradle",
        "cradles",
        "cradling",
        "latch",
        "latches",
        "latching",
        "lock",
        "locks",
        "locking",
        "pinch",
        "pinches",
        "pinching",
        "tongs",
        "tweezers",
        "pincer",
        "pincers",
        "suction",
        "sticky",
        "hang",
        "hangs",
        "hanging",
        "suspend",
        "suspends",
        "suspending",
        "contain",
        "contains",
        "containing",
        "trap",
        "traps",
        "trapping",
    ),
    "route": (
        "maze",
        "mazes",
        "labyrinth",
        "labyrinths",
        "path",
        "paths",
        "route",
        "routes",
        "routing",
        "wall",
        "walls",
        "escape",
        "escapes",
        "escaping",
        "navigate",
        "navigates",
        "navigating",
        "navigation",
        "direction",
        "directions",
        "corridor",
        "corridors",
        "tunnel",
        "tunnels",
        "track",
        "tracks",
        "trail",
        "trails",
        "road",
        "roads",
        "street",
        "streets",
        "map",
        "maps",
        "exit",
        "exits",
        "entrance",
        "entrances",
        "dead end",
        "dead ends",
        "obstacle",
        "obstacles",
        "obstacle course",
        "find way",
        "find the way",
        "get through",
        "get out",
        "way out",
    ),
    "spin": (
        "spin",
        "spins",
        "spinning",
        "spun",
        "rotate",
        "rotates",
        "rotating",
        "rotation",
        "twirl",
        "twirls",
        "twirling",
        "whirl",
        "whirls",
        "whirling",
        "swirl",
        "swirls",
        "swirling",
        "revolve",
        "revolves",
        "revolving",
        "circle",
        "circles",
        "circling",
        "circular",
        "carousel",
        "carousels",
        "merry-go-round",
        "merry go round",
        "ferris",
        "ferris wheel",
        "ferris wheels",
        "teacup",
        "teacups",
        "turntable",
        "turntables",
        "spinner",
        "spinners",
        "fidget spinner",
        "windmill",
        "windmills",
        "roundabout",
        "roundabouts",
        "turn around",
        "turning around",
    ),
    "ride": (
        "ride",
        "rides",
        "riding",
        "rode",
        "ridden",
        "joyride",
        "passenger",
        "passengers",
        "bus",
        "buses",
        "car",
        "cars",
        "cart",
        "carts",
        "wagon",
        "wagons",
        "train",
        "trains",
        "taxi",
        "taxis",
        "truck",
        "trucks",
        "sled",
        "sleds",
        "sleigh",
        "sleighs",
        "scooter",
        "scooters",
        "bike",
        "bikes",
        "bicycle",
        "bicycles",
        "trike",
        "trikes",
        "skateboard",
        "skateboards",
        "roller skate",
        "roller skates",
        "go-kart",
        "go-karts",
        "go-cart",
        "go-carts",
        "cable car",
        "cable cars",
        "carousel",
        "carousels",
        "merry-go-round",
        "merry go round",
        "ferris",
        "ferris wheel",
        "teacup",
        "teacups",
        "roller coaster",
        "roller coasters",
        "coaster",
        "coasters",
        "amusement park",
        "ride-on",
        "journey",
        "journeys",
        "travel",
        "travels",
        "travelling",
        "traveling",
        "commute",
    ),
    "roll": (
        "roll",
        "rolls",
        "rolling",
        "rolled",
        "wheel",
        "wheels",
        "wheeled",
        "axle",
        "axles",
        "tire",
        "tires",
        "tyre",
        "tyres",
        "ramp",
        "ramps",
        "slope",
        "slopes",
        "incline",
        "inclines",
        "downhill",
        "gravity",
        "race",
        "races",
        "racing",
        "racer",
        "racers",
        "drive",
        "drives",
        "driving",
        "driven",
        "vehicle",
        "vehicles",
        "car",
        "cars",
        "bus",
        "buses",
        "cart",
        "carts",
        "truck",
        "trucks",
        "sled",
        "sleds",
        "sleigh",
        "sleighs",
        "bobsled",
        "bobsleds",
        "skateboard",
        "skateboards",
        "roller skate",
        "roller skates",
        "coast",
        "coasts",
        "coasting",
        "glide",
        "glides",
        "gliding",
        "slide",
        "slides",
        "sliding",
        "tumble",
        "tumbles",
        "tumbling",
    ),
    "aim": (
        "aim",
        "aims",
        "aiming",
        "target",
        "targets",
        "goal",
        "goals",
        "throw",
        "throws",
        "throwing",
        "throw at",
        "shoot",
        "shoots",
        "shooting",
        "shot",
        "hit",
        "hits",
        "hitting",
        "score",
        "scores",
        "scoring",
        "bullseye",
        "dart",
        "darts",
        "archery",
        "bow and arrow",
        "basketball",
        "soccer",
        "football",
        "hockey",
        "golf",
        "bowling",
        "bowl",
        "bowls",
        "pinball",
        "swing",
        "swings",
        "swinging",
        "bat",
        "bats",
        "racket",
        "rackets",
        "paddle",
        "paddles",
        "net",
        "nets",
        "hoop",
        "hoops",
        "basket",
        "baskets",
        "precision",
        "accuracy",
        "accurate",
    ),
    "launch": (
        "launch",
        "launches",
        "launching",
        "launched",
        "launcher",
        "launchers",
        "catapult",
        "catapults",
        "sling",
        "slings",
        "slingshot",
        "slingshots",
        "spring",
        "springs",
        "springy",
        "elastic",
        "rubber band",
        "rubber bands",
        "fling",
        "flings",
        "flinging",
        "propel",
        "propels",
        "propelling",
        "projectile",
        "projectiles",
        "fire",
        "fires",
        "firing",
        "fly",
        "flies",
        "flying",
        "jump",
        "jumps",
        "jumping",
        "leap",
        "leaps",
        "leaping",
        "hop",
        "hops",
        "hopping",
        "bounce",
        "bounces",
        "bouncing",
        "pop",
        "pops",
        "popping",
        "burst",
        "bursts",
        "bursting",
        "rocket",
        "rockets",
        "missile",
        "missiles",
        "cannon",
        "cannons",
        "trebuchet",
        "trebuchets",
        "ballista",
        "blast off",
        "take off",
        "eject",
        "ejects",
        "ejecting",
    ),
    "pass": (
        "pass",
        "passes",
        "passing",
        "passed",
        "pass it on",
        "pass along",
        "pass the parcel",
        "relay",
        "relays",
        "checkpoint",
        "checkpoints",
        "gate",
        "gates",
        "handoff",
        "handoffs",
        "hand off",
        "exchange",
        "exchanges",
        "share",
        "shares",
        "sharing",
        "toss",
        "tosses",
        "tossing",
        "give",
        "gives",
        "giving",
        "send",
        "sends",
        "sending",
        "forward",
        "forwards",
        "baton",
        "batons",
    ),
    "support": (
        "tower",
        "towers",
        "platform",
        "platforms",
        "base",
        "bases",
        "support",
        "supports",
        "supporting",
        "bridge",
        "bridges",
        "treehouse",
        "treehouses",
        "tree",
        "trees",
        "stable",
        "stability",
        "strong",
        "strength",
        "structure",
        "structures",
        "frame",
        "frames",
        "foundation",
        "foundations",
        "column",
        "columns",
        "pillar",
        "pillars",
        "beam",
        "beams",
        "arch",
        "arches",
        "span",
        "spans",
        "balance",
        "balances",
        "balancing",
        "stack",
        "stacks",
        "stacking",
        "pile",
        "piles",
        "piling",
        "stand",
        "stands",
        "standing",
        "brace",
        "braces",
        "bracing",
        "buttress",
        "scaffold",
        "scaffolding",
        "cantilever",
        "load-bearing",
        "sturdy",
    ),
    "gear": (
        "gear",
        "gears",
        "cog",
        "cogs",
        "transmission",
        "transmissions",
        "gearing",
        "sprocket",
        "sprockets",
        "gear train",
        "gear trains",
        "gear ratio",
        "gearbox",
        "gearboxes",
        "mechanism",
        "mechanisms",
        "machine",
        "machines",
        "motor",
        "motors",
        "motorised",
        "motorized",
        "powered",
        "wind-up",
        "wind up",
        "clockwork",
        "drive shaft",
        "drive shafts",
        "crank",
        "cranks",
        "cranking",
    ),
    "pulley": (
        "pulley",
        "pulleys",
        "belt",
        "belts",
        "string",
        "strings",
        "cord",
        "cords",
        "rope",
        "ropes",
        "cable",
        "cables",
        "chain",
        "chains",
        "winch",
        "winches",
        "spool",
        "spools",
        "reel",
        "reels",
        "block and tackle",
        "zipline",
        "zip line",
        "clothesline",
        "washing line",
        "fishing line",
        "thread",
        "threads",
    ),
    "sense": (
        "alarm",
        "alarms",
        "motion",
        "motions",
        "movement",
        "movements",
        "sensor",
        "sensors",
        "detect",
        "detects",
        "detecting",
        "detected",
        "detection",
        "snail",
        "snails",
        "light",
        "lights",
        "tripwire",
        "tripwires",
        "trigger",
        "triggers",
        "triggered",
        "triggering",
        "respond",
        "responds",
        "responding",
        "response",
        "responses",
        "react",
        "reacts",
        "reacting",
        "reaction",
        "reactions",
        "proximity",
        "bump",
        "bumps",
        "bumping",
        "noise",
        "noises",
        "sound",
        "sounds",
        "touch",
        "touches",
        "touching",
        "switch",
        "switches",
        "pressure",
        "magnetic",
        "magnet",
        "magnets",
        "metal detector",
        "heat",
        "temperature",
        "smoke",
        "fire alarm",
        "security",
        "burglar",
        "intruder",
        "sense",
        "senses",
        "sensing",
        "feel",
        "feels",
        "feeling",
        "hear",
        "hears",
        "hearing",
        "listen",
        "listens",
        "listening",
        "ultrasonic",
        "infrared",
        "laser",
        "lasers",
        "colour sensor",
        "color sensor",
    ),
}

# One reviewed function profile per authored build. This is the semantic layer
# that the page/part data does not provide on its own. Extend it when a build is
# added; do not add a new synonym for every game noun.
BUILD_CAPABILITIES: Mapping[str, frozenset[str]] = {
    "a-maze-ing": frozenset({"route"}),
    "animal-alarm-session-3": frozenset({"sense"}),
    "avoid-the-edge": frozenset({"route"}),
    "big-bus": frozenset({"ride", "roll"}),
    "big-little-helper": frozenset({"hold", "support"}),
    "bioglow-book-1": frozenset(),
    "bioglow-book-2-inventory": frozenset(),
    "bobsled": frozenset({"ride", "roll"}),
    "bowling-fun": frozenset({"aim"}),
    "cable-car": frozenset({"ride", "roll", "pulley"}),
    "car-launcher": frozenset({"launch", "roll"}),
    "catapult": frozenset({"launch"}),
    "classic-carousel": frozenset({"ride", "spin"}),
    "cooling-fan": frozenset({"spin"}),
    "crazy-floors": frozenset({"route", "support"}),
    "detecting-motion": frozenset({"sense"}),
    "fast-lane": frozenset({"route", "roll"}),
    "flashing-snail": frozenset({"sense"}),
    "free-throw": frozenset({"aim"}),
    "gears": frozenset({"gear"}),
    "go-cart": frozenset({"ride", "roll"}),
    "good-morning-machine": frozenset({"support"}),
    "grabber": frozenset({"hold"}),
    "gravity-car-derby": frozenset({"roll"}),
    "high-stick-hockey": frozenset({"aim"}),
    "high-tech-playground": frozenset({"sense"}),
    "hovering-helicopter": frozenset({"lift", "spin"}),
    "junior-pinball": frozenset({"aim"}),
    "levers": frozenset({"lift"}),
    "literary-randomizer": frozenset(),
    "merry-go-round": frozenset({"ride", "spin"}),
    "mini-mini-golf": frozenset({"aim"}),
    "perfect-swing": frozenset({"aim"}),
    "pulleys": frozenset({"lift", "pulley"}),
    "race-car": frozenset({"ride", "roll"}),
    "spinning-ferris-wheel": frozenset({"ride", "spin"}),
    "trash-monster-machine": frozenset({"hold"}),
    "treehouse-camp-session-4": frozenset({"support"}),
    "twirling-teacups": frozenset({"ride", "spin"}),
    "weightlifter": frozenset({"lift", "hold"}),
    "wheels-and-axles": frozenset({"roll"}),
    "winning-goal": frozenset({"aim"}),
}

BUILD_ALIASES: Mapping[str, tuple[str, ...]] = {
    "detecting-motion": (
        "spot who",
        "spots who",
        "spot someone",
        "spots someone",
        "spot anyone",
        "spots anyone",
        "detect who",
        "detect someone",
        "motion detector",
        "come through",
        "comes through",
        "passes through",
    ),
    "trash-monster-machine": (
        "pick up trash",
        "picks up trash",
        "picking up trash",
        "picked up trash",
        "trash pickup",
        "trash pick up",
        "collect trash",
        "collecting trash",
        "garbage",
        "rubbish",
        "litter",
        "waste",
        "trash",
    ),
    "big-bus": (
        "school bus",
        "school run",
        "school pickup",
        "pick up kids",
        "pick up the kids",
        "pick kids up",
        "collect kids",
        "collect the kids",
        "drop off kids",
        "kids from school",
        "kids to school",
        "children from school",
        "children to school",
        "pick up children",
        "pick up the children",
        "collect children",
        "drop off children",
        "pick up students",
        "collect students",
        "drop off students",
        "pick up passengers",
        "collect passengers",
    ),
}

MIN_SCORE = 0.20
MIN_TEXT_SCORE = 0.25
MIN_AVAILABILITY = 0.50
ALIAS_SCORE = 0.30
_NUMBER = re.compile(r"\d+")
_STOPWORDS = frozenset(
    {
        "a",
        "about",
        "an",
        "and",
        "build",
        "can",
        "child",
        "could",
        "create",
        "for",
        "game",
        "games",
        "give",
        "i",
        "in",
        "it",
        "kid",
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
class BuildProfile:
    build_id: str
    title: str
    capabilities: frozenset[str]
    required_parts: tuple[tuple[str, int], ...]
    title_tokens: frozenset[str]
    body_tokens: frozenset[str]
    alias_phrases: tuple[str, ...]


@dataclass(frozen=True)
class BuildMatch:
    build_id: str
    title: str
    score: float
    capability_score: float
    text_score: float
    availability: float
    matched_capabilities: tuple[str, ...]
    matched_aliases: tuple[str, ...]
    missing_parts: tuple[str, ...]
    part_count: int

    @property
    def buildable(self) -> bool:
        return not self.missing_parts


@dataclass(frozen=True)
class Substitution:
    """One substitute edge for a required design."""

    part_id: str
    parts_per_set: int
    relation: str | None


@dataclass(frozen=True)
class BuildIndex:
    builds: tuple[BuildProfile, ...]
    idf: Mapping[str, float]
    substitutions: Mapping[str, tuple[Substitution, ...]]


# "Pick up" is a lift for a block and a ride for a passenger. These nouns let
# the same verb contribute the passenger reading without teaching the matcher
# every noun in the language; the lift/hold components stay available too.
PASSENGER_NOUNS: frozenset[str] = frozenset(
    {
        "baby",
        "child",
        "children",
        "dad",
        "daughter",
        "family",
        "friend",
        "grandparent",
        "guest",
        "kid",
        "mom",
        "mum",
        "parent",
        "passenger",
        "people",
        "person",
        "pupil",
        "son",
        "student",
        "teen",
        "teenager",
        "toddler",
    }
)

_PICKUP_TOKENS = frozenset(
    {
        "pick",
        "picks",
        "picking",
        "picked",
        "pickup",
        "collect",
        "collects",
        "collecting",
        "collected",
        "drop",
        "drops",
        "dropping",
        "dropped",
    }
)


def is_passenger_pickup(text: str) -> bool:
    """True when "pick up" also means collect people, not only lift an object."""
    ordered = normalise(text).split()
    for index, token in enumerate(ordered):
        if token not in _PICKUP_TOKENS:
            continue
        window = ordered[index + 1 : index + 5]
        if any(singular(item) in PASSENGER_NOUNS for item in window):
            return True
    return False


_RIDE_GIVE_TOKENS = frozenset(
    {
        "give",
        "gives",
        "giving",
        "gave",
        "given",
        "offer",
        "offers",
        "offering",
        "offered",
        "take",
        "takes",
        "taking",
        "took",
        "taken",
    }
)


def is_passenger_ride(text: str) -> bool:
    """True when someone is giving a passenger a ride, not an amusement ride."""
    ordered = normalise(text).split()
    for index, token in enumerate(ordered):
        if token not in _RIDE_GIVE_TOKENS:
            continue
        window = ordered[index + 1 : index + 7]
        if "ride" not in window:
            continue
        if not any(singular(item) in PASSENGER_NOUNS for item in window):
            continue
        ride_index = window.index("ride")
        after = window[ride_index + 1 :]
        if after and after[0] in {"at", "on"}:
            continue
        return True
    return False


def capabilities_for_text(text: str) -> frozenset[str]:
    normalised = f" {normalise(text)} "
    words = tokens(text)
    found: set[str] = set()
    for capability, aliases in CAPABILITY_WORDS.items():
        for alias in aliases:
            alias_text = normalise(alias)
            if not alias_text:
                continue
            if " " in alias_text:
                if f" {alias_text} " in normalised:
                    found.add(capability)
                    break
            elif singular(alias_text) in words:
                found.add(capability)
                break
    # "Pick up" is kept as lift/hold evidence even when a passenger follows:
    # a school run can still need a hold or a lift component. The passenger
    # reading adds ride as additional evidence, it does not erase the others.
    if is_passenger_pickup(text):
        found.add("ride")
    return frozenset(found)


@lru_cache(maxsize=1)
def build_index() -> BuildIndex:
    pages = load_pages().get("builds", [])
    rows = load_parts().get("rows", [])
    parts_by_build: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict):
            continue
        build_id = str(row.get("build_id") or "")
        if build_id:
            parts_by_build[build_id].append(row)

    profiles: list[BuildProfile] = []
    for build in pages:
        if not isinstance(build, dict):
            continue
        build_id = str(build.get("build_id") or "")
        title = str(build.get("title") or build_id)
        build_rows = parts_by_build.get(build_id, [])
        required: Counter[str] = Counter()
        part_names: list[str] = []
        for row in build_rows:
            part_id = str(row.get("candidate_design_id") or "")
            if not part_id or part_id.startswith("not in "):
                continue
            required[part_id] += _quantity(row.get("quantity"))
            part_names.append(str(row.get("candidate_name") or part_id))

        instructions: list[str] = []
        for page in build.get("pages", []):
            if not isinstance(page, dict):
                continue
            instructions.extend(_instructions(page))
            instructions.extend(_verification(page))

        body = " ".join((*part_names, *instructions))
        profiles.append(
            BuildProfile(
                build_id=build_id,
                title=title,
                capabilities=BUILD_CAPABILITIES.get(build_id, frozenset()),
                required_parts=tuple(sorted(required.items())),
                title_tokens=tokens(title),
                body_tokens=tokens(body),
                alias_phrases=tuple(
                    normalise(phrase)
                    for phrase in BUILD_ALIASES.get(build_id, ())
                ),
            )
        )

    document_frequency: Counter[str] = Counter()
    for profile in profiles:
        for token in profile.title_tokens | profile.body_tokens:
            document_frequency[token] += 1
    total = len(profiles)
    idf = {
        token: math.log((total + 1) / (frequency + 1)) + 1.0
        for token, frequency in document_frequency.items()
    }
    return BuildIndex(
        builds=tuple(profiles),
        idf=idf,
        substitutions=_substitutions(),
    )


def rank_builds(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    index: BuildIndex | None = None,
    limit: int | None = None,
    capabilities: frozenset[str] | None = None,
) -> tuple[BuildMatch, ...]:
    corpus = index or build_index()
    snapshot = inventory or inventory_from_availability()
    query_tokens = _query_tokens(text)
    query_capabilities = (
        capabilities
        if capabilities is not None
        else capabilities_for_text(text)
    )
    normalised = f" {normalise(text)} "
    matches: list[BuildMatch] = []
    for profile in corpus.builds:
        availability, missing = _parts_available(
            profile, snapshot, corpus.substitutions
        )
        capability_score = _capability_score(
            query_capabilities, profile.capabilities
        )
        text_score = _text_score(query_tokens, profile, corpus.idf)
        aliases = tuple(
            phrase
            for phrase in profile.alias_phrases
            if f" {phrase} " in normalised
        )
        alias_score = ALIAS_SCORE * min(1, len(aliases))
        if query_capabilities:
            score = (
                0.60 * capability_score
                + 0.20 * availability
                + 0.20 * text_score
            )
        else:
            score = 0.60 * text_score + 0.30 * availability
        score += alias_score
        matches.append(
            BuildMatch(
                build_id=profile.build_id,
                title=profile.title,
                score=score,
                capability_score=capability_score,
                text_score=text_score,
                availability=availability,
                matched_capabilities=tuple(
                    sorted(query_capabilities & profile.capabilities)
                ),
                matched_aliases=aliases,
                missing_parts=missing,
                part_count=len(profile.required_parts),
            )
        )

    ranked = sorted(
        matches,
        key=lambda item: (
            -item.score,
            len(item.missing_parts),
            item.title.casefold(),
            item.build_id,
        ),
    )
    if limit is not None:
        ranked = ranked[:limit]
    return tuple(ranked)


def source_build_id(composition: Composition) -> str | None:
    if composition.source_build_ids:
        return composition.source_build_ids[0]
    kit = select_kit(
        composition.pattern_id, composition.theme_id, composition.kit_id
    )
    return None if kit == "content-pack" else kit


def best_build_match(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    index: BuildIndex | None = None,
) -> BuildMatch | None:
    return _best_match(rank_builds(text, inventory=inventory, index=index))


def specific_build_match(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    index: BuildIndex | None = None,
) -> BuildMatch | None:
    query = _query_tokens(text)
    if not query:
        return None
    for match in rank_builds(text, inventory=inventory, index=index):
        if match.part_count == 0:
            continue
        title_tokens = {
            token for token in tokens(match.title) if token not in _STOPWORDS
        }
        shared = query & title_tokens
        if not title_tokens or not shared:
            continue
        coverage = len(shared) / len(title_tokens)
        distinctive = any(len(token) >= 5 for token in shared)
        if coverage == 1.0 or (coverage >= 0.5 and distinctive):
            return match
    return None


def preferred_build_match(
    text: str,
    *,
    inventory: InventorySnapshot | None = None,
    index: BuildIndex | None = None,
) -> BuildMatch | None:
    named = specific_build_match(text, inventory=inventory, index=index)
    if named is not None and named.availability >= MIN_AVAILABILITY:
        return named
    return best_build_match(text, inventory=inventory, index=index)


def authored_composition_for_build(
    pack: ContentPack, build_id: str
) -> Composition | None:
    for composition in pack.compositions:
        if source_build_id(composition) == build_id:
            return composition
    return None


def nearest_composition(
    text: str,
    pack: ContentPack,
    inventory: InventorySnapshot | None = None,
    *,
    index: BuildIndex | None = None,
) -> tuple[Composition | None, BuildMatch | None]:
    ranked = rank_builds(text, inventory=inventory, index=index)
    for match in ranked:
        if match.score < MIN_SCORE:
            break
        if not _has_evidence(match):
            continue
        if match.availability < MIN_AVAILABILITY:
            continue
        composition = authored_composition_for_build(pack, match.build_id)
        if composition is not None:
            return composition, match
        if match.part_count > 0:
            return None, match
    return None, None


def _best_match(ranked: tuple[BuildMatch, ...]) -> BuildMatch | None:
    for match in ranked:
        if match.score < MIN_SCORE:
            break
        if not _has_evidence(match):
            continue
        if match.part_count == 0:
            continue
        if match.availability < MIN_AVAILABILITY:
            continue
        return match
    return None


def _has_evidence(match: BuildMatch) -> bool:
    return (
        match.capability_score > 0
        or match.text_score >= MIN_TEXT_SCORE
        or bool(match.matched_aliases)
    )


def _query_tokens(text: str) -> frozenset[str]:
    return frozenset(
        token for token in tokens(text) if token not in _STOPWORDS
    )


def _quantity(value: object) -> int:
    match = _NUMBER.search(str(value or ""))
    return int(match.group()) if match else 0


def _instructions(page: dict[str, Any]) -> list[str]:
    action = page.get("spatial_action")
    if not isinstance(action, dict):
        return []
    values = action.get("instructions")
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if value]


def _verification(page: dict[str, Any]) -> list[str]:
    values = page.get("verification")
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if value]


def _substitutions() -> Mapping[str, tuple[Substitution, ...]]:
    edges: dict[str, set[Substitution]] = defaultdict(set)
    for edge in edge_list():
        if not isinstance(edge, dict):
            continue
        source = str(edge.get("from_part_id") or "")
        target = str(edge.get("to_part_id") or "")
        if not source or not target:
            continue
        relation = str(edge.get("relation")) if edge.get("relation") else None
        parts_per_set = int(edge.get("to_quantity") or 1)
        edges[source].add(
            Substitution(
                part_id=target,
                parts_per_set=max(1, parts_per_set),
                relation=relation,
            )
        )
    return {
        source: tuple(
            sorted(
                targets,
                key=lambda item: (
                    item.part_id,
                    item.parts_per_set,
                    item.relation or "",
                ),
            )
        )
        for source, targets in edges.items()
    }


def _capability_score(
    wanted: frozenset[str], offered: frozenset[str]
) -> float:
    if not wanted:
        return 0.0
    return len(wanted & offered) / len(wanted)


def _text_score(
    query: frozenset[str], profile: BuildProfile, idf: Mapping[str, float]
) -> float:
    if not query:
        return 0.0
    denominator = sum(idf.get(token, 1.0) for token in query) or 1.0
    title = sum(
        idf.get(token, 1.0) for token in query & profile.title_tokens
    ) / denominator
    body = sum(
        idf.get(token, 1.0) for token in query & profile.body_tokens
    ) / denominator
    return 0.70 * title + 0.30 * body


def _parts_available(
    profile: BuildProfile,
    inventory: InventorySnapshot,
    substitutions: Mapping[str, tuple[Substitution, ...]],
) -> tuple[float, tuple[str, ...]]:
    total = len(profile.required_parts)
    if total == 0:
        return 1.0, ()
    present = 0
    missing: list[str] = []
    for part_id, required in profile.required_parts:
        coverage = _quantity_in_inventory(part_id, inventory)
        if coverage < required:
            for substitute in substitutions.get(part_id, ()):
                if substitute.relation == "representation_only":
                    continue
                coverage += (
                    _quantity_in_inventory(substitute.part_id, inventory)
                    // substitute.parts_per_set
                )
                if coverage >= required:
                    break
        if coverage >= required:
            present += 1
        else:
            missing.append(part_id)
    return present / total, tuple(missing)


def _quantity_in_inventory(
    part_id: str, inventory: InventorySnapshot
) -> int:
    return sum(int(tier.get(part_id, 0)) for tier in inventory.tiers.values())
