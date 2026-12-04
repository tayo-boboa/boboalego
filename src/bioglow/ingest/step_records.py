"""Typed, source-located build-step records (spec 0011).

The text build instructions (``build-text-1``) carry the rich, explicit facts:
part names with colour and dimensions, actions, and spatial relations. This
module turns that prose into typed step records with per-fact provenance and an
explicit ``unknown``/``needs_review`` state for anything the text does not
settle. Vision is an optional, targeted enrichment — never a mandatory
per-step caption (spec 0011 §8).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, replace
from enum import StrEnum
from typing import Any

BUILD_RECORD_SCHEMA_VERSION = "3"


def _slug(value: str) -> str:
    """Stable lowercase identifier fragment for record IDs."""
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "unnamed"


class EvidenceSource(StrEnum):
    TEXT = "text"
    OCR = "ocr"
    VISION = "vision"


class ReviewState(StrEnum):
    SOURCE_STATED = "source_stated"
    OCR_EXTRACTED = "ocr_extracted"
    VISION_OBSERVED = "vision_observed"
    UNKNOWN = "unknown"
    NEEDS_REVIEW = "needs_review"


@dataclass(frozen=True)
class FactEvidence:
    source_path: str
    source_hash: str
    page: int
    text_span: str = ""
    bbox: list[float] | None = None
    crop_path: str | None = None


@dataclass(frozen=True)
class PartOccurrence:
    concept: str | None
    concept_id: str | None
    wording: str
    count: int | None = None
    colour: str | None = None
    colours: list[str] | None = None
    shape: str | None = None
    source: EvidenceSource = EvidenceSource.TEXT
    review: ReviewState = ReviewState.SOURCE_STATED
    evidence: FactEvidence | None = None


@dataclass(frozen=True)
class Action:
    verb: str
    object_ref: str | None = None
    source: EvidenceSource = EvidenceSource.TEXT
    review: ReviewState = ReviewState.SOURCE_STATED
    evidence: FactEvidence | None = None


@dataclass(frozen=True)
class Relation:
    predicate: str
    subject: str | None = None
    object: str | None = None
    qualifiers: dict[str, str] = field(default_factory=dict)
    source: EvidenceSource = EvidenceSource.TEXT
    review: ReviewState = ReviewState.SOURCE_STATED
    evidence: FactEvidence | None = None


@dataclass(frozen=True)
class ReviewNote:
    field: str
    state: ReviewState
    reason: str


@dataclass(frozen=True)
class VisualObservation:
    field: str
    value: str | None
    evidence: FactEvidence
    review: ReviewState = ReviewState.NEEDS_REVIEW
    source: EvidenceSource = EvidenceSource.VISION


@dataclass(frozen=True)
class StepRecord:
    doc_id: str
    source_path: str
    source_hash: str
    page: int
    step: int | None
    substep: str | None
    sub_build: str | None = None
    book: int | None = None
    bag: int | None = None
    group: int | None = None
    ocr_text: str = ""
    bbox: list[float] | None = None
    crop_path: str | None = None
    parts: list[PartOccurrence] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    relations: list[Relation] = field(default_factory=list)
    review: list[ReviewNote] = field(default_factory=list)
    visual_observations: list[VisualObservation] = field(default_factory=list)

    @property
    def record_id(self) -> str:
        suffix = f"-{_slug(self.sub_build)}" if self.sub_build else ""
        if self.step is None:
            return f"{self.doc_id}#p{self.page:03d}{suffix}"
        step_id = f"{self.step:02d}"
        if self.substep:
            step_id = f"{step_id}.{self.substep}"
        return f"{self.doc_id}#p{self.page:03d}-step{step_id}{suffix}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "schema_version": BUILD_RECORD_SCHEMA_VERSION,
            "doc_id": self.doc_id,
            "source_path": self.source_path,
            "source_hash": self.source_hash,
            "book": self.book,
            "bag": self.bag,
            "group": self.group,
            "sub_build": self.sub_build,
            "page": self.page,
            "step": self.step,
            "substep": self.substep,
            "bbox": self.bbox,
            "crop_path": self.crop_path,
            "ocr_text": self.ocr_text,
            "parts": [asdict(part) for part in self.parts],
            "actions": [asdict(action) for action in self.actions],
            "relations": [asdict(relation) for relation in self.relations],
            "review": [asdict(note) for note in self.review],
            "visual_observations": [
                asdict(observation) for observation in self.visual_observations
            ],
            "text": verbalize(self),
        }


# --- prose parsing -------------------------------------------------------

_STEP_HEADER = re.compile(r"^(\d+(?:\.\d+)*)\.\s*(.*)$")
_BAG_HEADER = re.compile(r"^Bag\s+(\d+)\b", re.IGNORECASE)
_GROUP_HEADER = re.compile(r"^Group\s+(\d+)\b", re.IGNORECASE)
_SUB_BUILD_HEADER = re.compile(r"^Sub-Build:\s*(.+)$", re.IGNORECASE)
_BOOK_HEADER = re.compile(r"^Book\s+(\d+)\b", re.IGNORECASE)
_INSTRUCTIONS_HEADER = re.compile(r"^Building\s+Instructions:?\s*$", re.IGNORECASE)

_COLOURS = (
    "dark green",
    "dark brown",
    "dark gray",
    "dark grey",
    "light blue",
    "light brown",
    "light gray",
    "light grey",
    "light green",
    "dark blue",
    "tan",
    "green",
    "red",
    "yellow",
    "blue",
    "brown",
    "black",
    "white",
    "orange",
    "grey",
    "gray",
)
_DIMENSION = re.compile(r"\b(\d+)x(\d+)(?:x(\d+))?\b")
_PART_TYPES = (
    "electric color sensor",
    "quarter circle tile",
    "inverted half arch",
    "jumper plate",
    "technic connector",
    "quarter cylinder",
    "arch",
    "plate",
    "brick",
    "tile",
    "connector",
    "cylinder",
    "beam",
    "axle",
    "bush",
    "gear",
    "slope",
    "panel",
)
_PART_MENTION_STARTS = (
    "a",
    "an",
    "one",
    "another",
    "two",
    "three",
    "four",
    "five",
    *_COLOURS,
    *_PART_TYPES,
)
_PART_SPLIT = re.compile(
    r"\band\s+(?=(?:"
    + "|".join(re.escape(term) for term in sorted(_PART_MENTION_STARTS, key=len, reverse=True))
    + r"|\d+\s*x\s*\d+))\b",
    re.IGNORECASE,
)
_ACTION_VERBS = {
    "place": "Place",
    "placing": "Place",
    "attach": "Attach",
    "attaching": "Attach",
    "connect": "Connect",
    "connecting": "Connect",
    "push": "Push",
    "pushing": "Push",
    "insert": "Insert",
    "inserting": "Insert",
    "repeat": "Repeat",
    "repeating": "Repeat",
    "build": "Build",
    "building": "Build",
    "add": "Add",
    "adding": "Add",
    "put": "Put",
    "putting": "Put",
    "find": "Find",
    "rotate": "Rotate",
    "turn": "Turn",
}
_ACTION_START = re.compile(
    r"^\s*(?:(?:let['’]s|lets)\s+(?:start\s+by\s+)?)?("
    + "|".join(sorted(_ACTION_VERBS, key=len, reverse=True))
    + r")\b",
    re.IGNORECASE,
)
_RELATION_PREDICATES = (
    "attached to",
    "attaches to",
    "connected to",
    "connects to",
    "touches",
    "touch",
    "in front of",
    "behind",
    "to the left of",
    "to the right of",
    "left of",
    "right of",
    "on top of",
    "centered",
    "centred",
    "under",
    "over",
    "beside",
    "between",
    "on",
)
_RELATION_SPLIT = re.compile(
    r"\b(?:"
    + "|".join(
        re.escape(term)
        for term in sorted(_RELATION_PREDICATES, key=len, reverse=True)
    )
    + r")\b",
    re.IGNORECASE,
)
_UNRESOLVED_REF = re.compile(
    r"\b(?:"
    r"(?:the\s+)?previous(?:ly placed)?(?:\s+two)?\s+(?:pieces?|steps?)"
    r"|that one|that piece|this piece|it\b"
    r"|the piece from (?:the )?previous step"
    r"|the piece from step \d+"
    r")\b",
    re.IGNORECASE,
)


def _sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", text) if sentence.strip()]


def _first_group(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1) if match else None


def _step_parts(prefix: str) -> tuple[int, str | None]:
    parts = prefix.split(".")
    return int(parts[0]), ".".join(parts[1:]) or None


def _normalise_name(value: str) -> str:
    return " ".join(value.casefold().split())


def _colours_of(text: str) -> list[str]:
    matches: list[tuple[int, int, str]] = []
    lowered = text.casefold()
    for colour in _COLOURS:
        for match in re.finditer(rf"\b{re.escape(colour)}\b", lowered):
            if any(match.start() < end and start < match.end() for start, end, _ in matches):
                continue
            matches.append((match.start(), match.end(), colour))
    matches.sort(key=lambda item: item[0])
    return list(dict.fromkeys(colour for _, _, colour in matches))


def _colour_of(text: str) -> str | None:
    colours = _colours_of(text)
    return colours[0] if colours else None


def _dimensions_of(text: str) -> str | None:
    match = _DIMENSION.search(text)
    if not match:
        return None
    parts = [match.group(1), match.group(2)]
    if match.group(3):
        parts.append(match.group(3))
    return "x".join(parts)


def _part_type_of(text: str) -> str | None:
    lowered = text.lower()
    plurals = {
        "arch": "arches",
        "inverted half arch": "inverted half arches",
        "brick": "bricks",
        "plate": "plates",
        "tile": "tiles",
        "quarter cylinder": "quarter cylinders",
    }
    for part_type in _PART_TYPES:
        plural = plurals.get(part_type)
        forms = [part_type]
        if plural:
            forms.append(plural)
        pattern = r"(?:" + "|".join(rf"\b{re.escape(form)}\b" for form in forms) + r")"
        if re.search(pattern, lowered):
            return part_type
    return None


def _count_of(text: str, *, colour: str | None, dimensions: str | None) -> int | None:
    """Return only quantities stated before the part description."""
    lowered = text.lower()
    number_words = {"two": 2, "three": 3, "four": 4, "five": 5}
    markers: list[tuple[int, int]] = []
    for match in re.finditer(r"\b(?:\d+|two|three|four|five)\b", lowered):
        token = match.group()
        number = int(token) if token.isdigit() else number_words[token]
        markers.append((match.start(), number))
    anchor = len(lowered)
    for anchor_token in (colour, dimensions):
        if anchor_token and (index := lowered.find(anchor_token)) != -1:
            anchor = min(anchor, index)
    before = [number for position, number in markers if position < anchor]
    if before:
        return max(before)
    if re.search(r"\b(?:a|an|one|another)\b", lowered[:anchor]):
        return 1
    return None


def _extract_parts(
    sentence: str, *, evidence: FactEvidence | None = None
) -> list[PartOccurrence]:
    """Extract explicitly named part occurrences from a sentence."""
    if re.search(
        r"\bbricks for the blind\b|\bregistered tax exempt\b",
        sentence,
        re.IGNORECASE,
    ):
        return []
    occurrences: list[PartOccurrence] = []
    for relation_fragment in _RELATION_SPLIT.split(sentence):
        for fragment in _PART_SPLIT.split(relation_fragment):
            colour = _colour_of(fragment)
            dimensions = _dimensions_of(fragment)
            part_type = _part_type_of(fragment)
            if part_type is None:
                continue

            wording = " ".join(fragment.split())
            components = [value for value in (colour, dimensions, part_type) if value]
            concept = " ".join(components) if components else None
            occurrences.append(
                PartOccurrence(
                    concept=concept,
                    concept_id=(
                        "part:colour-sensor"
                        if part_type == "electric color sensor"
                        else f"part:{part_type.replace(' ', '-')}"
                        if part_type is not None
                        else None
                    ),
                    wording=wording,
                    count=_count_of(fragment, colour=colour, dimensions=dimensions),
                    colour=colour,
                    shape=dimensions,
                    review=(
                        ReviewState.SOURCE_STATED
                        if part_type is not None
                        else ReviewState.NEEDS_REVIEW
                    ),
                    evidence=evidence,
                )
            )
    return occurrences


def _context_reference(text: str) -> str | None:
    lowered = " ".join(text.casefold().split()).strip(" ,.;")
    pair = re.search(
        r"\b((?:(?:front|left|right|back)\s+)?pair of .+?)(?:\s+so\b|[,.;]|$)",
        lowered,
    )
    if pair:
        return pair.group(1).removeprefix("the ")
    if "right rectangular hole" in lowered:
        return "right rectangular hole on the hub box"
    if "holes on the back side" in lowered:
        return "two holes on the back side of the sensor"
    if "pins on the front side" in lowered:
        return "two pins on the front side of the frame"
    if "cable" in lowered:
        return "cable on the electric color sensor"
    if "electric color sensor" in lowered or re.search(r"\bsensor\b", lowered):
        return "electric color sensor"
    if "lift research device" in lowered:
        return "lift research device"
    if re.search(r"\bwing\b", lowered):
        return "wing"
    if "rest of the tree" in lowered:
        return "rest of the tree"
    if "rest of the creature" in lowered:
        return "the rest of the creature"
    return None


def _context_subject_reference(text: str) -> str | None:
    match = re.search(r"\b(?:two|three|four|five|\d+)\s+free studs\b", text, re.IGNORECASE)
    if match:
        return " ".join(match.group().casefold().split())
    return None


def _action_target(
    sentence: str,
    parts: list[PartOccurrence],
    verb: str,
) -> str | None:
    if parts:
        return parts[0].concept
    lowered = sentence.casefold()
    if verb in {"Rotate", "Turn"} and re.search(r"\bsensor\b", lowered):
        return "electric color sensor"
    if verb in {"Attach", "Connect"} and "cable" in lowered:
        return "cable on the electric color sensor"
    if verb == "Push" and "holes on the back side" in lowered:
        return "two holes on the back side of the sensor"
    return _context_reference(sentence)


def _extract_actions(
    sentence: str, *, evidence: FactEvidence | None = None
) -> list[Action]:
    match = _ACTION_START.match(sentence)
    if match is None:
        return []

    verb = _ACTION_VERBS[match.group(1).lower()]
    parts = _extract_parts(sentence, evidence=evidence)
    reference = _action_target(sentence, parts, verb)
    return [
        Action(
            verb=verb,
            object_ref=reference,
            review=(
                ReviewState.SOURCE_STATED
                if reference is not None
                else ReviewState.NEEDS_REVIEW
            ),
            evidence=evidence,
        )
    ]


def _extract_relations(
    sentence: str,
    *,
    evidence: FactEvidence | None = None,
    previous_piece: str | None = None,
    current_piece: str | None = None,
) -> list[Relation]:
    matches: list[tuple[int, int, str]] = []
    for predicate in sorted(_RELATION_PREDICATES, key=len, reverse=True):
        for match in re.finditer(rf"\b{re.escape(predicate)}\b", sentence, re.IGNORECASE):
            if any(match.start() < end and start < match.end() for start, end, _ in matches):
                continue
            matches.append((match.start(), match.end(), predicate))
    matches.sort(key=lambda item: item[0])

    relations: list[Relation] = []
    for index, (start, end, predicate) in enumerate(matches):
        predicate = {
            "attaches to": "attached_to",
            "attached to": "attached_to",
            "connects to": "connected_to",
            "connected to": "connected_to",
            "touch": "touches",
        }.get(predicate.casefold(), predicate.casefold())
        before = sentence[:start]
        before = re.sub(
            r"^\s*(?:(?:let['’]s|lets)\s+(?:start\s+by\s+)?)?"
            r"(?:place|placing|attach|attaching|connect|connecting|push|pushing|"
            r"insert|inserting|repeat|repeating|build|building|add|adding|put|putting|"
            r"find|rotate|turn)\b",
            "",
            before,
            flags=re.IGNORECASE,
        ).strip(" ,.;")
        next_start = matches[index + 1][0] if index + 1 < len(matches) else len(sentence)
        after_segment = sentence[end:next_start].strip(" ,.;")
        builder_frame = (
            predicate == "in front of"
            and re.match(r"you\b", after_segment, re.IGNORECASE) is not None
        )
        subject_parts = _extract_parts(before, evidence=evidence)
        object_parts = _extract_parts(after_segment, evidence=evidence)
        unresolved = _UNRESOLVED_REF.search(after_segment) is not None
        context_subject = _context_subject_reference(before)
        subjects: list[str | None]
        if context_subject is not None:
            subjects = [context_subject]
        else:
            piece_pronoun = (
                _UNRESOLVED_REF.search(before) is not None
                or re.search(
                    r"\bthe\s+(?:right|left|front|back)\s+side\b",
                    before,
                    re.IGNORECASE,
                )
                is not None
            )
            subjects = [subject_parts[0].concept] if subject_parts else []
            if not subjects:
                subjects = [
                    previous_piece
                    if previous_piece is not None
                    and (piece_pronoun or builder_frame)
                    else None
                ]
        plural_previous = re.search(
            r"\bprevious(?:ly placed)?\s+two\s+pieces?\b",
            after_segment,
            re.IGNORECASE,
        )
        referent: str | None = None
        if unresolved and plural_previous is None:
            referent = (
                current_piece or previous_piece
                if re.search(r"\bit\b", after_segment, re.IGNORECASE)
                else previous_piece
            )
        if unresolved and referent is not None:
            objects: list[str | None] = [referent]
            unresolved = False
        else:
            context_object = _context_reference(after_segment)
            objects = [context_object] if context_object is not None else []
            if not objects:
                objects = [object_parts[0].concept] if object_parts else []
            if not objects:
                objects = [None]
        qualifiers: dict[str, str] = {}
        if predicate in {"centered", "centred"}:
            axes = [
                axis
                for axis in ("vertically", "horizontally")
                if re.search(rf"\b{axis}\b", after_segment, re.IGNORECASE)
            ]
            if axes:
                qualifiers["axes"] = ",".join(axes)
        if builder_frame:
            qualifiers["frame"] = "builder"
        for subject in subjects:
            for object_ref in objects:
                centered_is_complete = (
                    predicate in {"centered", "centred"}
                    and bool(qualifiers.get("axes"))
                )
                review = (
                    ReviewState.NEEDS_REVIEW
                    if unresolved
                    or subject is None
                    or (object_ref is None and not centered_is_complete and not builder_frame)
                    else ReviewState.SOURCE_STATED
                )
                relations.append(
                    Relation(
                        predicate=predicate,
                        subject=subject,
                        object=None if unresolved or builder_frame else object_ref,
                        qualifiers=dict(qualifiers),
                        source=EvidenceSource.TEXT,
                        review=review,
                        evidence=evidence,
                    )
                )
    action_match = _ACTION_START.match(sentence)
    if (
        action_match
        and action_match.group(1).casefold()
        in {"attach", "attaching", "push", "pushing"}
    ):
        verb = action_match.group(1).casefold()
        connection_match = re.search(
            r"\b(?:attach|attaching|push|pushing)\s+(.+?)\s+to\s+(.+?)(?:[.!?]|$)",
            sentence,
            re.IGNORECASE,
        )
        if connection_match:
            subject_text, object_text = connection_match.groups()
            subject_parts = _extract_parts(subject_text, evidence=evidence)
            object_parts = _extract_parts(object_text, evidence=evidence)
            connection_subject = _context_reference(subject_text) or (
                subject_parts[0].concept if subject_parts else None
            )
            connection_object = _context_reference(object_text) or (
                object_parts[0].concept if object_parts else None
            )
            predicate = "connected_to" if verb in {"push", "pushing"} else "attached_to"
            relations.append(
                Relation(
                    predicate=predicate,
                    subject=connection_subject,
                    object=connection_object,
                    source=EvidenceSource.TEXT,
                    review=(
                        ReviewState.SOURCE_STATED
                        if connection_subject is not None and connection_object is not None
                        else ReviewState.NEEDS_REVIEW
                    ),
                    evidence=evidence,
                )
            )
    return relations


def _document_lines(document: dict[str, Any]) -> list[tuple[int, str, list[float] | None]]:
    lines: list[tuple[int, str, list[float] | None]] = []
    for page in document.get("pages", []):
        page_number = int(page["page"])
        for block in page.get("blocks", []):
            source_lines = block.get("lines")
            if source_lines:
                line_items = [
                    (str(line.get("text", "")), line.get("bbox", block.get("bbox")))
                    for line in source_lines
                ]
            else:
                line_items = [
                    (raw, block.get("bbox"))
                    for raw in str(block.get("text", "")).splitlines()
                ]
            for raw, bbox in line_items:
                text = raw.strip()
                if text:
                    normalized_bbox = (
                        [float(value) for value in bbox] if bbox is not None else None
                    )
                    lines.append((page_number, text, normalized_bbox))
    return lines


def parse_text_steps(document: dict[str, Any], *, source_hash: str) -> list[StepRecord]:
    """Parse the text build instructions into typed step records.

    ``document`` is a T-003 page document (``pages.json``) for ``build-text-1``.
    The prose opens with a bag/group summary ("Bag 1 … Group 1 …") followed by
    the numbered instructions ("1.1. …", "2. …"). Bag membership is taken from
    the summary's group→bag mapping, so the "Main Build" (groups 1–4) resolves
    to bag 1 rather than inheriting the last summary bag.
    """
    records: list[StepRecord] = []
    doc_id = str(document["doc_id"])
    source_path = str(document["source_path"])
    lines = _document_lines(document)

    # Pass 1: group -> bag and sub-build -> bag from the summary.
    group_bag: dict[int, int] = {}
    sub_build_groups: dict[str, list[int]] = {}
    current_bag: int | None = None
    current_sub_build: str | None = None
    instructions_start = 0
    for index, (_, line, _) in enumerate(lines):
        if _INSTRUCTIONS_HEADER.match(line):
            instructions_start = index + 1
            break
    for _, line, _ in lines[:instructions_start]:
        bag_match = _BAG_HEADER.match(line)
        if bag_match:
            bag_number = int(bag_match.group(1))
            if bag_number != 0:
                current_bag = bag_number
            continue
        sub_build_match = _SUB_BUILD_HEADER.match(line)
        if sub_build_match:
            current_sub_build = sub_build_match.group(1).strip()
            sub_build_groups[current_sub_build] = []
            continue
        group_match = _GROUP_HEADER.match(line)
        if group_match and current_bag is not None:
            group_number = int(group_match.group(1))
            group_bag[group_number] = current_bag
            if current_sub_build is not None:
                sub_build_groups[current_sub_build].append(group_number)

    sub_build_bag: dict[str, int] = {}
    for name, groups in sub_build_groups.items():
        if groups and groups[0] in group_bag:
            sub_build_bag[_normalise_name(name)] = group_bag[groups[0]]
    sub_build_groups_by_key = {
        _normalise_name(name): groups for name, groups in sub_build_groups.items()
    }

    book: int | None = None
    doc_book = re.search(r"-text-(\d+)$", doc_id)
    if doc_book:
        book = int(doc_book.group(1))
    bag: int | None = None
    group: int | None = None
    sub_build: str | None = None
    current_step: int | None = None
    current: dict[str, Any] | None = None
    previous_piece: str | None = None
    previous_part: PartOccurrence | None = None

    def flush() -> None:
        nonlocal current, previous_piece, previous_part
        if current is None:
            return
        body_lines: list[tuple[str, list[float] | None]] = current["body"]
        body = " ".join(text for text, _ in body_lines)
        boxes = [bbox for _, bbox in body_lines if bbox is not None]
        bbox = (
            [
                min(box[0] for box in boxes),
                min(box[1] for box in boxes),
                max(box[2] for box in boxes),
                max(box[3] for box in boxes),
            ]
            if boxes
            else None
        )
        parts: list[PartOccurrence] = []
        actions: list[Action] = []
        relations: list[Relation] = []
        latest_piece = previous_piece
        latest_part = previous_part
        sentences = _sentences(body)
        for sentence in sentences:
            evidence = FactEvidence(
                source_path=source_path,
                source_hash=source_hash,
                page=int(current["page"]),
                text_span=sentence,
                bbox=bbox,
            )
            sentence_parts = _extract_parts(sentence, evidence=evidence)
            sentence_actions = _extract_actions(sentence, evidence=evidence)
            if (
                sentence_actions
                and sentence_actions[0].verb == "Repeat"
                and not sentence_parts
                and latest_part is not None
            ):
                sentence_parts = [
                    replace(latest_part, count=1, evidence=evidence)
                ]
                sentence_actions = [
                    replace(
                        sentence_actions[0],
                        object_ref=latest_part.concept,
                        review=ReviewState.SOURCE_STATED,
                    )
                ]
            sentence_target = (
                sentence_actions[0].object_ref if sentence_actions else None
            )
            parts.extend(sentence_parts)
            actions.extend(sentence_actions)
            relations.extend(
                _extract_relations(
                    sentence,
                    evidence=evidence,
                    previous_piece=latest_piece,
                    current_piece=sentence_target,
                )
            )
            if sentence_actions and sentence_actions[0].object_ref is not None:
                latest_piece = sentence_actions[0].object_ref
                latest_part = next(
                    (
                        part
                        for part in sentence_parts
                        if part.concept == sentence_actions[0].object_ref
                    ),
                    latest_part,
                )
        sensor_index = next(
            (
                index
                for index, part in enumerate(parts)
                if part.concept_id == "part:colour-sensor"
            ),
            None,
        )
        sensor_sentence = next(
            (sentence for sentence in sentences if "electric color sensor" in sentence.casefold()),
            None,
        )
        sensor_description = next(
            (
                sentence
                for sentence in sentences
                if len(_colours_of(sentence)) > 1
                and _dimensions_of(sentence) is not None
                and "cube" in sentence.casefold()
            ),
            None,
        )
        if (
            sensor_index is not None
            and sensor_sentence is not None
            and sensor_description is not None
        ):
            sensor = parts[sensor_index]
            sensor_evidence = replace(
                sensor.evidence,
                text_span=f"{sensor_sentence} {sensor_description}",
            ) if sensor.evidence is not None else None
            parts[sensor_index] = replace(
                sensor,
                colours=_colours_of(sensor_description),
                shape=_dimensions_of(sensor_description),
                evidence=sensor_evidence,
            )
        record = StepRecord(
            doc_id=doc_id,
            source_path=source_path,
            source_hash=source_hash,
            page=int(current["page"]),
            step=int(current["step"]),
            substep=current["substep"],
            sub_build=current["sub_build"],
            book=current["book"],
            bag=current["bag"],
            group=current["group"],
            ocr_text=body,
            parts=parts,
            actions=actions,
            relations=relations,
        )
        uses_relations = [
            Relation(
                predicate="uses_part",
                subject=record.record_id,
                object=part.concept_id,
                qualifiers={
                    "part_label": part.concept or "",
                    **(
                        {"count": str(part.count)}
                        if part.count is not None
                        else {}
                    ),
                },
                source=part.source,
                review=(
                    part.review
                    if part.concept_id is not None
                    else ReviewState.NEEDS_REVIEW
                ),
                evidence=part.evidence,
            )
            for part in record.parts
        ]
        if uses_relations:
            record = replace(record, relations=[*record.relations, *uses_relations])
        if _UNRESOLVED_REF.search(body):
            record.review.append(
                ReviewNote("reference", ReviewState.NEEDS_REVIEW, "unresolved reference")
            )
        if not record.parts and not record.actions and not record.relations:
            record.review.append(
                ReviewNote("facts", ReviewState.NEEDS_REVIEW, "no typed facts extracted")
            )
        records.append(record)
        previous_piece = latest_piece
        previous_part = latest_part
        current = None

    for page_number, line, bbox in lines[instructions_start:]:
        book_match = _BOOK_HEADER.match(line)
        if book_match:
            book = int(book_match.group(1))
            continue
        sub_build_match = _SUB_BUILD_HEADER.match(line)
        if sub_build_match:
            previous_piece = None
            previous_part = None
            sub_build = sub_build_match.group(1).strip()
            sub_build_key = _normalise_name(sub_build)
            bag = sub_build_bag.get(sub_build_key, bag)
            sub_build_groups_for_current = sub_build_groups_by_key.get(
                sub_build_key, []
            )
            group = sub_build_groups_for_current[0] if sub_build_groups_for_current else None
            current_step = 0
            continue
        bag_match = _BAG_HEADER.match(line)
        if bag_match:
            # "Bag 0." is a large-piece supplement, not a section boundary.
            if int(bag_match.group(1)) != 0:
                bag = int(bag_match.group(1))
                previous_piece = None
                previous_part = None
            continue
        group_match = _GROUP_HEADER.match(line)
        if group_match:
            previous_piece = None
            previous_part = None
            group = int(group_match.group(1))
            bag = group_bag.get(group, bag)
            continue
        header = _STEP_HEADER.match(line)
        if header:
            step, substep = _step_parts(header.group(1))
            if (
                substep is None
                and current is not None
                and current_step is not None
                and step <= current_step
            ):
                # A numbered list item inside the current step, not a new step.
                current["body"].append((line, bbox))
                continue
            flush()
            current_step = step
            current = {
                "page": page_number,
                "step": step,
                "substep": substep,
                "sub_build": sub_build,
                "book": book,
                "bag": bag,
                "group": group,
                "body": [(header.group(2), bbox)],
            }
            continue
        if current is not None:
            current["body"].append((line, bbox))

    flush()
    return records


def parse_visual_page(
    page: dict[str, Any],
    *,
    source_hash: str,
    crop_paths: list[str] | None = None,
) -> list[StepRecord]:
    """Create source-located step records from one T-008 OCR page.

    OCR text is preserved as evidence, but diagram callouts alone do not
    establish typed part/action/relation facts. Those remain reviewable rather
    than being inferred from sparse labels.
    """
    from bioglow.ingest.build_steps import detect_steps

    regions = detect_steps(page)
    if crop_paths is None:
        resolved_crop_paths: list[str | None] = [None] * len(regions)
    else:
        if len(crop_paths) != len(regions):
            raise ValueError("crop_paths must have one path per detected region")
        resolved_crop_paths = list(crop_paths)

    records: list[StepRecord] = []
    for region, crop_path in zip(regions, resolved_crop_paths, strict=True):
        review: list[ReviewNote] = []
        if region.step is None:
            review.append(
                ReviewNote("step", ReviewState.NEEDS_REVIEW, "no step marker detected")
            )
        if page.get("low_confidence"):
            review.append(
                ReviewNote("ocr", ReviewState.NEEDS_REVIEW, "low-confidence OCR page")
            )
        if not region.ocr_text:
            review.append(ReviewNote("ocr", ReviewState.UNKNOWN, "no OCR text extracted"))
        review.append(
            ReviewNote(
                "facts",
                ReviewState.NEEDS_REVIEW,
                "visual OCR alone did not establish typed part/action/relation facts",
            )
        )
        records.append(
            StepRecord(
                doc_id=str(page["doc_id"]),
                source_path=str(page["source_path"]),
                source_hash=source_hash,
                page=int(page["page"]),
                step=region.step,
                substep=None,
                book=region.book,
                bag=region.bag,
                ocr_text=region.ocr_text,
                bbox=[float(value) for value in region.bbox],
                crop_path=crop_path,
                review=review,
            )
        )
    return records


def extract_build_records(
    text_document: dict[str, Any],
    visual_pages: list[dict[str, Any]],
    *,
    source_hashes: dict[str, str],
    crop_paths: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Extract deterministic source-located records from text and OCR documents.

    Text instructions supply typed part/action/relation facts. Visual OCR pages
    supply page/step regions and OCR evidence; sparse diagram OCR is not used to
    invent typed facts. Records are sorted by canonical document ID and source
    locator, independent of input page order.
    """
    doc_ids = {str(text_document["doc_id"])} | {
        str(page["doc_id"]) for page in visual_pages
    }
    missing_hashes = sorted(doc_id for doc_id in doc_ids if doc_id not in source_hashes)
    if missing_hashes:
        raise ValueError(f"source hashes missing for: {', '.join(missing_hashes)}")

    records = parse_text_steps(
        text_document,
        source_hash=source_hashes[str(text_document["doc_id"])],
    )
    for page in visual_pages:
        doc_id = str(page["doc_id"])
        page_records = parse_visual_page(page, source_hash=source_hashes[doc_id])
        for record in page_records:
            crop_path = (crop_paths or {}).get(record.record_id)
            if crop_path is not None:
                record = replace(record, crop_path=crop_path)
            records.append(record)

    ordered = sorted(
        records,
        key=lambda record: (
            record.doc_id,
            record.page,
            record.step is None,
            record.step if record.step is not None else 0,
            record.substep or "",
            record.sub_build or "",
        ),
    )
    return [record.to_dict() for record in ordered]


