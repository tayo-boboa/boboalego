"""Grounded curriculum assistance for session slides and build slides.

The source of truth is human-authored curriculum material: slide titles,
bullets, facilitator notes, ontology intent, activity tasks, outcomes,
notebook references, and build evidence. The deterministic guide never invents
a fact outside that brief. It uses a three-step hint ladder so a child is
guided toward understanding rather than handed an answer.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from typing import Any, Literal

from bioglow.assistant_safety import screen_message
from bioglow.config import REPO_ROOT
from bioglow.content_ontology import ContentUnit
from bioglow.session_catalog import build_detail, session_detail
from bioglow.session_outline import OutlineBundle, load_bundle

Audience = Literal["student", "facilitator"]
AgeMode = Literal["sprout", "builder"]

_IDEA_PATTERN = re.compile(
    r"\b(?:i think|i think that|maybe|what if|we could|could we|my idea|"
    r"i have an idea|i've got an idea|i got an idea|i wonder|imagine|"
    r"suppose|i noticed|i saw|we can|let's try|i want to)\b",
    re.IGNORECASE,
)
_QUESTION_STARTERS = (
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
    "should",
    "will",
    "would",
    "could",
)
_QUESTION_WORD_PATTERN = re.compile(
    r"\b(?:what|why|how|when|where|who|which)\b",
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
        "today",
        "lesson",
    }
)
_VOCABULARY_PATTERN = re.compile(
    r"^(?P<term>[A-Za-z][A-Za-z \-']{1,39}):\s*(?P<definition>.{10,})$"
)
_NOTEBOOK_NAMED_PATTERN = re.compile(
    r"(?:engineering\s+notebook|notebook)[^.\n]{0,80}?page\s+(\d+)",
    re.IGNORECASE,
)
_NOTEBOOK_REVERSE_PATTERN = re.compile(
    r"page\s+(\d+)\s+of\s+(?:your\s+)?engineering\s+notebook",
    re.IGNORECASE,
)
_NOTEBOOK_TASK_PATTERN = re.compile(
    r"(?:write|draw|list|record|fill in)[^.\n]{0,80}?page\s+(\d+)",
    re.IGNORECASE,
)

_ROLE_LABELS = {
    "title": "Welcome",
    "opener": "Today's goal",
    "vocabulary": "Word wall",
    "discussion": "Discussion",
    "activity": "Activity",
    "build": "Build",
    "challenge": "Challenge",
    "share": "Share",
    "notebook": "Notebook",
    "career": "Career",
    "cleanup": "Clean up",
    "legal": "Grown-ups",
    "recap": "Remember",
}

_IDEA_FOLLOW_UPS = {
    "build": "How could you add that to your model without knocking it over?",
    "discussion": (
        "What made you think of that? Can you connect it to the rainforest?"
    ),
    "challenge": "What would happen if you tried it? What would you change first?",
    "share": "How would you explain that idea to your team in one sentence?",
    "notebook": "Could you draw that idea and label the important part?",
    "career": "What would a wildlife biologist notice about that idea?",
    "vocabulary": "Can you use one of today's words to explain it?",
    "cleanup": "How could that idea help your team clean up faster?",
    "activity": "What would you try first? How would you know it worked?",
    "opener": "What would you try first in the lesson?",
    "title": "What would you try first in the lesson?",
    "recap": "What would you try first today?",
}


@dataclass(frozen=True)
class VocabularyTerm:
    term: str
    definition: str


@dataclass(frozen=True)
class BuildContext:
    build_id: str
    title: str
    source: str
    page_start: int | None
    page_end: int | None
    step_count: int
    first_pages: tuple[str, ...]
    step_excerpts: tuple[str, ...]
    parts: tuple[str, ...]
    parts_note: str | None


@dataclass(frozen=True)
class SlideBrief:
    session_number: int
    session_title: str
    session_outcomes: tuple[str, ...]
    session_build_title: str | None
    session_build_slide: int | None
    session_activity_title: str | None
    session_activity_slide: int | None
    session_next_activity_title: str | None
    session_next_activity_slide: int | None
    later_slides: tuple[tuple[int, str], ...]
    slide_number: int
    slide_kind: str
    role: str
    role_label: str
    title: str
    bullets: tuple[str, ...]
    notes: tuple[str, ...]
    guiding_questions: tuple[str, ...]
    activity_title: str | None
    activity_tasks: tuple[str, ...]
    learning_intent: str | None
    learner_action: str | None
    facilitation_how: str | None
    outcomes: tuple[str, ...]
    notebook_pages: tuple[int, ...]
    build: BuildContext | None
    visual_notes: tuple[str, ...]
    goal: str
    expected: tuple[str, ...]
    hints: tuple[str, ...]
    facilitator_moves: tuple[str, ...]
    vocabulary: tuple[VocabularyTerm, ...]
    citations: tuple[str, ...]


@dataclass(frozen=True)
class AssistantReply:
    text: str
    suggestions: tuple[str, ...]
    hint_level: int
    intent: str
    audience: str
    role: str
    citations: tuple[str, ...]
    provider: str = "guide"
    safety_category: str | None = None
    model: str | None = None


@cache
def _bundle() -> OutlineBundle:
    return load_bundle()


@cache
def _session(number: int) -> dict[str, Any] | None:
    return session_detail(number)


@cache
def _build(build_id: str) -> dict[str, Any] | None:
    return build_detail(build_id)


@cache
def _step_records() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for name in ("build-text-1", "build-text-2"):
        path = REPO_ROOT / "data" / "raw" / name / "steps.json"
        if not path.is_file():
            continue
        for record in json.loads(path.read_text(encoding="utf-8")):
            records[str(record["record_id"])] = record
    return records


@cache
def _units_by_slide(session_number: int) -> dict[int, tuple[ContentUnit, ...]]:
    grouped: dict[int, list[ContentUnit]] = defaultdict(list)
    for unit in _bundle().units_by_session.get(f"session-{session_number}", ()):
        slide = unit.locator.get("slide")
        if isinstance(slide, int):
            grouped[slide].append(unit)
    return {key: tuple(value) for key, value in grouped.items()}


def _clean(text: object) -> str:
    value = str(text or "").replace("\ufffd", "-").replace("\u2019", "'")
    return " ".join(value.split())


def _sentence(text: object) -> str:
    value = _clean(text).rstrip(".")
    return f"{value}." if value else ""


def _paragraphs(text: object) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for raw in str(text or "").splitlines():
        line = raw.strip().lstrip("-•* ").strip()
        line = re.sub(r"^\d+[.)]\s*", "", line)
        if not line or line in seen:
            continue
        seen.add(line)
        result.append(line)
    return tuple(result)


def _vocabulary(slide: dict[str, Any]) -> tuple[VocabularyTerm, ...]:
    terms: list[VocabularyTerm] = []
    seen: set[str] = set()
    for value in (slide.get("title"), *(slide.get("bullets") or [])):
        match = _VOCABULARY_PATTERN.match(_clean(value))
        if match is None:
            continue
        term = match.group("term").strip()
        definition = match.group("definition").strip()
        if term.casefold() in seen:
            continue
        seen.add(term.casefold())
        terms.append(VocabularyTerm(term=term, definition=definition))
    return tuple(terms)


def _guiding_questions(slide: dict[str, Any]) -> tuple[str, ...]:
    questions: list[str] = []
    for value in (slide.get("title"), *(slide.get("bullets") or [])):
        text = _clean(value)
        if text.endswith("?") and text not in questions:
            questions.append(text)
    for note in _paragraphs(slide.get("notes")):
        if note.endswith("?") and note not in questions:
            questions.append(note)
    return tuple(questions)


def _notebook_pages(
    slide: dict[str, Any],
    activity: ContentUnit | None,
) -> tuple[int, ...]:
    pages: set[int] = {
        int(page) for page in slide.get("notebook_pages") or [] if page
    }
    text = "\n".join(
        [
            str(slide.get("notes") or ""),
            " ".join(str(value) for value in slide.get("bullets") or []),
            " ".join(
                str(task.get("text") or "")
                for task in (activity.tasks if activity else ())
            ),
        ]
    )
    for pattern in (
        _NOTEBOOK_NAMED_PATTERN,
        _NOTEBOOK_REVERSE_PATTERN,
        _NOTEBOOK_TASK_PATTERN,
    ):
        pages.update(int(value) for value in pattern.findall(text))
    return tuple(sorted(pages))


def _activity_unit(
    session_number: int,
    slide_number: int,
    slide: dict[str, Any],
) -> ContentUnit | None:
    units = _units_by_slide(session_number).get(slide_number, ())
    activity_id = slide.get("activity_id")
    if activity_id:
        for unit in units:
            if unit.unit_id == activity_id:
                return unit
    for unit in units:
        if (
            unit.unit_type == "activity"
            and unit.locator.get("slide") == slide_number
        ):
            return unit
    return None


def _slide_unit(
    session_number: int,
    slide_number: int,
) -> ContentUnit | None:
    for unit in _units_by_slide(session_number).get(slide_number, ()):
        if unit.unit_type == "slide":
            return unit
    return None


def _role(
    slide: dict[str, Any],
    intent: str | None,
    has_build: bool,
    notebook_pages: tuple[int, ...],
) -> str:
    kind = _clean(slide.get("kind"))
    title = _clean(slide.get("title")).lower()
    title_and_bullets = " ".join(
        [title, *(str(value).lower() for value in slide.get("bullets") or [])]
    )
    if notebook_pages and (
        "fill in" in title or "notebook" in title
    ) and not has_build:
        return "notebook"
    if kind in {"career", "vocabulary", "legal", "cleanup"}:
        return kind
    if kind == "title":
        return "title"
    if kind == "challenge":
        return "challenge"
    if has_build or intent == "build_code":
        return "build"
    if intent == "prompt_discussion":
        return "discussion"
    if intent == "design_create":
        return "challenge"
    if intent == "reflect_share":
        return "share"
    if intent == "logistics_safety_cleanup":
        return "cleanup"
    if intent == "define_explain":
        return "vocabulary"
    if kind == "objective":
        return "discussion"
    if kind == "share":
        return "share"
    if kind == "discussion":
        return "discussion"
    if notebook_pages and any(
        word in title_and_bullets
        for word in ("write", "draw", "record", "fill in")
    ):
        return "notebook"
    if intent == "orient_recall":
        return "recap"
    return "activity"


def _build_context(
    session: dict[str, Any],
    activity: ContentUnit | None,
    has_build: bool,
) -> BuildContext | None:
    if not has_build:
        return None
    builds = session.get("builds") or []
    if not builds:
        return None
    reference = builds[0]
    build_id = str(reference.get("build_id") or "")
    detail = _build(build_id)
    if detail is None:
        return None
    parts = sorted(
        (part for part in detail.get("parts") or [] if part.get("quantity")),
        key=lambda part: (-int(part.get("quantity") or 0), str(part.get("name"))),
    )
    part_labels = tuple(
        f"{int(part.get('quantity') or 0)}x {_clean(part.get('name'))}"
        for part in parts[:12]
    )
    step_pages = [
        _clean(page.get("title"))
        for page in detail.get("pages") or []
        if page.get("kind") == "step"
    ]
    first_pages = tuple(step_pages[:6]) or tuple(
        _clean(page.get("title")) for page in (detail.get("pages") or [])[:6]
    )
    step_count = (
        len(activity.required_build_steps) if activity is not None else 0
    ) or len(step_pages) or len(detail.get("pages") or [])
    step_ids = activity.required_build_steps if activity is not None else ()
    step_excerpts = tuple(
        _clean(_step_records().get(step_id, {}).get("ocr_text"))
        for step_id in step_ids[:6]
        if _step_records().get(step_id, {}).get("ocr_text")
    )
    return BuildContext(
        build_id=build_id,
        title=_clean(reference.get("title")),
        source=_clean(detail.get("source")),
        page_start=reference.get("page_start"),
        page_end=reference.get("page_end"),
        step_count=step_count,
        first_pages=first_pages,
        step_excerpts=step_excerpts,
        parts=part_labels,
        parts_note=_clean(detail.get("parts_note")) or None,
    )


def _visual_notes(
    session_number: int,
    slide_number: int,
    slide: dict[str, Any],
) -> tuple[str, ...]:
    notes: list[str] = []
    slide_text = " ".join(
        [
            str(slide.get("title") or ""),
            " ".join(str(value) for value in slide.get("bullets") or []),
            str(slide.get("notes") or ""),
        ]
    ).lower()
    for unit in _units_by_slide(session_number).get(slide_number, ()):
        if unit.unit_type not in {"diagram", "visual"}:
            continue
        for value in (unit.what_it_shows, unit.visual_message):
            text = _clean(value)
            lowered = text.lower()
            if not text or len(text) < 25:
                continue
            if lowered.startswith("slide ") and "image for activity" in lowered:
                continue
            if "visual support for activity" in lowered:
                continue
            if any(
                marker in lowered
                for marker in (
                    "activity 1 tasks",
                    "activity 2 tasks",
                    "activity 3 tasks",
                    "session tips",
                )
            ):
                continue
            if lowered in slide_text:
                continue
            if text not in notes:
                notes.append(text)
    for image in slide.get("images") or []:
        text = _clean(image.get("alt"))
        if text.lower() in {"session image", "image", "activity image"}:
            continue
        if re.search(r"\.(?:png|svg|jpe?g|gif)$", text, re.IGNORECASE):
            continue
        if text and text not in notes:
            notes.append(text)
    return tuple(notes[:3])


def _context_text(
    slide: dict[str, Any],
    activity: ContentUnit | None,
) -> str:
    values = [
        str(slide.get("title") or ""),
        " ".join(str(value) for value in slide.get("bullets") or []),
        str(slide.get("notes") or ""),
        " ".join(
            str(task.get("text") or "")
            for task in (activity.tasks if activity else ())
        ),
    ]
    return " ".join(values).lower()


def _specific_expected(
    role: str,
    context: str,
    activity: ContentUnit | None,
) -> tuple[str, ...]:
    del activity  # The slide text already carries the task language.
    expected: list[str] = []
    if role == "build" and "forest floor" in context and "canopy" in context:
        expected.append(
            "Name one animal that lives on the forest floor and one that "
            "lives in the canopy."
        )
    if role == "activity" and "explore story" in context:
        expected.append(
            "Say what you notice in the Explore Story and what the "
            "characters might be doing."
        )
    if role == "share":
        expected.append(
            "Say what you built, what you noticed, and what you would try next."
        )
    if role == "notebook":
        expected.append(
            "Draw or write one idea and add a label so your team knows "
            "what it shows."
        )
    if role == "career" and "wildlife biologist" in context:
        expected.append("Say what the scientist studies and ask one question.")
    if role == "cleanup" and ("clean up" in context or "cleanup" in context):
        expected.append("Keep the model assembled and sort the pieces.")
    if "layers of the tree" in context:
        expected.append("Point to the layers of the tree you built.")
    if "biodiversity" in context:
        expected.append(
            "Use the word biodiversity to describe the many living things."
        )
    if role != "activity" and "explore story" in context:
        expected.append(
            "Say what you notice in the Explore Story and what the "
            "characters might be doing."
        )
    if "move the leaves" in context or "change the tree" in context:
        expected.append(
            "Explain why you moved the leaves and who might live there now."
        )
    if "write or draw" in context:
        expected.append("Write or draw one idea so your team can remember it.")
    if "program" in context or "code" in context:
        expected.append("Explain what the program makes the model do.")
    if "sensor" in context:
        expected.append(
            "Say what the sensor notices and how the model reacts."
        )
    if "motor" in context:
        expected.append("Say what the motor moves.")
    return tuple(dict.fromkeys(expected))


def _expected(
    role: str,
    context: str,
    activity: ContentUnit | None,
) -> tuple[str, ...]:
    specific = _specific_expected(role, context, activity)
    defaults: dict[str, tuple[str, ...]] = {
        "title": ("You know what today's session is about.",),
        "opener": ("You can say what your team is trying today.",),
        "recap": ("You can share one thing your team remembers.",),
        "vocabulary": ("Use the word in a sentence about the rainforest.",),
        "discussion": (
            "A strong share gives one idea and one reason.",
            "Listen to a teammate and build on their idea.",
        ),
        "activity": (
            "Notice one detail, explain it, and listen to a teammate.",
        ),
        "build": (
            "Follow the steps, check the picture, and explain what you built.",
        ),
        "challenge": (
            "Change one thing, then explain why you changed it.",
        ),
        "share": (
            "Say what you built, what you noticed, and what you would try next.",
        ),
        "notebook": (
            "One clear drawing or sentence with a label.",
        ),
        "career": (
            "Say what the scientist studies and ask one question.",
        ),
        "cleanup": (
            "All pieces are sorted and the model is safe for next time.",
        ),
        "legal": ("This slide is for grown-ups.",),
    }
    return tuple(dict.fromkeys((*specific, *defaults.get(role, defaults["activity"]))))


def _short_outcome(text: str) -> str:
    value = re.sub(
        r"^The team will\s+", "", _clean(text), flags=re.IGNORECASE
    )
    value = re.sub(r"\bthey\b", "you", value, flags=re.IGNORECASE)
    value = re.sub(r"\btheir\b", "your", value, flags=re.IGNORECASE)
    value = re.sub(r"\bthem\b", "you", value, flags=re.IGNORECASE)
    return value.rstrip(".")


def _friendly_build(title: str | None) -> str | None:
    if not title:
        return None
    value = _clean(title)
    lowered = value.lower()
    if "tree" in lowered and "book" in lowered:
        return "the tree model"
    if "animal alarm" in lowered:
        return "the Animal Alarm model"
    if "treehouse" in lowered:
        return "the Treehouse Camp model"
    if "lift" in lowered:
        return "the lift model"
    if "hub" in lowered or "sensor" in lowered:
        return "the research device"
    return value


def _friendly_activity(title: str | None) -> str | None:
    if not title:
        return None
    return re.sub(
        r"^Activity\s*\d+\s*:\s*",
        "",
        _clean(title),
        flags=re.IGNORECASE,
    )


def _overview_text(
    brief: SlideBrief,
    age_mode: AgeMode,
    *,
    greeting: bool,
    next_step: bool = False,
) -> str:
    goal = _sentence(brief.goal)
    outcomes = [
        outcome
        for outcome in (
            _short_outcome(value) for value in brief.session_outcomes[:2]
        )
        if outcome
    ]
    build = _friendly_build(brief.session_build_title)
    activity = _friendly_activity(brief.session_activity_title)
    if next_step:
        parts = [goal]
        if activity:
            slide = brief.session_activity_slide
            slide_label = f" on slide {slide}" if slide else ""
            parts.append(
                f"Tap Next to open the first activity{slide_label}: "
                f"{_sentence(activity)}"
            )
        elif build:
            parts.append(f"Tap Next to open the build: {_sentence(build)}")
        else:
            parts.append("Tap Next when you are ready.")
        return " ".join(parts)
    if age_mode == "sprout":
        lead = "Hi! " if greeting else ""
        text = f"{lead}{goal}"
        if build:
            text += f" You'll build {_sentence(build)}"
        elif outcomes:
            text += f" You'll {outcomes[0]}."
        if activity:
            text += f" First up: {_sentence(activity)}"
        return text
    lead = "Hi! " if greeting else ""
    parts = [f"{lead}{goal}"]
    if outcomes:
        parts.append(f"Your team will {outcomes[0]}.")
        if len(outcomes) > 1:
            parts.append(f"Then you'll {outcomes[1]}.")
    if build and "build" not in " ".join(outcomes).lower():
        parts.append(f"The build is {_sentence(build)}")
    if activity:
        parts.append(f"First up: {_sentence(activity)}")
    parts.append("Tap Next when you are ready, or ask me what is first.")
    return " ".join(parts)


def _overview_reply(
    brief: SlideBrief,
    age_mode: AgeMode,
    *,
    next_step: bool = False,
) -> AssistantReply:
    text = _overview_text(
        brief, age_mode, greeting=False, next_step=next_step
    )
    if age_mode == "sprout":
        text = _limit_sentences(text, 3)
    return AssistantReply(
        text=text,
        suggestions=(
            "What are we doing today?",
            "What do we build?",
            "What's first?",
        ),
        hint_level=0,
        intent="overview",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _start_reply(
    brief: SlideBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    lowered = message.lower()
    activity = _friendly_activity(brief.session_activity_title)
    slide = brief.session_activity_slide
    build = _friendly_build(brief.session_build_title)
    slide_label = f"slide {slide}" if slide else "the first activity slide"
    if any(
        phrase in lowered
        for phrase in ("from there", "after that", "then what", "what next")
    ):
        next_activity = _friendly_activity(
            brief.session_next_activity_title
        )
        next_slide = brief.session_next_activity_slide
        if next_activity and next_slide:
            text = (
                f"After Activity 1, the next activity is on slide {next_slide}. "
                "Follow the lesson steps there."
            )
        elif build:
            text = f"After the lesson, keep building {_sentence(build)}"
        else:
            text = "After that, follow the next step in the lesson."
        if build:
            text += f" Keep building {_sentence(build)}"
    else:
        if activity:
            text = (
                f"Tap Next to open Activity 1 on {slide_label}: "
                f"{_sentence(activity)}"
            )
        else:
            text = "Tap Next to open the first activity."
        if build:
            text += f" Then you'll build {_sentence(build)}"
    if age_mode == "sprout":
        text = _limit_sentences(text, 3)
    return AssistantReply(
        text=text,
        suggestions=("What's first?", "What do we build?", "Give me a hint"),
        hint_level=0,
        intent="next",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _plan_reply(
    brief: SlideBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    lowered = message.lower()
    slide = brief.session_activity_slide
    build = _friendly_build(brief.session_build_title)
    slide_label = f"slide {slide}" if slide else "the first activity slide"
    if any(word in lowered for word in ("sensor", "detect", "notice")):
        text = (
            f"Good plan. The sensor activity is in Activity 1 on {slide_label}. "
            "Tap Next to test what it notices."
        )
    elif any(word in lowered for word in ("part", "piece", "lego", "collect")):
        text = (
            "You don't need the parts list yet. "
            "Tap Next; the lesson will show you the pieces."
        )
    elif any(word in lowered for word in ("spike", "app", "open", "lesson")):
        text = (
            "Yes—open the SPIKE App and start the lesson. "
            f"Tap Next to go to {slide_label}."
        )
    elif any(word in lowered for word in ("biologist", "rainforest", "learn")):
        text = (
            "Nice goal. Tap Next to start the lesson; the biologist and "
            "rainforest ideas come up as you build."
        )
    else:
        text = f"Good plan. Tap Next to open Activity 1 on {slide_label}."
    if build:
        text += f" Then you'll build {_sentence(build)}"
    if age_mode == "sprout":
        text = _limit_sentences(text, 3)
    return AssistantReply(
        text=text,
        suggestions=("What's first?", "What do we build?", "Give me a hint"),
        hint_level=0,
        intent="plan",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _is_overview_question(message: str) -> bool:
    lowered = message.lower()
    return any(
        phrase in lowered
        for phrase in (
            "what are we doing",
            "what are we learning",
            "what is this session",
            "what's this session",
            "what is today",
            "what's today",
            "today's session",
        )
    )


def _scope_reply(
    brief: SlideBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    lowered = message.lower()
    build = _friendly_build(brief.session_build_title)
    if (
        any(word in lowered for word in ("part", "piece", "brick"))
        and brief.session_build_slide
    ):
        build_text = f" when you build {_sentence(build)}" if build else ""
        text = (
            f"The parts come up on slide {brief.session_build_slide}{build_text}"
        )
    else:
        tokens = {
            token
            for token in re.findall(r"[a-z0-9]+", lowered)
            if len(token) >= 4 and token not in _SCOPE_STOPWORDS
        }
        best_score = 0
        match: tuple[int, str] | None = None
        for number, title in brief.later_slides:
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
                f"That comes up on slide {match[0]}: "
                f"{_trim(label, 90)} We'll cover it soon."
            )
        else:
            text = (
                "That's not on this slide. This slide is about: "
                f"{_sentence(brief.goal)} We'll keep going with the lesson."
            )
    if age_mode == "sprout":
        text = _limit_sentences(text, 3)
    return AssistantReply(
        text=text,
        suggestions=("What's first?", "What do we build?", "Give me a hint"),
        hint_level=0,
        intent="scope",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _first_note_fact(notes: tuple[str, ...]) -> str | None:
    skip = (
        "session tips",
        "activity",
        "challenge",
        "share",
        "cleanup pointers",
        "introduction",
    )
    candidates = [
        note
        for note in notes
        if len(note) > 35 and not note.lower().startswith(skip)
    ]
    if not candidates:
        return None
    preferred = (
        "biodiversity",
        "rainforest",
        "canopy",
        "habitat",
        "animal",
        "layers",
        "scientist",
        "motor",
        "sensor",
        "code",
    )
    for note in candidates:
        if any(word in note.lower() for word in preferred):
            return note
    return candidates[0]


def _anchor(brief: SlideBrief) -> str:
    if brief.build is not None:
        if "tree" in brief.build.title.lower():
            return "the tree model"
        return brief.build.title
    if brief.role == "notebook" and brief.notebook_pages:
        return f"notebook page {brief.notebook_pages[0]}"
    if brief.role in {"activity", "challenge"} and brief.title:
        return brief.title
    if brief.guiding_questions:
        return brief.guiding_questions[0]
    if brief.vocabulary:
        return brief.vocabulary[0].term
    if brief.notebook_pages:
        return f"notebook page {brief.notebook_pages[0]}"
    return brief.title


def _notebook_entry(brief: SlideBrief) -> tuple[str, int | None]:
    candidates = [brief.title, *brief.bullets, *brief.activity_tasks]
    for text in candidates:
        lowered = text.lower()
        if any(
            marker in lowered
            for marker in (
                "write or draw",
                "draw ",
                "write ",
                "record ",
                "fill in",
                "list ",
            )
        ):
            match = re.search(r"page\s+(\d+)", text, re.IGNORECASE)
            page = int(match.group(1)) if match is not None else None
            return text, page
    return "Draw the big idea first, then add one label.", None


def _hints(
    role: str,
    brief: SlideBrief,
    context: str,
) -> tuple[str, ...]:
    anchor = _anchor(brief)
    build_step = (
        _action_sentence(brief.build.step_excerpts[0])
        if brief.build is not None and brief.build.step_excerpts
        else None
    )
    level_one = {
        "build": (
            f"Find the first step and the picture for {anchor}. "
            "What piece do you see first?"
        ),
        "activity": f"{anchor} What is one thing you notice?",
        "discussion": _discussion_hint(brief),
        "vocabulary": (
            f"Say the word {anchor} out loud. What picture comes to mind?"
        ),
        "notebook": (
            f"Start with the biggest idea for {anchor}. "
            "What shape or color shows it?"
        ),
        "share": (
            "Start with one sentence: 'We built...'"
        ),
        "challenge": (
            f"Look at {anchor}. What is one small change you could test?"
        ),
        "career": (
            "What does this scientist study? What tool do they use?"
        ),
        "cleanup": (
            "Pick one job: pieces, floor, or keeping the model safe."
        ),
        "opener": (
            "Look at the title. What do you think your team will do today?"
        ),
        "recap": (
            "Think back to last time. What is one thing your team did?"
        ),
        "title": (
            "Look at the title. What do you think your team will do today?"
        ),
        "legal": "This slide is for grown-ups.",
    }.get(role, "Look closely at the slide. What is one thing you notice?")
    level_two = {
        "build": (
            f"The step text says: {build_step} Which piece does it name?"
            if build_step
            else (
                "Check the parts list and the previous step. "
                "What piece or color changes?"
            )
        ),
        "activity": (
            "Pick one detail you noticed and ask: why does it matter?"
        ),
        "discussion": (
            "Pick one idea and give a reason. "
            "What clue from the rainforest supports it?"
        ),
        "vocabulary": (
            "Look at the definition. Which words tell you what it means?"
        ),
        "notebook": (
            "Add one label to your drawing that tells what it shows."
        ),
        "share": (
            "Add one thing you noticed and one thing you would try next."
        ),
        "challenge": (
            "Change one piece at a time. What happened to the model?"
        ),
        "career": (
            "Connect the scientist to your build. What would they notice?"
        ),
        "cleanup": (
            "Sort the pieces by color or size, then check the floor."
        ),
        "opener": (
            "Look at the session goal. Which word sounds most important?"
        ),
        "recap": (
            "Name one thing your team built or talked about last time."
        ),
        "title": (
            "Look at the session goal. Which word sounds most important?"
        ),
        "legal": "This slide is for grown-ups.",
    }.get(role, "Which part of the slide gives you a clue?")
    expected = brief.expected[0] if brief.expected else "Share one clear idea."
    if role == "build":
        level_three = (
            "Place the piece, then check the picture. If it does not match, "
            "compare the studs and try again."
        )
    else:
        level_three = (
            f"A strong answer includes: {expected} "
            "Try saying it in your own words."
        )
    if role in {"title", "opener"} and brief.session_outcomes:
        outcome = _short_outcome(brief.session_outcomes[0])
        level_one = (
            "Look at the session goal. What is one thing you will build "
            "or learn today?"
        )
        level_two = (
            f"The session goal says your team will {outcome}. "
            "Which word sounds most important?"
        )
        build = _friendly_build(brief.session_build_title)
        if build:
            level_two += f" The build is {_sentence(build)}"
        level_three = (
            f"A strong answer mentions: your team will {outcome}."
        )
    return tuple(dict.fromkeys((level_one, level_two, level_three)))


def _stretch_question(brief: SlideBrief) -> str:
    return {
        "build": (
            "Ask: What would you change if your model had to survive a "
            "rainstorm?"
        ),
        "activity": (
            "Ask: Can you connect your idea to another animal or another "
            "layer of the rainforest?"
        ),
        "discussion": (
            "Ask: Can you connect your idea to another animal or another "
            "layer of the rainforest?"
        ),
        "challenge": "Ask: What is one more change you could test?",
        "vocabulary": "Ask: Can you use two of today's words in one sentence?",
        "career": "Ask: What tool would this scientist invent?",
        "share": "Ask: What would you tell the next team?",
        "notebook": "Ask: Can you add a label or a second idea?",
        "cleanup": "Ask: How could your team clean up faster next time?",
        "opener": "Ask: What would you like to try first?",
        "recap": "Ask: What is one thing you want to remember today?",
        "title": "Ask: What would you like to try first?",
        "legal": "Ask the coach about the photo or trademark rules.",
    }.get(brief.role, "Ask: What would you try next?")


def _facilitator_moves(brief: SlideBrief) -> tuple[str, ...]:
    question = (
        brief.guiding_questions[0]
        if brief.guiding_questions
        else brief.title
    )
    first_task = brief.activity_tasks[0] if brief.activity_tasks else None
    moves: tuple[str, ...]
    if brief.role == "build":
        first_page = (
            brief.build.first_pages[0]
            if brief.build and brief.build.first_pages
            else "the first step"
        )
        step_text = (
            _trim(brief.build.step_excerpts[0], 220)
            if brief.build and brief.build.step_excerpts
            else None
        )
        moves = (
            f"Ask: What is the first step on the build page? ({first_page})",
            (
                f"Step text: {step_text}"
                if step_text
                else "Watch for: teams skipping the picture check."
            ),
            f"Listen for: {brief.expected[0]}",
            "Differentiate: one teammate reads the step, one finds the piece, "
            "one checks the picture.",
        )
    elif brief.role == "discussion":
        moves = (
            f"Ask: {_kid_question(question)}",
            "Wait: give 10 seconds of quiet think time before taking answers.",
            f"Listen for: {brief.expected[0]}",
            f"Stretch: {_stretch_question(brief)}",
        )
    elif brief.role == "activity":
        moves = (
            f"Ask: {first_task or brief.title}",
            "Wait: let every teammate notice one detail before sharing.",
            f"Listen for: {brief.expected[0]}",
            f"Stretch: {_stretch_question(brief)}",
        )
    elif brief.role == "notebook":
        moves = (
            "Model: show how to draw the big idea first, then add a label.",
            f"Prompt: {_notebook_entry(brief)[0]}",
            f"Check: {brief.expected[0]}",
            "Stretch: invite a teammate to add a second label or sentence.",
        )
    elif brief.role == "vocabulary":
        term = brief.vocabulary[0] if brief.vocabulary else None
        moves = (
            (
                f"Say: {term.term} means {term.definition}."
                if term
                else "Say the word and its meaning."
            ),
            "Ask: Where could you see or use this word in the rainforest?",
            f"Check: {brief.expected[0]}",
            "Stretch: ask for a sentence that uses two words from the slide.",
        )
    elif brief.role == "career":
        moves = (
            "Ask: What does this scientist study?",
            "Connect: How does their work help the rainforest?",
            f"Listen for: {brief.expected[0]}",
            f"Stretch: {_stretch_question(brief)}",
        )
    elif brief.role == "share":
        moves = (
            "Invite: 'Tell us what you built and one thing you noticed.'",
            "Prompt: 'What would you try next?'",
            f"Listen for: {brief.expected[0]}",
            "Celebrate: name one specific idea each team shared.",
        )
    elif brief.role == "challenge":
        moves = (
            f"Launch: {brief.title}",
            "Ask: What is one change you can test?",
            f"Listen for: {brief.expected[0]}",
            f"Stretch: {_stretch_question(brief)}",
        )
    elif brief.role == "cleanup":
        moves = (
            "Signal: give a two-minute warning before clean-up.",
            "Assign: pieces, floor, and model-safe jobs.",
            "Check: the model stays assembled for next time.",
            "Celebrate: thank the team for leaving the room ready.",
        )
    elif brief.role in {"opener", "recap", "title"}:
        moves = (
            f"Preview: {brief.goal}",
            "Ask: What do you remember about the last session?",
            "Set up: materials, notebook pages, and team roles.",
            "Listen for: one connection to the last session.",
        )
    elif brief.role == "legal":
        moves = (
            "This slide is for grown-ups. Skip it with the team.",
            "If a child asks, say the coach will explain the photo rules.",
            "Move on to the next slide.",
        )
    else:
        moves = (
            f"Ask: {first_task or question}",
            "Wait: give think time before sharing.",
            f"Listen for: {brief.expected[0]}",
            f"Stretch: {_stretch_question(brief)}",
        )
    return moves


def _goal(
    role: str,
    slide: dict[str, Any],
    session_title: str,
    build: BuildContext | None,
    vocabulary: tuple[VocabularyTerm, ...],
) -> str:
    title = _clean(slide.get("title")).rstrip("?")
    if role == "title":
        return _sentence(f"Today we're exploring {session_title}")
    if role == "opener":
        return _sentence(f"Get ready for {session_title}")
    if role == "recap":
        return "Remember what your team did last time and get ready to build on it."
    if role == "vocabulary":
        if vocabulary:
            terms = ", ".join(term.term for term in vocabulary[:4])
            return f"Learn the rainforest words on this slide: {terms}."
        return "Learn the new words on this slide."
    if role == "discussion":
        return f"Share ideas about: {title}?"
    if role == "activity":
        return f"Try this: {_sentence(title)}"
    if role == "build":
        if build is not None and "tree" in build.title.lower():
            return "Build the tree model with your team."
        if build is not None:
            return f"Build {build.title} with your team."
        return "Build the model with your team."
    if role == "challenge":
        return "Change the model and explain your choice."
    if role == "share":
        return "Share what your team built and learned."
    if role == "notebook":
        return "Record your team's thinking in the notebook."
    if role == "career":
        return "Meet a scientist who studies wild animals and their homes."
    if role == "cleanup":
        return "Clean up and keep the model safe for next time."
    if role == "legal":
        return "This slide is for grown-ups."
    return f"Try this: {title}."


def build_slide_brief(
    session_number: int,
    slide_number: int,
) -> SlideBrief | None:
    """Build a grounded brief for one session slide, or return ``None``."""
    session = _session(session_number)
    if session is None:
        return None
    slide = next(
        (
            item
            for item in session.get("slides") or []
            if int(item.get("number") or 0) == slide_number
        ),
        None,
    )
    if slide is None:
        return None
    activity = _activity_unit(session_number, slide_number, slide)
    slide_unit = _slide_unit(session_number, slide_number)
    intent = (
        slide_unit.pedagogical_intent.primary
        if slide_unit is not None and slide_unit.pedagogical_intent
        else None
    )
    has_build = bool(slide.get("build_relevant")) or bool(
        activity is not None and activity.required_build_steps
    )
    notebook_pages = _notebook_pages(slide, activity)
    role = _role(slide, intent, has_build, notebook_pages)
    vocabulary = _vocabulary(slide)
    build = _build_context(session, activity, has_build)
    notes = _paragraphs(slide.get("notes"))
    bullets = tuple(_clean(value) for value in slide.get("bullets") or [])
    activity_tasks = (
        tuple(
            _clean(task.get("text"))
            for task in activity.tasks
            if _clean(task.get("text"))
        )
        if activity is not None
        else ()
    )
    learning_intent = (
        _clean(slide_unit.pedagogical_intent.what)
        if slide_unit is not None and slide_unit.pedagogical_intent
        else None
    )
    learner_action = (
        _clean(slide_unit.pedagogical_intent.learner_action)
        if slide_unit is not None and slide_unit.pedagogical_intent
        else None
    )
    facilitation_how = (
        _clean(slide_unit.pedagogical_intent.how)
        if slide_unit is not None and slide_unit.pedagogical_intent
        else None
    )
    outcome_ids: list[str] = []
    if slide_unit is not None and slide_unit.pedagogical_intent:
        outcome_ids.extend(slide_unit.pedagogical_intent.outcome_ids)
    if activity is not None and activity.pedagogical_intent:
        outcome_ids.extend(activity.pedagogical_intent.outcome_ids)
    session_record = _bundle().sessions.get(f"session-{session_number}")
    if session_record is not None:
        outcome_ids.extend(session_record.outcome_ids)
    outcomes = tuple(
        dict.fromkeys(
            _bundle().outcomes[outcome_id].text
            for outcome_id in outcome_ids
            if outcome_id in _bundle().outcomes
        )
    )[:4]
    session_outcomes = tuple(
        _bundle().outcomes[outcome_id].text
        for outcome_id in (session_record.outcome_ids if session_record else ())
        if outcome_id in _bundle().outcomes
    )[:4]
    context = _context_text(slide, activity)
    expected = _expected(role, context, activity)
    citations = tuple(
        dict.fromkeys(
            [
                f"slides-{session_number}#s{slide_number:02d}",
                *([activity.unit_id] if activity is not None else []),
                *outcome_ids,
                *([build.build_id] if build is not None else []),
                *[
                    f"student-engineering-book#p{page:03d}"
                    for page in notebook_pages
                ],
            ]
        )
    )
    builds = session.get("builds") or []
    activities = session.get("activities") or []
    first_activity = activities[0] if activities else None
    next_activity = activities[1] if len(activities) > 1 else None
    build_slide = next(
        (
            int(item.get("number") or 0)
            for item in session.get("slides") or []
            if item.get("build_relevant")
        ),
        None,
    )
    activity_slide = (
        int(first_activity.get("slide") or 0)
        if first_activity is not None
        else 0
    )
    next_activity_slide = (
        int(next_activity.get("slide") or 0)
        if next_activity is not None
        else 0
    )
    later_slides = tuple(
        (
            int(item.get("number") or 0),
            _clean(item.get("title")),
        )
        for item in session.get("slides") or []
        if int(item.get("number") or 0) > slide_number
    )[:8]
    brief = SlideBrief(
        session_number=session_number,
        session_title=_clean(session.get("title")),
        session_outcomes=session_outcomes,
        session_build_title=(
            _clean(builds[0].get("title")) if builds else None
        ),
        session_build_slide=build_slide,
        session_activity_title=(
            _clean(first_activity.get("title"))
            if first_activity is not None
            else None
        ),
        session_activity_slide=activity_slide or None,
        session_next_activity_title=(
            _clean(next_activity.get("title"))
            if next_activity is not None
            else None
        ),
        session_next_activity_slide=next_activity_slide or None,
        later_slides=later_slides,
        slide_number=slide_number,
        slide_kind=_clean(slide.get("kind")),
        role=role,
        role_label=_ROLE_LABELS.get(role, "Activity"),
        title=_clean(slide.get("title")),
        bullets=bullets,
        notes=notes,
        guiding_questions=_guiding_questions(slide),
        activity_title=_clean(activity.title) if activity is not None else None,
        activity_tasks=activity_tasks,
        learning_intent=learning_intent,
        learner_action=learner_action,
        facilitation_how=facilitation_how,
        outcomes=outcomes,
        notebook_pages=notebook_pages,
        build=build,
        visual_notes=_visual_notes(session_number, slide_number, slide),
        goal=_goal(
            role,
            slide,
            _clean(session.get("title")),
            build,
            vocabulary,
        ),
        expected=expected,
        hints=(),
        facilitator_moves=(),
        vocabulary=vocabulary,
        citations=citations,
    )
    hints = _hints(role, brief, context)
    moves = _facilitator_moves(brief)
    return SlideBrief(
        session_number=brief.session_number,
        session_title=brief.session_title,
        session_outcomes=brief.session_outcomes,
        session_build_title=brief.session_build_title,
        session_build_slide=brief.session_build_slide,
        session_activity_title=brief.session_activity_title,
        session_activity_slide=brief.session_activity_slide,
        session_next_activity_title=brief.session_next_activity_title,
        session_next_activity_slide=brief.session_next_activity_slide,
        later_slides=brief.later_slides,
        slide_number=brief.slide_number,
        slide_kind=brief.slide_kind,
        role=brief.role,
        role_label=brief.role_label,
        title=brief.title,
        bullets=brief.bullets,
        notes=brief.notes,
        guiding_questions=brief.guiding_questions,
        activity_title=brief.activity_title,
        activity_tasks=brief.activity_tasks,
        learning_intent=brief.learning_intent,
        learner_action=brief.learner_action,
        facilitation_how=brief.facilitation_how,
        outcomes=brief.outcomes,
        notebook_pages=brief.notebook_pages,
        build=brief.build,
        visual_notes=brief.visual_notes,
        goal=brief.goal,
        expected=brief.expected,
        hints=hints,
        facilitator_moves=moves,
        vocabulary=brief.vocabulary,
        citations=brief.citations,
    )


def _is_question(text: str) -> bool:
    lowered = text.strip().lower()
    return (
        "?" in lowered
        or lowered.startswith(_QUESTION_STARTERS)
        or bool(_QUESTION_WORD_PATTERN.search(lowered))
    )


def _looks_like_idea(text: str, role: str) -> bool:
    lowered = text.strip().lower()
    if not lowered:
        return False
    if _IDEA_PATTERN.search(lowered):
        return True
    if role not in {"discussion", "share", "notebook", "activity"}:
        return False
    if _is_question(lowered):
        return False
    return len(lowered.split()) >= 1


def classify_intent(message: str, brief: SlideBrief) -> str:
    """Classify a child or facilitator message against the current slide."""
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
        for phrase in ("ask me a question", "ask me something")
    ):
        return "discussion"
    if _is_question(text) and any(
        word in text for word in ("clean up", "cleanup", "tidy")
    ):
        return "cleanup"
    if any(
        phrase in text
        for phrase in ("is this right", "did i", "does this count", "check my")
    ):
        return "check"
    if _is_question(text) and any(
        word in text for word in ("parts", "pieces", "piece", "bricks", "lego")
    ):
        return "parts"
    if _is_question(text) and any(
        word in text for word in ("notebook", "write", "draw")
    ):
        return "notebook"
    if _is_question(text) and any(
        word in text for word in ("job", "career", "biologist", "scientist")
    ):
        return "career"
    if _is_question(text) and any(
        phrase in text
        for phrase in ("share", "present", "tell my team", "explain to")
    ):
        return "share"
    if any(
        phrase in text
        for phrase in (
            "first",
            "next",
            "what do i do",
            "how do i start",
            "how should i start",
            "where do i start",
            "where do i go",
            "where should i",
            "from there",
            "after that",
            "then what",
            "what next",
            "get started",
            "start the lesson",
            "open the lesson",
            "open spike",
            "open the app",
        )
    ):
        return "next"
    if text.startswith(("ask me", "tell me", "show me", "give me")):
        return "explain"
    if _IDEA_PATTERN.search(text):
        return "idea"
    if _looks_like_idea(message, brief.role):
        return "idea"
    if _is_question(text):
        return "explain"
    if brief.role in {"title", "opener", "recap"} and len(text.split()) >= 3:
        return "plan"
    return "explain"


def _trim(text: str, limit: int = 120) -> str:
    value = " ".join(text.split())
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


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


def _limit_sentences(text: str, limit: int) -> str:
    parts = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    if len(parts) <= limit:
        return " ".join(parts)
    return " ".join(parts[:limit])


def _discussion_idea_follow_up(message: str) -> str:
    lowered = message.lower()
    if any(word in lowered for word in ("plant", "eat", "food")):
        return "What else would it need to stay healthy?"
    if any(
        fragment in lowered
        for fragment in ("monk", "monek", "animal", "climb")
    ):
        return "Where would it hide in the tree—up in the canopy or lower down?"
    if "canopy" in lowered:
        return "What would it find up in the canopy?"
    if "rainforest" in lowered:
        return "What is one sound or color you would notice there?"
    if "tree" in lowered:
        return "Which layer of the tree would it use, and why?"
    return "What is one more detail you noticed?"


def _idea_reply(
    brief: SlideBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    normalized = message.strip().lower().rstrip("!")
    if normalized in {
        "i have an idea",
        "i've got an idea",
        "i got an idea",
        "i have a idea",
    }:
        text = (
            "Ooh, tell me your idea! What would you try?"
            if age_mode == "sprout"
            else (
                "Ooh, I want to hear it! What is your idea, and what would "
                "you try first?"
            )
        )
        return AssistantReply(
            text=text,
            suggestions=("What if we...", "We could...", "I noticed..."),
            hint_level=0,
            intent="idea",
            audience="student",
            role=brief.role,
            citations=(),
        )
    lowered = message.lower()
    if brief.role in {"title", "opener"}:
        if "sound" in lowered or "alarm" in lowered:
            follow_up = "What sound would you choose, and when should it play?"
        elif "sensor" in lowered or "notice" in lowered:
            follow_up = (
                "What would the sensor notice first when you get closer?"
            )
        elif "detect" in lowered or "animal" in lowered:
            follow_up = "Which animal would it detect, and how?"
        elif "model" in lowered:
            follow_up = "What part of the model would do that?"
        else:
            follow_up = _IDEA_FOLLOW_UPS["title"]
    elif brief.role in {"discussion", "share", "notebook", "activity"}:
        follow_up = _discussion_idea_follow_up(message)
    else:
        follow_up = _IDEA_FOLLOW_UPS.get(
            brief.role, _IDEA_FOLLOW_UPS["activity"]
        )
    idea = _trim(message)
    openers = (
        "Nice thinking!",
        "I like that!",
        "Good observation!",
        "That's a great idea!",
        "Ooh, I love that idea!",
    )
    opener = openers[(len(message) + brief.slide_number) % len(openers)]
    short = len(message.split()) <= 2
    if age_mode == "sprout":
        first_question = re.split(r"(?<=[?])\s+", follow_up)[0]
        if short:
            text = f"{opener} {first_question}"
        else:
            text = f"{opener} You said “{idea}”. {first_question}"
    elif short:
        text = f"{opener} {follow_up}"
    else:
        text = f"{opener} You said: “{idea}”. {follow_up}"
    return AssistantReply(
        text=text,
        suggestions=(
            "What if we tried...",
            "How could we show that?",
            "What would your teammate add?",
        ),
        hint_level=2,
        intent="idea",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _parts_reply(brief: SlideBrief, age_mode: AgeMode) -> AssistantReply:
    if brief.build is None:
        text = (
            "This slide does not need a parts list. "
            f"{brief.goal} What is one thing you can do first?"
        )
    elif not brief.build.parts:
        text = (
            f"{brief.build.parts_note} Start with the first page and check "
            "the picture before you build."
            if brief.build.parts_note
            else (
                "The parts for this model are shown on the build pages. "
                "Start with the first page and check the picture before you build."
            )
        )
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
    else:
        count = 3 if age_mode == "sprout" else 6
        parts = ", ".join(brief.build.parts[:count])
        build_name = (
            "the tree model"
            if "tree" in brief.build.title.lower()
            else brief.build.title
        )
        text = (
            f"For {build_name}, the parts list includes: {parts}. "
            "Start with the pieces for the first step, then check the picture."
        )
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=(
            "What do I do first?",
            "How do I check my build?",
            "Give me a hint",
        ),
        hint_level=1,
        intent="parts",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _notebook_reply(brief: SlideBrief) -> AssistantReply:
    task, page = _notebook_entry(brief)
    if page is None and brief.role == "notebook" and brief.notebook_pages:
        page = brief.notebook_pages[0]
    if page is not None:
        task = re.sub(
            r"\s+(?:in your Engineering Notebook\s+)?on page\s+\d+.*$",
            "",
            task,
            flags=re.IGNORECASE,
        ).strip()
        if task and task[-1] not in ".!?":
            task += "."
        text = (
            f"Open your Engineering Notebook to page {page}. {task} "
            f"A strong page has: {brief.expected[0]}"
        )
    else:
        text = (
            f"Find the notebook page your coach shows you. {task} "
            f"A strong page has: {brief.expected[0]}"
        )
    return AssistantReply(
        text=text,
        suggestions=(
            "Can I draw it?",
            "Give me a sentence starter",
            "Give me a hint",
        ),
        hint_level=1,
        intent="notebook",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _career_reply(brief: SlideBrief) -> AssistantReply:
    facts = [value for value in (*brief.bullets, *brief.notes) if len(value) > 20]
    fact = facts[0] if facts else "They study wild animals and their homes."
    text = (
        f"{fact} What would you want to ask a wildlife biologist?"
    )
    return AssistantReply(
        text=text,
        suggestions=(
            "What do they study?",
            "What tool do they use?",
            "I have a question",
        ),
        hint_level=1,
        intent="career",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _share_reply(brief: SlideBrief, age_mode: AgeMode) -> AssistantReply:
    if age_mode == "sprout":
        text = (
            "Tell your team what you built and one thing you noticed. "
            "What would you try next?"
        )
    else:
        text = (
            "When you share, try three things: 1) what you built, "
            "2) one thing you noticed, 3) what you would try next. "
            f"{brief.guiding_questions[0] if brief.guiding_questions else ''}"
        ).strip()
    return AssistantReply(
        text=text,
        suggestions=(
            "Give me a sentence starter",
            "What should I share?",
            "I have an idea!",
        ),
        hint_level=1,
        intent="share",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _cleanup_reply(brief: SlideBrief) -> AssistantReply:
    note = next(
        (
            value
            for value in brief.notes
            if "keep" in value.lower() or "model" in value.lower()
        ),
        "",
    )
    text = (
        "Clean-up time! Sort the pieces, check the floor, and keep the model "
        "safe for next time. Which job will you take?"
    )
    if note:
        text = f"{text} Your slide says: {note}"
    return AssistantReply(
        text=text,
        suggestions=(
            "What should I clean first?",
            "Give me a job",
            "I have an idea!",
        ),
        hint_level=1,
        intent="cleanup",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _discussion_hint(brief: SlideBrief) -> str:
    text = " ".join(
        [
            brief.title,
            *brief.guiding_questions,
            *brief.bullets,
            *brief.notes,
        ]
    ).lower()
    if "discovery" in text:
        return "Think of a time you tried something new. What did you learn?"
    if "impact" in text:
        return "Think of a time your team made something better. What changed?"
    if "teamwork" in text:
        return "Think of a time your team worked together. What made it work?"
    if "fun" in text:
        return "Think of a time your team had fun building. What made it fun?"
    if "innovation" in text:
        return "Think of a time you tried a new way to do something. What happened?"
    if "inclusion" in text:
        return "Think of a time everyone got a turn. How did that feel?"
    if "layers" in text:
        return "Picture the forest from the ground to the treetops. Where would you hide?"
    if "rainforest" in text or "biodiversity" in text:
        return "Look at the picture or Explore Story. What is one plant or animal you notice?"
    if "animal" in text:
        return "Think of an animal you know. Where would it live in the tree?"
    if "last session" in text:
        return "Think of one thing your team built or talked about last time."
    return "Think of something you have seen or done that connects to this question."


def _kid_question(question: str) -> str:
    match = re.match(
        r"can your team provide examples of how they have used (.+?)\?",
        question,
        re.IGNORECASE,
    )
    if match is not None:
        return (
            f"Think of a time your team used {match.group(1)}. "
            "What happened?"
        )
    if "what did we do last session" in question.lower():
        return "What is one thing you remember from last time?"
    return question


def _discussion_reply(
    brief: SlideBrief,
    age_mode: AgeMode,
) -> AssistantReply:
    hint = _discussion_hint(brief)
    if age_mode == "sprout":
        text = _limit_sentences(hint, 2)
    else:
        text = (
            f"{hint} There is no single right answer, "
            "so share what you notice."
        )
    return AssistantReply(
        text=text,
        suggestions=(
            "Ask me a question",
            "Give me a hint",
            "I have an idea!",
        ),
        hint_level=1,
        intent="discussion",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _build_reply(
    brief: SlideBrief,
    age_mode: AgeMode,
    intent: str,
) -> AssistantReply:
    if brief.build is None:
        text = (
            f"{brief.goal} {brief.hints[0]} "
            "What is one thing you can do first?"
        )
    else:
        first_step = (
            brief.build.first_pages[0]
            if brief.build.first_pages
            else "the first step"
        )
        first_excerpt = (
            brief.build.step_excerpts[0]
            if brief.build.step_excerpts
            else None
        )
        action = _action_sentence(first_excerpt) if first_excerpt else None
        if age_mode == "sprout":
            if action:
                text = f"Start here: {action} Which piece do you need?"
            else:
                text = (
                    f"Start with {first_step}. "
                    "What is the first piece you need?"
                )
        elif intent == "next":
            if first_excerpt:
                text = f"Start here: {first_excerpt}"
                if len(re.split(r"(?<=[.!?])\s+", first_excerpt)) < 3:
                    text += " What do you notice?"
            else:
                text = (
                    f"Start with {first_step}. {brief.hints[0]} "
                    "Try that, then tell me what you notice."
                )
        elif action:
            text = f"Start here: {action} Which piece does it name?"
        else:
            text = (
                f"{brief.goal} Start with {first_step}. {brief.hints[0]} "
                "Check the picture before you add the next piece."
            )
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=(
            "What parts do I need?",
            "How do I check my build?",
            "Give me a hint",
        ),
        hint_level=1,
        intent=intent,
        audience="student",
        role=brief.role,
        citations=(),
    )


def _explain_reply(
    brief: SlideBrief,
    message: str,
    age_mode: AgeMode,
) -> AssistantReply:
    lowered = message.lower()
    for term in brief.vocabulary:
        if term.term.lower() in lowered:
            text = f"{term.term} means {term.definition}"
            if age_mode == "builder":
                text += " Can you use it in a sentence about the rainforest?"
            return AssistantReply(
                text=text,
                suggestions=(
                    "Give me an example",
                    "What does the other word mean?",
                    "I have an idea!",
                ),
                hint_level=1,
                intent="explain",
                audience="student",
                role=brief.role,
                citations=(),
            )
    fact = _first_note_fact(brief.notes)
    if "why" in lowered and (brief.learner_action or fact):
        detail = brief.learner_action or fact or brief.goal
        text = f"This slide helps your team {detail}."
        if fact and fact != detail:
            text += f" {fact}"
        text += " What do you think?"
    elif brief.visual_notes and any(
        word in lowered for word in ("see", "look", "picture", "image", "show")
    ):
        text = (
            f"Look closely: {brief.visual_notes[0]} "
            "What is one detail you notice?"
        )
    elif brief.role == "activity":
        text = brief.hints[0]
    else:
        text = f"{brief.goal} {brief.hints[0]}"
    if age_mode == "sprout":
        text = _limit_sentences(text, 2)
    return AssistantReply(
        text=text,
        suggestions=(
            "Give me a hint",
            "Ask me a question",
            "I have an idea!",
        ),
        hint_level=1,
        intent="explain",
        audience="student",
        role=brief.role,
        citations=(),
    )


def _student_reply(
    brief: SlideBrief,
    message: str,
    *,
    age_mode: AgeMode,
    hint_level: int,
    intent: str,
) -> AssistantReply:
    if intent == "idea":
        return _idea_reply(brief, message, age_mode)
    if intent == "hint":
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
            suggestions=(
                "Give me another hint",
                "I have an idea!",
                "What do I do next?",
            ),
            hint_level=min(level + 1, len(brief.hints)),
            intent="hint",
            audience="student",
            role=brief.role,
            citations=(),
        )
    if brief.role in {"title", "opener"}:
        if intent == "next":
            return _start_reply(brief, message, age_mode)
        if intent == "plan":
            return _plan_reply(brief, message, age_mode)
        if _is_overview_question(message):
            return _overview_reply(brief, age_mode, next_step=False)
        return _scope_reply(brief, message, age_mode)
    if intent == "parts":
        return _parts_reply(brief, age_mode)
    if intent == "notebook":
        return _notebook_reply(brief)
    if intent == "career":
        return _career_reply(brief)
    if intent == "share":
        return _share_reply(brief, age_mode)
    if intent == "cleanup":
        return _cleanup_reply(brief)
    if intent == "check":
        text = (
            f"Let's check together. A strong answer on this slide includes: "
            f"{brief.expected[0]} Does yours have that? What could you add?"
        )
        if brief.role == "build":
            text = (
                "Check the picture. Does your model match? "
                "What is one difference you can fix?"
            )
        return AssistantReply(
            text=text,
            suggestions=(
                "What should I add?",
                "Give me a hint",
                "I have an idea!",
            ),
            hint_level=1,
            intent="check",
            audience="student",
            role=brief.role,
            citations=(),
        )
    if intent == "next":
        if brief.role == "build":
            return _build_reply(brief, age_mode, "next")
        if brief.activity_tasks:
            text = (
                f"Your first job is: {brief.activity_tasks[0]} "
                f"{brief.hints[0]}"
            )
        else:
            text = f"{brief.goal} {brief.hints[0]}"
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
        return AssistantReply(
            text=text,
            suggestions=(
                "Give me a hint",
                "I have an idea!",
                "What do I do after that?",
            ),
            hint_level=1,
            intent="next",
            audience="student",
            role=brief.role,
            citations=(),
        )
    if brief.role == "build":
        return _build_reply(brief, age_mode, intent)
    if brief.role == "discussion":
        return _discussion_reply(brief, age_mode)
    if brief.role == "share":
        return _share_reply(brief, age_mode)
    if brief.role == "notebook":
        return _notebook_reply(brief)
    if brief.role == "career":
        return _career_reply(brief)
    if brief.role == "cleanup":
        return _cleanup_reply(brief)
    if brief.role == "challenge":
        text = (
            f"{brief.goal} {brief.hints[0]} "
            "Try one change at a time, then explain why you changed it."
        )
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
        return AssistantReply(
            text=text,
            suggestions=(
                "What should I change?",
                "Give me a hint",
                "I have an idea!",
            ),
            hint_level=1,
            intent="explain",
            audience="student",
            role=brief.role,
            citations=(),
        )
    if brief.role == "legal":
        return AssistantReply(
            text="This slide is for grown-ups. Your coach will explain it.",
            suggestions=("Go to the next slide",),
            hint_level=0,
            intent="explain",
            audience="student",
            role=brief.role,
            citations=(),
        )
    if brief.role == "opener" or brief.role == "title":
        text = f"{brief.goal} {brief.hints[0]}"
        if age_mode == "sprout":
            text = _limit_sentences(text, 2)
        return AssistantReply(
            text=text,
            suggestions=(
                "What are we doing today?",
                "What do I need?",
                "Give me a hint",
            ),
            hint_level=1,
            intent="start",
            audience="student",
            role=brief.role,
            citations=(),
        )
    return _explain_reply(brief, message, age_mode)


def _facilitator_reply(
    brief: SlideBrief,
    message: str,
    *,
    hint_level: int,
) -> AssistantReply:
    lowered = message.lower()
    if any(word in lowered for word in ("stuck", "struggl", "help")):
        text = (
            f"If a child is stuck, use this scaffold: {brief.hints[0]} "
            f"Then ask: {_stretch_question(brief)}"
        )
    elif any(word in lowered for word in ("stretch", "fast", "challenge")):
        text = (
            f"Stretch the fast team with: {_stretch_question(brief)} "
            f"Listen for: {brief.expected[0]}"
        )
    elif any(word in lowered for word in ("listen", "look for", "watch")):
        text = (
            f"Listen for: {brief.expected[0]} "
            f"Also notice when a teammate builds on another idea. "
            f"Watch for: teams skipping the picture or the reason."
        )
    else:
        moves = "\n".join(
            f"{index}. {move}"
            for index, move in enumerate(brief.facilitator_moves, start=1)
        )
        text = (
            f"Slide goal: {brief.goal}\n{moves}\n"
            f"If a child is stuck: {brief.hints[0]}"
        )
    return AssistantReply(
        text=text,
        suggestions=(
            "Give me a 1-minute plan",
            "What if a child is stuck?",
            "How do I stretch a fast team?",
            "What should I listen for?",
        ),
        hint_level=min(max(hint_level, 0) + 1, len(brief.hints)),
        intent="facilitate",
        audience="facilitator",
        role=brief.role,
        citations=brief.citations,
    )


def suggested_prompts(brief: SlideBrief, *, audience: Audience) -> tuple[str, ...]:
    if audience == "facilitator":
        return (
            "Give me a 1-minute plan",
            "What if a child is stuck?",
            "How do I stretch a fast team?",
            "What should I listen for?",
        )
    prompts = {
        "title": (
            "What are we doing today?",
            "What do we build?",
            "What's first?",
            "Give me a hint",
        ),
        "opener": (
            "What are we doing today?",
            "What do we build?",
            "What's first?",
            "Give me a hint",
        ),
        "recap": ("What did we do last time?", "Give me a hint", "I have an idea!"),
        "build": (
            "What do I do first?",
            "What parts do I need?",
            "How do I check my build?",
        ),
        "activity": (
            "What do I do first?",
            "Give me a hint",
            "What should I look for?",
        ),
        "discussion": (
            "Ask me a question",
            "Give me a hint",
            "I have an idea!",
        ),
        "notebook": (
            "What should I write?",
            "Give me a hint",
            "Can I draw it?",
        ),
        "vocabulary": (
            "What does this word mean?",
            "Give me an example",
            "I have an idea!",
        ),
        "career": (
            "Tell me about this job",
            "What do they study?",
            "I have a question",
        ),
        "share": (
            "How do I share?",
            "Give me a sentence starter",
            "I have an idea!",
        ),
        "cleanup": (
            "What should I clean first?",
            "Give me a job",
            "I have an idea!",
        ),
        "challenge": (
            "What should I change?",
            "Give me a hint",
            "I have an idea!",
        ),
    }.get(
        brief.role,
        (
            "What are we doing today?",
            "Give me a hint",
            "I have an idea!",
        ),
    )
    return tuple(dict.fromkeys((*prompts, "I have an idea!")))


def starter_message(
    brief: SlideBrief,
    *,
    audience: Audience,
    age_mode: AgeMode,
) -> str:
    if audience == "facilitator":
        return (
            f"Facilitator view. {brief.goal} "
            "Pick a prompt below for moves, scaffolds, and stretches."
        )
    if brief.role in {"title", "opener"}:
        return _overview_text(brief, age_mode, greeting=True)
    if age_mode == "sprout":
        return f"Hi! {brief.goal} What would you like to try?"
    return (
        f"Hi! I'm your slide helper. {brief.goal} "
        "Ask me anything, or tap a question below."
    )


def answer_curriculum_question(
    brief: SlideBrief,
    message: str,
    *,
    audience: Audience = "student",
    age_mode: AgeMode = "builder",
    hint_level: int = 0,
    history: tuple[dict[str, str], ...] = (),
) -> AssistantReply:
    """Answer a curriculum question from the grounded slide brief."""
    del history  # The guide is stateless; the client keeps the conversation.
    decision = screen_message(message, audience=audience)
    if not decision.allowed:
        return AssistantReply(
            text=decision.reply or "",
            suggestions=suggested_prompts(brief, audience=audience),
            hint_level=hint_level,
            intent="refusal",
            audience=audience,
            role=brief.role,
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


def public_brief(brief: SlideBrief) -> dict[str, Any]:
    """Return the safe, child-facing part of a slide brief."""
    return {
        "session": brief.session_number,
        "session_title": brief.session_title,
        "slide": brief.slide_number,
        "slide_title": brief.title,
        "role": brief.role,
        "role_label": brief.role_label,
        "goal": brief.goal,
        "expected": list(brief.expected),
        "notebook_pages": list(brief.notebook_pages),
        "build_title": brief.build.title if brief.build is not None else None,
        "vocabulary": [
            {"term": term.term, "definition": term.definition}
            for term in brief.vocabulary
        ],
        "hint_count": len(brief.hints),
    }
