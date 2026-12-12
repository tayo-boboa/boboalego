"""Normalized session and build-board data for the web UI.

The source facts stay in ``data/raw`` and ``data/ontology``. This module only
joins them into the fixed-template shapes the browser renders; it never writes
new session content or invents a build identity.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import cache
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

from bioglow.build_lab.blueprint import DESIGN_ID
from bioglow.build_lab.content import part_rows
from bioglow.build_lab.recipe import row_pages, row_quantity
from bioglow.config import REPO_ROOT
from bioglow.part_image_index import resolve_part_image

DATA = REPO_ROOT / "data"
ONTOLOGY = DATA / "ontology"
RAW = DATA / "raw"

_GROUP_ORDER = {"P1": 0, "P2": 1, "P3": 2, "addition": 3, "extra": 4}
_NOTEBOOK_RE = re.compile(
    r"(?:engineering\s+notebook|notebook)[^.\n]{0,80}?page\s+(\d+)"
    r"|page\s+(\d+)\s+of\s+your\s+engineering\s+notebook",
    re.IGNORECASE,
)
_NOTEBOOK_UNIT_RE = re.compile(
    r"(?:notebook-\d+|student-engineering-book)#p(\d+)",
    re.IGNORECASE,
)
_BOOK2_STEP_RE = re.compile(
    r"build-text-2#p(\d+)-step\S*?-([a-z0-9-]+)$",
    re.IGNORECASE,
)

_BOOK2_BUILDS = {
    "black-and-white-flying-creature": (
        "Black and White Flying Creature",
        3,
        6,
    ),
    "colorful-flying-creature": ("Colorful Flying Creature", 6, 9),
    "amphibious-creature": ("Amphibious Creature", 9, 12),
    "lift-research-device": ("Lift Research Device", 13, 16),
    "hub-and-sensor-frame": ("Hub and Sensor Frame", 16, 17),
}

_SESSION_NOTEBOOK_PAGES = {
    1: (8, 9),
    2: (7, 10, 11),
    3: (12, 13),
    4: (14, 15),
    5: (16, 17),
    6: (18, 19),
    7: (20, 21),
    8: (22, 23),
    9: (24, 25),
    10: (26, 27),
}

# Slides that should carry a specific engineering-notebook page even when the
# slide text does not spell out the page number. The notebook page image and
# the child's notepad are shown together.
_SLIDE_NOTEBOOK_PAGES: dict[int, dict[int, tuple[int, ...]]] = {
    1: {2: (7,), 5: (4,), 7: (30,), 8: (9,), 9: (9,), 10: (9,), 12: (5,)},
    2: {
        6: (10,),
        7: (10,),
        8: (10,),
        9: (11,),
        10: (11,),
        11: (11,),
        12: (11,),
    },
    3: {6: (12,), 7: (12,), 9: (13,), 10: (13,)},
    4: {
        5: (14,),
        6: (14,),
        7: (14,),
        8: (15,),
        9: (15,),
        10: (15,),
    },
    5: {5: (16,), 6: (16,), 7: (16,), 9: (17,), 10: (17,)},
    6: {6: (18,), 7: (18,), 9: (19,), 10: (19,)},
    7: {6: (5,), 13: (20,), 14: (21,), 15: (21,)},
    8: {6: (23,), 7: (22,), 8: (22,), 9: (22,)},
    9: {6: (24,), 7: (24,), 8: (25,), 9: (25,), 10: (25,)},
    10: {
        3: (26,),
        4: (26,),
        6: (27,),
        7: (27,),
        8: (26,),
        9: (26,),
        10: (27,),
    },
}

# Slides that should offer the notepad even when no scanned page is needed.
_SLIDE_NOTEPAD: dict[int, set[int]] = {
    2: {12},
    3: {7, 11},
    4: {7, 11},
    5: {11},
    6: {13},
    7: {16},
    8: {10, 11},
    9: {9, 10},
    10: {10},
}

_SESSION_BUILDS = {
    1: (("bioglow-book-1", "guided"),),
    2: (
        ("book2:black-and-white-flying-creature", "guided"),
        ("book2:colorful-flying-creature", "guided"),
        ("book2:amphibious-creature", "guided"),
    ),
    3: (("animal-alarm-session-3", "guided"),),
    4: (("treehouse-camp-session-4", "guided"),),
    5: (("book2:lift-research-device", "guided"),),
    6: (("book2:hub-and-sensor-frame", "guided"),),
    7: (("treehouse-camp-session-4", "reused"),),
    8: (),
    9: (),
    10: (),
}


def _load(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


@cache
def _slide_docs() -> dict[int, dict[str, Any]]:
    docs: dict[int, dict[str, Any]] = {}
    for number in range(1, 11):
        path = RAW / f"slides-{number}" / "slides.json"
        if path.is_file():
            docs[number] = _load(path)
    return docs


@cache
def _ontology() -> tuple[
    dict[str, dict[str, Any]],
    dict[str, list[dict[str, Any]]],
    dict[str, str],
]:
    sessions: dict[str, dict[str, Any]] = {}
    units: dict[str, list[dict[str, Any]]] = defaultdict(list)
    outcomes: dict[str, str] = {}
    files = (
        "intro-sessions-1-3-v1.3.json",
        "sessions-4-6-7-v1.3.json",
        "sessions-8-10-v1.3.json",
        "session-5-v1.4.json",
    )
    for name in files:
        data = _load(ONTOLOGY / name)
        for session in data.get("sessions", []):
            sessions[str(session["session_id"])] = session
        for outcome in data.get("outcomes", []):
            outcomes[str(outcome["outcome_id"])] = str(outcome.get("text") or "")
        for unit in data.get("units", []):
            session_id = unit.get("session_id")
            if session_id:
                units[str(session_id)].append(unit)
    return sessions, units, outcomes


@cache
def _deck_images() -> dict[str, dict[int, list[dict[str, str]]]]:
    data = _load(ONTOLOGY / "deck-image-manifest.json")
    result: dict[str, dict[int, list[dict[str, str]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for deck in data.get("decks", []):
        deck_id = str(deck.get("deck_id") or "")
        for media in deck.get("media", []):
            if media.get("status") != "extracted" or media.get("role") != "content":
                continue
            output = str(media.get("output_name") or "")
            if not output:
                continue
            for slide in media.get("slides", []):
                result[deck_id][int(slide)].append(
                    {
                        "url": f"/media/decks/{output}",
                        "alt": str(media.get("media_name") or "Session image"),
                    }
                )
    return result


_DECK_SLIDES = DATA / "media" / "deck-slides"

ILLUSTRATION_ROOT = (
    REPO_ROOT
    / "web"
    / "public"
    / "media"
    / "illustrations-animation"
)

# Phase-strip GIFs re-exported with the ASSEMBLE tab active. Preferred over the
# originals so the animation always plays under ASSEMBLE instead of cycling
# through PREPARE and VERIFY.
ASSEMBLE_ILLUSTRATION_ROOT = (
    REPO_ROOT
    / "web"
    / "public"
    / "media"
    / "illustrations-animation-assemble"
)

_ILLUSTRATION_FOLDERS = {
    "bioglow-book-1": ("Biglow-book1-aninmation", "page"),
    "animal-alarm-session-3": ("Animal-Alarm-animation", "step"),
    "treehouse-camp-session-4": ("treehouse-animation", "step"),
}


def _illustration_relative_paths(build_id: str, page: int) -> tuple[str, ...]:
    if build_id.startswith("book2:"):
        folder, prefix = "Biglow-book2-animation", "page"
    else:
        folder, prefix = _ILLUSTRATION_FOLDERS.get(
            build_id, (build_id.replace(":", "-"), "step")
        )
    return (
        f"{folder}/{prefix}-{page:02d}.gif",
        f"{folder}/page-{page:02d}.gif",
        f"{folder}/step-{page:02d}.gif",
        f"{build_id.replace(':', '-')}.gif",
    )


def find_illustration(
    build_id: str,
    page: int,
    root: Path = ILLUSTRATION_ROOT,
) -> Path | None:
    """Resolve the per-page GIF animation for a build page.

    When the default illustration root is used, the ASSEMBLE-only export is
    preferred with the original folder as a fallback. An explicit ``root`` keeps
    isolation for tests and callers.
    """
    relative_paths = _illustration_relative_paths(build_id, page)
    roots = (
        (ASSEMBLE_ILLUSTRATION_ROOT, root)
        if root == ILLUSTRATION_ROOT
        else (root,)
    )
    for base in roots:
        for relative in relative_paths:
            candidate = base / relative
            if candidate.is_file():
                return candidate
    return None


def illustration_url(
    build_id: str,
    page: int,
    root: Path = ILLUSTRATION_ROOT,
) -> str | None:
    if find_illustration(build_id, page, root) is None:
        return None
    encoded = quote(build_id, safe="")
    return f"/api/builds/{encoded}/pages/{page}/illustration"




@cache
def _build_index() -> dict[str, dict[str, Any]]:
    data = _load(ONTOLOGY / "build-step-page-index.json")
    return {str(build["build_id"]): build for build in data.get("builds", [])}


@cache
def _registry() -> dict[str, dict[str, Any]]:
    data = _load(ONTOLOGY / "supplement-build-registry.json")
    return {str(build["build_id"]): build for build in data.get("builds", [])}


@cache
def _book2_build_pages() -> dict[str, dict[str, Any]]:
    data = _load(ONTOLOGY / "book2-build-ontology.json")
    pages: dict[str, set[int]] = defaultdict(set)
    for unit in data.get("units", []):
        match = _BOOK2_STEP_RE.match(str(unit.get("unit_id") or ""))
        if match:
            pages[match.group(2)].add(int(match.group(1)))
    result: dict[str, dict[str, Any]] = {}
    for slug, (title, start, end) in _BOOK2_BUILDS.items():
        observed = pages.get(slug, set())
        result[f"book2:{slug}"] = {
            "build_id": f"book2:{slug}",
            "title": title,
            "page_start": min(observed) if observed else start,
            "page_end": max(observed) if observed else end,
            "source": "Book 2 build ontology",
            "kit": "Book 2",
        }
    return result


@cache
def _notebook_pages() -> dict[int, str]:
    data = _load(RAW / "student-engineering-book" / "pages.json")
    pages: dict[int, str] = {}
    for page in data.get("pages", []):
        text = "\n".join(
            str(block.get("text") or "").strip()
            for block in page.get("blocks", [])
            if str(block.get("text") or "").strip()
        )
        pages[int(page["page"])] = text
    return pages


def _session_id(number: int) -> str:
    return f"session-{number}"


def _number_from_id(session_id: str) -> int:
    return int(session_id.rsplit("-", 1)[-1])


def _slide_kind(slide: dict[str, Any], index: int, total: int) -> str:
    title = str(slide.get("title") or "")
    notes = str(slide.get("notes") or "")
    text = f"{title} {notes} {slide.get('text') or ''}".lower()
    if index == 0:
        return "title"
    if index == total - 1 and ("trademark" in text or "copyright" in text):
        return "legal"
    if "clean up" in text or "cleanup" in text:
        return "cleanup"
    if "challenge" in text:
        return "challenge"
    if "share" in title.lower() or notes.lower().startswith("share"):
        return "share"
    if "activity" in notes.lower():
        return "activity"
    if "vocabulary" in text or re.search(r"^[a-z ]+:", title.lower()):
        return "vocabulary"
    if "biologist" in title.lower() or "career" in text:
        return "career"
    if "introduction" in notes.lower() or "objective" in text:
        return "objective"
    if "?" in title:
        return "discussion"
    if "tips" in notes.lower():
        return "coach_note"
    return "activity"


def _notebook_numbers(text: str) -> list[int]:
    found = {
        int(first or second)
        for first, second in _NOTEBOOK_RE.findall(text)
        if first or second
    }
    return sorted(found)


def _activity_units(
    units: list[dict[str, Any]],
) -> tuple[dict[int, dict[str, Any]], list[dict[str, Any]]]:
    by_slide: dict[int, dict[str, Any]] = {}
    activities: list[dict[str, Any]] = []
    for unit in units:
        if unit.get("unit_type") != "activity":
            continue
        locator = unit.get("locator") or {}
        slide = locator.get("slide")
        required_steps = unit.get("required_build_steps") or []
        related_steps = unit.get("related_build_steps") or []
        title = str(unit.get("title") or "").lower()
        build_relevant = bool(required_steps) or any(
            marker in title
            for marker in ("build", "design", "add a", "model")
        )
        activity = {
                "unit_id": unit.get("unit_id"),
                "title": unit.get("title"),
                "tasks": [
                    str(task.get("text") or "")
                    for task in unit.get("tasks", [])
                    if task.get("text")
                ],
                "outcomes": (unit.get("pedagogical_intent") or {}).get(
                    "outcome_ids", []
                ),
                "review_state": unit.get("review_state"),
                "slide": slide,
                "build_relevant": build_relevant,
                "build_step_count": len(required_steps) + len(related_steps),
            }
        if isinstance(slide, int):
            by_slide[slide] = activity
        activities.append(activity)
    return by_slide, activities


def _build_ref(build_id: str, role: str) -> dict[str, Any] | None:
    if build_id.startswith("book2:"):
        book2_build = _book2_build_pages()[build_id]
        return {
            "build_id": build_id,
            "title": book2_build["title"],
            "role": role,
            "kind": "book2",
            "group": None,
            "page_start": book2_build["page_start"],
            "page_end": book2_build["page_end"],
            "page_count": (
                book2_build["page_end"] - book2_build["page_start"] + 1
            ),
        }
    guide_build = _build_index().get(build_id)
    if guide_build is None:
        return None
    pages = guide_build.get("pages", [])
    return {
        "build_id": build_id,
        "title": guide_build.get("title"),
        "role": role,
        "kind": "guide",
        "group": None,
        "page_start": pages[0].get("page") if pages else None,
        "page_end": pages[-1].get("page") if pages else None,
        "page_count": len(pages) or guide_build.get("page_count"),
    }


def _session_builds(number: int) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for build_id, role in _SESSION_BUILDS.get(number, ()):
        ref = _build_ref(build_id, role)
        if ref is not None:
            result.append(ref)
    return result


@cache
def _session_supplements() -> dict[int, tuple[str, ...]]:
    data = _load(ONTOLOGY / "session-supplements.json")
    raw = data.get("sessions", {})
    known = set(_registry()) | set(_book2_build_pages())
    result: dict[int, tuple[str, ...]] = {}
    for number in range(1, 11):
        values = raw.get(str(number))
        if not isinstance(values, list) or len(values) != 4:
            raise ValueError(
                f"session {number} needs four additional fun builds"
            )
        if len(set(values)) != 4:
            raise ValueError(
                f"session {number} additional fun builds must be unique"
            )
        unknown = set(values) - known
        if unknown:
            raise ValueError(
                f"session {number} has unknown fun builds {sorted(unknown)}"
            )
        result[number] = tuple(str(value) for value in values)
    return result


def _session_supplement_builds(number: int) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for build_id in _session_supplements().get(number, ()):
        ref = _build_ref(build_id, "fun")
        if ref is None:
            continue
        registry = _registry().get(build_id, {})
        ref["group"] = registry.get("group")
        result.append(ref)
    return result


def _supplemental_builds(exclude: set[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for build_id, build in _registry().items():
        if build_id in exclude or build_id == "bioglow-book-2-inventory":
            continue
        rows.append(
            {
                "build_id": build_id,
                "title": build.get("title"),
                "role": "supplement",
                "kind": "guide",
                "group": build.get("group"),
                "page_count": build.get("page_count"),
            }
        )
    rows.sort(
        key=lambda item: (
            _GROUP_ORDER.get(str(item.get("group")), 9),
            str(item.get("title") or "").casefold(),
        )
    )
    return rows


def list_sessions() -> list[dict[str, Any]]:
    sessions, _, outcomes = _ontology()
    result: list[dict[str, Any]] = []
    for number in range(1, 11):
        session_id = _session_id(number)
        session = sessions.get(session_id, {})
        slides = _slide_docs().get(number, {}).get("slides", [])
        builds = _session_builds(number)
        result.append(
            {
                "number": number,
                "session_id": session_id,
                "title": session.get("title")
                or (slides[0].get("title") if slides else f"Session {number}"),
                "outcomes": [
                    outcomes.get(outcome_id, outcome_id)
                    for outcome_id in session.get("outcome_ids", [])
                ],
                "slide_count": len(slides),
                "builds": builds,
                "supplement_count": len(
                    _session_supplements().get(number, ())
                ),
            }
        )
    return result


def session_detail(number: int) -> dict[str, Any] | None:
    if not 1 <= number <= 10:
        return None
    sessions, units_by_session, outcomes = _ontology()
    session_id = _session_id(number)
    session = sessions.get(session_id)
    slide_doc = _slide_docs().get(number)
    if session is None or slide_doc is None:
        return None
    units = units_by_session.get(session_id, [])
    activity_by_slide, activities = _activity_units(units)
    images = _deck_images().get(f"slides-{number}", {})
    slides: list[dict[str, Any]] = []
    notebook: set[int] = set(_SESSION_NOTEBOOK_PAGES.get(number, ()))
    raw_slides = slide_doc.get("slides", [])
    for index, raw in enumerate(raw_slides):
        slide_number = int(raw.get("slide") or index + 1)
        text = "\n".join(
            [
                str(raw.get("title") or ""),
                *[str(item) for item in raw.get("bullets", [])],
                str(raw.get("notes") or ""),
            ]
        )
        raw_pages = sorted(
            set(_notebook_numbers(text))
            | set(_SLIDE_NOTEBOOK_PAGES.get(number, {}).get(slide_number, ()))
        )
        notepad = slide_number in _SLIDE_NOTEPAD.get(number, set())
        notebook.update(raw_pages)
        activity = activity_by_slide.get(slide_number)
        kind = _slide_kind(raw, index, len(raw_slides))
        build_relevant = bool(activity and activity.get("build_relevant"))
        if (
            not build_relevant
            and kind == "challenge"
            and _SESSION_BUILDS.get(number)
        ):
            title_text = str(raw.get("title") or "").lower()
            build_relevant = any(
                marker in title_text
                for marker in ("model", "build", "treehouse")
            )
        slides.append(
            {
                "number": slide_number,
                "kind": kind,
                "title": raw.get("title"),
                "bullets": raw.get("bullets", []),
                "notes": raw.get("notes"),
                # Title and legal slides carry branding, not a useful build cue.
                "images": (
                    [] if kind in ("title", "legal") else images.get(slide_number, [])
                ),
                "image_url": (
                    f"/api/sessions/{number}/slides/{slide_number}/image"
                    if (
                        _DECK_SLIDES
                        / f"slides-{number}"
                        / f"slide-{slide_number:02d}.png"
                    ).is_file()
                    else None
                ),
                "notebook_pages": raw_pages,
                "notepad": notepad,
                "activity_id": activity.get("unit_id") if activity else None,
                "build_relevant": build_relevant,
            }
        )
    for unit in units:
        for value in (unit.get("unit_id"), unit.get("source_id")):
            if value:
                notebook.update(
                    int(match) for match in _NOTEBOOK_UNIT_RE.findall(str(value))
                )
    builds = _session_builds(number)
    return {
        "number": number,
        "session_id": session_id,
        "title": session.get("title"),
        "outcomes": [
            outcomes.get(outcome_id, outcome_id)
            for outcome_id in session.get("outcome_ids", [])
        ],
        "slides": slides,
        "activities": activities,
        "builds": builds,
        "supplemental_builds": _session_supplement_builds(number),
        "notebook_pages": sorted(notebook),
    }


def list_builds() -> list[dict[str, Any]]:
    rows = _supplemental_builds(set())
    for build_id, build in _book2_build_pages().items():
        rows.append(
            {
                "build_id": build_id,
                "title": build["title"],
                "role": "book2",
                "kind": "book2",
                "group": None,
                "page_start": build["page_start"],
                "page_end": build["page_end"],
            }
        )
    return rows


def _parts(build_id: str) -> list[dict[str, Any]]:
    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    for row in part_rows(build_id):
        part_id = str(row.get("candidate_design_id") or "")
        if not DESIGN_ID.match(part_id):
            continue
        color = (
            str(row.get("candidate_colour") or "unknown")
            .lower()
            .replace(" ", "_")
        )
        entry = aggregated.setdefault(
            (part_id, color),
            {
                "part_id": part_id,
                "name": str(row.get("candidate_name") or part_id),
                "color": None if color == "unknown" else color,
                "quantity": 0,
                "pages": set(),
                "confidence_band": str(row.get("confidence_band") or "answer"),
            },
        )
        entry["quantity"] += row_quantity(row.get("quantity"))
        entry["pages"].update(row_pages(row.get("page")))
    result: list[dict[str, Any]] = []
    for entry in sorted(aggregated.values(), key=lambda item: item["part_id"]):
        if int(entry["quantity"]) <= 0:
            continue
        image = resolve_part_image(
            entry["part_id"], entry["color"], build_id=build_id
        )
        result.append(
            {
                "part_id": entry["part_id"],
                "name": entry["name"],
                "color": entry["color"],
                "quantity": int(entry["quantity"]),
                "pages": sorted(entry["pages"]),
                "confidence_band": entry["confidence_band"],
                "image_url": (
                    image.image_url if image is not None else None
                ),
            }
        )
    return result


@cache
def _source_names() -> dict[str, str]:
    return {
        build_id: str(build.get("source_pdf") or "")
        for build_id, build in _registry().items()
        if build.get("source_pdf")
    }


def find_source_pdf(build_id: str, source_dir: Path) -> Path | None:
    """Resolve a build's PDF in the configured source tree."""
    name = _source_names().get(build_id)
    if not name:
        if build_id.startswith("book2:"):
            name = _source_names().get("bioglow-book-2-inventory", "")
        if not name:
            return None
    candidate = Path(name)
    if candidate.is_file():
        return candidate
    direct = REPO_ROOT / candidate
    if direct.is_file():
        return direct
    return next(source_dir.rglob(candidate.name), None)


