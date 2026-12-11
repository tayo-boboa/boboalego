"""Deterministic session packs for offline use.

A pack is a cached projection of one session for one age mode. It contains a
plan, a derived deck, suggested questions, three ideas, and a vocabulary card.
Nothing in a pack is profile-specific; personalization happens when the pack is
rendered for the active child.

The pack builder is deterministic and never calls a model. That keeps offline
mode useful even when the network is unavailable.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

from bioglow.session_catalog import build_detail, session_detail

ROOT = Path(__file__).resolve().parents[2]
PACKS_DIR = ROOT / "data" / "packs"
MEDIA_ROOT = ROOT / "data" / "media"
LARGE_512_DIR = (
    MEDIA_ROOT / "build" / "parts" / "_large_variants" / "large_512"
)
XL_1024_DIR = (
    MEDIA_ROOT / "build" / "parts" / "_large_variants" / "xl_1024"
)
LARGE_512_BUDGET_BYTES = 40 * 1024 * 1024
XL_1024_BUDGET_BYTES = 110 * 1024 * 1024
PACK_SCHEMA_VERSION = "1.0"
PACK_BUILDER_VERSION = "1"
DEFAULT_MINUTES = 75
PackMode = Literal["sprout", "builder"]
MODES: tuple[PackMode, ...] = ("sprout", "builder")
SESSION_NUMBERS = tuple(range(1, 11))
MAX_STEPS_SPROUT = 3
MAX_STEPS_BUILDER = 4
MAX_DECK_SLIDES = 14
MIN_DECK_SLIDES = 8


def _clean(text: object, limit: int = 220) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def _clean_steps(steps: Sequence[object], limit: int = 220) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for step in steps:
        value = _clean(step, limit)
        key = value.lower()
        if value and key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _dedupe(values: Sequence[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        key = value.lower()
        if value and key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _slides(detail: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [
        slide
        for slide in detail.get("slides") or []
        if isinstance(slide, Mapping)
    ]


def _activities(detail: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [
        activity
        for activity in detail.get("activities") or []
        if isinstance(activity, Mapping)
    ]


def _vocabulary(detail: Mapping[str, Any]) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for slide in _slides(detail):
        if slide.get("kind") != "vocabulary":
            continue
        lines: list[str] = []
        if slide.get("title"):
            lines.append(str(slide["title"]))
        lines.extend(str(item) for item in slide.get("bullets") or [])
        for line in lines:
            term, separator, definition = line.partition(":")
            term = _clean(term, 80)
            definition = _clean(definition, 240)
            if not separator or not term or not definition:
                continue
            key = term.lower()
            if key in seen:
                continue
            seen.add(key)
            result.append({"term": term, "definition": definition})
    return result


def _objective(detail: Mapping[str, Any]) -> str:
    outcomes = [
        _clean(item, 240) for item in detail.get("outcomes") or [] if item
    ]
    if outcomes:
        return " ".join(outcomes[:2])
    for slide in _slides(detail):
        if slide.get("kind") == "objective" and slide.get("title"):
            return _clean(slide["title"], 240)
    return f"Explore {detail.get('title') or 'this session'} with the team."


def _intro_steps(detail: Mapping[str, Any]) -> list[str]:
    steps: list[object] = []
    for slide in _slides(detail):
        kind = str(slide.get("kind") or "")
        if kind not in {"title", "objective", "discussion"}:
            continue
        if slide.get("title"):
            steps.append(slide["title"])
        steps.extend(slide.get("bullets") or [])
        if slide.get("notes"):
            steps.append(slide["notes"])
        if len(steps) >= 6:
            break
    return _clean_steps(steps)[:4] or [
        "Welcome the team and share today's goal.",
        "Look at the session slide together.",
        "Ask one question about what the team already knows.",
    ]


def _share_steps(detail: Mapping[str, Any]) -> list[str]:
    steps: list[object] = []
    for slide in _slides(detail):
        if slide.get("kind") != "share":
            continue
        if slide.get("title"):
            steps.append(slide["title"])
        steps.extend(slide.get("bullets") or [])
        if slide.get("notes"):
            steps.append(slide["notes"])
    return _clean_steps(steps)[:4] or [
        "Share one thing your team built.",
        "Ask one question about another team's model.",
        "Name one thing you would change next time.",
    ]


def _cleanup_steps(detail: Mapping[str, Any]) -> list[str]:
    steps: list[object] = []
    for slide in _slides(detail):
        if slide.get("kind") != "cleanup":
            continue
        if slide.get("title"):
            steps.append(slide["title"])
        steps.extend(slide.get("bullets") or [])
        if slide.get("notes"):
            steps.append(slide["notes"])
    return _clean_steps(steps)[:4] or [
        "Put the LEGO pieces back in the bags.",
        "Leave the mat and tools ready for the next team.",
    ]


def _materials(detail: Mapping[str, Any]) -> list[str]:
    materials: list[str] = []
    for build in detail.get("builds") or []:
        if not isinstance(build, Mapping):
            continue
        title = _clean(build.get("title"), 120)
        start = build.get("page_start")
        end = build.get("page_end")
        if title and start and end:
            materials.append(f"{title} (pages {start}-{end})")
        elif title:
            materials.append(title)
    for build in (detail.get("supplemental_builds") or [])[:2]:
        if not isinstance(build, Mapping):
            continue
        title = _clean(build.get("title"), 120)
        if title:
            materials.append(f"Optional: {title}")
    materials.append("Engineering Notebook")
    materials.append("Explore Mat")
    pages = [str(page) for page in detail.get("notebook_pages") or []]
    if pages:
        materials.append(f"Engineering Notebook pages {', '.join(pages)}")
    return _dedupe(materials)


def _activity_steps(activity: Mapping[str, Any]) -> list[str]:
    tasks = [
        str(task)
        for task in activity.get("tasks") or []
        if str(task or "").strip()
    ]
    if tasks:
        return _clean_steps(tasks)
    title = _clean(activity.get("title"), 220)
    return [title] if title else []


def _is_challenge(activity: Mapping[str, Any]) -> bool:
    return "challenge" in str(activity.get("title") or "").lower()


def _split_minutes(total: int, count: int) -> list[int]:
    if count <= 0:
        return []
    base, remainder = divmod(total, count)
    return [base + (1 if index < remainder else 0) for index in range(count)]


def _timeline(
    detail: Mapping[str, Any], mode: PackMode, minutes: int
) -> list[dict[str, Any]]:
    intro_minutes = max(5, round(minutes * 0.13))
    share_minutes = max(5, round(minutes * 0.13))
    cleanup_minutes = max(5, round(minutes * 0.07))
    activity_minutes = minutes - intro_minutes - share_minutes - cleanup_minutes
    if activity_minutes < 5:
        activity_minutes = 5
        intro_minutes = max(5, minutes - activity_minutes - share_minutes - cleanup_minutes)

    activities = _activities(detail)
    if not activities:
        activities = [
            {
                "title": "Team build",
                "tasks": _intro_steps(detail)[:2],
            }
        ]

    per_activity = _split_minutes(activity_minutes, len(activities))
    phases: list[dict[str, Any]] = [
        {
            "phase": "intro",
            "minutes": intro_minutes,
            "steps": _intro_steps(detail),
            "audio_script": " ".join(_intro_steps(detail)),
        }
    ]
    for index, activity in enumerate(activities):
        steps = _activity_steps(activity)
        phase = "challenge" if _is_challenge(activity) else "activity"
        phases.append(
            {
                "phase": phase,
                "minutes": per_activity[index],
                "steps": steps,
                "audio_script": " ".join(steps),
            }
        )
    phases.append(
        {
            "phase": "share",
            "minutes": share_minutes,
            "steps": _share_steps(detail),
            "audio_script": " ".join(_share_steps(detail)),
        }
    )
    phases.append(
        {
            "phase": "cleanup",
            "minutes": cleanup_minutes,
            "steps": _cleanup_steps(detail),
            "audio_script": " ".join(_cleanup_steps(detail)),
        }
    )
    # Keep the requested duration exact even after rounding.
    difference = minutes - sum(int(phase["minutes"]) for phase in phases)
    if difference:
        phases[-2]["minutes"] = int(phases[-2]["minutes"]) + difference
    return phases


def _differentiation(mode: PackMode) -> dict[str, str]:
    if mode == "sprout":
        return {
            "sprout": "Use short sentences, one action at a time, and point to the picture.",
            "builder": "Read the step together, name the part, and ask why it works.",
        }
    return {
        "sprout": "Offer a picture and one action at a time.",
        "builder": "Read the step, name the part or block, and ask the team to explain it.",
    }


def _citations(detail: Mapping[str, Any]) -> list[str]:
    citations: list[str] = []
    session = detail.get("number")
    if session:
        citations.append(f"session-{session}")
    for slide in _slides(detail):
        number = slide.get("number")
        if number:
            citations.append(f"slides-{session}#s{int(number):02d}")
    for activity in _activities(detail):
        unit_id = activity.get("unit_id")
        if unit_id:
            citations.append(str(unit_id))
    for build in detail.get("builds") or []:
        if isinstance(build, Mapping) and build.get("build_id"):
            citations.append(str(build["build_id"]))
    return _dedupe(citations)


def _activity_groups(
    detail: Mapping[str, Any],
) -> list[tuple[str, list[Mapping[str, Any]]]]:
    activities = _activities(detail)
    if not activities:
        return [("Activity 1", [])]
    if len(activities) <= 3:
        groups = [
            (
                "Challenge" if _is_challenge(activity) else f"Activity {index + 1}",
                [activity],
            )
            for index, activity in enumerate(activities)
        ]
        return groups
    groups = [
        ("Activity 1", [activities[0]]),
        (f"Activities 2-{len(activities) - 1}", activities[1:-1]),
        (
            "Challenge" if _is_challenge(activities[-1]) else f"Activity {len(activities)}",
            [activities[-1]],
        ),
    ]
    return groups


def _deck_steps(
    activities: Sequence[Mapping[str, Any]], mode: PackMode
) -> list[str]:
    limit = MAX_STEPS_SPROUT if mode == "sprout" else MAX_STEPS_BUILDER
    steps: list[object] = []
    for activity in activities:
        steps.extend(_activity_steps(activity))
    return _clean_steps(steps)[:limit]


def _slide(
    kind: str,
    title: str,
    body: Sequence[str],
    *,
    minutes: int | None = None,
    audience: str = "all",
) -> dict[str, Any]:
    return {
        "kind": kind,
        "title": title,
        "body": [item for item in body if item],
        "minutes": minutes,
        "audience": audience,
    }


def _timeline_phase(
    timeline: Sequence[Mapping[str, Any]],
    name: str,
    *,
    minutes: int,
    steps: Sequence[str],
) -> Mapping[str, Any]:
    for phase in timeline:
        if phase.get("phase") == name:
            return phase
    return {"minutes": minutes, "steps": list(steps)}


def _deck(
    detail: Mapping[str, Any],
    mode: PackMode,
    plan: Mapping[str, Any],
    minutes: int,
) -> dict[str, Any]:
    session = int(plan["session"])
    title = str(plan["title"])
    vocab = _vocabulary(detail)
    timeline = [phase for phase in plan["timeline"] if isinstance(phase, Mapping)]
    intro = _timeline_phase(
        timeline, "intro", minutes=10, steps=_intro_steps(detail)
    )
    share = _timeline_phase(
        timeline, "share", minutes=10, steps=_share_steps(detail)
    )
    cleanup = _timeline_phase(
        timeline, "cleanup", minutes=5, steps=_cleanup_steps(detail)
    )
    activity_phases = [
        phase
        for phase in timeline
        if phase.get("phase") in {"activity", "challenge"}
    ]
    groups = _activity_groups(detail)
    slides: list[dict[str, Any]] = [
        _slide(
            "title",
            f"Session {session}: {title}",
            [
                str(plan["objective"]),
                f"{mode.title()} mode · {minutes} minutes",
                "Materials: " + ", ".join(plan["materials"][:4]),
            ],
        ),
        _slide(
            "objective",
            "Today's goal",
            [str(plan["objective"])],
            minutes=5,
        ),
    ]
    if vocab:
        slides.append(
            _slide(
                "vocabulary",
                "Words to know",
                [f"{item['term']}: {item['definition']}" for item in vocab[:3]],
                minutes=5,
            )
        )
    slides.append(
        _slide(
            "materials",
            "Materials",
            [str(item) for item in plan["materials"]],
            minutes=5,
        )
    )
    slides.append(
        _slide(
            "intro",
            "Welcome and warm-up",
            [str(step) for step in intro.get("steps") or []],
            minutes=int(intro.get("minutes") or 10),
        )
    )
    for index, (group_title, group_activities) in enumerate(groups):
        phase = (
            activity_phases[index]
            if index < len(activity_phases)
            else activity_phases[-1] if activity_phases else {}
        )
        kind = "challenge" if group_title == "Challenge" else "activity"
        slides.append(
            _slide(
                kind,
                group_title,
                _deck_steps(group_activities, mode),
                minutes=int(phase.get("minutes") or 10),
            )
        )
    slides.append(
        _slide(
            "share",
            "Share and reflect",
            [str(step) for step in share.get("steps") or []],
            minutes=int(share.get("minutes") or 10),
        )
    )
    slides.append(
        _slide(
            "cleanup",
            "Clean up",
            [str(step) for step in cleanup.get("steps") or []],
            minutes=int(cleanup.get("minutes") or 5),
        )
    )
    citations = plan.get("citations") or []
    slides.append(
        _slide(
            "coach_note",
            "Coach note",
            [
                f"Total: {minutes} minutes",
                "Citations: " + ", ".join(str(item) for item in citations[:6]),
            ],
            audience="coach",
        )
    )
    if len(slides) > MAX_DECK_SLIDES:
        # Drop the materials slide first; it is the least essential repeat.
        slides = [
            slide for slide in slides if slide["kind"] != "materials"
        ][:MAX_DECK_SLIDES]
    if len(slides) < MIN_DECK_SLIDES:
        # Split the longest activity slide until the deck reaches the minimum.
        while len(slides) < MIN_DECK_SLIDES:
            candidates = [
                index
                for index, slide in enumerate(slides)
                if slide["kind"] in {"activity", "challenge"}
                and len(slide["body"]) > 1
            ]
            if not candidates:
                break
            index = max(candidates, key=lambda item: len(slides[item]["body"]))
            slide = slides[index]
            body = slide["body"]
            midpoint = (len(body) + 1) // 2
            slides[index] = {**slide, "body": body[:midpoint]}
            slides.insert(
                index + 1,
                {**slide, "title": f"{slide['title']} (continued)", "body": body[midpoint:]},
            )
    for number, slide in enumerate(slides, start=1):
        slide["number"] = number
    return {
        "deck_id": f"session-{session}-{mode}",
        "session": session,
        "mode": mode,
        "total_minutes": minutes,
        "slides": slides,
    }


def _suggested_questions(
    detail: Mapping[str, Any], vocabulary: Sequence[Mapping[str, str]]
) -> list[str]:
    questions = [
        f"What does {item['term']} mean?" for item in vocabulary[:2]
    ]
    activities = _activities(detail)
    if activities:
        title = _clean(activities[0].get("title"), 120)
        title = title.split(":", 1)[-1].strip() or title
        title = title.rstrip(" .?!")
        questions.append(f"What do we do in {title}?")
    questions.extend(
        [
            "What should we build today?",
            "How does our model help scientists?",
        ]
    )
    return _dedupe(questions)[:4]


def _idea(
    title: str,
    detail: Mapping[str, Any],
    materials: Sequence[str],
    *,
    label: str,
    mode: PackMode,
    citation: str,
) -> dict[str, Any]:
    return {
        "title": _clean(title, 120),
        "concept_tie_in": f"{detail.get('title') or 'This session'}: {_objective(detail)}",
        "materials": list(materials[:6]),
        "steps": [
            "Choose the pieces you need from the team inventory.",
            "Build the idea with your team.",
            "Test it and change one part.",
        ],
        "difficulty": "easy" if mode == "sprout" else "medium",
        "minutes": 20,
        "label": label,
        "citations": [citation, f"session-{detail.get('number')}"],
    }


def _ideas(
    detail: Mapping[str, Any], mode: PackMode, materials: Sequence[str]
) -> list[dict[str, Any]]:
    ideas: list[dict[str, Any]] = []
    for build in detail.get("builds") or []:
        if not isinstance(build, Mapping):
            continue
        title = _clean(build.get("title"), 120)
        if title:
            ideas.append(
                _idea(
                    title,
                    detail,
                    materials,
                    label="guide",
                    mode=mode,
                    citation=str(build.get("build_id") or f"session-{detail.get('number')}"),
                )
            )
    for build in (detail.get("supplemental_builds") or [])[:2]:
        if not isinstance(build, Mapping):
            continue
        title = _clean(build.get("title"), 120)
        if title:
            ideas.append(
                _idea(
                    title,
                    detail,
                    materials,
                    label="extra",
                    mode=mode,
                    citation=str(build.get("build_id") or f"session-{detail.get('number')}"),
                )
            )
    fallbacks = [
        "Add a moving part to your model",
        "Build a sign or label for your model",
        "Build a home for a rainforest animal",
    ]
    for title in fallbacks:
        if len(ideas) >= 3:
            break
        ideas.append(
            _idea(
                title,
                detail,
                materials,
                label="extra",
                mode=mode,
                citation=f"session-{detail.get('number')}",
            )
        )
    return ideas[:3]


def _part_assets(
    detail: Mapping[str, Any], *, include_xl: bool
) -> dict[str, Any]:
    rows: dict[str, dict[str, Any]] = {}
    large_bytes = 0
    xl_bytes = 0
    for build in detail.get("builds") or []:
        if not isinstance(build, Mapping):
            continue
        build_id = str(build.get("build_id") or "")
        if not build_id:
            continue
        info = build_detail(build_id)
        if info is None:
            continue
        for part in info.get("parts") or []:
            if not isinstance(part, Mapping):
                continue
            image_url = str(part.get("image_url") or "")
            filename = Path(image_url).name
            if not filename:
                continue
            large_path = LARGE_512_DIR / filename
            if not large_path.is_file():
                continue
            key = f"{part.get('part_id')}:{part.get('color')}"
            if key in rows:
                continue
            large_bytes += large_path.stat().st_size
            row: dict[str, Any] = {
                "part_id": part.get("part_id"),
                "name": part.get("name"),
                "color": part.get("color"),
                "quantity": part.get("quantity"),
                "large_512": (
                    "/media/build/parts/_large_variants/large_512/"
                    f"{filename}"
                ),
                "xl_1024": None,
            }
            if include_xl:
                xl_path = XL_1024_DIR / filename
                if xl_path.is_file():
                    xl_bytes += xl_path.stat().st_size
                    row["xl_1024"] = (
                        "/media/build/parts/_large_variants/xl_1024/"
                        f"{filename}"
                    )
            rows[key] = row
    total_bytes = large_bytes + xl_bytes
    budget = XL_1024_BUDGET_BYTES if include_xl else LARGE_512_BUDGET_BYTES
    return {
        "image_variant": "xl_1024" if include_xl else "large_512",
        "xl_1024_included": include_xl,
        "large_512_bytes": large_bytes,
        "xl_1024_bytes": xl_bytes,
        "total_bytes": total_bytes,
        "within_budget": total_bytes <= budget,
        "part_images": sorted(
            rows.values(), key=lambda row: str(row.get("part_id") or "")
        ),
    }


def _plan(
    detail: Mapping[str, Any], mode: PackMode, minutes: int
) -> dict[str, Any]:
    return {
        "session": int(detail.get("number") or 0),
        "title": str(detail.get("title") or "Session"),
        "objective": _objective(detail),
        "vocabulary": _vocabulary(detail),
        "materials": _materials(detail),
        "timeline": _timeline(detail, mode, minutes),
        "differentiation": _differentiation(mode),
        "citations": _citations(detail),
    }


def content_version(detail: Mapping[str, Any]) -> str:
    """Stable hash of the session content used by a pack."""
    payload = json.dumps(
        detail, sort_keys=True, ensure_ascii=False, default=str
    )
    return hashlib.sha256(
        f"{PACK_BUILDER_VERSION}:{payload}".encode()
    ).hexdigest()[:16]


def profile_hash(mode: PackMode) -> str:
    """Hash the profile dimensions that are baked into a pack."""
    age_band = "5-7" if mode == "sprout" else "8-12"
    return hashlib.sha256(f"{mode}:{age_band}".encode()).hexdigest()[:12]


def build_pack(
    session: int,
    mode: PackMode,
    *,
    minutes: int = DEFAULT_MINUTES,
    detail: Mapping[str, Any] | None = None,
    generated_at: str | None = None,
    include_xl: bool = False,
) -> dict[str, Any]:
    """Build one deterministic pack without a model call."""
    if mode not in MODES:
        raise ValueError(f"unknown mode: {mode}")
    if not 1 <= session <= 10:
        raise ValueError(f"session out of range: {session}")
    source = detail or session_detail(session)
    if source is None:
        raise ValueError(f"session {session} is not available")
    vocabulary = _vocabulary(source)
    plan = _plan(source, mode, minutes)
    deck = _deck(source, mode, plan, minutes)
    return {
        "schema_version": PACK_SCHEMA_VERSION,
        "pack_id": f"session-{session}-{mode}",
        "session": session,
        "mode": mode,
        "title": plan["title"],
        "content_version": content_version(source),
        "profile_hash": profile_hash(mode),
        "generated_at": generated_at or datetime.now(UTC).isoformat(),
        "plan": plan,
        "deck": deck,
        "suggested_questions": _suggested_questions(source, vocabulary),
        "ideas": _ideas(source, mode, plan["materials"]),
        "vocabulary_card": vocabulary,
        "citations": plan["citations"],
        "assets": _part_assets(source, include_xl=include_xl),
    }


def pack_path(
    session: int, mode: PackMode, directory: Path | None = None
) -> Path:
    return (directory or PACKS_DIR) / f"{session}-{mode}.json"


def write_pack(
    pack: Mapping[str, Any], directory: Path | None = None
) -> Path:
    session = int(pack["session"])
    mode = cast(PackMode, pack["mode"])
    path = pack_path(session, mode, directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(pack, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def load_pack(
    session: int, mode: PackMode, directory: Path | None = None
) -> dict[str, Any] | None:
    path = pack_path(session, mode, directory)
    if not path.is_file():
        return None
    return cast(
        dict[str, Any],
        json.loads(path.read_text(encoding="utf-8")),
    )


def build_all_packs(
    *,
    sessions: Sequence[int] = SESSION_NUMBERS,
    modes: Sequence[PackMode] = MODES,
    directory: Path | None = None,
    minutes: int = DEFAULT_MINUTES,
    include_xl: bool = False,
) -> list[Path]:
    paths: list[Path] = []
    for session in sessions:
        for mode in modes:
            paths.append(
                write_pack(
                    build_pack(
                        session,
                        mode,
                        minutes=minutes,
                        include_xl=include_xl,
                    ),
                    directory,
                )
            )
    return paths


def invalidate_pack(
    session: int, mode: PackMode, directory: Path | None = None
) -> bool:
    path = pack_path(session, mode, directory)
    if path.is_file():
        path.unlink()
        return True
    return False


def invalidate_all(directory: Path | None = None) -> int:
    target = directory or PACKS_DIR
    removed = 0
    for path in target.glob("*.json"):
        path.unlink()
        removed += 1
    return removed


def pack_is_current(
    pack: Mapping[str, Any],
    detail: Mapping[str, Any],
    mode: PackMode,
) -> bool:
    return (
        pack.get("content_version") == content_version(detail)
        and pack.get("profile_hash") == profile_hash(mode)
        and pack.get("mode") == mode
    )


def pack_status(directory: Path | None = None) -> dict[str, Any]:
    target = directory or PACKS_DIR
    expected = [
        pack_path(session, mode, target)
        for session in SESSION_NUMBERS
        for mode in MODES
    ]
    present = [path for path in expected if path.is_file()]
    missing = [
        f"{path.stem}" for path in expected if not path.is_file()
    ]
    return {
        "expected": len(expected),
        "count": len(present),
        "complete": len(present) == len(expected),
        "missing": missing,
    }


def pack_list(directory: Path | None = None) -> list[dict[str, Any]]:
    target = directory or PACKS_DIR
    rows: list[dict[str, Any]] = []
    for path in sorted(target.glob("*.json")):
        try:
            pack = cast(
                dict[str, Any],
                json.loads(path.read_text(encoding="utf-8")),
            )
        except (OSError, json.JSONDecodeError):
            continue
        rows.append(
            {
                "pack_id": pack.get("pack_id"),
                "session": pack.get("session"),
                "mode": pack.get("mode"),
                "title": pack.get("title"),
                "content_version": pack.get("content_version"),
                "generated_at": pack.get("generated_at"),
            }
        )
    return rows


def validate_pack(pack: Mapping[str, Any]) -> list[str]:
    """Return a list of schema and content problems."""
    errors: list[str] = []
    if pack.get("schema_version") != PACK_SCHEMA_VERSION:
        errors.append("schema_version mismatch")
    session = pack.get("session")
    if not isinstance(session, int) or not 1 <= session <= 10:
        errors.append("session must be 1-10")
    mode = pack.get("mode")
    if mode not in MODES:
        errors.append("mode must be sprout or builder")
    plan = pack.get("plan")
    if not isinstance(plan, Mapping):
        return errors + ["plan missing"]
    for key in (
        "session",
        "title",
        "objective",
        "vocabulary",
        "materials",
        "timeline",
        "differentiation",
        "citations",
    ):
        if key not in plan:
            errors.append(f"plan.{key} missing")
    timeline = plan.get("timeline") or []
    if not isinstance(timeline, list) or not timeline:
        errors.append("plan.timeline must be a non-empty list")
    else:
        total = 0
        for phase in timeline:
            if not isinstance(phase, Mapping):
                errors.append("plan.timeline contains a non-object")
                continue
            minutes = phase.get("minutes")
            if not isinstance(minutes, int) or minutes <= 0:
                errors.append("plan.timeline minutes must be positive")
            else:
                total += minutes
            if not isinstance(phase.get("steps"), list) or not phase["steps"]:
                errors.append("plan.timeline steps must be a non-empty list")
        if total != DEFAULT_MINUTES:
            errors.append(f"plan.timeline sums to {total}, expected {DEFAULT_MINUTES}")
    vocabulary = plan.get("vocabulary") or []
    if not isinstance(vocabulary, list):
        errors.append("plan.vocabulary must be a list")
    deck = pack.get("deck")
    if not isinstance(deck, Mapping):
        return errors + ["deck missing"]
    slides = deck.get("slides") or []
    if not isinstance(slides, list):
        return errors + ["deck.slides must be a list"]
    if not MIN_DECK_SLIDES <= len(slides) <= MAX_DECK_SLIDES:
        errors.append(
            f"deck has {len(slides)} slides, expected "
            f"{MIN_DECK_SLIDES}-{MAX_DECK_SLIDES}"
        )
    if slides:
        if slides[0].get("kind") != "title":
            errors.append("deck must start with a title slide")
        if slides[-1].get("kind") != "coach_note":
            errors.append("deck must end with a coach note")
    limit = MAX_STEPS_SPROUT if mode == "sprout" else MAX_STEPS_BUILDER
    for slide in slides:
        if not isinstance(slide, Mapping):
            errors.append("deck contains a non-object slide")
            continue
        if slide.get("kind") in {"activity", "challenge"}:
            body = slide.get("body") or []
            if len(body) > limit:
                errors.append(
                    f"deck {slide.get('kind')} slide has {len(body)} steps, "
                    f"limit {limit}"
                )
        if slide.get("kind") == "vocabulary":
            body = slide.get("body") or []
            if len(body) > 3:
                errors.append("vocabulary slide has more than 3 terms")
    if not pack.get("citations"):
        errors.append("citations missing")
    if not pack.get("suggested_questions"):
        errors.append("suggested_questions missing")
    if len(pack.get("ideas") or []) != 3:
        errors.append("exactly three ideas are required")
    assets = pack.get("assets")
    if not isinstance(assets, Mapping):
        errors.append("assets missing")
    else:
        part_images = assets.get("part_images")
        if not isinstance(part_images, list):
            errors.append("assets.part_images must be a list")
        else:
            for image in part_images:
                if not isinstance(image, Mapping) or not image.get(
                    "large_512"
                ):
                    errors.append("part image is missing large_512")
                    break
        if assets.get("within_budget") is not True:
            errors.append("part image budget exceeded")
    return errors
