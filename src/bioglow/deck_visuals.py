"""Bind extracted deck images to the activities as canonical slide visuals.

Selection is deterministic: content-role media on the activity's slide, deduped
by image hash, with the largest content image(s) selected. Layout/branding and
tiny icons are excluded. Existing reviewed slide regions are reused. Every new
record is needs_review and the image contents still require visual review.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY_DIR = ROOT / "data" / "ontology"
MANIFEST = ONTOLOGY_DIR / "deck-image-manifest.json"
MEDIA_DIR = ROOT / "data" / "media" / "decks"
OUTPUT = ONTOLOGY_DIR / "deck-visual-records.json"
SCHEMA_VERSION = "1.0"
ARTIFACT_ID = "deck-visual-records"
MIN_SELECTION_BYTES = 10_000
RELATIVE_SELECTION = 0.30

DECK_ONTOLOGY = {
    "slides-1": ONTOLOGY_DIR / "intro-sessions-1-3-v1.3.json",
    "slides-2": ONTOLOGY_DIR / "intro-sessions-1-3-v1.3.json",
    "slides-3": ONTOLOGY_DIR / "intro-sessions-1-3-v1.3.json",
    "slides-4": ONTOLOGY_DIR / "sessions-4-6-7-v1.3.json",
    "slides-5": ONTOLOGY_DIR / "session-5-v1.4.json",
    "slides-6": ONTOLOGY_DIR / "sessions-4-6-7-v1.3.json",
    "slides-7": ONTOLOGY_DIR / "sessions-4-6-7-v1.3.json",
    "slides-8": ONTOLOGY_DIR / "sessions-8-10-v1.3.json",
    "slides-9": ONTOLOGY_DIR / "sessions-8-10-v1.3.json",
    "slides-10": ONTOLOGY_DIR / "sessions-8-10-v1.3.json",
}

SELECTION_RULE = {
    "role": "Only media with role=content is eligible; layout_branding is excluded.",
    "size": (
        "Select content media at or above max(10 KB, 30% of the largest content "
        "image on the slide). If none clears the threshold, fall back to the "
        "largest content image and mark it needs_review."
    ),
    "duplicates": "Deduplicate by output SHA-256; one unit per media file.",
    "existing": "Existing slide region/diagram units are reused before new media units.",
    "review": "Every new unit is needs_review; image contents still need visual review.",
}


@dataclass(frozen=True)
class DeckMedia:
    deck_id: str
    media_name: str
    output_name: str
    output_sha256: str
    role: str
    status: str
    size: int
    slides: tuple[int, ...]
    extension: str

    @property
    def path(self) -> Path:
        return MEDIA_DIR / self.output_name

    @property
    def media_stem(self) -> str:
        match = re.match(r"^[^_]+__([^.]+)", self.output_name)
        return match.group(1) if match else Path(self.output_name).stem


def load_manifest() -> dict[str, list[DeckMedia]]:
    raw = json.loads(MANIFEST.read_text(encoding="utf-8"))
    decks: dict[str, list[DeckMedia]] = {}
    for deck in raw.get("decks", []):
        deck_id = str(deck["deck_id"])
        items: list[DeckMedia] = []
        for media in deck.get("media", []):
            items.append(
                DeckMedia(
                    deck_id=deck_id,
                    media_name=str(media.get("media_name") or ""),
                    output_name=str(media.get("output_name") or ""),
                    output_sha256=str(media.get("output_sha256") or ""),
                    role=str(media.get("role") or ""),
                    status=str(media.get("status") or ""),
                    size=int(media.get("size") or 0),
                    slides=tuple(int(item) for item in media.get("slides") or []),
                    extension=str(media.get("extension") or ""),
                )
            )
        decks[deck_id] = items
    return decks


def _deck_for_session(session_id: str) -> str:
    number = int(session_id.split("-")[-1])
    return f"slides-{number}"


def _slide_unit_id(deck_id: str, slide: int) -> str:
    return f"{deck_id}#s{slide:02d}"


def _existing_visuals(units: dict[str, Any], slide_unit_id: str) -> list[Any]:
    return sorted(
        (
            unit
            for unit in units.values()
            if unit.get("unit_type") in {"region", "diagram"}
            and unit.get("parent_id") == slide_unit_id
            and "#media-" not in unit["unit_id"]
        ),
        key=lambda unit: unit["unit_id"],
    )


def _outcome_id(activity: dict[str, Any]) -> str | None:
    intent = activity.get("pedagogical_intent") or {}
    outcome_ids = intent.get("outcome_ids") or []
    return str(outcome_ids[0]) if outcome_ids else None


def _visual_unit(
    *,
    activity: dict[str, Any],
    deck_id: str,
    slide: int,
    media: DeckMedia,
    slide_text: str,
) -> dict[str, Any]:
    slide_unit_id = _slide_unit_id(deck_id, slide)
    chunk_id = str(activity.get("locator", {}).get("chunk_id") or "")
    activity_title = str(activity.get("title") or activity["unit_id"])
    title = f"Slide {slide} image for {activity_title}"
    surrounding = f"Slide {slide} of {deck_id}."
    if slide_text:
        surrounding += f" Slide text: {slide_text[:240]}"
    explanation = (
        "Selected content-role image for the activity slide. The image contents "
        "still need visual review; this record binds the extracted media to the "
        "activity and slide."
    )
    unit_id = f"{deck_id}#media-{media.media_stem}"
    return {
        "unit_id": unit_id,
        "unit_type": "diagram",
        "source_id": deck_id,
        "parent_id": slide_unit_id,
        "locator": {
            "slide": slide,
            "chunk_id": chunk_id,
            "bbox": [0.0, 0.0, 1.0, 1.0],
            "media_name": media.media_name,
            "output_name": media.output_name,
            "output_sha256": media.output_sha256,
        },
        "bounds": {"x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0},
        "visual_role": "example",
        "visual_message": slide_text[:240] if slide_text else title,
        "what_it_shows": title,
        "diagram_type": "activity_visual",
        "part_ids": [],
        "part_labels": [],
        "parts_unknown_reason": "image_parts_not_reviewed",
        "learning_goal_id": _outcome_id(activity),
        "source_page": slide,
        "crop_path": f"data/media/decks/{media.output_name}",
        "ocr_text": slide_text or None,
        "ocr_quality": "clean",
        "pedagogical_intent": {
            "primary": "demonstrate",
            "secondary": [],
            "what": f"Visual support for {activity_title}.",
            "how": "Show the image with the activity slide.",
            "sequence_role": f"Activity visual on slide {slide}.",
            "learner_action": "Observe and discuss the visual with the team.",
            "outcome_ids": [value for value in [_outcome_id(activity)] if value],
            "no_direct_outcome": _outcome_id(activity) is None,
            "no_direct_outcome_rationale": None,
        },
        "assistant_intents": ["explain", "locate"],
        "facilitation_moves": [],
        "timing": {},
        "review_state": "needs_review",
        "approval_state": "candidate",
        "session_id": activity.get("session_id"),
        "rights_status": "provided",
        "audience": "learner",
        "uses": [
            {
                "use_id": f"{unit_id}-slide-{slide:02d}",
                "source_id": deck_id,
                "locator": {"slide": slide, "chunk_id": chunk_id},
                "surrounding_description": surrounding,
                "explanation": explanation,
                "source_ref": {
                    "source_id": deck_id,
                    "locator": {"slide": slide, "chunk_id": chunk_id},
                    "span": surrounding[:200],
                },
            },
            {
                "use_id": f"{unit_id}-{activity['unit_id']}",
                "source_id": activity["unit_id"],
                "locator": {"slide": slide, "chunk_id": chunk_id},
                "surrounding_description": activity_title,
                "explanation": "Required visual for this activity.",
                "source_ref": {
                    "source_id": activity["unit_id"],
                    "locator": {"slide": slide, "chunk_id": chunk_id},
                    "span": activity_title[:200],
                },
            },
        ],
    }


def _select_media(
    media: list[DeckMedia], slide: int
) -> tuple[list[DeckMedia], str | None]:
    candidates = [
        item
        for item in media
        if slide in item.slides
        and item.role == "content"
        and item.status == "extracted"
        and item.path.is_file()
        and item.output_sha256
    ]
    deduped: dict[str, DeckMedia] = {}
    for item in candidates:
        deduped.setdefault(item.output_sha256, item)
    candidates = sorted(deduped.values(), key=lambda item: (-item.size, item.output_name))
    if not candidates:
        return [], "No extracted content-role image exists on this activity slide."
    largest = candidates[0]
    threshold = max(MIN_SELECTION_BYTES, int(largest.size * RELATIVE_SELECTION))
    selected = [item for item in candidates if item.size >= threshold]
    if not selected:
        selected = [largest]
    return selected, None


def build_deck_visuals() -> dict[str, Any]:
    decks = load_manifest()
    ontology_cache: dict[Path, dict[str, Any]] = {}
    units_cache: dict[Path, dict[str, Any]] = {}
    for path in set(DECK_ONTOLOGY.values()):
        ontology = json.loads(path.read_text(encoding="utf-8"))
        ontology_cache[path] = ontology
        units_cache[path] = {
            unit["unit_id"]: unit for unit in ontology.get("units", [])
        }

    activity_records: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    created_units: set[str] = set()
    reused_units: set[str] = set()

    for path in ontology_cache:
        units = units_cache[path]
        activities = [
            unit
            for unit in units.values()
            if unit.get("unit_type") == "activity" and unit.get("session_id")
        ]
        for activity in activities:
            session_id = str(activity["session_id"])
            deck_id = _deck_for_session(session_id)
            if deck_id not in DECK_ONTOLOGY or DECK_ONTOLOGY[deck_id] != path:
                continue
            slide = (activity.get("locator") or {}).get("slide")
            if not isinstance(slide, int):
                continue
            slide_unit_id = _slide_unit_id(deck_id, slide)
            existing = _existing_visuals(units, slide_unit_id)
            if existing:
                visual_ids = sorted(unit["unit_id"] for unit in existing)
                reused_units.update(visual_ids)
                selection = "existing_region"
            else:
                selectable, reason = _select_media(decks.get(deck_id, []), slide)
                if not selectable:
                    gaps.append(
                        {
                            "activity_id": activity["unit_id"],
                            "session_id": session_id,
                            "deck_id": deck_id,
                            "slide": slide,
                            "reason": reason,
                        }
                    )
                    continue
                slide_text = ""
                slide_unit = units.get(slide_unit_id)
                if slide_unit:
                    slide_text = str(
                        (slide_unit.get("pedagogical_intent") or {}).get("what") or ""
                    )
                visual_ids = []
                for media in selectable:
                    unit = _visual_unit(
                        activity=activity,
                        deck_id=deck_id,
                        slide=slide,
                        media=media,
                        slide_text=slide_text,
                    )
                    existing_unit = units.get(unit["unit_id"])
                    if existing_unit is None or "#media-" in unit["unit_id"]:
                        units[unit["unit_id"]] = unit
                        created_units.add(unit["unit_id"])
                    else:
                        existing_use_ids = {
                            use.get("use_id")
                            for use in existing_unit.get("uses") or []
                        }
                        for use in unit["uses"]:
                            if use.get("use_id") not in existing_use_ids:
                                existing_unit.setdefault("uses", []).append(use)
                    visual_ids.append(unit["unit_id"])
                visual_ids = sorted(dict.fromkeys(visual_ids))
                selection = "media"
            activity["required_visual_ids"] = visual_ids
            activity_records.append(
                {
                    "activity_id": activity["unit_id"],
                    "session_id": session_id,
                    "deck_id": deck_id,
                    "slide": slide,
                    "required_visual_ids": visual_ids,
                    "selection": selection,
                }
            )
    for path, ontology in ontology_cache.items():
        ontology["units"] = sorted(
            units_cache[path].values(), key=lambda item: item["unit_id"]
        )
        path.write_text(
            json.dumps(ontology, indent=2, ensure_ascii=False, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )

    deck_summary: dict[str, dict[str, int]] = defaultdict(
        lambda: {"activities": 0, "visuals": 0, "gaps": 0}
    )
    for record in activity_records:
        deck_summary[record["deck_id"]]["activities"] += 1
        deck_summary[record["deck_id"]]["visuals"] += len(
            record["required_visual_ids"]
        )
    for gap in gaps:
        deck_summary[gap["deck_id"]]["gaps"] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": ARTIFACT_ID,
        "selection_rule": SELECTION_RULE,
        "decks": [
            {"deck_id": deck_id, **counts}
            for deck_id, counts in sorted(deck_summary.items())
        ],
        "activities": sorted(
            activity_records, key=lambda item: item["activity_id"]
        ),
        "gaps": sorted(gaps, key=lambda item: item["activity_id"]),
        "summary": {
            "activities": len(activity_records),
            "with_visuals": sum(
                1 for record in activity_records if record["required_visual_ids"]
            ),
            "visual_units": len(created_units | reused_units),
            "created_units": len(created_units),
            "reused_units": len(reused_units),
            "gaps": len(gaps),
            "rights_approved": 0,
        },
        "boundaries": {
            "rights": "Deck rights remain provided; supplements remain pending.",
            "review": "Every new visual is needs_review; no visual is source-described.",
            "release": "No release or image redistribution is authorized.",
        },
    }


def write_artifact(document: dict[str, Any], path: Path = OUTPUT) -> None:
    Path(path).write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    document = build_deck_visuals()
    write_artifact(document)
    summary = document["summary"]
    print(
        f"wrote {OUTPUT}: {summary['activities']} activities, "
        f"{summary['visual_units']} visual units "
        f"({summary['created_units']} new, {summary['reused_units']} reused), "
        f"{summary['gaps']} gap(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