def verbalize(record: StepRecord) -> str:
    """Deterministic retrieval text from the typed facts plus source wording."""
    parts: list[str] = []
    for part in record.parts:
        label = part.concept or part.wording
        if part.count is not None:
            label = f"{part.count}× {label}"
        if part.review is ReviewState.UNKNOWN:
            label += " (unknown)"
        parts.append(label)
    lines: list[str] = []
    if record.step is not None:
        label = f"Step {record.step}"
        if record.substep:
            label += f".{record.substep}"
        if record.sub_build:
            label = f"{record.sub_build} · {label}"
        if record.bag is not None:
            label += f" · Bag {record.bag}"
        lines.append(label)
    if parts:
        lines.append("Parts: " + "; ".join(parts))
    for action in record.actions:
        tail = f" {action.object_ref}" if action.object_ref else ""
        lines.append(f"Action: {action.verb}{tail}")
    for relation in record.relations:
        subject = relation.subject or "unknown"
        object_ref = relation.object or "unknown"
        qualifiers = " ".join(
            f"{key}={value}" for key, value in sorted(relation.qualifiers.items())
        )
        suffix = f" ({qualifiers})" if qualifiers else ""
        lines.append(f"Relation: {subject} {relation.predicate} {object_ref}{suffix}")
    if record.ocr_text:
        lines.append("Source: " + record.ocr_text)
    return "\n".join(lines)
