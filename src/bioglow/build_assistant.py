"""Grounded build-page assistance.

Build pages already carry human-written page descriptions: image orientation,
visible landmarks, pieces needed, step instructions, assembly checks, and safety
notes. The build helper reads those records first, then falls back to the human
build-step text. It never invents a piece or a step.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from typing import Any, cast

from bioglow.assistant_safety import screen_message
from bioglow.config import REPO_ROOT
from bioglow.curriculum_assistant import (
    AgeMode,
    AssistantReply,
    Audience,
    _limit_sentences,
    _sentence,
    _trim,
)
from bioglow.session_catalog import build_detail

SUPPLEMENT_PAGES = REPO_ROOT / "data" / "ontology" / "supplement-build-pages.json"
RAW_STEPS = (
    REPO_ROOT / "data" / "raw" / "build-text-1" / "steps.json",
    REPO_ROOT / "data" / "raw" / "build-text-2" / "steps.json",
)
BOOK2_SUB_BUILDS = {
    "black-and-white-flying-creature": "Black and White Flying Creature",
    "colorful-flying-creature": "Colorful Flying Creature",
    "amphibious-creature": "Amphibious Creature",
    "lift-research-device": "Lift Research Device",
    "hub-and-sensor-frame": "Hub and Sensor Frame",
}
_ACTION_STARTS = (
    "place",
    "put",
    "add",
    "attach",
    "find",
    "build",
    "snap",
    "slide",
    "insert",
    "connect",
    "press",
    "turn",
    "count",
)
_IDEA_PATTERN = re.compile(
    r"\b(?:i think|what if|maybe|we could|could we|my idea|i have an idea|"
    r"i wonder|imagine|suppose|i noticed|let's try|i want to)\b",
    re.IGNORECASE,
)
_SCOPE_STOPWORDS = frozenset(
    {
        "what",
        "when",
        "where",
        "who",
        "why",
        "how",
        "does",
        "doing",
        "did",
        "are",
        "was",
        "were",
        "the",
        "and",
        "with",
        "from",
        "this",
        "that",
        "your",
        "you",
        "can",
        "could",
        "should",
        "would",
        "will",
        "about",
        "into",
        "they",
        "them",
        "their",
        "there",
        "here",
        "have",
        "has",
        "had",
        "been",
        "being",
        "for",
        "not",
        "but",
        "just",
        "like",
        "want",
        "need",
        "tell",
        "show",
        "please",
        "page",
        "build",
    }
)


@dataclass(frozen=True)
class BuildPiece:
    label: str
    quantity: str | None


@dataclass(frozen=True)
class BuildPageBrief:
    build_id: str
    build_title: str
    page: int
    page_count: int
    page_title: str
    page_kind: str
    step_number: int | None
    sub_build: str | None
    description: str | None
    view_direction: str | None
    view_type: str | None
    landmarks: tuple[str, ...]
    hidden: tuple[str, ...]
    rotation: tuple[str, ...]
    instructions: tuple[str, ...]
    pieces: tuple[BuildPiece, ...]
    verification: tuple[str, ...]
    coach_checks: tuple[str, ...]
    safety: tuple[str, ...]
    previous_page: tuple[int, str] | None
    next_page: tuple[int, str] | None
    later_pages: tuple[tuple[int, str], ...]
    goal: str
    expected: tuple[str, ...]
    hints: tuple[str, ...]
    facilitator_moves: tuple[str, ...]
    citations: tuple[str, ...]


def _clean(text: object) -> str:
    value = str(text or "").replace("\ufffd", "-").replace("\u2019", "'")
    return " ".join(value.split())


def _clean_list(values: object) -> tuple[str, ...]:
    if not isinstance(values, (list, tuple)):
        return ()
    result: list[str] = []
    for value in values:
        text = _clean(value)
        if text and text not in result:
            result.append(text)
    return tuple(result)


def _filtered_safety(values: object) -> tuple[str, ...]:
    return tuple(
        note
        for note in _clean_list(values)
        if any(word in note.lower() for word in _SAFETY_WORDS)
    )


def _action_sentence(text: str) -> str:
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", _clean(text))
        if sentence.strip()
    ]
    for sentence in sentences:
        if sentence.lower().startswith(_ACTION_STARTS):
            return sentence
    return sentences[-1] if sentences else _clean(text)


def _strip_period(text: str) -> str:
    return _clean(text).rstrip(".")


def _as_sentence(text: str) -> str:
    value = _clean(text).rstrip(".")
    return f"{value}." if value else ""


_SAFETY_WORDS = (
    "pin",
    "electrical",
    "socket",
    "choke",
    "small part",
    "battery",
    "heat",
    "sharp",
    "supervis",
    "adult",
    "safe",
)


@cache
def _supplement_pages() -> dict[str, dict[int, dict[str, Any]]]:
    if not SUPPLEMENT_PAGES.is_file():
        return {}
    data = json.loads(SUPPLEMENT_PAGES.read_text(encoding="utf-8"))
    result: dict[str, dict[int, dict[str, Any]]] = defaultdict(dict)
    for build in data.get("builds", []):
        build_id = str(build.get("build_id") or "")
        for page in build.get("pages", []):
            provenance = page.get("provenance") or {}
            number = provenance.get("pdf_page") or provenance.get("printed_page")
            if not isinstance(number, int) or number <= 0:
                match = re.search(r"#p(\d+)", str(page.get("record_id") or ""))
                number = int(match.group(1)) if match is not None else 0
            if number:
                result[build_id][int(number)] = page
    return {key: dict(value) for key, value in result.items()}


@cache
def _raw_steps() -> tuple[dict[str, Any], ...]:
    records: list[dict[str, Any]] = []
    for path in RAW_STEPS:
        if path.is_file():
            records.extend(json.loads(path.read_text(encoding="utf-8")))
    return tuple(records)


@cache
def _raw_by_page() -> dict[tuple[str, int], tuple[dict[str, Any], ...]]:
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for record in _raw_steps():
        grouped[
            (str(record.get("doc_id") or ""), int(record.get("page") or 0))
        ].append(record)
    return {
        key: tuple(
            sorted(
                value,
                key=lambda item: (
                    int(item.get("step") or 0),
                    str(item.get("substep") or ""),
                ),
            )
        )
        for key, value in grouped.items()
    }


@cache
def _raw_by_step() -> dict[tuple[str, int], tuple[dict[str, Any], ...]]:
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for record in _raw_steps():
        grouped[
            (str(record.get("doc_id") or ""), int(record.get("step") or 0))
        ].append(record)
    return {
        key: tuple(
            sorted(
                value,
                key=lambda item: str(item.get("substep") or ""),
            )
        )
        for key, value in grouped.items()
    }


@cache
def _build(build_id: str) -> dict[str, Any] | None:
    return build_detail(build_id)


def _page(detail: dict[str, Any], page: int) -> dict[str, Any] | None:
    pages = detail.get("pages") or []
    if not isinstance(pages, list):
        return None
    for item in pages:
        if isinstance(item, dict) and int(item.get("page") or 0) == page:
            return cast(dict[str, Any], item)
    return None


def _raw_for_page(
    build_id: str,
    page: int,
    supplement: dict[str, Any] | None,
) -> tuple[dict[str, Any], ...]:
    if build_id.startswith("book2:"):
        slug = build_id.split(":", 1)[1]
        sub_build = BOOK2_SUB_BUILDS.get(slug)
        records = _raw_by_page().get(("build-text-2", page), ())
        return tuple(
            record
            for record in records
            if sub_build is None or record.get("sub_build") == sub_build
        )
    if build_id == "bioglow-book-1" and supplement is not None:
        step = supplement.get("step")
        step_number = 0
        if step is not None:
            try:
                step_number = int(step)
            except (TypeError, ValueError):
                step_number = 0
        if step_number > 0:
            return _raw_by_step().get(("build-text-1", step_number), ())
    return ()


def _instructions(
    supplement: dict[str, Any] | None,
    raw: tuple[dict[str, Any], ...],
) -> tuple[str, ...]:
    if supplement is not None:
        actions = supplement.get("spatial_action") or {}
        instructions = _clean_list(actions.get("instructions"))
        if instructions:
            return instructions[:8]
    texts = _clean_list([record.get("ocr_text") for record in raw])
    return texts[:8]


def _pieces(
    supplement: dict[str, Any] | None,
    raw: tuple[dict[str, Any], ...],
    detail: dict[str, Any],
    page: int,
) -> tuple[BuildPiece, ...]:
    pieces: list[BuildPiece] = []
    seen: set[tuple[str, str | None]] = set()
    if supplement is not None:
        for piece in supplement.get("pieces_needed") or []:
            label = _clean(piece.get("label"))
            quantity = _clean(piece.get("quantity")) or None
            key = (label, quantity)
            if label and key not in seen:
                seen.add(key)
                pieces.append(BuildPiece(label=label, quantity=quantity))
    if not pieces:
        for record in raw:
            for part in record.get("parts") or []:
                label = _clean(
                    part.get("concept") or part.get("wording")
                )
                quantity = _clean(part.get("count")) or None
                key = (label, quantity)
                if label and key not in seen:
                    seen.add(key)
                    pieces.append(BuildPiece(label=label, quantity=quantity))
    if not pieces:
        for part in detail.get("parts") or []:
            if page not in (part.get("pages") or []):
                continue
            label = _clean(part.get("name"))
            quantity = _clean(part.get("quantity")) or None
            key = (label, quantity)
            if label and key not in seen:
                seen.add(key)
                pieces.append(BuildPiece(label=label, quantity=quantity))
    return tuple(pieces[:10])


def _page_title(
    page: dict[str, Any],
    supplement: dict[str, Any] | None,
) -> str:
    return _clean(
        (supplement or {}).get("title")
        or page.get("title")
        or f"Build page {page.get('page')}"
    )


def _page_kind(
    page: dict[str, Any],
    supplement: dict[str, Any] | None,
) -> str:
    return _clean(
        page.get("kind")
        or (supplement or {}).get("record_type")
        or "step"
    )


def _step_number(
    page_title: str,
    supplement: dict[str, Any] | None,
    raw: tuple[dict[str, Any], ...],
) -> int | None:
    if supplement is not None and supplement.get("step") is not None:
        try:
            return int(supplement["step"])
        except (TypeError, ValueError):
            pass
    match = re.search(r"step\s*(\d+)", page_title, re.IGNORECASE)
    if match is not None:
        return int(match.group(1))
    if raw:
        return int(raw[0].get("step") or 0) or None
    return None


def _goal(
    build_title: str,
    page: int,
    page_count: int,
    page_title: str,
    page_kind: str,
    step_number: int | None,
) -> str:
    if page_kind in {"cover", "reference"}:
        return f"Page {page} of {page_count}: {page_title}"
    if (
        "page" in page_title.lower()
        and build_title.lower() in page_title.lower()
    ):
        return f"Build page {page}: {build_title}."
    if step_number is not None:
        title = re.sub(
            r"^step\s*\d+\s*[:\-\u2014]\s*",
            "",
            page_title,
            flags=re.IGNORECASE,
        )
        return f"Step {step_number}: {title or page_title}"
    return f"Page {page} of {page_count}: {page_title}"


def _expected(
    verification: tuple[str, ...],
    instructions: tuple[str, ...],
    supplement: dict[str, Any] | None,
) -> tuple[str, ...]:
    if verification:
        return verification[:2]
    if supplement is not None:
        after = _clean((supplement.get("spatial_action") or {}).get("after_state"))
        if after:
            return (after,)
    if instructions:
        return (
            "All the pieces on this page are pressed down and your model "
            "matches the picture.",
        )
    return ("Your model matches the picture and the pieces are pressed down.",)


def _hints(
    page_kind: str,
    pieces: tuple[BuildPiece, ...],
    instructions: tuple[str, ...],
    verification: tuple[str, ...],
    view_direction: str | None,
    landmarks: tuple[str, ...],
) -> tuple[str, ...]:
    piece_text = ", ".join(
        f"{piece.quantity}x {piece.label}" if piece.quantity else piece.label
        for piece in pieces[:3]
    )
    instruction = instructions[0] if instructions else None
    check = verification[0] if verification else None
    if page_kind in {"cover", "reference"}:
        return (
            "This page is a reference. What parts of the model can you name?",
            "Look for one shape or color you recognize in your own build.",
            "Use this page to check the model's overall silhouette and details.",
        )
    if page_kind == "inventory":
        return (
            "This page shows parts and quantities. Which piece do you need first?",
            "Find the quantity next to the piece you need.",
            "Count the pieces before you start so you do not run out.",
        )
    view = view_direction or (
        landmarks[0] if landmarks else "match the studs and colors"
    )
    return (
        (
            f"Find the pieces for this page: {piece_text}. "
            "What colors and shapes do you see?"
            if piece_text
            else "Look at the picture. What do you notice first?"
        ),
        (
            f"The step says: {_strip_period(instruction)}. "
            "Which piece goes first?"
            if instruction
            else "Read the step and find the first piece."
        ),
        (
            f"Check the picture: {_strip_period(view)}. "
            f"{check or 'Does your model match?'}"
        ),
    )


def _stretch(build_title: str) -> str:
    title = build_title.lower()
    if "tree" in title:
        return "What animal habitat could you add after the tree matches?"
    if "animal alarm" in title:
        return "What new sound could you code for an animal?"
    if "treehouse" in title:
        return "What would you change to hide the treehouse in the rainforest?"
    if "lift" in title:
        return "What would you lift next, and how high could it go?"
    if "sensor" in title or "hub" in title:
        return "What new color or sensor could you use to trigger the model?"
    if "flying" in title:
        return "What new flying creature could you invent with the same pieces?"
    return "What could you change or add after the build matches?"


def _facilitator_moves(
    build_title: str,
    expected: tuple[str, ...],
    hidden: tuple[str, ...],
    rotation: tuple[str, ...],
    safety: tuple[str, ...],
    coach_checks: tuple[str, ...],
) -> tuple[str, ...]:
    moves: list[str] = [
        "Ask: What do you notice first in the picture?",
        (
            f"Watch for: {hidden[0]}"
            if hidden
            else (
                f"Rotation: {rotation[0]}"
                if rotation
                else "Watch for: teams skipping the picture check."
            )
        ),
        f"Listen for: {expected[0]}",
        (
            "Differentiate: one teammate finds the piece, one reads the step, "
            "one checks the picture."
        ),
        f"Stretch: {_stretch(build_title)}",
    ]
    if safety:
        moves.append(f"Safety: {safety[0]}")
    if coach_checks and coach_checks[0] not in expected:
        moves.append(f"Coach check: {coach_checks[0]}")
    return tuple(moves)


def build_page_brief(build_id: str, page: int) -> BuildPageBrief | None:
    """Build a grounded brief for one build page, or return ``None``."""
    detail = _build(build_id)
    if detail is None:
        return None
    page_record = _page(detail, page)
    if page_record is None:
        return None
    supplement = _supplement_pages().get(build_id, {}).get(page)
    raw = _raw_for_page(build_id, page, supplement)
    page_title = _page_title(page_record, supplement)
    page_count = len(detail.get("pages") or [])
    page_kind = _page_kind(page_record, supplement)
    step_number = _step_number(page_title, supplement, raw)
    build_title = _clean(detail.get("title"))
    instructions = _instructions(supplement, raw)
    pieces = _pieces(supplement, raw, detail, page)
    orientation = (supplement or {}).get("orientation") or {}
    verification = _clean_list((supplement or {}).get("verification"))
    coach_checks = tuple(
        _clean(check.get("text"))
        for check in (supplement or {}).get("verification_checks") or []
        if check.get("coach_only") and _clean(check.get("text"))
    )
    safety = _filtered_safety((supplement or {}).get("safety"))
    description = _clean(orientation.get("raw_text")) or None
    view_direction = _clean(orientation.get("view_direction")) or None
    view_type = _clean(orientation.get("view_type")) or None
    if view_type == "unknown":
        view_type = None
    landmarks = _clean_list(orientation.get("fixed_landmarks"))
    hidden = _clean_list(orientation.get("hidden_or_obscured"))
    rotation = _clean_list(orientation.get("rotation_instruction"))
    expected = _expected(verification, instructions, supplement)
    previous_page = None
    next_page = None
    if page > 1:
        previous = _page(detail, page - 1)
        if previous is not None:
            previous_page = (page - 1, _page_title(previous, None))
    if page < page_count:
        following = _page(detail, page + 1)
        if following is not None:
            next_page = (page + 1, _page_title(following, None))
    later_pages = tuple(
        (
            int(item.get("page") or 0),
            _page_title(item, None),
        )
        for item in detail.get("pages") or []
        if int(item.get("page") or 0) > page
    )[:5]
    record_id = _clean((supplement or {}).get("record_id")) or (
        f"{build_id}#p{page:03d}"
    )
    sub_build = (
        BOOK2_SUB_BUILDS.get(build_id.split(":", 1)[1])
        if build_id.startswith("book2:")
        else None
    )
    citations = tuple(
        dict.fromkeys(
            [
                record_id,
                *(
                    str(record.get("record_id"))
                    for record in raw
                    if record.get("record_id")
                ),
                build_id,
            ]
        )
    )
    hints = _hints(
        page_kind,
        pieces,
        instructions,
        verification,
        view_direction,
        landmarks,
    )
    moves = _facilitator_moves(
        build_title,
        expected,
        hidden,
        rotation,
        safety,
        coach_checks,
    )
    return BuildPageBrief(
        build_id=build_id,
        build_title=build_title,
        page=page,
        page_count=page_count,
        page_title=page_title,
        page_kind=page_kind,
        step_number=step_number,
        sub_build=sub_build,
        description=description,
        view_direction=view_direction,
        view_type=view_type,
        landmarks=landmarks,
        hidden=hidden,
        rotation=rotation,
        instructions=instructions,
        pieces=pieces,
        verification=verification,
        coach_checks=coach_checks,
        safety=safety,
        previous_page=previous_page,
        next_page=next_page,
        later_pages=later_pages,
        goal=_goal(
            build_title,
            page,
            page_count,
            page_title,
            page_kind,
            step_number,
        ),
        expected=expected,
        hints=hints,
        facilitator_moves=moves,
        citations=citations,
    )


def role_label(brief: BuildPageBrief) -> str:
    return {
        "step": "Build step",
        "reference": "Reference",
        "cover": "Cover",
        "inventory": "Parts list",
    }.get(brief.page_kind, "Build page")


def public_brief(brief: BuildPageBrief) -> dict[str, Any]:
    """Return the child-facing part of a build-page brief."""
    return {
        "build_id": brief.build_id,
        "build_title": brief.build_title,
        "page": brief.page,
        "page_count": brief.page_count,
        "page_title": brief.page_title,
        "page_kind": brief.page_kind,
        "role_label": role_label(brief),
        "step_number": brief.step_number,
        "goal": brief.goal,
        "expected": list(brief.expected),
        "pieces": [
            {"label": piece.label, "quantity": piece.quantity}
            for piece in brief.pieces
        ],
        "safety": list(brief.safety),
        "hint_count": len(brief.hints),
        "has_description": brief.description is not None,
    }


def suggested_prompts(
    brief: BuildPageBrief,
    *,
    audience: Audience,
) -> tuple[str, ...]:
    if audience == "facilitator":
        return (
            "Give me a 1-minute plan",
            "What if a child is stuck?",
            "What should I check?",
            "How do I stretch a fast team?",
        )
    if brief.page_kind in {"cover", "reference"}:
        return (
            "What does this page show?",
            "What parts can you name?",
            "Give me a hint",
        )
    return (
        "What do I do first?",
        "Which pieces do I need?",
        "Does my build match?",
        "I have an idea!",
    )


def starter_message(
    brief: BuildPageBrief,
    *,
    audience: Audience,
    age_mode: AgeMode,
) -> str:
    safety = f" Safety first: {brief.safety[0]}" if brief.safety else ""
    if audience == "facilitator":
        return (
            f"Facilitator view. {_as_sentence(brief.goal)}{safety} "
            "Pick a prompt for moves, checks, and stretches."
        )
    if age_mode == "sprout":
        return (
            f"Hi! {_as_sentence(brief.goal)}{safety} "
            "What would you like to try?"
        )
    return (
        f"Hi! I'm your build helper. {_as_sentence(brief.goal)}{safety} "
        "Ask me anything, or tap a question below."
    )


def _parts_reply(brief: BuildPageBrief, age_mode: AgeMode) -> AssistantReply:
    if brief.page_kind in {"cover", "reference"}:
        text = (
            f"This is a reference page: {brief.page_title}. "
            "You do not need to build from it. Use it to check the model's shape."
        )
    elif not brief.pieces:
        text = (
            "The pieces for this page are shown in the picture. "
            "Find the pieces in the blue box before you start."
        )
    else:
        count = 4 if age_mode == "sprout" else 8
        pieces = ", ".join(
            f"{piece.quantity}x {piece.label}" if piece.quantity else piece.label
            for piece in brief.pieces[:count]
        )
        text = (
            f"For this page you need: {pieces}. "
            "Start with the first piece and check the picture."
        )
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=("What do I do first?", "Does my build match?", "Give me a hint"),
        hint_level=1,
        intent="parts",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _check_reply(brief: BuildPageBrief) -> AssistantReply:
    check = brief.expected[0]
    text = f"Let's check. {check} Does your model match the picture?"
    if brief.view_direction:
        text = (
            f"Let's check. {check} Look at the picture from the same view: "
            f"{brief.view_direction}"
        )
    return AssistantReply(
        text=text,
        suggestions=("What should I fix?", "Give me a hint", "I have an idea!"),
        hint_level=1,
        intent="check",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _idea_reply(brief: BuildPageBrief, message: str, age_mode: AgeMode) -> AssistantReply:
    normalized = message.strip().lower().rstrip("!")
    if normalized in {
        "i have an idea",
        "i've got an idea",
        "i got an idea",
        "i have a idea",
    }:
        text = (
            "Ooh, tell me your idea! What would you change or add?"
            if age_mode == "sprout"
            else (
                "Ooh, I want to hear it! What is your idea, and what would "
                "you try after the page matches?"
            )
        )
        return AssistantReply(
            text=text,
            suggestions=(
                "What if we tried...",
                "How could we test it?",
                "What would your teammate add?",
            ),
            hint_level=0,
            intent="idea",
            audience="student",
            role=brief.page_kind,
            citations=(),
        )
    follow = _stretch(brief.build_title)
    idea = _trim(message)
    if age_mode == "sprout":
        text = (
            f"Ooh, I love that idea! You said \"{idea}\". "
            "What would you try first?"
        )
    else:
        text = (
            f"Ooh, I love that idea! You said: \"{idea}\". "
            f"After your model matches the page, try it. {follow}"
        )
    return AssistantReply(
        text=text,
        suggestions=(
            "What if we tried...",
            "How could we test it?",
            "What would your teammate add?",
        ),
        hint_level=2,
        intent="idea",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _safety_reply(brief: BuildPageBrief) -> AssistantReply:
    if not brief.safety:
        text = (
            "There is no special safety note on this page. "
            "Keep the pieces on the table and press them down gently."
        )
    else:
        text = "Safety first: " + " ".join(brief.safety)
    return AssistantReply(
        text=text,
        suggestions=("What do I do first?", "Which pieces do I need?", "Does my build match?"),
        hint_level=1,
        intent="safety",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _hint_reply(brief: BuildPageBrief, hint_level: int, age_mode: AgeMode) -> AssistantReply:
    level = max(0, min(hint_level, len(brief.hints) - 1))
    text = brief.hints[level]
    if level < len(brief.hints) - 1:
        text += " Take your time. You do not need the whole answer yet."
    else:
        text += " If you are still stuck, ask a teammate or your coach."
    if age_mode == "sprout":
        text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=("Give me another hint", "I have an idea!", "What do I do next?"),
        hint_level=min(level + 1, len(brief.hints)),
        intent="hint",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _reference_reply(brief: BuildPageBrief, age_mode: AgeMode) -> AssistantReply:
    if age_mode == "sprout":
        text = (
            f"Look at this reference: {brief.page_title}. "
            "What parts of the model can you name?"
        )
    else:
        text = f"This is a reference page: {brief.page_title}."
        if brief.description:
            text += f" {_limit_sentences(brief.description, 2)}"
        text += " What parts of the model can you name?"
    return AssistantReply(
        text=text,
        suggestions=("What does this page show?", "Give me a hint", "I have an idea!"),
        hint_level=1,
        intent="explain",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _scope_reply(
    brief: BuildPageBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    lowered = message.lower()
    if "next page" in lowered and brief.next_page is not None:
        text = (
            f"The next page is page {brief.next_page[0]}: "
            f"{_sentence(brief.next_page[1])} We'll do that next."
        )
    else:
        tokens = {
            token
            for token in re.findall(r"[a-z0-9]+", lowered)
            if len(token) >= 4 and token not in _SCOPE_STOPWORDS
        }
        best_score = 0
        match: tuple[int, str] | None = None
        for number, title in brief.later_pages:
            title_lowered = title.lower()
            score = sum(
                1
                for token in tokens
                if re.search(rf"\b{re.escape(token)}\b", title_lowered)
            )
            if score > best_score:
                best_score = score
                match = (number, title)
        if match is not None:
            label = (
                match[1].split(":", 1)[0]
                if ":" in match[1]
                else match[1]
            )
            text = (
                f"That comes up on page {match[0]}: "
                f"{_trim(label, 90)} We'll cover it soon."
            )
        else:
            text = (
                "That's not on this page. This page is about: "
                f"{_sentence(brief.goal)} We'll keep going with the build."
            )
    if age_mode == "sprout":
        text = _limit_sentences(text, 3)
    return AssistantReply(
        text=text,
        suggestions=("What do I do first?", "Does my build match?", "Give me a hint"),
        hint_level=0,
        intent="scope",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _student_reply(
    brief: BuildPageBrief,
    message: str,
    *,
    age_mode: AgeMode,
    hint_level: int,
    intent: str,
) -> AssistantReply:
    if intent == "scope":
        return _scope_reply(brief, message, age_mode)
    if intent == "idea":
        return _idea_reply(brief, message, age_mode)
    if intent == "parts":
        return _parts_reply(brief, age_mode)
    if intent == "check":
        return _check_reply(brief)
    if intent == "safety":
        return _safety_reply(brief)
    if intent == "hint":
        return _hint_reply(brief, hint_level, age_mode)
    if brief.page_kind in {"cover", "reference"}:
        return _reference_reply(brief, age_mode)
    if brief.safety and intent in {"start", "next", "explain"}:
        safety = f" Safety first: {brief.safety[0]}"
    else:
        safety = ""
    if intent == "next":
        instruction = (
            brief.instructions[0] if brief.instructions else brief.hints[0]
        )
        if age_mode == "sprout":
            instruction = _action_sentence(instruction)
            text = _limit_sentences(
                f"{instruction}{safety} What do you notice?", 3
            )
        else:
            instruction = _limit_sentences(instruction, 3)
            text = (
                f"{_as_sentence(brief.goal)} {instruction}{safety} "
                "What do you notice?"
            )
        return AssistantReply(
            text=text,
            suggestions=("Which pieces do I need?", "Does my build match?", "Give me a hint"),
            hint_level=1,
            intent="next",
            audience="student",
            role=brief.page_kind,
            citations=(),
        )
    if intent == "explain":
        if brief.description:
            if age_mode == "sprout":
                description = _limit_sentences(brief.description, 1)
                text = _limit_sentences(
                    f"{description}{safety} What do you notice?", 3
                )
            else:
                description = _limit_sentences(brief.description, 2)
                text = (
                    f"This page shows: {description}"
                    f"{safety} What do you notice first?"
                )
        elif brief.instructions:
            if age_mode == "sprout":
                text = _limit_sentences(
                    f"{_action_sentence(brief.instructions[0])}"
                    f"{safety} What piece do you need first?",
                    3,
                )
            else:
                text = (
                    f"This page says: "
                    f"{_limit_sentences(brief.instructions[0], 2)}"
                    f"{safety} What piece do you need first?"
                )
        else:
            text = f"{_as_sentence(brief.goal)} {brief.hints[0]}{safety}"
        if age_mode == "sprout":
            text = _limit_sentences(text, 3)
        return AssistantReply(
            text=text,
            suggestions=("What do I do first?", "Which pieces do I need?", "Give me a hint"),
            hint_level=1,
            intent="explain",
            audience="student",
            role=brief.page_kind,
            citations=(),
        )
    text = f"{_as_sentence(brief.goal)} {brief.hints[0]}{safety}"
    if age_mode == "sprout":
        text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=("What do I do first?", "Which pieces do I need?", "Give me a hint"),
        hint_level=1,
        intent="start",
        audience="student",
        role=brief.page_kind,
        citations=(),
    )


def _facilitator_reply(
    brief: BuildPageBrief,
    message: str,
    *,
    hint_level: int,
) -> AssistantReply:
    lowered = message.lower()
    if any(word in lowered for word in ("stuck", "struggl", "help")):
        text = (
            f"If a child is stuck, use this scaffold: {brief.hints[0]} "
            f"Then ask: {_stretch(brief.build_title)}"
        )
    elif any(word in lowered for word in ("stretch", "fast", "challenge")):
        text = (
            f"Stretch the fast team with: {_stretch(brief.build_title)} "
            f"Listen for: {brief.expected[0]}"
        )
    elif any(word in lowered for word in ("check", "listen", "look for", "watch")):
        text = (
            f"Listen for: {brief.expected[0]} "
            f"Watch for: {brief.hidden[0] if brief.hidden else 'teams skipping the picture check.'}"
        )
    else:
        moves = "\n".join(
            f"{index}. {move}"
            for index, move in enumerate(brief.facilitator_moves, start=1)
        )
        text = f"Page goal: {brief.goal}\n{moves}"
    return AssistantReply(
        text=text,
        suggestions=(
            "Give me a 1-minute plan",
            "What if a child is stuck?",
            "What should I check?",
            "How do I stretch a fast team?",
        ),
        hint_level=min(max(hint_level, 0) + 1, len(brief.hints)),
        intent="facilitate",
        audience="facilitator",
        role=brief.page_kind,
        citations=brief.citations,
    )


def _question_is_about_page(
    message: str,
    brief: BuildPageBrief,
) -> bool:
    lowered = message.lower()
    if any(
        phrase in lowered
        for phrase in (
            "this page",
            "the page",
            "what does this page show",
            "what do i do",
            "how do i",
            "what is this",
            "where do i start",
        )
    ):
        return True
    tokens = {
        token
        for token in re.findall(r"[a-z0-9]+", lowered)
        if len(token) >= 4 and token not in _SCOPE_STOPWORDS
    }
    page_text = " ".join(
        [
            brief.page_title,
            brief.description or "",
            *brief.instructions,
            *[piece.label for piece in brief.pieces],
            *brief.verification,
            brief.goal,
        ]
    ).lower()
    return any(
        re.search(rf"\b{re.escape(token)}\b", page_text)
        for token in tokens
    )


def classify_intent(message: str, brief: BuildPageBrief) -> str:
    text = message.strip().lower()
    if not text or text in {"hi", "hello", "hey", "start", "begin"}:
        return "start"
    if any(
        phrase in text
        for phrase in (
            "hint",
            "stuck",
            "don't know",
            "dont know",
            "not sure",
            "confused",
            "help me",
        )
    ):
        return "hint"
    if any(
        phrase in text
        for phrase in (
            "next page",
            "later page",
            "after this page",
            "what page",
            "which page",
            "what comes after",
        )
    ):
        return "scope"
    if any(word in text for word in ("safety", "safe", "danger")):
        return "safety"
    if any(
        phrase in text
        for phrase in ("parts", "pieces", "piece", "pin", "need", "bag")
    ):
        return "parts"
    if any(
        phrase in text
        for phrase in ("match", "right", "correct", "check my", "does this look")
    ):
        return "check"
    if any(
        phrase in text
        for phrase in ("first", "next", "what do i do", "how do i start")
    ):
        return "next"
    if _IDEA_PATTERN.search(text):
        return "idea"
    question = text.endswith("?") or text.startswith(
        (
            "what",
            "why",
            "how",
            "when",
            "where",
            "who",
            "can",
            "does",
            "do",
            "is",
            "are",
        )
    )
    if question and not _question_is_about_page(message, brief):
        return "scope"
    if question:
        return "explain"
    if brief.page_kind in {"cover", "reference"}:
        return "explain"
    return "start"


def answer_build_question(
    brief: BuildPageBrief,
    message: str,
    *,
    audience: Audience = "student",
    age_mode: AgeMode = "builder",
    hint_level: int = 0,
    history: tuple[dict[str, str], ...] = (),
) -> AssistantReply:
    """Answer a build-page question from the grounded page brief."""
    del history
    decision = screen_message(message, audience=audience)
    if not decision.allowed:
        return AssistantReply(
            text=decision.reply or "",
            suggestions=suggested_prompts(brief, audience=audience),
            hint_level=hint_level,
            intent="refusal",
            audience=audience,
            role=brief.page_kind,
            citations=() if audience == "student" else brief.citations,
            safety_category=decision.category,
        )
    if audience == "facilitator":
        return _facilitator_reply(brief, message, hint_level=hint_level)
    intent = classify_intent(message, brief)
    return _student_reply(
        brief,
        message,
        age_mode=age_mode,
        hint_level=hint_level,
        intent=intent,
    )
