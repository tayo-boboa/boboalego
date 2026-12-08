"""Canonical locations for build page images and derived step crops.

Several build sources ship their page images under a source-named directory
(``SPIKE-U4L4``, ``ELR-068``, ``BricQ-Race-Car``) while others use their build
id. Keeping the mapping in one module stops the index builder, the crop builder
and the page renderer from each guessing a directory from the source PDF.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEDIA_ROOT = ROOT / "data" / "media"

# Directory name relative to ``data/media`` for every registered build.
BUILD_MEDIA_DIR: dict[str, str] = {
    "a-maze-ing": "supplement-builds/SPIKE-U4L4",
    "animal-alarm-session-3": "supplement-builds/animal-alarm-session-3",
    "avoid-the-edge": "supplement-builds/SPIKE-U4L5",
    "big-bus": "supplement-builds/SPIKE-U3L6",
    "big-little-helper": "supplement-builds/SPIKE-U5L2",
    "bioglow-book-1": "build/build-visual-1",
    "bioglow-book-2-inventory": "build/build-visual-2",
    "bobsled": "supplement-builds/BricQ-Bobsled",
    "bowling-fun": "supplement-builds/SPIKE-U4L2",
    "cable-car": "supplement-builds/SPIKE-U3L5",
    "car-launcher": "supplement-builds/car-launcher",
    "catapult": "supplement-builds/catapult",
    "classic-carousel": "supplement-builds/SPIKE-U2L2",
    "cooling-fan": "supplement-builds/cooling-fan",
    "crazy-floors": "supplement-builds/crazy-floors",
    "detecting-motion": "supplement-builds/detecting-motion",
    "fast-lane": "supplement-builds/SPIKE-U2L1",
    "flashing-snail": "supplement-builds/flashing-snail",
    "free-throw": "supplement-builds/BricQ-Free-Throw",
    "gears": "supplement-builds/SM-Gears",
    "go-cart": "supplement-builds/go-cart",
    "good-morning-machine": "supplement-builds/SPIKE-U5L1",
    "grabber": "supplement-builds/grabber",
    "gravity-car-derby": "supplement-builds/BricQ-Gravity-Car-Derby",
    "high-stick-hockey": "supplement-builds/SPIKE-U4L3",
    "high-tech-playground": "supplement-builds/ELR-060",
    "hovering-helicopter": "supplement-builds/SPIKE-U3L3",
    "junior-pinball": "supplement-builds/SPIKE-U4L6",
    "levers": "supplement-builds/SM-Levers",
    "literary-randomizer": "supplement-builds/ELR-062",
    "merry-go-round": "supplement-builds/SM-Merry-Go-Round",
    "mini-mini-golf": "supplement-builds/SPIKE-U4L1",
    "perfect-swing": "supplement-builds/SPIKE-U2L3",
    "pulleys": "supplement-builds/SM-Pulleys",
    "race-car": "supplement-builds/BricQ-Race-Car",
    "spinning-ferris-wheel": "supplement-builds/SPIKE-U2L6",
    "trash-monster-machine": "supplement-builds/ELR-064",
    "treehouse-camp-session-4": "supplement-builds/treehouse-camp-session-4",
    "twirling-teacups": "supplement-builds/SPIKE-U2L5",
    "weightlifter": "supplement-builds/ELR-068",
    "wheels-and-axles": "supplement-builds/SM-Wheels-Axles",
    "winning-goal": "supplement-builds/ELR-066",
}

STEP_CROPS_DIR = "supplement-steps"


def media_dir(build_id: str) -> Path:
    return MEDIA_ROOT / BUILD_MEDIA_DIR[build_id]


def page_image_path(build_id: str, page: int) -> Path | None:
    """Return the rendered page image for a build page, or ``None``.

    Page images are named ``page-{n}.png`` by ``render_pages``; older extracts
    zero-pad the number to two or three digits, so all spellings are tried.
    """
    if build_id not in BUILD_MEDIA_DIR:
        return None
    directory = media_dir(build_id)
    for name in (f"page-{page}.png", f"page-{page:02d}.png", f"page-{page:03d}.png"):
        candidate = directory / name
        if candidate.is_file():
            return candidate
    return None


def available_page_numbers(build_id: str) -> set[int]:
    """Every page number that has a rendered ``page-N.png`` image."""
    if build_id not in BUILD_MEDIA_DIR:
        return set()
    directory = media_dir(build_id)
    if not directory.is_dir():
        return set()
    numbers = set()
    for path in directory.glob("page-*.png"):
        match = re.fullmatch(r"page-(\d+)\.png", path.name)
        if match:
            numbers.add(int(match.group(1)))
    return numbers


def crop_path(build_id: str, name: str) -> Path:
    return MEDIA_ROOT / STEP_CROPS_DIR / build_id / name