def build_page_file(build_id: str, page: int) -> Path | None:
    """Return the recorded page image, used when a source PDF is unavailable."""
    if build_id.startswith("book2:"):
        candidate = DATA / "media" / "build" / "build-visual-2" / f"page-{page}.png"
        return candidate if candidate.is_file() else None
    build = _build_index().get(build_id)
    if build is None:
        return None
    for item in build.get("pages", []):
        if int(item.get("page") or -1) == page and item.get("image"):
            path = REPO_ROOT / str(item["image"])
            return path if path.is_file() else None
    return None


def build_detail(build_id: str) -> dict[str, Any] | None:
    if build_id.startswith("book2:"):
        build = _book2_build_pages().get(build_id)
        if build is None:
            return None
        encoded = quote(build_id, safe="")
        return {
            "build_id": build_id,
            "title": build["title"],
            "source": build["source"],
            "illustration_url": illustration_url(build_id, build["page_start"]),
            "pages": [
                {
                    "page": page,
                    "title": f"{build['title']} — page {page}",
                    "image_url": (
                        f"/api/builds/{encoded}/pages/{page}/image?dpi=180"
                    ),
                    "fallback_url": (
                        f"/media/build/build-visual-2/page-{page}.png"
                    ),
                    "illustration_url": illustration_url(build_id, page),
                }
                for page in range(build["page_start"], build["page_end"] + 1)
            ],
            "parts": [],
            "parts_note": "The Book 2 pages carry the parts for this model.",
        }
    build = _build_index().get(build_id)
    if build is None:
        return None
    encoded = quote(build_id, safe="")
    pages = [
        {
            "page": page.get("page"),
            "title": page.get("title"),
            "kind": page.get("kind"),
            "image_url": (
                f"/api/builds/{encoded}/pages/{page.get('page')}/image?dpi=180"
                if page.get("image")
                else None
            ),
            "fallback_url": (
                "/" + str(page.get("image", "")).replace("data/media/", "media/")
                if page.get("image")
                else None
            ),
            "illustration_url": (
                illustration_url(build_id, int(page.get("page") or 0))
                if page.get("page")
                else None
            ),
        }
        for page in build.get("pages", [])
    ]
    first_illustration = next(
        (page["illustration_url"] for page in pages if page["illustration_url"]),
        None,
    )
    return {
        "build_id": build_id,
        "title": build.get("title"),
        "source": "Reviewed build guide",
        "illustration_url": first_illustration,
        "pages": pages,
        "steps": build.get("steps", []),
        "parts": _parts(build_id),
        "parts_note": None,
    }


def notebook_page(page: int) -> dict[str, Any] | None:
    text = _notebook_pages().get(page)
    if text is None:
        return None
    first_line = next(
        (line for line in text.splitlines() if line.strip()), f"Page {page}"
    )
    return {
        "page": page,
        "title": first_line[:120],
        "text": text,
        "image_url": f"/api/notebook/{page}/image?dpi=180",
    }
