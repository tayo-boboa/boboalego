"""Build a playable case from an indexed source build.

The authored compositions are hand-written recipes. A build case is the
generic fallback: take one authored build guide, keep its pages and part rows,
and wrap them in the same pattern/session shape. It does not invent steps; it
plays the source model as closely as the guide allows.
"""

from __future__ import annotations

import re
from functools import cache
from typing import Any

from bioglow.build_lab.content import (
    Composition,
    ContentPack,
    Seed,
    Slot,
    load_pages,
    part_rows,
)
from bioglow.build_lab.types import AGE_BAND_TURNS, AgeBand

AUTO_SEED_PREFIX = "seed-build-"
AUTO_PATTERN = "build_case"


def auto_seed_id(build_id: str) -> str:
    return f"{AUTO_SEED_PREFIX}{build_id}"


def build_id_for_seed(seed_id: str) -> str | None:
    if not seed_id.startswith(AUTO_SEED_PREFIX):
        return None
    return seed_id[len(AUTO_SEED_PREFIX) :]


@cache
def composition_for_build(
    build_id: str, session_number: int
) -> Composition | None:
    build = _build_record(build_id)
    if build is None:
        return None
    pages = [page for page in build.get("pages", []) if isinstance(page, dict)]
    if not pages:
        return None
    if not part_rows(build_id):
        # A guide with no part rows cannot become a material-backed plan.
        return None
    page_numbers = _page_numbers(pages)
    title = str(build.get("title") or build_id)
    strict_title = title.strip()
    inline_title = _inline_title(strict_title)
    return Composition(
        composition_id=auto_seed_id(build_id),
        pattern_id=AUTO_PATTERN,
        kit_id=build_id,
        theme_id=build_id,
        twist_id="source_model",
        title=strict_title,
        summary=f"Build the {inline_title} from the build guide and test it.",
        goal=(
            f"Follow the pictured steps to build the {inline_title}, "
            "then test it."
        ),
        rules=(
            "Follow the pictured steps in order.",
            "Use the listed parts.",
            "Check the model after each assembly.",
            "Test the finished model.",
        ),
        keywords=(strict_title.lower(),),
        session_number=session_number,
        evidence_tier="build_backed",
        build_backed=True,
        role_by_part=_role_by_part(build_id),
        page_numbers=page_numbers,
        source_build_ids=(build_id,),
        test_instruction=(
            f"Test the {inline_title} and check that it matches the finished model."
        ),
        test_verification=_last_verification(pages),
        include_build_parts=True,
    )


def composition_for_seed(
    seed_id: str, session_number: int
) -> Composition | None:
    build_id = build_id_for_seed(seed_id)
    if build_id is None:
        return None
    return composition_for_build(build_id, session_number)


def resolve_composition(
    pack: ContentPack, seed_id: str, session_number: int
) -> Composition | None:
    for composition in pack.compositions:
        if composition.composition_id == seed_id:
            return composition
    return composition_for_seed(seed_id, session_number)


def resolve_seed(
    pack: ContentPack, seed_id: str, session_number: int
) -> Seed | None:
    try:
        return pack.seed(seed_id)
    except KeyError:
        composition = composition_for_seed(seed_id, session_number)
        return None if composition is None else composition.to_seed()


def resolve_slots(
    pack: ContentPack, seed_id: str, band: AgeBand
) -> tuple[Slot, ...]:
    try:
        return pack.slots_for(seed_id, band)
    except KeyError:
        if build_id_for_seed(seed_id) is None:
            raise
        return _band_slots(_build_case_slots(), band)


def _build_record(build_id: str) -> dict[str, Any] | None:
    for build in load_pages().get("builds", []):
        if isinstance(build, dict) and build.get("build_id") == build_id:
            return build
    return None


def _inline_title(title: str) -> str:
    if title.lower().startswith("the "):
        return title[4:]
    return title


def _page_numbers(pages: list[dict[str, Any]]) -> tuple[int, ...]:
    numbers: list[int] = []
    for page in pages:
        record_id = str(page.get("record_id") or "")
        match = re.search(r"#p(\d+)$", record_id)
        if match:
            numbers.append(int(match.group(1)))
    if not numbers:
        numbers = list(range(1, len(pages) + 1))
    return tuple(sorted(set(numbers)))


def _last_verification(pages: list[dict[str, Any]]) -> str:
    for page in reversed(pages):
        values = page.get("verification")
        if not isinstance(values, list):
            continue
        for value in values:
            if value:
                return str(value)
    return "The model matches the finished picture."


def _role_by_part(build_id: str) -> tuple[tuple[str, str], ...]:
    roles: dict[str, str] = {}
    for row in part_rows(build_id):
        part_id = str(row.get("candidate_design_id") or "")
        if not part_id or part_id.startswith("not in "):
            continue
        roles.setdefault(part_id, _role_for_part(str(row.get("candidate_name") or "")))
    return tuple(sorted(roles.items()))


def _role_for_part(name: str) -> str:
    lowered = name.lower()
    for keyword, role in (
        ("gear", "gear"),
        ("motor", "drive"),
        ("hub", "drive"),
        ("axle", "axle"),
        ("wheel", "wheel"),
        ("tire", "wheel"),
        ("minifigure", "token"),
        ("figure", "token"),
        ("string", "cord"),
        ("cord", "cord"),
        ("slope", "ramp"),
        ("tile", "trim"),
        ("plate", "frame"),
        ("brick", "frame"),
        ("beam", "frame"),
    ):
        if keyword in lowered:
            return role
    return "part"


def _build_case_slots() -> tuple[Slot, ...]:
    return (
        Slot(
            "build:notice",
            "Pick a part to notice.",
            ("The base", "The moving part", "The top"),
        ),
        Slot(
            "build:choose",
            "Pick a way to build it.",
            ("Follow the steps", "Start with the base", "Build the moving part first"),
        ),
        Slot(
            "build:make",
            "Change one thing.",
            ("Keep it", "Change a colour", "Add a detail"),
        ),
        Slot("build:test", "Test it.", ("Try it", "Try again", "Explain it")),
        Slot(
            "build:explain",
            "Say how it works.",
            ("It spins", "It is stable", "It moves"),
        ),
    )


def _band_slots(
    slots: tuple[Slot, ...], band: AgeBand
) -> tuple[Slot, ...]:
    turns = AGE_BAND_TURNS[band]
    if turns == 3:
        return (slots[1], slots[2], slots[3])
    if turns == 4:
        return tuple(slots[:4])
    return tuple(slots)
