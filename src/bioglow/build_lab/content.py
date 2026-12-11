"""Deterministic content pack and artifact readers for the Build Lab.

The pack is authored content: seeds, turn slots, keywords, and household
records. The build, part, edge, availability, and page records are read from the
reviewed ontology artifacts.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from bioglow.build_lab.types import (
    AGE_BAND_TURNS,
    AgeBand,
    EvidenceTier,
    InventorySnapshot,
    Placement,
    Provenance,
    Suggestion,
)

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "ontology"
PAGES_PATH = DATA / "supplement-build-pages.json"
PARTS_PATH = DATA / "supplement-build-parts.json"
PROVISIONAL_PARTS_PATH = DATA / "supplement-build-parts-provisional.json"
CROSSWALK_PATH = DATA / "book2-element-crosswalk.json"
EDGES_PATH = DATA / "part-substitutions.json"
AVAILABILITY_PATH = DATA / "curriculum-part-availability.json"
BOOK_PAGES_PATH = ROOT / "data" / "raw" / "student-engineering-book" / "pages.json"
SESSION_8_PATH = DATA / "sessions-8-10-v1.3.json"
SESSION_4_6_7_PATH = DATA / "sessions-4-6-7-v1.3.json"


@dataclass(frozen=True)
class Seed:
    seed_id: str
    pattern_id: str
    title: str
    summary: str
    goal: str
    rules: tuple[str, ...]
    session_number: int
    evidence_tier: EvidenceTier
    kit_id: str | None
    theme: str
    build_backed: bool
    keywords: tuple[str, ...] = ()
    age_fit: tuple[AgeBand, ...] = ("sprout", "builder", "innovator")


@dataclass(frozen=True)
class RoleFiller:
    role: str
    kind: str
    part_id: str | None = None
    label: str = ""
    quantity: int = 1
    color: str | None = None
    instruction: str | None = None
    verification: str | None = None
    placement: Placement | None = None


@dataclass(frozen=True)
class InlinePart:
    """A part row supplied by a blueprint instead of a build guide."""

    part_id: str
    name: str
    quantity: int
    role: str = "part"
    color: str | None = None
    color_critical: bool = False
    confidence_band: str | None = "answer"
    provenance: tuple[Provenance, ...] = ()


@dataclass(frozen=True)
class InlineStep:
    """A build step supplied by a blueprint instead of a page record."""

    step_id: str
    instruction: str
    verification: str
    requirement_roles: tuple[str, ...] = ()
    placement: Placement | None = None
    provenance: tuple[Provenance, ...] = ()


@dataclass(frozen=True)
class Composition:
    """An authored pattern x kit x theme x twist recipe.

    A composition is not a hand-authored seed. The engine fills the pattern with
    the kit, theme, and twist at session time; `to_seed` exposes the resulting
    concrete game to the existing session and plan code.
    """

    composition_id: str
    pattern_id: str
    kit_id: str | None
    theme_id: str
    twist_id: str
    title: str
    summary: str
    goal: str
    rules: tuple[str, ...]
    keywords: tuple[str, ...]
    session_number: int
    evidence_tier: EvidenceTier
    build_backed: bool
    role_by_part: tuple[tuple[str, str], ...] = ()
    page_numbers: tuple[int, ...] = ()
    source_build_ids: tuple[str, ...] = ()
    fillers: tuple[RoleFiller, ...] = ()
    test_instruction: str = ""
    test_verification: str = ""
    session_title: str = "Science Helpers"
    core_values: tuple[str, ...] = ("discovery", "fun")
    prompt_units: tuple[str, ...] = ()
    prompt_text: str = ""
    prompt_coach_note: str | None = None
    include_test_step: bool = True
    include_build_parts: bool = False
    inline_parts: tuple[InlinePart, ...] = ()
    inline_steps: tuple[InlineStep, ...] = ()
    inline_test: InlineStep | None = None
    review_state: str = "reviewed"

    def to_seed(self) -> Seed:
        return Seed(
            seed_id=self.composition_id,
            pattern_id=self.pattern_id,
            title=self.title,
            summary=self.summary,
            goal=self.goal,
            rules=self.rules,
            session_number=self.session_number,
            evidence_tier=self.evidence_tier,
            kit_id=self.kit_id,
            theme=self.theme_id,
            build_backed=self.build_backed,
            keywords=self.keywords,
        )


@dataclass(frozen=True)
class Slot:
    slot_id: str
    prompt: str
    choices: tuple[str, ...]


@dataclass(frozen=True)
class HouseholdRecord:
    household_id: str
    label: str
    substitutes_roles: tuple[str, ...]
    substitutes_part_ids: tuple[str, ...]
    relation: str
    quantity_hint: str
    age_floor: AgeBand
    choking_hazard: bool
    allergens: tuple[str, ...]
    tools: tuple[str, ...]
    text_recipe: str
    image_kind: str | None
    image_uri: str | None
    limits: tuple[str, ...]
    cleanup: tuple[str, ...]
    # Authored steps for turning the household item into the part the build
    # needs. The recipe text is the one-line summary; these are the concrete
    # moves a child or coach can follow.
    conversion_steps: tuple[str, ...] = ()


@dataclass(frozen=True)
class ContentPack:
    pack_id: str
    version: str
    seeds: tuple[Seed, ...]
    slots: Mapping[str, tuple[Slot, ...]]
    household: tuple[HouseholdRecord, ...]
    synonyms: Mapping[str, tuple[str, ...]]
    compositions: tuple[Composition, ...] = ()
    mapping_threshold: float = 0.6

    def _all_seeds(self) -> tuple[Seed, ...]:
        return (*self.seeds, *(item.to_seed() for item in self.compositions))

    def seed(self, seed_id: str) -> Seed:
        for seed in self._all_seeds():
            if seed.seed_id == seed_id:
                return seed
        raise KeyError(seed_id)

    def seed_for_pattern(self, pattern_id: str) -> Seed:
        for seed in self._all_seeds():
            if seed.pattern_id == pattern_id:
                return seed
        raise KeyError(pattern_id)

    def seed_for_text(self, pattern_id: str, text: str) -> Seed:
        candidates = [
            seed for seed in self._all_seeds() if seed.pattern_id == pattern_id
        ]
        if not candidates:
            raise KeyError(pattern_id)
        lowered = text.lower()
        return max(
            candidates,
            key=lambda seed: sum(1 for word in seed.keywords if word in lowered),
        )

    def slots_for(self, seed_id: str, band: AgeBand) -> tuple[Slot, ...]:
        if seed_id not in self.slots:
            raise KeyError(seed_id)
        slots = self.slots[seed_id]
        turns = AGE_BAND_TURNS[band]
        if turns == 3:
            # The three-turn band drops the notice turn and keeps the test turn.
            return (slots[1], slots[2], slots[3])
        if turns == 4:
            return slots[:4]
        return slots


def _read(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return raw


@cache
def load_pages() -> dict[str, Any]:
    return _read(PAGES_PATH)


@cache
def load_parts() -> dict[str, Any]:
    document = _read(PARTS_PATH)
    if not PROVISIONAL_PARTS_PATH.is_file():
        return document
    provisional = _read(PROVISIONAL_PARTS_PATH)
    rows = list(document.get("rows", []))
    reviewed = {str(row.get("build_id")) for row in rows}
    rows.extend(
        row
        for row in provisional.get("rows", [])
        if str(row.get("build_id")) not in reviewed
    )
    return {**document, "rows": rows}


@cache
def load_edges() -> dict[str, Any]:
    return _read(EDGES_PATH)


@cache
def load_availability() -> dict[str, Any]:
    return _read(AVAILABILITY_PATH)


@cache
def load_crosswalk() -> dict[str, Any]:
    return _read(CROSSWALK_PATH)


@cache
def load_book_pages() -> dict[str, Any]:
    return _read(BOOK_PAGES_PATH)


@cache
def load_session_8_ontology() -> dict[str, Any]:
    return _read(SESSION_8_PATH)


@cache
def load_session_4_6_7_ontology() -> dict[str, Any]:
    return _read(SESSION_4_6_7_PATH)


@cache
def _book2_parts() -> dict[str, int]:
    """Roll the Book 2 element crosswalk up to design-ID quantities."""
    crosswalk = load_crosswalk()
    parts: dict[str, int] = {}
    for row in crosswalk.get("rows", []):
        design_id = str(row.get("design_id") or "")
        if not design_id:
            continue
        parts[design_id] = parts.get(design_id, 0) + int(
            row.get("book2_quantity") or 0
        )
    return parts


def inventory_from_availability() -> InventorySnapshot:
    """Default club inventory, including the BIOGLOW Book 1&2 set.

    The curriculum artifact is the primary source. The Book 2 crosswalk adds the
    designs that only exist in set 45833. ``main_inventory`` is a partial
    roll-up of that same set, so the overlapping designs are counted once:
    ``set_45833`` holds only the remainder. Other set tiers are distinct
    physical sets and are not netted against Book 2.
    """
    rows = load_availability().get("rows", [])
    tiers: dict[str, dict[str, int]] = {
        "main_inventory": {},
        "set_45345": {},
        "set_45401": {},
    }
    for row in rows:
        part_id = str(row["part_id"])
        for tier, key in (
            ("main_inventory", "main_quantity"),
            ("set_45345", "set_45345_quantity"),
            ("set_45401", "set_45401_quantity"),
        ):
            quantity = int(row.get(key, 0))
            if quantity:
                tiers[tier][part_id] = quantity

    main = tiers["main_inventory"]
    tiers["set_45833"] = {
        part_id: quantity - main.get(part_id, 0)
        for part_id, quantity in _book2_parts().items()
        if quantity > main.get(part_id, 0)
    }
    return InventorySnapshot(
        schema_version="1.0",
        snapshot_id="curriculum-baseline-2026-12-07",
        source="curriculum_baseline",
        tiers=tiers,
    )


def inventory_from_book2() -> InventorySnapshot:
    """Complete BIOGLOW Book 1&2 set (45833) as a stand-alone inventory.

    The crosswalk resolves Book 2 element IDs to design IDs. This snapshot is
    separate from the default baseline, which already folds the same designs
    into ``set_45833`` without double counting ``main_inventory``.
    """
    crosswalk = load_crosswalk()
    return InventorySnapshot(
        schema_version=str(crosswalk.get("schema_version") or "1.0"),
        snapshot_id="book2-crosswalk-45833",
        source="book2_crosswalk",
        tiers={"set_45833": _book2_parts()},
    )


def inventory_subset(parts: tuple[str, ...] | None = None) -> InventorySnapshot:
    snapshot = inventory_from_availability()
    if parts is None:
        return snapshot
    wanted = set(parts)
    tiers = {
        tier: {part: qty for part, qty in values.items() if part in wanted}
        for tier, values in snapshot.tiers.items()
    }
    return InventorySnapshot(
        schema_version=snapshot.schema_version,
        snapshot_id="fixture-" + snapshot.snapshot_id,
        source="fixture",
        tiers=tiers,
        unreviewed_tiers=tuple(
            tier for tier in snapshot.unreviewed_tiers if tiers.get(tier)
        ),
    )


@cache
def known_design_ids() -> frozenset[str]:
    """Every design ID the reviewed artifacts already name.

    A blueprint may only use one of these IDs; the set is the union of the
    availability artifact, build part rows, the Book 2 crosswalk, and both ends
    of every reviewed substitution edge.
    """
    ids: set[str] = set()
    for row in load_availability().get("rows", []):
        part_id = str(row.get("part_id") or "")
        if part_id:
            ids.add(part_id)
    for row in load_parts().get("rows", []):
        part_id = str(row.get("candidate_design_id") or "")
        if part_id and not part_id.startswith("not in "):
            ids.add(part_id)
    for row in load_crosswalk().get("rows", []):
        part_id = str(row.get("design_id") or "")
        if part_id:
            ids.add(part_id)
    for edge in load_edges().get("edges", []):
        for key in ("from_part_id", "to_part_id"):
            part_id = str(edge.get(key) or "")
            if part_id:
                ids.add(part_id)
    ids.discard("")
    return frozenset(ids)


def colour_index() -> dict[str, frozenset[str]]:
    colours: dict[str, set[str]] = {}
    for row in load_parts().get("rows", []):
        part_id = row.get("candidate_design_id")
        colour = row.get("candidate_colour")
        if part_id and colour:
            colours.setdefault(str(part_id), set()).add(str(colour).lower().replace(" ", "_"))
    return {part: frozenset(values) for part, values in colours.items()}


def page_records(build_id: str) -> dict[str, dict[str, Any]]:
    build = next(
        item for item in load_pages().get("builds", []) if item.get("build_id") == build_id
    )
    return {str(page["record_id"]): page for page in build.get("pages", [])}


def part_rows(build_id: str) -> list[dict[str, Any]]:
    return [
        row
        for row in load_parts().get("rows", [])
        if str(row.get("build_id")) == build_id
    ]


def edge_list() -> list[dict[str, Any]]:
    return list(load_edges().get("edges", []))


def household_records() -> tuple[HouseholdRecord, ...]:
    return (
        HouseholdRecord(
            household_id="hh-bottle-cap",
            label="Bottle cap",
            substitutes_roles=("token",),
            substitutes_part_ids=("54821",),
            relation="function_approximating",
            quantity_hint="one cap",
            age_floor="builder",
            choking_hazard=True,
            allergens=(),
            tools=(),
            text_recipe="A clean plastic bottle cap. It rolls; it does not click.",
            image_kind=None,
            image_uri=None,
            limits=("does not click", "rolls on a flat surface"),
            cleanup=("Recycle the cap.",),
            conversion_steps=(
                "Wash the cap with soapy water and dry it.",
                "Check the cap has no sharp edge and is too big to swallow.",
                "Place the cap flat side down where the build needs a round token.",
            ),
        ),
        HouseholdRecord(
            household_id="hh-cardboard-sheet",
            label="Cardboard sheet",
            substitutes_roles=("base_surface", "base", "scene_base"),
            substitutes_part_ids=("91405",),
            relation="function_approximating",
            quantity_hint="one sheet",
            age_floor="sprout",
            choking_hazard=False,
            allergens=(),
            tools=(),
            text_recipe="A flat piece of clean cardboard. It does not click.",
            image_kind=None,
            image_uri=None,
            limits=("does not hold a stud", "not for load-bearing steps"),
            cleanup=("Recycle the sheet.",),
            conversion_steps=(
                "Ask a coach to cut the cardboard to the size of the build base.",
                "Tape or fold the edges if the sheet is floppy.",
                "Place the sheet flat under the build so the studs stay level.",
            ),
        ),
        HouseholdRecord(
            household_id="hh-straw",
            label="Straw",
            substitutes_roles=("path_wall", "track"),
            substitutes_part_ids=(),
            relation="representation_only",
            quantity_hint="a handful",
            age_floor="builder",
            choking_hazard=True,
            allergens=(),
            tools=("scissors",),
            text_recipe="A clean drinking straw, cut by a coach.",
            image_kind=None,
            image_uri=None,
            limits=("does not connect",),
            cleanup=("Recycle the straw.",),
            conversion_steps=(
                "Ask a coach to cut the straw to the length you need.",
                "Pinch or sand the cut end so it is not sharp.",
                "Lay the straw along the path as a wall or track.",
            ),
        ),
        HouseholdRecord(
            household_id="hh-clay",
            label="Clay or dough",
            substitutes_roles=("base", "character"),
            substitutes_part_ids=(),
            relation="representation_only",
            quantity_hint="a handful",
            age_floor="sprout",
            choking_hazard=False,
            allergens=("wheat",),
            tools=(),
            text_recipe="Soft clay or dough. Shape it by hand.",
            image_kind=None,
            image_uri=None,
            limits=("does not click",),
            cleanup=("Seal it after use.",),
            conversion_steps=(
                "Wash your hands before you touch the clay.",
                "Knead the clay until it is soft and easy to shape.",
                "Shape the base or character, then press it gently onto the build.",
            ),
        ),
        HouseholdRecord(
            household_id="hh-toy-car",
            label="Toy car",
            substitutes_roles=("load",),
            substitutes_part_ids=(),
            relation="function_approximating",
            quantity_hint="one toy car",
            age_floor="builder",
            choking_hazard=True,
            allergens=(),
            tools=(),
            text_recipe=(
                "A toy car with a loop of string tied around it. It is the load "
                "for the lift."
            ),
            image_kind=None,
            image_uri=None,
            limits=("must fit on the lift hook",),
            cleanup=("Untie the string and put the car away.",),
            conversion_steps=(
                "Tie a loop of string around the toy car.",
                "Check the loop is tight and the car hangs level.",
                "Hook the loop on the lift and test with a small pull.",
            ),
        ),
        HouseholdRecord(
            household_id="hh-fabric-scrap",
            label="Fabric scrap",
            substitutes_roles=("base", "scene_base"),
            substitutes_part_ids=(),
            relation="representation_only",
            quantity_hint="one scrap",
            age_floor="sprout",
            choking_hazard=False,
            allergens=(),
            tools=(),
            text_recipe="A clean fabric scrap. It is a soft surface.",
            image_kind="material_photo",
            image_uri="media/household/fabric-scrap.jpg",
            limits=("does not click",),
            cleanup=("Shake it out.",),
            conversion_steps=(
                "Shake out the fabric and check for loose threads.",
                "Ask a coach to cut it to the size of the scene base.",
                "Lay the fabric flat under the build.",
            ),
        ),
    )


def _slots(pattern_id: str, prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick a place to start.",
            ("Rainforest", "Forest floor", "Canopy"),
        ),
        Slot(f"{prefix}:choose", "Pick a shape.", ("A loop", "A zigzag", "A spiral")),
        Slot(f"{prefix}:make", "Change one thing.", ("Keep it", "Move a wall", "Add a bridge")),
        Slot(f"{prefix}:test", "Try it out.", ("Run it", "Try again", "Explain it")),
        Slot(f"{prefix}:explain", "Say why you chose it.", ("It helps", "It is fun", "It is fair")),
    )


def _treehouse_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick a place for your treehouse.",
            ("Rainforest", "Forest floor", "Canopy"),
        ),
        Slot(
            f"{prefix}:choose",
            "Pick a tower.",
            ("A tall tower", "A wide tower", "A tree with a platform"),
        ),
        Slot(
            f"{prefix}:make",
            "Add one thing.",
            ("Keep it", "Add a railing", "Add a roof"),
        ),
        Slot(
            f"{prefix}:test",
            "Test it.",
            ("Count to three", "Try again", "Explain it"),
        ),
        Slot(
            f"{prefix}:explain",
            "Say why it matters.",
            ("It is strong", "It is safe", "It is fun"),
        ),
    )


def _target_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick a target.",
            ("A near target", "A far target", "A high target"),
        ),
        Slot(
            f"{prefix}:choose",
            "Pick the lever.",
            ("A short arm", "A long arm", "A two-arm crane"),
        ),
        Slot(
            f"{prefix}:make",
            "Add one thing.",
            ("Keep it", "Add a counterweight", "Add a basket"),
        ),
        Slot(
            f"{prefix}:test",
            "Test it.",
            ("Lift and drop", "Try again", "Explain it"),
        ),
        Slot(
            f"{prefix}:explain",
            "Say why it worked.",
            ("The arm is long", "The load is light", "The base is wide"),
        ),
    )


def _penalty_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick where the hole goes.",
            ("A near hole", "A far hole", "A corner hole"),
        ),
        Slot(
            f"{prefix}:choose",
            "Pick the path.",
            ("A straight path", "A zigzag path", "A loop path"),
        ),
        Slot(
            f"{prefix}:make",
            "Add one thing.",
            ("Keep it", "Add a wall", "Add a gate"),
        ),
        Slot(
            f"{prefix}:test",
            "Kick it.",
            ("Kick once", "Try again", "Explain it"),
        ),
        Slot(
            f"{prefix}:explain",
            "Say why it worked.",
            ("The path is clear", "The hole is wide", "The ball is round"),
        ),
    )


def _relay_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick a starting spot.",
            ("The centre", "The edge", "A corner"),
        ),
        Slot(
            f"{prefix}:choose",
            "Pick the spin.",
            ("A slow spin", "A fast spin", "A count-the-turns spin"),
        ),
        Slot(
            f"{prefix}:make",
            "Add one thing.",
            ("Keep it", "Add a wall", "Add a gate"),
        ),
        Slot(
            f"{prefix}:test",
            "Spin it.",
            ("Spin once", "Try again", "Explain it"),
        ),
        Slot(
            f"{prefix}:explain",
            "Say why it moved.",
            ("The platform turns", "The ball is round", "The base is flat"),
        ),
    )


def _lift_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick what to rescue.",
            ("A broken car", "A heavy box", "A fallen sign"),
        ),
        Slot(
            f"{prefix}:choose",
            "Pick the lift.",
            ("A low lift", "A high lift", "A slow lift"),
        ),
        Slot(
            f"{prefix}:make",
            "Add one thing.",
            ("Keep it", "Add a wide base", "Add a hook"),
        ),
        Slot(
            f"{prefix}:test",
            "Lift it.",
            ("Hold for three", "Try again", "Explain it"),
        ),
        Slot(
            f"{prefix}:explain",
            "Say why it held.",
            ("The base is wide", "The load is balanced", "The cord is tight"),
        ),
    )


def _story_slots(prefix: str) -> tuple[Slot, ...]:
    return (
        Slot(
            f"{prefix}:notice",
            "Pick a discovery.",
            ("A plant or animal", "A rainforest job", "A tool"),
        ),
        Slot(f"{prefix}:choose", "Pick a model part.", ("Our plant or animal", "A job", "A tool")),
        Slot(f"{prefix}:make", "Choose how to show it.", ("Keep it", "Add a label", "Add a prop")),
        Slot(f"{prefix}:test", "Share the story.", ("Tell it", "Show it", "Ask a question")),
        Slot(f"{prefix}:explain", "Say why it matters.", ("It helps", "It is fun", "It is fair")),
    )


def default_content_pack() -> ContentPack:
    return ContentPack(
        pack_id="t041-build-lab",
        version="1.0.0",
        seeds=(),
        slots={
            "seed-path-maze-a-maze-ing": _slots("path_maze", "maze"),
            "seed-treehouse-session-4": _treehouse_slots("tower"),
            "seed-crane-lever-session-5": _target_slots("crane"),
            "seed-target-path-penalty": _penalty_slots("penalty"),
            "seed-spin-ball-session-5": _relay_slots("spin"),
            "seed-rescue-lift-session-5": _lift_slots("lift"),
            "seed-story-session-8-team-model": _story_slots("story"),
        },
        household=household_records(),
        synonyms={
            "path_maze": ("maze", "path", "labyrinth", "rescue"),
            "balance_tower": (
                "treehouse",
                "tree house",
                "tower",
                "balance",
                "platform",
                "broken",
                "car",
                "object",
                "hold",
                "load",
                "lift",
                "rescue lift",
                "box",
                "crate",
            ),
            "target_aim": (
                "crane",
                "lever",
                "lift",
                "launch",
                "target",
                "aim",
                "drop",
                "penalty",
                "ball",
                "kick",
                "hole",
                "football",
            ),
            "relay_race": (
                "relay",
                "race",
                "ride",
                "spin",
                "turn",
                "circuit",
                "merry-go-round",
                "carousel",
                "ball",
            ),
            "story_roleplay": ("story", "role-play", "roleplay", "team model", "poster", "scene"),
        },
        compositions=(
            Composition(
                composition_id="seed-spin-ball-session-5",
                pattern_id="relay_race",
                kit_id=None,
                theme_id="spin_round",
                twist_id="ball_circuit",
                title="Spin the Ball",
                summary="Spin the ball around the merry-go-round and count the turns.",
                goal=(
                    "Place the ball on the merry-go-round, spin it, and count "
                    "how many turns it makes."
                ),
                rules=(
                    "Pick a starting spot.",
                    "Place the ball on the platform.",
                    "Spin once per turn.",
                    "Count the turns until the ball stops.",
                ),
                keywords=(
                    "relay",
                    "race",
                    "spin",
                    "turn",
                    "circuit",
                    "merry-go-round",
                    "carousel",
                    "ball",
                ),
                session_number=5,
                evidence_tier="build_backed",
                build_backed=True,
                role_by_part=(
                    ("3649", "track"),
                    ("3648b", "track"),
                    ("3650c", "track"),
                    ("3737", "track"),
                    ("3020", "track"),
                    ("9689 figures", "track"),
                    ("3703", "track"),
                    ("3702", "track"),
                    ("3001", "track"),
                    ("3023", "track"),
                    ("42136", "track"),
                ),
                page_numbers=(1, 2, 3, 4, 5, 6, 7, 8),
                source_build_ids=("merry-go-round",),
                fillers=(
                    RoleFiller(
                        role="token",
                        kind="content_pack",
                        part_id="54821",
                        label="Red ball",
                        color="red",
                        instruction="Place the red ball on the spinning platform.",
                        verification="The ball sits on the platform.",
                    ),
                    RoleFiller(
                        role="start_finish",
                        kind="content_pack",
                        part_id="3003",
                        label="Green start marker",
                        color="green",
                        instruction="Place the green marker on the edge of the platform.",
                        verification="The marker shows where the count starts.",
                    ),
                    RoleFiller(role="obstacle", kind="action"),
                ),
                test_instruction=(
                    "Spin the platform once and count the turns until the ball stops."
                ),
                test_verification="The ball stays on the platform for the count.",
                session_title="Science Helpers",
                core_values=("discovery", "fun"),
            ),
            Composition(
                composition_id="seed-story-session-8-team-model",
                pattern_id="story_roleplay",
                kit_id=None,
                theme_id="team_model_story",
                twist_id="story_scene",
                title="Team Model Story",
                summary="Show one team discovery on the team model.",
                goal="Choose one model element and tell its rainforest story.",
                rules=(
                    "Pick one discovery from your team's work.",
                    "Point to the model element that shows it.",
                    "Tell the story in three sentences.",
                ),
                keywords=("story", "role-play", "team model", "poster"),
                session_number=8,
                evidence_tier="slide_backed",
                build_backed=False,
                prompt_units=(
                    "slides-8#s07",
                    "student-engineering-book#p022",
                    "student-engineering-book#p023",
                ),
                prompt_text=(
                    "Draw your team model on page 22. Check the requirements on page 23."
                ),
                prompt_coach_note=(
                    "A model-design discussion, not a build instruction."
                ),
                include_test_step=False,
                session_title="Team Model",
                core_values=("inclusion", "impact"),
            ),
            Composition(
                composition_id="seed-rescue-lift-session-5",
                pattern_id="balance_tower",
                kit_id=None,
                theme_id="rescue_lift",
                twist_id="hold_load",
                title="Rescue Lift",
                summary=(
                    "Lift a broken car with a wide-based lift and hold it for "
                    "three seconds."
                ),
                goal=(
                    "Build a lift with a wide base, hook the broken car, and hold "
                    "it up for three seconds without tipping."
                ),
                rules=(
                    "Choose the load.",
                    "Build the lift with a wide base.",
                    "Hook the load and turn the crank.",
                    "The load must hold for three seconds.",
                ),
                keywords=(
                    "lift",
                    "rescue",
                    "broken",
                    "car",
                    "object",
                    "hold",
                    "load",
                ),
                session_number=5,
                evidence_tier="build_backed",
                build_backed=True,
                role_by_part=(
                    ("92438", "base"),
                    ("3010", "base"),
                    ("3020", "tower"),
                    ("50451", "tower"),
                    ("73090b", "counterweight"),
                    ("14226c41", "launcher"),
                    ("55981", "launcher"),
                    ("56904", "launcher"),
                    ("3023", "tower"),
                    ("3022 or 3023", "counterweight"),
                    ("2456", "counterweight"),
                    ("3703", "tower"),
                    ("3298", "tower"),
                    ("3022", "tower"),
                    ("35446", "tower"),
                    ("61485", "tower"),
                    ("60485", "launcher"),
                ),
                page_numbers=(68, 69, 70, 71, 72, 73, 74, 75, 76, 77),
                source_build_ids=("weightlifter",),
                fillers=(
                    RoleFiller(
                        role="load",
                        kind="content_pack",
                        part_id="toy-car",
                        label="Broken toy car",
                        instruction=(
                            "Tie the string loop around the broken toy car and "
                            "hook it to the lift."
                        ),
                        verification=(
                            "The car hangs from the cord and does not touch the "
                            "base."
                        ),
                    ),
                ),
                test_instruction=(
                    "Turn the crank to lift the broken car and hold it for "
                    "three seconds."
                ),
                test_verification=(
                    "The car stays up for three seconds and the lift does not tip."
                ),
                session_title="Science Helpers",
                core_values=("innovation", "impact"),
            ),
            Composition(
                composition_id="seed-treehouse-session-4",
                pattern_id="balance_tower",
                kit_id=None,
                theme_id="treehouse",
                twist_id="tower_platform",
                title="Treehouse Camp",
                summary="Build a treehouse tower that stands for three seconds.",
                goal="Build a treehouse tower with a platform and test that it stands.",
                rules=(
                    "Choose a base.",
                    "Build a tower.",
                    "Add a platform.",
                    "The tower must stand for three seconds.",
                ),
                keywords=("treehouse", "tree house", "tower", "balance"),
                session_number=4,
                evidence_tier="lesson_backed",
                build_backed=False,
                source_build_ids=("treehouse-camp-session-4",),
                fillers=(
                    RoleFiller(
                        role="base",
                        kind="content_pack",
                        part_id="91405",
                        label="White 16 x 16 base plate",
                        color="white",
                        instruction="Place the white 16 x 16 base plate flat.",
                        verification="The base sits flat and does not rock.",
                        placement=Placement(0, 0, 16, 16, 0, 0, "stud", None),
                    ),
                    RoleFiller(
                        role="tower",
                        kind="content_pack",
                        part_id="3001",
                        label="Four green 2 x 4 bricks",
                        quantity=4,
                        color="green",
                        instruction=(
                            "Place a 2 x 4 brick at each corner to make four posts."
                        ),
                        verification=(
                            "The four posts are at the corners and the same height."
                        ),
                    ),
                    RoleFiller(
                        role="platform",
                        kind="content_pack",
                        part_id="41539",
                        label="One green 8 x 8 platform",
                        color="green",
                        instruction=(
                            "Place the 8 x 8 platform on top of the four posts."
                        ),
                        verification=(
                            "The platform is level and rests on all four posts."
                        ),
                        placement=Placement(4, 4, 8, 8, 1, 0, "stud", None),
                    ),
                    RoleFiller(
                        role="railing",
                        kind="content_pack",
                        part_id="3010",
                        label="Four brown 1 x 4 bricks",
                        quantity=4,
                        color="brown",
                        instruction=(
                            "Add the 1 x 4 bricks around the platform, leaving "
                            "one side open."
                        ),
                        verification=(
                            "The rails leave an opening for the treehouse door."
                        ),
                    ),
                ),
                test_instruction=(
                    "Let go and count to three. Does the treehouse stand?"
                ),
                test_verification="The treehouse stands for three seconds.",
                session_title="Treehouse Camp",
                core_values=("innovation", "fun"),
            ),
            Composition(
                composition_id="seed-path-maze-a-maze-ing",
                pattern_id="path_maze",
                kit_id=None,
                theme_id="rainforest_rescue",
                twist_id="rescue_path",
                title="Rainforest Rescue Maze",
                summary="Guide a rescuer to the animal.",
                goal="Roll the token from the start to the goal without crossing a wall.",
                rules=(
                    "Choose a start and a goal.",
                    "The walls make the path.",
                    "Move the token one space per turn.",
                    "Do not cross a wall.",
                ),
                keywords=("maze", "path", "rescue", "labyrinth"),
                session_number=1,
                evidence_tier="build_backed",
                build_backed=True,
                role_by_part=(
                    ("91405", "base_surface"),
                    ("3702", "path_wall"),
                    ("3004", "path_wall"),
                    ("3010", "path_wall"),
                    ("3703", "path_wall"),
                    ("2654", "goal_marker"),
                ),
                page_numbers=(1, 2, 3, 4, 5),
                source_build_ids=("a-maze-ing",),
                fillers=(
                    RoleFiller(
                        role="token",
                        kind="content_pack",
                        part_id="54821",
                        label="Red rolling token",
                        color="red",
                        instruction="Place the red token at the start of the path.",
                        verification="The token sits on the start.",
                    ),
                    RoleFiller(
                        role="start_marker",
                        kind="content_pack",
                        part_id="3003",
                        label="Green start marker",
                        color="green",
                        instruction="Place the green start marker at the open corner.",
                        verification="The marker sits inside the walls.",
                    ),
                    RoleFiller(
                        role="goal_marker",
                        kind="content_pack",
                        part_id="3003",
                        label="Red goal marker",
                        color="red",
                        instruction="Place the red goal marker inside the far corner.",
                        verification="The marker sits inside the walls.",
                    ),
                ),
                test_instruction=(
                    "Roll the token from the start to the goal without crossing a wall."
                ),
                test_verification="The token reaches the goal.",
                session_title="Canopy Connections",
                core_values=("discovery", "fun"),
            ),
            Composition(
                composition_id="seed-crane-lever-session-5",
                pattern_id="target_aim",
                kit_id=None,
                theme_id="crane",
                twist_id="lever_lift",
                title="Crane Lever",
                summary="Lift the load with a lever and drop it on the target.",
                goal=(
                    "Build a crane with a lever. Press the long end to lift the load "
                    "and drop it on the target."
                ),
                rules=(
                    "Choose a target.",
                    "Build the lever crane.",
                    "Press the long end once per turn.",
                    "The game ends when the load lands on the target.",
                ),
                keywords=("crane", "lever", "lift"),
                session_number=5,
                evidence_tier="build_backed",
                build_backed=True,
                role_by_part=(
                    ("73843", "token"),
                    ("2780", "pivot"),
                    ("3713", "pivot"),
                    ("3673", "pivot"),
                    ("42136", "pivot"),
                    ("4032a", "pivot"),
                    ("3703", "launcher"),
                    ("3702", "launcher"),
                    ("3700", "launcher"),
                    ("3701", "launcher"),
                    ("3001", "launcher"),
                    ("3069", "launcher"),
                    ("2431", "launcher"),
                    ("3020", "base"),
                    ("3022", "base"),
                ),
                page_numbers=(2, 3, 4, 5, 6, 7, 8, 9, 10),
                source_build_ids=("levers",),
                fillers=(
                    RoleFiller(
                        role="target",
                        kind="content_pack",
                        part_id="3021",
                        label="Yellow target plate",
                        color="yellow",
                        instruction=(
                            "Place the yellow target plate beyond the long end "
                            "of the lever."
                        ),
                        verification="The target is in front of the long end.",
                    ),
                    RoleFiller(role="backstop", kind="action"),
                ),
                test_instruction=(
                    "Press the long end of the lever once. Does the load lift "
                    "and drop on the target?"
                ),
                test_verification="The load leaves the lever and lands on the target.",
            ),
            Composition(
                composition_id="seed-target-path-penalty",
                pattern_id="target_aim",
                kit_id=None,
                theme_id="penalty",
                twist_id="ball_to_hole",
                title="Penalty Path",
                summary="Kick the ball around the path and into the hole.",
                goal=(
                    "Kick the ball along the path, stay inside the walls, "
                    "and get the ball into the hole."
                ),
                rules=(
                    "Choose where the hole goes.",
                    "Kick the ball along the path.",
                    "Stay inside the walls.",
                    "The game ends when the ball drops into the hole.",
                ),
                keywords=("penalty", "ball", "kick", "hole", "football", "goal"),
                session_number=5,
                evidence_tier="build_backed",
                build_backed=True,
                role_by_part=(
                    ("91405", "base_surface"),
                    ("3702", "path_wall"),
                    ("3004", "path_wall"),
                    ("3010", "path_wall"),
                    ("3703", "path_wall"),
                    ("2654", "goal_marker"),
                ),
                page_numbers=(1, 2, 3, 4, 5),
                source_build_ids=("a-maze-ing",),
                fillers=(
                    RoleFiller(
                        role="token",
                        kind="content_pack",
                        part_id="54821",
                        label="Red rolling ball",
                        color="red",
                        instruction="Place the red ball at the start of the path.",
                        verification="The ball sits on the start.",
                    ),
                    RoleFiller(
                        role="start_marker",
                        kind="content_pack",
                        part_id="3003",
                        label="Green start marker",
                        color="green",
                        instruction="Place the green start marker at the open corner.",
                        verification="The marker sits inside the walls.",
                    ),
                    RoleFiller(
                        role="goal_marker",
                        kind="content_pack",
                        part_id="3003",
                        label="Red hole marker",
                        color="red",
                        instruction="Place the red hole marker beyond the path.",
                        verification="The marker shows where the hole target is.",
                    ),
                    RoleFiller(role="launcher", kind="action"),
                ),
                test_instruction=(
                    "Kick the ball around the path and into the hole without crossing a wall."
                ),
                test_verification="The ball drops into the hole.",
            ),
        ),
    )


def suggestions(pack: ContentPack) -> tuple[Suggestion, ...]:
    maze = pack.seed("seed-path-maze-a-maze-ing")
    treehouse = pack.seed("seed-treehouse-session-4")
    return (
        Suggestion(
            suggestion_id="suggest-maze",
            kind="seed",
            seed_id=maze.seed_id,
            pattern_id=maze.pattern_id,
            title=maze.title,
            summary=maze.summary,
            why="It uses the maze build and a rolling token.",
            materials_summary="Base plates, beams, and a small rolling token.",
        ),
        Suggestion(
            suggestion_id="suggest-treehouse",
            kind="seed",
            seed_id=treehouse.seed_id,
            pattern_id=treehouse.pattern_id,
            title=treehouse.title,
            summary=treehouse.summary,
            why="It builds a tower with a platform and tests it.",
            materials_summary="A base plate, bricks, and an 8 x 8 platform.",
        ),
        Suggestion(
            suggestion_id="suggest-describe",
            kind="describe",
            seed_id=None,
            pattern_id=None,
            title="Describe your own game",
            summary="Tell us what you want to build and play.",
            why="We will find the nearest bounded pattern.",
            materials_summary="We will check the club materials first.",
        ),
    )
