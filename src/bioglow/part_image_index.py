"""Resolve reviewed design IDs to small part-image URLs.

Part images live under ``data/media`` and are already served by the ``/media``
static mount.  This module only joins the reviewed crosswalk and supplement
manifest to a design/colour pair.  It never invents an image or promotes an
unreviewed candidate.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Literal

from bioglow.config import REPO_ROOT

MEDIA_ROOT = REPO_ROOT / "data" / "media"
CROSSWALK_PATH = REPO_ROOT / "data" / "ontology" / "book2-element-crosswalk.json"
SUPPLEMENT_MANIFEST_PATH = MEDIA_ROOT / "supplement-parts" / "_manifest.json"

ImageMatch = Literal["exact", "colour_family", "design"]

_COLOUR_PREFIXES = frozenset(
    {
        "bright",
        "dark",
        "light",
        "medium",
        "metallic",
        "pearl",
        "flat",
        "satin",
        "trans",
        "transparent",
    }
)
_COLOUR_SYNONYMS = {
    "azure": "blue",
    "bluish": "blue",
    "gray": "grey",
    "lime": "green",
    "violet": "purple",
    "cream": "white",
    "tan": "tan",
}


@dataclass(frozen=True)
class PartImage:
    part_id: str
    color: str
    element_id: str | None
    image_url: str
    source: str
    builds: tuple[str, ...] = ()


def _text(value: object) -> str:
    return " ".join(str(value or "").split())


def _media_url(path: Path) -> str | None:
    try:
        relative = path.resolve().relative_to(MEDIA_ROOT.resolve())
    except ValueError:
        return None
    return "/media/" + relative.as_posix()


def _colour_words(value: str) -> frozenset[str]:
    text = re.sub(r"[_\-]+", " ", value.lower())
    words = [
        _COLOUR_SYNONYMS.get(word, word)
        for word in text.split()
        if word and word not in _COLOUR_PREFIXES
    ]
    return frozenset(words)


def _load_crosswalk() -> list[PartImage]:
    try:
        raw = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    rows: list[PartImage] = []
    for row in raw.get("rows", []):
        if not isinstance(row, dict):
            continue
        design_id = _text(row.get("design_id"))
        colour = _text(row.get("colour"))
        element_id = _text(row.get("element_id"))
        if not design_id or not element_id:
            continue
        path = MEDIA_ROOT / "build" / "parts" / f"{element_id}.png"
        image_url = _media_url(path) if path.is_file() else None
        if image_url is None:
            continue
        rows.append(
            PartImage(
                part_id=design_id,
                color=colour,
                element_id=element_id,
                image_url=image_url,
                source="book2_crosswalk",
            )
        )
    return rows


def _load_supplement() -> list[PartImage]:
    try:
        raw = json.loads(SUPPLEMENT_MANIFEST_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    rows: list[PartImage] = []
    for row in raw.get("images", []):
        if not isinstance(row, dict):
            continue
        design_id = _text(row.get("design_id"))
        colour = _text(row.get("colour"))
        element_id = _text(row.get("element_id"))
        image_path = _text(row.get("image_path"))
        if not design_id or not image_path:
            continue
        path = REPO_ROOT / image_path
        image_url = _media_url(path) if path.is_file() else None
        if image_url is None:
            continue
        builds = row.get("builds")
        rows.append(
            PartImage(
                part_id=design_id,
                color=colour,
                element_id=element_id or None,
                image_url=image_url,
                source="supplement_manifest",
                builds=tuple(
                    _text(build)
                    for build in (builds if isinstance(builds, list) else [])
                    if _text(build)
                ),
            )
        )
    return rows


@cache
def part_image_index() -> tuple[PartImage, ...]:
    rows = [*_load_crosswalk(), *_load_supplement()]
    seen: set[tuple[str, str, str]] = set()
    unique: list[PartImage] = []
    for row in rows:
        key = (row.part_id, row.color.lower(), row.image_url)
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return tuple(unique)


def _by_part() -> dict[str, tuple[PartImage, ...]]:
    rows: dict[str, list[PartImage]] = {}
    for row in part_image_index():
        rows.setdefault(row.part_id, []).append(row)
    return {part_id: tuple(items) for part_id, items in rows.items()}


def resolve_part_image(
    part_id: str | None,
    color: str | None,
    *,
    build_id: str | None = None,
) -> PartImage | None:
    """Return the best reviewed image for a design/colour pair.

    Preference order: exact colour, colour family, any image for the design.
    A build name from the supplement manifest is a tie-breaker.
    """
    if not part_id:
        return None
    candidates = _by_part().get(str(part_id).strip())
    if not candidates:
        return None
    wanted = _colour_words(color or "")
    if build_id:
        named = [
            item
            for item in candidates
            if build_id in item.builds
        ]
        if named:
            candidates = tuple(named)
    if wanted:
        exact = [
            item for item in candidates if _colour_words(item.color) == wanted
        ]
        if exact:
            return exact[0]
        family = [
            item
            for item in candidates
            if _colour_words(item.color) & wanted
        ]
        if family:
            return family[0]
    return candidates[0]
