# ruff: noqa: E501
"""Canonical supplement-build registry and structured guide semantics.

The 43 human-verify guides describe 42 builds. This module maps every guide to
one canonical build, then projects each page/step into structured semantic
fields: parts, visual representation, orientation, spatial action, verification,
safety, and provenance. The owner has verified and cleared the collection.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bioglow.human_verify_clearance import (
    APPROVAL_STATE,
    CLEARANCE_ID,
    PUBLICATION,
    REVIEW_STATE,
    RIGHTS_STATUS,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = (
    ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Extended-Learning-Resources"
    / "lego-education-grades-2-5"
    / "human-verify-instructions"
)
CORPUS_REGISTER = ROOT / "data" / "ontology" / "grades-2-5-corpus-register.json"
PART_CSVS = tuple(
    sorted((ROOT / "docs" / "research").glob("2026-12-07-parts-extraction-*.csv"))
)
PROVISIONAL_CSVS = tuple(
    sorted((ROOT / "docs" / "research").glob("2026-12-10-parts-extraction-*.csv"))
)
REGISTRY_OUTPUT = ROOT / "data" / "ontology" / "supplement-build-registry.json"
PAGES_OUTPUT = ROOT / "data" / "ontology" / "supplement-build-pages.json"
PARTS_OUTPUT = ROOT / "data" / "ontology" / "supplement-build-parts.json"
PROVISIONAL_PARTS_OUTPUT = (
    ROOT / "data" / "ontology" / "supplement-build-parts-provisional.json"
)
SUBSTITUTIONS_OUTPUT = ROOT / "data" / "ontology" / "part-substitutions.json"
CURRICULUM_AVAILABILITY_OUTPUT = (
    ROOT / "data" / "ontology" / "curriculum-part-availability.json"
)
SUBSTITUTION_DOSSIER = (
    ROOT / "docs" / "research" / "2026-12-06-supplement-build-parts-and-substitutes.md"
)
SCHEMA_VERSION = "1.0"

REVIEW_POLICY = {
    "uploader_verified": True,
    "owner_signoff": True,
    "approval": True,
    "review_state": REVIEW_STATE,
    "rights_status": RIGHTS_STATUS,
    "approval_state": APPROVAL_STATE,
    "reason": "owner verified and cleared for child-facing publication and download",
    "clearance_id": CLEARANCE_ID,
}

CONFIDENCE_BANDS = {
    "exact": ("answer", 0.90),
    "probable": ("candidate_high", 0.70),
    "uncertain": ("candidate", 0.50),
    "unresolved": ("below_threshold", 0.30),
    "n/a": ("not_applicable", 0.0),
}


def confidence_band(value: str | None) -> tuple[str | None, float | None]:
    if not value:
        return None, None
    return CONFIDENCE_BANDS.get(str(value).lower(), (None, None))

BOTH_BOOK_B = "45401_BI_BK2_V143_6324972.pdf"
PAGE_HEADING = re.compile(
    r"^#{2,3}\s+Page\s+(\d+)(?:\s*\(printed page\s+(\d+)\))?\s*[—\-–:]\s*(.*)$",
    re.M,
)
STEP_HEADING = re.compile(r"^###\s+Step\s+(\d+)\s*[—\-–:]\s*(.*)$", re.M)
BULLET = re.compile(r"^\s*[-*]\s+(.*)$")
NUMBERED = re.compile(r"^\s*\d+\.\s+(.*)$")
QUANTITY = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:[×x]\s*)?(.+)$", re.I)
INVENTORY_ROW = re.compile(
    r"^\|\s*(\d+)\s*\|\s*`?(\d{6,7})`?\s*\|\s*(.*?)\s*\|\s*$", re.M
)
ACTION_VERBS = (
    "place",
    "attach",
    "insert",
    "push",
    "press",
    "rotate",
    "turn",
    "flip",
    "slide",
    "fit",
    "connect",
    "route",
    "hang",
    "stack",
    "align",
    "remove",
    "seat",
    "mount",
    "snap",
    "clip",
)


@dataclass(frozen=True)
class BuildSpec:
    build_id: str
    title: str
    group: str
    source_pdf: str
    page_start: int
    page_end: int
    guide: str
    structure: str = "page"
    family_title: str | None = None
    candidate_name: str | None = None
    variants: tuple[tuple[str, int, int, str], ...] = field(default_factory=tuple)
    note: str | None = None
    parse_start: int | None = None
    parse_end: int | None = None
    printed_start: int | None = None

    @property
    def guide_page_start(self) -> int:
        return self.parse_start if self.parse_start is not None else self.page_start

    @property
    def guide_page_end(self) -> int:
        return self.parse_end if self.parse_end is not None else self.page_end

    @property
    def printed_page_start(self) -> int:
        return self.printed_start if self.printed_start is not None else self.page_start


TARGET_SPECS: tuple[BuildSpec, ...] = (
    BuildSpec("high-tech-playground", "High-Tech Playground", "P1", "High-Tech-Playground-Instructions.pdf", 1, 25, "high-tech-playground-building-guide.md", family_title="High-Tech Playground", candidate_name="High-Tech Playground"),
    BuildSpec("literary-randomizer", "Literary Randomizer", "P1", "Literary-Randomizer-building-instructions.pdf", 1, 18, "Literary-Randomizer-building-guide-expanded.md", family_title="Literary Randomizer", candidate_name="Literary Randomizer", note="Expanded guide is canonical."),
    BuildSpec("trash-monster-machine", "Trash Monster Machine", "P1", "Trash-Monster-Machine-building-Instructions.pdf", 1, 25, "trash-monster-machine-building-guide.md", family_title="Trash Monster Machine", candidate_name="Trash Monster Machine"),
    BuildSpec("winning-goal", "Winning Goal", "P1", "Winning-Goal-building-instructions.pdf", 1, 24, "winning-goal-building-guide.md", family_title="Winning Goal", candidate_name="Winning Goal"),
    BuildSpec("weightlifter", "Weightlifter", "P1", BOTH_BOOK_B, 68, 87, "ELR-068-complete.md", family_title="Weightlifter", candidate_name="Weightlifter", note="No dedicated guide; canonical source is the complete Book B section, pages 68-87."),
    BuildSpec("good-morning-machine", "Good Morning Machine", "P2", "U5L1.pdf", 1, 12, "U5L1-building-guide.md", family_title="Good Morning Machine", candidate_name="Good Morning Machine"),
    BuildSpec("big-little-helper", "Big Little Helper", "P2", "U5L2.pdf", 1, 31, "U5L2-building-guide.md", family_title="Big Little Helper", candidate_name="Big Little Helper"),
    BuildSpec("race-car", "Race Car", "P2", BOTH_BOOK_B, 4, 18, "BricQ-Race-Car.md", candidate_name="Race Car", variants=(("ELR-068-complete.md", 4, 18, "book_variant"),)),
    BuildSpec("free-throw", "Free Throw", "P2", BOTH_BOOK_B, 20, 38, "BricQ-Free-Throw.md", candidate_name="Free Throw", variants=(("ELR-068-complete.md", 20, 38, "book_variant"),)),
    BuildSpec("bobsled", "Bobsled", "P2", BOTH_BOOK_B, 40, 66, "BricQ-Bobsled-Building-Guide.md", structure="step", candidate_name="Bobsled", variants=(("ELR-068-complete.md", 40, 67, "book_variant"),), note="Step-level guide; uses PDF page markers and a page index.", parse_start=1, parse_end=27, printed_start=40),
    BuildSpec("gravity-car-derby", "Gravity Car Derby", "P2", BOTH_BOOK_B, 88, 102, "BricQ-Gravity-Car-Derby.md", candidate_name="Gravity Car Derby", variants=(("ELR-068-complete.md", 88, 102, "book_variant"),)),
    BuildSpec("fast-lane", "The Fast Lane", "P3", "U2L1.pdf", 1, 22, "U2L1-building-guide.md", family_title="The Fast Lane", candidate_name="The Fast Lane"),
    BuildSpec("classic-carousel", "Classic Carousel", "P3", "U2L2.pdf", 1, 12, "U2L2-building-guide.md", family_title="Classic Carousel", candidate_name="Classic Carousel"),
    BuildSpec("perfect-swing", "The Perfect Swing", "P3", "U2L3.pdf", 1, 24, "U2L3-building-guide.md", family_title="The Perfect Swing", candidate_name="The Perfect Swing"),
    BuildSpec("twirling-teacups", "Twirling Teacups", "P3", "U2L5.pdf", 1, 22, "U2L5-building-guide.md", family_title="Twirling Teacups", candidate_name="Twirling Teacups"),
    BuildSpec("spinning-ferris-wheel", "The Spinning Ferris Wheel", "P3", "U2L6.pdf", 1, 29, "spinning-ferrywheel-building-guide.md", family_title="The Spinning Ferris Wheel", candidate_name="The Spinning Ferris Wheel"),
    BuildSpec("mini-mini-golf", "Mini Mini-Golf", "P3", "U4L1.pdf", 1, 20, "U4L1-building-guide.md", family_title="Mini Mini-Golf", candidate_name="Mini Mini-Golf"),
    BuildSpec("bowling-fun", "Bowling Fun", "P3", "U4L2.pdf", 1, 29, "U4L2-building-guide.md", family_title="Bowling Fun", candidate_name="Bowling Fun"),
    BuildSpec("high-stick-hockey", "High Stick Hockey", "P3", "U4L3.pdf", 1, 24, "U4L3-building-guide.md", family_title="High Stick Hockey", candidate_name="High Stick Hockey"),
    BuildSpec("a-maze-ing", "A-Maze-Ing", "P3", "U4L4.pdf", 1, 24, "U4L4-building-guide.md", family_title="A-Maze-Ing", candidate_name="A-Maze-Ing"),
    BuildSpec("avoid-the-edge", "Avoid the Edge", "P3", "U4L5.pdf", 1, 20, "U4L5-building-guide.md", family_title="Avoid the Edge", candidate_name="Avoid the Edge"),
    BuildSpec("junior-pinball", "Junior Pinball", "P3", "U4L6.pdf", 1, 26, "junior-pingball-building-guide.md", family_title="Junior Pinball", candidate_name="Junior Pinball"),
    BuildSpec("hovering-helicopter", "Hovering Helicopter", "P3", "U3L3.pdf", 1, 29, "U3L3-building-guide.md", family_title="Hovering Helicopter", candidate_name="Hovering Helicopter"),
    BuildSpec("cable-car", "Cable Car", "P3", "U3L5.pdf", 1, 29, "U3L5-building-guide.md", family_title="Cable Car", candidate_name="Cable Car"),
    BuildSpec("big-bus", "Big Bus", "P3", "U3L6.pdf", 1, 43, "happy-traveller-building-guide.md", family_title="Big Bus", candidate_name="Big Bus"),
    BuildSpec("gears", "Gears", "P3", "gears-principle-bi.pdf", 1, 31, "gears-principle-building-guide-expanded.md", family_title="Simple Machines – Principle Models: Gears", candidate_name="Gears", variants=(("gears-principle-building-guide.md", 1, 31, "duplicate_variant"),), note="Expanded guide is canonical; base guide is a variant."),
    BuildSpec("levers", "Levers", "P3", "levers-principle-bi.pdf", 1, 13, "levers-principle-building-guide.md", family_title="Simple Machines – Principle Models: Levers", candidate_name="Levers"),
    BuildSpec("pulleys", "Pulleys", "P3", "pulleys-principle-bi.pdf", 1, 31, "pulleys-principle-building-guide.md", family_title="Simple Machines – Principle Models: Pulleys", candidate_name="Pulleys"),
    BuildSpec("wheels-and-axles", "Wheels and Axles", "P3", "wheel-and-axles-principle-bi.pdf", 1, 19, "wheel-and-axles-principle-building-guide.md", family_title="Simple Machines – Principle Models: Wheels and Axles", candidate_name="Wheels and Axles"),
    BuildSpec("merry-go-round", "Merry-Go-Round", "P3", "merry-go-round-building-instructions.pdf", 1, 20, "merry-go-round-building-guide.md", family_title="Merry-Go-Round", candidate_name="Merry-Go-Round"),
    BuildSpec("car-launcher", "Car Launcher", "addition", "car-launcher-building-instructions.pdf", 1, 2, "car-launcher-building-guide.md", family_title="Car Launcher", candidate_name="Car Launcher"),
    BuildSpec("catapult", "Catapult", "addition", "catapult-building-instructions.pdf", 1, 18, "catapult-building-guide.md", family_title="Catapult", candidate_name="Catapult"),
    BuildSpec("cooling-fan", "Cooling Fan", "addition", "cooling-fan-instructions.pdf", 1, 10, "cooling-fan-building-guide.md", family_title="Cooling Fan", candidate_name="Cooling Fan"),
    BuildSpec("crazy-floors", "Crazy Floors", "addition", "crazy-floors-building-instructions.pdf", 1, 24, "crazy-floors-building-guide.md", family_title="Crazy Floors", candidate_name="Crazy Floors"),
    BuildSpec("detecting-motion", "Detecting Motion", "addition", "detecting-motion-instructions.pdf", 1, 19, "detecting-motion-building-guide.md", family_title="Detecting Motion (Spy Robot)", candidate_name="Detecting Motion"),
    BuildSpec("flashing-snail", "Flashing Snail", "addition", "flashing-snail-instructions.pdf", 1, 7, "flashing-snail-building-guide.md", family_title="Flashing Snail (Glowing Snail)", candidate_name="Flashing Snail"),
    BuildSpec("go-cart", "Go-Cart", "addition", "go-cart-building-instructions.pdf", 1, 20, "go-cart-building-guide.md", family_title="Go-Cart", candidate_name="Go-Cart"),
    BuildSpec("grabber", "Grabber", "addition", "grabber.pdf", 1, 83, "grabber-building-guide.md", family_title="Grabber (Grabbing Objects)", candidate_name="Grabber"),
)

EXTRA_SPECS: tuple[BuildSpec, ...] = (
    BuildSpec("bioglow-book-1", "BIOGLOW Book 1 — Tree", "extra", "biglow-buidling-instrction-visual-1.pdf", 1, 64, "bioglow-book-1-building-guide.md"),
    BuildSpec("bioglow-book-2-inventory", "BIOGLOW Book 2 — Parts Inventory", "extra", "45833_BI_BK2_V29_V39.indd - biglow-buidling-instrction-visual-2(1).pdf", 60, 64, "bioglow-book-2-inventory-guide.md", structure="inventory", note="Printed pages 60-64; 277 inventory rows.", parse_start=1, parse_end=5, printed_start=60),
    BuildSpec("animal-alarm-session-3", "Animal Alarm — Session 3", "extra", "animal-alarm-building-instruction-session3.pdf", 1, 28, "animal-alarm-building-guide.md", family_title="Animal Alarm"),
    BuildSpec("treehouse-camp-session-4", "Treehouse Camp — Session 4", "extra", "tree-camphouse-building-instruction-session4.pdf", 1, 21, "tree-camphouse-building-guide.md", family_title="Treehouse Camp"),
)

ALL_SPECS = (*TARGET_SPECS, *EXTRA_SPECS)


def _family_lookup() -> dict[str, str]:
    data = json.loads(CORPUS_REGISTER.read_text(encoding="utf-8"))
    lookup = {str(f["title"]): str(f["family_id"]) for f in data.get("families", [])}
    for alias in data.get("aliases", []):
        lookup[str(alias["title"])] = str(alias["family_id"])
    return lookup


def load_csv_rows(paths: tuple[Path, ...]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in paths:
        with path.open(encoding="utf-8", newline="") as handle:
            rows.extend(dict(row) for row in csv.DictReader(handle))
    deduped: dict[tuple[str, ...], dict[str, str]] = {}
    for row in rows:
        key = tuple(sorted(row.items()))
        deduped[key] = row
    return list(deduped.values())


def load_part_rows() -> list[dict[str, str]]:
    return load_csv_rows(PART_CSVS)


def load_provisional_rows() -> list[dict[str, str]]:
    return load_csv_rows(PROVISIONAL_CSVS)


def _page_range(value: str) -> tuple[int, int] | None:
    value = value.strip()
    match = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", value)
    if match:
        return int(match.group(1)), int(match.group(2))
    match = re.match(r"^(\d+)$", value)
    if match:
        number = int(match.group(1))
        return number, number
    return None


def _page_candidates(
    rows: list[dict[str, str]],
    build_name: str | None,
    page: int,
    page_start: int,
    page_end: int,
) -> list[dict[str, Any]]:
    if not build_name:
        return []
    matched: list[dict[str, Any]] = []
    for row in rows:
        if row.get("build") != build_name:
            continue
        span = _page_range(str(row.get("page") or ""))
        if span is None:
            continue
        start, end = span
        build_level = start == page_start and end >= page_end
        if build_level and page != page_start:
            continue
        if not build_level and not (start <= page <= end):
            continue
        matched.append(
            {
                "visual_piece": str(row.get("visual_piece") or ""),
                "quantity": row.get("qty"),
                "candidate_design_id": str(row.get("candidate_design_id") or ""),
                "candidate_name": str(row.get("candidate_name") or ""),
                "candidate_colour": str(row.get("candidate_colour") or ""),
                "confidence": str(row.get("confidence") or ""),
                "confidence_band": confidence_band(row.get("confidence"))[0],
                "confidence_score": confidence_band(row.get("confidence"))[1],
                "note": str(row.get("note") or ""),
                "scope": "build" if build_level else "page",
            }
        )
    return matched


def _tokens(value: str) -> set[str]:
    synonyms = {
        "plates": "plate",
        "pins": "pin",
        "bricks": "brick",
        "tiles": "tile",
        "connectors": "pin",
        "connector": "pin",
        "slopes": "slope",
        "beams": "beam",
        "gears": "gear",
        "wheels": "wheel",
        "axles": "axle",
        "studs": "stud",
        "holes": "hole",
        "elements": "element",
        "pieces": "piece",
        "baseplate": "plate",
        "baseplates": "plate",
    }
    return {
        synonyms.get(token, token)
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if len(token) >= 2
    }


GENERIC_TOKENS = frozenset(
    {
        "plate",
        "brick",
        "tile",
        "element",
        "piece",
        "technic",
        "slope",
        "beam",
        "connector",
        "pin",
        "axle",
        "gear",
        "wheel",
        "stud",
        "hole",
        "small",
        "large",
        "long",
        "short",
        "thin",
        "with",
        "and",
        "the",
        "two",
        "one",
    }
)
COLOURS = frozenset(
    {
        "white",
        "black",
        "light",
        "dark",
        "gray",
        "grey",
        "red",
        "blue",
        "yellow",
        "green",
        "lime",
        "tan",
        "brown",
        "orange",
        "purple",
        "magenta",
        "cyan",
        "azure",
    }
)


def _match_piece(
    label: str, candidates: list[dict[str, Any]]
) -> dict[str, Any] | None:
    wanted = _tokens(label)
    label_colours = wanted & COLOURS
    if not wanted:
        return None
    best: tuple[float, dict[str, Any]] | None = None
    for candidate in candidates:
        candidate_colour = str(candidate.get("candidate_colour") or "").lower()
        candidate_tokens = _tokens(candidate["visual_piece"])
        overlap = wanted & candidate_tokens
        if not overlap:
            continue
        colour_words = set(re.findall(r"[a-z]+", candidate_colour))
        if candidate_colour and label_colours and not (colour_words & label_colours):
            continue
        coverage = len(overlap) / len(wanted)
        head_tokens = {
            token
            for token in (candidate_tokens - GENERIC_TOKENS - COLOURS)
            if not token.isdigit()
        }
        head_match = bool(head_tokens & wanted)
        score = max(coverage, 0.5 if head_match else 0.0)
        if best is None or score > best[0]:
            best = (score, candidate)
    if best is not None and best[0] >= 0.4:
        return best[1]
    return None


def _section(text: str, labels: tuple[str, ...], stops: tuple[str, ...]) -> str:
    pattern = re.compile(
        r"(?:^|\n)(?:[-*]\s*)?(?:#{2,4}\s*|\*\*)("
        + "|".join(labels)
        + r")(?:\*\*)?\s*:?\s*",
        re.I,
    )
    match = pattern.search(text)
    if match is None:
        return ""
    start = match.end()
    stop_pattern = re.compile(
        r"(?:^|\n)(?:[-*]\s*)?(?:#{2,4}\s+|\*\*)(?:"
        + "|".join(stops)
        + r")(?:\*\*)?\s*:?\s*",
        re.I,
    )
    stop = stop_pattern.search(text, start)
    end = stop.start() if stop else len(text)
    value = text[start:end].strip()
    value = re.sub(r"^\*{1,2}\s*", "", value)
    return value.strip()


def _bullets(text: str) -> list[str]:
    values: list[str] = []
    for line in text.splitlines():
        match = BULLET.match(line)
        if match:
            value = match.group(1).strip()
            if value:
                values.append(value)
    return values


def _numbered(text: str) -> list[str]:
    values: list[str] = []
    for line in text.splitlines():
        match = NUMBERED.match(line)
        if match:
            value = match.group(1).strip()
            if value:
                values.append(value)
    return values


def _pieces(text: str) -> list[dict[str, Any]]:
    lines = _bullets(text)
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if (
        first
        and not first.startswith(("-", "*"))
        and not first.startswith("**")
        and not first.startswith("#")
    ):
        lines.insert(0, first)
    expanded: list[str] = []
    for line in lines:
        line = re.sub(r"^Step\s+\d+\s*:\s*", "", line, flags=re.I)
        parts = re.split(r";\s*|,\s*(?=\d)", line)
        expanded.extend(part.strip().rstrip(".") for part in parts if part.strip())
    pieces: list[dict[str, Any]] = []
    for line in expanded:
        if line.strip() in {"---", "***", "—"}:
            continue
        if re.search(r"no new pieces|none|reference only", line, re.I):
            continue
        match = QUANTITY.match(line)
        quantity = match.group(1) if match else None
        label = match.group(2).strip() if match else line.strip()
        pieces.append(
            {
                "quantity": quantity,
                "label": label,
                "candidate_design_id": None,
                "candidate_name": None,
                "candidate_colour": None,
                "confidence": None,
                "confidence_band": None,
                "confidence_score": None,
                "unresolved_reason": None,
            }
        )
    return pieces


def _orientation(text: str) -> dict[str, Any]:
    lowered = text.lower()
    if "exploded" in lowered:
        view_type = "exploded"
    elif any(word in lowered for word in ("underside", "upside down", "inverted", "bottom")):
        view_type = "underside"
    elif any(word in lowered for word in ("from above", "top view", "plan view", "above")):
        view_type = "top"
    elif any(word in lowered for word in ("three-quarter", "oblique", "isometric", "diagonal")):
        view_type = "oblique"
    else:
        view_type = "unknown"
    sentences = re.split(r"(?<=[.!?])\s+", text)
    rotation = [
        sentence.strip()
        for sentence in sentences
        if re.search(r"\b(rotate|turn|flip|rotation symbol)\b", sentence, re.I)
    ]
    hidden = [
        sentence.strip()
        for sentence in sentences
        if re.search(r"\b(hidden|obscured|concealed|not visible)\b", sentence, re.I)
    ]
    faces = sorted(
        {
            face
            for face in ("front", "back", "left", "right", "top", "underside", "near", "far")
            if re.search(rf"\b{face}\b", lowered)
        }
    )
    return {
        "view_type": view_type,
        "view_direction": sentences[0].strip() if sentences and sentences[0].strip() else "",
        "fixed_landmarks": [
            sentence.strip()
            for sentence in sentences
            if re.search(r"\b(front|rear|left|right|corner|landmark)\b", sentence, re.I)
        ][:6],
        "rotation_instruction": rotation,
        "visible_faces": faces,
        "hidden_or_obscured": hidden,
        "raw_text": text,
    }


def _visual(pieces: list[dict[str, Any]], orientation: dict[str, Any], title: str) -> dict[str, Any]:
    raw = str(orientation.get("raw_text", "")).lower()
    if any(word in raw for word in ("finished", "preview", "final")):
        visual_type = "preview"
    elif "inset" in raw:
        visual_type = "inset"
    elif "subassembly" in raw:
        visual_type = "subassembly"
    elif "reference" in raw or "cover" in raw:
        visual_type = "reference"
    else:
        visual_type = "model"
    labels = [piece["label"] for piece in pieces]
    return {
        "what_it_shows": title,
        "visual_type": visual_type,
        "visible_components": labels,
        "new_components": labels,
        "component_roles": [],
        "precedence": "human",
        "derived_comparison": {
            "status": "not_merged",
            "policy": "human_guide_supplements_derived_image_description",
        },
    }


def _safety_category(text: str) -> str:
    lowered = text.lower()
    if "chok" in lowered or "small part" in lowered:
        return "choking_hazard"
    if "pinch" in lowered or "finger" in lowered:
        return "pinch_point"
    if any(word in lowered for word in ("eye", "launch", "fly", "projectile")):
        return "projectile"
    if any(word in lowered for word in ("battery", "motor", "electrical")):
        return "electrical"
    if any(word in lowered for word in ("fall", "drop", "stability", "stand")):
        return "fall_or_stability"
    return "supervision"


def _verification_checks(
    record_id: str, items: list[str], citation: dict[str, Any]
) -> list[dict[str, Any]]:
    return [
        {
            "check_id": f"{record_id}-verify-{index:02d}",
            "claim_type": "verification_check",
            "text": text,
            "citation": {**citation, "section": "Assembly verification"},
            "relationship": "verifies_assembly_instructions",
            "coach_only": True,
            "description_method": "human",
            "review_state": REVIEW_STATE,
            "rights_status": RIGHTS_STATUS,
            "approval_state": APPROVAL_STATE,
        }
        for index, text in enumerate(items, start=1)
    ]


def _safety_checks(
    record_id: str, items: list[str], citation: dict[str, Any]
) -> list[dict[str, Any]]:
    return [
        {
            "check_id": f"{record_id}-safety-{index:02d}",
            "claim_type": "safety_note",
            "text": text,
            "safety_category": _safety_category(text),
            "citation": {**citation, "section": "Safety"},
            "coach_only": True,
            "description_method": "human",
            "review_state": REVIEW_STATE,
            "rights_status": RIGHTS_STATUS,
            "approval_state": APPROVAL_STATE,
        }
        for index, text in enumerate(items, start=1)
    ]


def _spatial(instructions: list[str]) -> dict[str, Any]:
    lowered = " ".join(instructions).lower()
    actions = sorted({verb for verb in ACTION_VERBS if re.search(rf"\b{verb}", lowered)})
    targets = [
        sentence.strip()
        for sentence in instructions
        if re.search(r"\b(onto|into|on|at|inside|under|across)\b", sentence, re.I)
    ]
    return {
        "actions": actions,
        "instructions": instructions,
        "target_location": targets[:6],
        "before_state": instructions[0] if instructions else "",
        "after_state": instructions[-1] if instructions else "",
    }


def _record(
    spec: BuildSpec,
    *,
    page: int,
    title: str,
    step: str | None,
    section: str,
    printed_page: int | None = None,
    record_type: str = "build_step",
) -> dict[str, Any]:
    pieces_text = _section(
        section,
        ("Pieces needed", "Parts"),
        ("Image orientation and surroundings", "View and surroundings", "Building instructions", "Build", "Assembly verification", "Purpose and check"),
    )
    orientation_text = _section(
        section,
        ("Image orientation and surroundings", "View and surroundings"),
        ("Building instructions", "Build", "Assembly verification", "Purpose and check", "Safety"),
    )
    instructions_text = _section(
        section,
        ("Building instructions", "Build"),
        ("Assembly verification", "Assembly check", "Purpose and check", "Safety"),
    )
    verification_text = _section(
        section,
        ("Assembly verification", "Assembly check", "Purpose and check"),
        ("Safety",),
    )
    pieces = _pieces(pieces_text)
    if record_type == "inventory":
        pieces = []
    instructions = _numbered(instructions_text) or [
        line.strip() for line in instructions_text.splitlines() if line.strip()
    ]
    verification = [
        line.strip()
        for line in verification_text.splitlines()
        if line.strip()
        and line.strip() not in {"---", "***", "—"}
        and not line.strip().startswith(("- ", "* "))
    ] or _bullets(verification_text)
    safety = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", section)
        if re.search(r"\b(safety|warning|caution|do not|keep clear|choking)\b", sentence, re.I)
    ]
    candidate_page = printed_page if printed_page is not None else page
    candidates = _page_candidates(
        _PART_ROWS,
        spec.candidate_name,
        candidate_page,
        spec.printed_page_start,
        spec.printed_page_start
        + (spec.page_end - spec.page_start),
    )
    for piece in pieces:
        match = _match_piece(str(piece["label"]), candidates)
        if match and match.get("confidence") != "unresolved":
            piece["candidate_design_id"] = match["candidate_design_id"]
            piece["candidate_name"] = match["candidate_name"]
            piece["candidate_colour"] = match["candidate_colour"]
            piece["confidence"] = match["confidence"]
            piece["confidence_band"], piece["confidence_score"] = confidence_band(
                match["confidence"]
            )
        else:
            piece["unresolved_reason"] = "no_candidate_match_on_page"
    orientation = _orientation(orientation_text)
    if record_type == "inventory":
        orientation["view_type"] = "inventory"
    suffix = (
        f"-step{int(step):02d}"
        if spec.structure == "step" and step and step.isdigit()
        else ""
    )
    record_id = f"{spec.build_id}#p{candidate_page:03d}{suffix}"
    citation = {
        "guide_path": f"docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions/{spec.guide}",
        "source_pdf": spec.source_pdf,
        "pdf_page": page,
        "printed_page": printed_page if printed_page is not None else page,
        "step": step,
        "record_id": record_id,
    }
    return {
        "record_id": record_id,
        "build_id": spec.build_id,
        "title": title,
        "record_type": record_type,
        "step": step,
        "pieces_needed": pieces,
        "visual_representation": _visual(pieces, orientation, title),
        "orientation": orientation,
        "spatial_action": _spatial(instructions),
        "verification": verification,
        "verification_checks": _verification_checks(record_id, verification, citation),
        "safety": safety,
        "safety_checks": _safety_checks(record_id, safety, citation),
        "part_candidates": candidates,
        "provenance": {
            "guide_path": citation["guide_path"],
            "source_pdf": spec.source_pdf,
            "pdf_page": page,
            "printed_page": citation["printed_page"],
            "step": step,
            "span": section.strip()[:240],
        },
        "claim_type": "derived",
        "description_method": "human",
        "review_state": REVIEW_STATE,
        "rights_status": RIGHTS_STATUS,
        "approval_state": APPROVAL_STATE,
        "publication": PUBLICATION,
    }


def _parse_page_guide(spec: BuildSpec, text: str) -> list[dict[str, Any]]:
    matches = list(PAGE_HEADING.finditer(text))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        page = int(match.group(1))
        if not (spec.guide_page_start <= page <= spec.guide_page_end):
            continue
        title = match.group(3).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[start:end]
        step_match = re.search(r"Step\s+([0-9.]+)", title, re.I)
        printed_page = (
            int(match.group(2))
            if match.group(2)
            else spec.printed_page_start + (page - spec.guide_page_start)
        )
        records.append(
            _record(
                spec,
                page=page,
                title=title,
                step=step_match.group(1) if step_match else None,
                section=section,
                printed_page=printed_page,
                record_type="inventory" if spec.structure == "inventory" else "build_step",
            )
        )
    return records


def _parse_step_guide(spec: BuildSpec, text: str) -> list[dict[str, Any]]:
    matches = list(STEP_HEADING.finditer(text))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[start:end]
        page_match = re.search(r"PDF\s*p\.\s*(\d+)", section, re.I)
        page = int(page_match.group(1)) if page_match else spec.guide_page_start
        if not (spec.guide_page_start <= page <= spec.guide_page_end):
            continue
        step = match.group(1)
        title = match.group(2).strip()
        printed_page = spec.printed_page_start + (page - spec.guide_page_start)
        records.append(
            _record(
                spec,
                page=page,
                title=f"Step {step} — {title}",
                step=step,
                section=section,
                printed_page=printed_page,
            )
        )
    return records


def _parse_inventory(spec: BuildSpec, text: str) -> list[dict[str, Any]]:
    matches = list(PAGE_HEADING.finditer(text))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        page = int(match.group(1))
        if not (spec.guide_page_start <= page <= spec.guide_page_end):
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[start:end]
        rows = [
            {
                "quantity": int(quantity),
                "element_id": element_id,
                "description": description.strip(),
            }
            for quantity, element_id, description in INVENTORY_ROW.findall(section)
        ]
        printed_page = (
            int(match.group(2))
            if match.group(2)
            else spec.printed_page_start + (page - spec.guide_page_start)
        )
        record = _record(
            spec,
            page=page,
            title=match.group(3).strip(),
            step=None,
            section=section,
            printed_page=printed_page,
            record_type="inventory",
        )
        record["inventory_rows"] = rows
        record["element_ids"] = [row["element_id"] for row in rows]
        records.append(record)
    return records


def parse_guide(spec: BuildSpec) -> list[dict[str, Any]]:
    path = SOURCE_ROOT / spec.guide
    text = path.read_text(encoding="utf-8")
    if spec.structure == "inventory":
        return _parse_inventory(spec, text)
    if spec.structure == "step":
        return _parse_step_guide(spec, text)
    return _parse_page_guide(spec, text)


def build_registry() -> dict[str, Any]:
    families = _family_lookup()
    builds: list[dict[str, Any]] = []
    guide_files: list[dict[str, Any]] = []
    for spec in ALL_SPECS:
        family_id = families.get(spec.family_title or "")
        guide_files.append(
            {
                "guide_path": f"docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions/{spec.guide}",
                "build_id": spec.build_id,
                "role": "canonical",
                "page_start": spec.page_start,
                "page_end": spec.page_end,
            }
        )
        for guide, start, end, role in spec.variants:
            guide_files.append(
                {
                    "guide_path": f"docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions/{guide}",
                    "build_id": spec.build_id,
                    "role": role,
                    "page_start": start,
                    "page_end": end,
                }
            )
        builds.append(
            {
                "build_id": spec.build_id,
                "title": spec.title,
                "group": spec.group,
                "target": spec.group != "extra",
                "family_id": family_id,
                "source_pdf": spec.source_pdf,
                "page_start": spec.page_start,
                "page_end": spec.page_end,
                "page_count": spec.page_end - spec.page_start + 1,
                "structure": spec.structure,
                "canonical_guide": spec.guide,
                "candidate_name": spec.candidate_name,
                "notes": spec.note,
                "review_state": REVIEW_STATE,
                "rights_status": RIGHTS_STATUS,
                "approval_state": APPROVAL_STATE,
                "publication": PUBLICATION,
            }
        )
    builds.sort(key=lambda item: item["build_id"])
    guide_files.sort(key=lambda item: (item["build_id"], item["role"], item["guide_path"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": "supplement-build-registry",
        "source_root": "docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/lego-education-grades-2-5/human-verify-instructions",
        "builds": builds,
        "guide_files": guide_files,
        "summary": {
            "builds": len(builds),
            "target_builds": sum(1 for build in builds if build["target"]),
            "extra_builds": sum(1 for build in builds if not build["target"]),
            "guide_files": len(guide_files),
            "physical_guide_files": len({guide["guide_path"] for guide in guide_files}),
            "canonical_guides": sum(1 for guide in guide_files if guide["role"] == "canonical"),
            "variants": sum(1 for guide in guide_files if guide["role"] != "canonical"),
        },
        "review_policy": REVIEW_POLICY,
        "publication": PUBLICATION,
        "boundaries": {
            "review": "Every build guide record is reviewed and approved.",
            "rights": "Every build guide record is rights_status=provided.",
            "release": "Publication, child-facing use, and download are authorized.",
        },
    }


def build_pages() -> dict[str, Any]:
    builds: list[dict[str, Any]] = []
    for spec in ALL_SPECS:
        records = parse_guide(spec)
        builds.append(
            {
                "build_id": spec.build_id,
                "title": spec.title,
                "pages": records,
            }
        )
    total_pages = sum(len(build["pages"]) for build in builds)
    orientation_pages = sum(
        1
        for build in builds
        for page in build["pages"]
        if page["orientation"]["raw_text"].strip()
    )
    verification_pages = sum(
        1
        for build in builds
        for page in build["pages"]
        if page["verification"]
    )
    part_pages = sum(
        1
        for build in builds
        for page in build["pages"]
        if page["pieces_needed"]
    )
    verification_checks = sum(
        len(page["verification_checks"])
        for build in builds
        for page in build["pages"]
    )
    safety_checks = sum(
        len(page["safety_checks"])
        for build in builds
        for page in build["pages"]
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": "supplement-build-pages",
        "builds": builds,
        "summary": {
            "builds": len(builds),
            "pages": total_pages,
            "pages_with_parts": part_pages,
            "pages_with_orientation": orientation_pages,
            "pages_with_verification": verification_pages,
            "verification_checks": verification_checks,
            "safety_checks": safety_checks,
            "pieces": sum(
                len(page["pieces_needed"])
                for build in builds
                for page in build["pages"]
            ),
            "part_candidates": sum(
                len(page["part_candidates"])
                for build in builds
                for page in build["pages"]
            ),
            "inventory_rows": sum(
                len(page.get("inventory_rows") or [])
                for build in builds
                for page in build["pages"]
            ),
            "rights_approved": total_pages,
        },
        "review_policy": REVIEW_POLICY,
        "publication": PUBLICATION,
        "visual_policy": {
            "human_guide": "takes_precedence_for_build_steps",
            "derived_image_description": "kept_as_supporting_provenance",
            "conflict_rule": "record_both_do_not_overwrite_derived_evidence",
            "coach_only": True,
        },
        "boundaries": {
            "claim": "Every page is a derived human interpretation.",
            "review": "Every page is reviewed and approved.",
            "rights": "Every page is rights_status=provided.",
        },
    }


def _build_by_name() -> dict[str, str]:
    names: dict[str, str] = {}
    for spec in ALL_SPECS:
        name = spec.candidate_name or spec.family_title or spec.title
        names[name] = spec.build_id
    return names


def _parts_document(
    source_rows: list[dict[str, str]],
    *,
    artifact_id: str,
    default_review_state: str,
    review_policy: dict[str, Any],
    boundaries: dict[str, str],
) -> dict[str, Any]:
    build_by_name = _build_by_name()
    rows: list[dict[str, Any]] = []
    for row in source_rows:
        build_name = str(row.get("build") or "")
        band, score = confidence_band(row.get("confidence"))
        review_state = str(row.get("review_state") or default_review_state)
        rows.append(
            {
                "build_id": build_by_name.get(build_name),
                "build_name": build_name,
                "page": row.get("page"),
                "quantity": row.get("qty"),
                "visual_piece": row.get("visual_piece"),
                "candidate_design_id": row.get("candidate_design_id"),
                "candidate_name": row.get("candidate_name"),
                "candidate_colour": row.get("candidate_colour"),
                "confidence": row.get("confidence"),
                "confidence_band": band,
                "confidence_score": score,
                "note": row.get("note"),
                "claim_type": "derived",
                "review_state": review_state,
                "rights_status": RIGHTS_STATUS,
                "approval_state": (
                    APPROVAL_STATE if review_state == REVIEW_STATE else "pending"
                ),
                "publication": PUBLICATION,
            }
        )
    rows.sort(
        key=lambda item: (
            str(item["build_name"]),
            str(item["page"]),
            str(item["visual_piece"]),
            str(item["candidate_design_id"]),
        )
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": artifact_id,
        "rows": rows,
        "summary": {
            "rows": len(rows),
            "builds": len({row["build_name"] for row in rows}),
            "exact": sum(1 for row in rows if row["confidence"] == "exact"),
            "probable": sum(1 for row in rows if row["confidence"] == "probable"),
            "uncertain": sum(1 for row in rows if row["confidence"] == "uncertain"),
            "unresolved": sum(1 for row in rows if row["confidence"] == "unresolved"),
            "bands": {
                band: sum(1 for row in rows if row["confidence_band"] == band)
                for band in (
                    "answer",
                    "candidate_high",
                    "candidate",
                    "below_threshold",
                    "not_applicable",
                )
            },
            "rights_approved": len(rows),
            "reviewed": sum(
                1 for row in rows if row["review_state"] == REVIEW_STATE
            ),
            "needs_review": sum(
                1 for row in rows if row["review_state"] != REVIEW_STATE
            ),
        },
        "review_policy": review_policy,
        "publication": PUBLICATION,
        "boundaries": boundaries,
    }


def build_parts() -> dict[str, Any]:
    return _parts_document(
        _PART_ROWS,
        artifact_id="supplement-build-parts",
        default_review_state=REVIEW_STATE,
        review_policy=REVIEW_POLICY,
        boundaries={
            "review": "Every candidate row is reviewed and approved.",
            "substitution": "No substitution is automatic; a coach must confirm.",
            "rights": "Every row is rights_status=provided.",
        },
    )


def build_provisional_parts() -> dict[str, Any]:
    return _parts_document(
        load_provisional_rows(),
        artifact_id="supplement-build-parts-provisional",
        default_review_state="needs_review",
        review_policy={
            **REVIEW_POLICY,
            "uploader_verified": False,
            "owner_signoff": False,
            "approval": False,
            "review_state": "needs_review",
            "reason": "Derived from guide prose; awaiting human part-identity review.",
        },
        boundaries={
            "review": "No row is reviewed or approved yet.",
            "substitution": "No substitution is automatic; a coach must confirm.",
            "rights": "Every row is rights_status=provided.",
        },
    )


_PART_ROWS = load_part_rows()


CARD_HEADING = re.compile(r"^### 7\.(\d+)\s+(.+?)\s+—\s+(.+)$", re.M)
SUBSTITUTE_LINE = re.compile(
    r"^\s*-\s*\*(Function-preserving|Function-approximating|Representation-only):\*\s*(.+)$",
    re.I,
)
DESIGN_ID = re.compile(r"\b(\d{4,6}[a-z0-9]*)\b", re.I)


def _card_field(body: str, label: str) -> str:
    match = re.search(
        rf"\*\*{re.escape(label)}:\*\*\s*(.*?)(?=\n- \*\*|\n### |\Z)",
        body,
        re.S,
    )
    return " ".join(match.group(1).split()) if match else ""


def _table_quantity(value: str) -> int:
    value = value.strip()
    if value in {"", "—", "–", "-"}:
        return 0
    match = re.match(r"(\d+)", value)
    return int(match.group(1)) if match else 0


def _table_section(text: str, heading: str, stop: str) -> str:
    start = text.find(heading)
    if start < 0:
        return ""
    start += len(heading)
    end = text.find(stop, start)
    return text[start:end] if end >= 0 else text[start:]


_QUANTITY_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "a": 1,
    "an": 1,
}


def _substitute_quantity(phrase: str, to_part_id: str | None) -> int | None:
    """Derive the primary target-part count from a substitute phrase.

    The source labels are prose. The count is the larger of the leading number
    word and the number of times the target design ID appears, so
    "one 3010 1 x 4 plus one 3010" is two. A label with no design ID has no
    structured piece count.
    """
    if not to_part_id:
        return None
    leading = 1
    match = re.match(r"^\s*(one|two|three|four|five|six|a|an)\b", phrase, re.I)
    if match:
        leading = _QUANTITY_WORDS[match.group(1).lower()]
    occurrences = len(
        re.findall(
            rf"(?<![0-9a-z]){re.escape(to_part_id)}(?![0-9a-z])",
            phrase,
            re.I,
        )
    )
    return max(leading, occurrences, 1)


def build_curriculum_availability() -> dict[str, Any]:
    """Parse the parent-set and main-inventory quantities from the dossier."""
    text = SUBSTITUTION_DOSSIER.read_text(encoding="utf-8")
    rows: dict[str, dict[str, Any]] = {}

    section_61 = _table_section(text, "### 6.1", "### 6.2")
    for line in section_61.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 7 or not cells[0].isdigit():
            continue
        part_id = cells[1].strip("`")
        main_quantity = _table_quantity(cells[3])
        quantity_45345 = _table_quantity(cells[4])
        quantity_45401 = _table_quantity(cells[5])
        rows[part_id] = {
            "part_id": part_id,
            "name": cells[2],
            "main_quantity": main_quantity,
            "set_45345_quantity": quantity_45345,
            "set_45401_quantity": quantity_45401,
            "supplement_only": False,
            "priority": cells[6],
            "source_table": "6.1",
        }

    section_62 = _table_section(text, "### 6.2", "## 7")
    for line in section_62.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0].lower() == "part":
            continue
        part_id = cells[0].strip("`")
        if not re.match(r"^\d{4,6}[a-z0-9]*$", part_id, re.I):
            continue
        set_label = cells[2]
        set_labels = [label.strip() for label in set_label.split("/")]
        quantities = [part.strip() for part in cells[3].split("/")]
        row = rows.setdefault(
            part_id,
            {
                "part_id": part_id,
                "name": cells[1],
                "main_quantity": 0,
                "set_45345_quantity": 0,
                "set_45401_quantity": 0,
                "supplement_only": True,
                "priority": cells[4],
                "source_table": "6.2",
            },
        )
        row["supplement_only"] = True
        for label, quantity_text in zip(set_labels, quantities, strict=False):
            quantity = _table_quantity(quantity_text)
            if label == "main":
                row["main_quantity"] = max(row["main_quantity"], quantity)
            elif "45345" in label:
                row["set_45345_quantity"] = max(
                    row["set_45345_quantity"], quantity
                )
            elif "45401" in label:
                row["set_45401_quantity"] = max(
                    row["set_45401_quantity"], quantity
                )

    output_rows: list[dict[str, Any]] = []
    for part_id in sorted(rows):
        row = rows[part_id]
        sources: list[str] = []
        if row["main_quantity"] > 0:
            sources.append("main_inventory")
        if row["set_45345_quantity"] > 0:
            sources.append("45345")
        if row["set_45401_quantity"] > 0:
            sources.append("45401")
        row["availability_sources"] = sources
        row["in_curriculum"] = bool(sources)
        output_rows.append(row)

    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": "curriculum-part-availability",
        "sources": {
            "dossier": "docs/research/2026-12-06-supplement-build-parts-and-substitutes.md",
            "tables": ["6.1", "6.2"],
        },
        "rows": output_rows,
        "summary": {
            "rows": len(output_rows),
            "in_curriculum": sum(1 for row in output_rows if row["in_curriculum"]),
            "main_inventory": sum(
                1 for row in output_rows if row["main_quantity"] > 0
            ),
            "set_45345": sum(
                1 for row in output_rows if row["set_45345_quantity"] > 0
            ),
            "set_45401": sum(
                1 for row in output_rows if row["set_45401_quantity"] > 0
            ),
            "supplement_only": sum(
                1 for row in output_rows if row["supplement_only"]
            ),
        },
        "review_policy": REVIEW_POLICY,
        "publication": PUBLICATION,
        "boundaries": {
            "claim": "Quantities are copied from the research dossier tables.",
            "review": "Availability is reviewed and approved.",
            "rights": "Set inventory is cleared for publication and download.",
        },
    }


def build_substitutions() -> dict[str, Any]:
    text = SUBSTITUTION_DOSSIER.read_text(encoding="utf-8")
    availability = {
        row["part_id"]: row
        for row in build_curriculum_availability()["rows"]
    }
    matches = list(CARD_HEADING.finditer(text))
    parts: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        card_number = match.group(1)
        part_id = match.group(2).strip()
        part_name = match.group(3).strip()
        confidence_text = _card_field(body, "Confidence")
        confidence = "B" if "B" in confidence_text else confidence_text
        substitutes_match = re.search(
            r"\*\*Substitutes:\*\*\s*(.*?)(?=\n- \*\*Confidence:|\n### |\Z)",
            body,
            re.S,
        )
        substitutes_text = substitutes_match.group(1) if substitutes_match else ""
        card_edges: list[dict[str, Any]] = []
        for line in substitutes_text.splitlines():
            line_match = SUBSTITUTE_LINE.match(line)
            if line_match is None:
                continue
            label, phrases = line_match.group(1), line_match.group(2)
            relation = {
                "function-preserving": "function_preserving",
                "function-approximating": "function_approximating",
                "representation-only": "representation_only",
            }[label.lower()]
            for phrase_index, phrase in enumerate(
                (part.strip() for part in phrases.split(";") if part.strip()),
                start=1,
            ):
                design_match = DESIGN_ID.search(phrase)
                substitute_id = design_match.group(1) if design_match else None
                to_quantity = _substitute_quantity(phrase, substitute_id)
                available = availability.get(substitute_id or "")
                in_curriculum = bool(available and available["in_curriculum"])
                constraints = (
                    phrase
                    if re.search(r"\b(only if|changes|if)\b", phrase, re.I)
                    else None
                )
                edge = {
                    "edge_id": f"{re.sub(r'[^a-z0-9]+', '-', part_id.lower())}-{relation}-{phrase_index:02d}",
                    "from_part_id": part_id,
                    "from_part_name": part_name,
                    "to_part_id": substitute_id,
                    "to_label": phrase,
                    "to_quantity": to_quantity,
                    "quantity_unit": (
                        "parts_per_set" if to_quantity is not None else None
                    ),
                    "to_quantity_basis": (
                        "source_label" if to_quantity is not None else "not_applicable"
                    ),
                    "relation": relation,
                    "availability": (
                        "in_curriculum" if in_curriculum else "replacement"
                    ),
                    "availability_sources": (
                        available["availability_sources"] if in_curriculum else []
                    ),
                    "curriculum_quantities": (
                        {
                            "main_inventory": available["main_quantity"],
                            "45345": available["set_45345_quantity"],
                            "45401": available["set_45401_quantity"],
                        }
                        if in_curriculum
                        else {}
                    ),
                    "constraints": constraints,
                    "confidence": confidence,
                    "requires_coach_confirmation": True,
                    "claim_type": "derived",
                    "review_state": REVIEW_STATE,
                    "rights_status": RIGHTS_STATUS,
                    "approval_state": APPROVAL_STATE,
                    "publication": PUBLICATION,
                    "source_ref": {
                        "source_path": "docs/research/2026-12-06-supplement-build-parts-and-substitutes.md",
                        "card": f"7.{card_number}",
                        "heading": f"{part_id} — {part_name}",
                    },
                }
                card_edges.append(edge)
                edges.append(edge)
        parts.append(
            {
                "part_id": part_id,
                "part_name": part_name,
                "what_it_is": _card_field(body, "What it is"),
                "main_role": _card_field(body, "Main role"),
                "supplement_role": _card_field(body, "Supplement role"),
                "comparable_design_ids": sorted(
                    set(DESIGN_ID.findall(_card_field(body, "Comparable LEGO parts")))
                ),
                "substitutes": card_edges,
                "curriculum_substitute_count": sum(
                    1
                    for edge in card_edges
                    if edge["availability"] == "in_curriculum"
                ),
                "replacement_substitute_count": sum(
                    1
                    for edge in card_edges
                    if edge["availability"] == "replacement"
                ),
                "confidence": confidence,
                "claim_type": "derived",
                "review_state": REVIEW_STATE,
                "rights_status": RIGHTS_STATUS,
                "approval_state": APPROVAL_STATE,
                "publication": PUBLICATION,
                "source_ref": {
                    "source_path": "docs/research/2026-12-06-supplement-build-parts-and-substitutes.md",
                    "card": f"7.{card_number}",
                    "heading": f"{part_id} — {part_name}",
                },
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": "part-substitutions",
        "parts": parts,
        "edges": edges,
        "summary": {
            "parts": len(parts),
            "edges": len(edges),
            "function_preserving": sum(
                1 for edge in edges if edge["relation"] == "function_preserving"
            ),
            "function_approximating": sum(
                1 for edge in edges if edge["relation"] == "function_approximating"
            ),
            "representation_only": sum(
                1 for edge in edges if edge["relation"] == "representation_only"
            ),
            "edges_with_design_id": sum(1 for edge in edges if edge["to_part_id"]),
            "edges_with_piece_count": sum(
                1 for edge in edges if edge["to_quantity"] is not None
            ),
            "edges_in_curriculum": sum(
                1 for edge in edges if edge["availability"] == "in_curriculum"
            ),
            "edges_replacement": sum(
                1 for edge in edges if edge["availability"] == "replacement"
            ),
            "rights_approved": len(edges),
        },
        "review_policy": REVIEW_POLICY,
        "publication": PUBLICATION,
        "boundaries": {
            "review": "Every substitute edge is reviewed and approved.",
            "confirmation": (
                "No substitution is automatic; the child chooses. The legacy "
                "coach-confirmation flag is ignored at render time."
            ),
            "rights": "Every edge is rights_status=provided.",
        },
    }



def write_json(document: dict[str, Any], path: Path) -> None:
    Path(path).write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    registry = build_registry()
    pages = build_pages()
    parts = build_parts()
    provisional = build_provisional_parts()
    curriculum = build_curriculum_availability()
    substitutions = build_substitutions()
    write_json(registry, REGISTRY_OUTPUT)
    write_json(pages, PAGES_OUTPUT)
    write_json(parts, PARTS_OUTPUT)
    write_json(provisional, PROVISIONAL_PARTS_OUTPUT)
    write_json(curriculum, CURRICULUM_AVAILABILITY_OUTPUT)
    write_json(substitutions, SUBSTITUTIONS_OUTPUT)
    print(
        f"wrote {REGISTRY_OUTPUT}: {registry['summary']}\n"
        f"wrote {PAGES_OUTPUT}: {pages['summary']}\n"
        f"wrote {PARTS_OUTPUT}: {parts['summary']}\n"
        f"wrote {PROVISIONAL_PARTS_OUTPUT}: {provisional['summary']}\n"
        f"wrote {CURRICULUM_AVAILABILITY_OUTPUT}: {curriculum['summary']}\n"
        f"wrote {SUBSTITUTIONS_OUTPUT}: {substitutions['summary']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
