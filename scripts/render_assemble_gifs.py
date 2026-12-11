"""Export a complete served illustration set from the source GIFs.

The source GIFs remain untouched. The exported set lives in
``web/public/media/illustrations-animation-assemble`` and is preferred by the
API.

Phase-strip GIFs show three tabs (PREPARE / ASSEMBLE / VERIFY) directly below a
dark header. The active tab is a solid dark-green pill while the inactive tabs
are light grey. For those GIFs only the frames where the middle ASSEMBLE tab is
active are kept, so the animation always plays under ASSEMBLE instead of cycling
through every phase.

GIFs without a phase strip (small step animations and thumbnails) are copied
unchanged so the exported folder is a complete replacement for the originals.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

from bioglow.config import REPO_ROOT

SOURCE = REPO_ROOT / "web" / "public" / "media" / "illustrations-animation"
TARGET = (
    REPO_ROOT / "web" / "public" / "media" / "illustrations-animation-assemble"
)
FOLDERS = (
    "Biglow-book1-aninmation",
    "Biglow-book2-animation",
    "treehouse-animation",
)
# The tab strip sits just below the header; these fractions of the frame height
# bound the row that contains the three pills.
TAB_BAND = (0.125, 0.215)
# Each tab occupies one of three horizontal slots.
TAB_SLOTS = ((0.02, 0.33), (0.35, 0.65), (0.67, 0.98))
ASSEMBLE_SLOT = 1
# A real active tab covers a large share of its slot; random art does not.
MIN_ACTIVE_SHARE = 0.40


def _dark_green_share(image: Image.Image) -> float:
    pixels = image.convert("RGB").get_flattened_data()
    total = 0
    dark = 0
    for red, green, blue in pixels:
        total += 1
        if green > 80 and red < 90 and blue < 110 and green > red + 30:
            dark += 1
    return dark / total if total else 0.0


def _active_slot(frame: Image.Image) -> int | None:
    width, height = frame.size
    top = int(height * TAB_BAND[0])
    bottom = int(height * TAB_BAND[1])
    band = frame.crop((0, top, width, bottom))
    if band.width < 3 or band.height < 3:
        return None
    band_width = band.width
    shares = []
    for left, right in TAB_SLOTS:
        slot = band.crop(
            (int(band_width * left), 0, int(band_width * right), band.height)
        )
        shares.append(_dark_green_share(slot))
    best = max(range(len(shares)), key=lambda index: shares[index])
    if shares[best] < MIN_ACTIVE_SHARE:
        return None
    return best


def assemble_frames(image: Image.Image) -> tuple[list[Image.Image], list[int]]:
    frames: list[Image.Image] = []
    durations: list[int] = []
    for index in range(getattr(image, "n_frames", 1)):
        image.seek(index)
        frame = image.convert("RGB")
        if _active_slot(frame) != ASSEMBLE_SLOT:
            continue
        frames.append(frame.copy())
        durations.append(int(image.info.get("duration") or 100))
    return frames, durations


def process(path: Path, target_root: Path) -> tuple[str, int, int]:
    """Return (outcome, kept_frames, total_frames).

    ``outcome`` is ``"assembled"`` when ASSEMBLE-only frames were written and
    ``"copied"`` when the GIF has no phase strip and was copied unchanged.
    """
    target = target_root / path.relative_to(SOURCE)
    target.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(path)
    total = getattr(image, "n_frames", 1)
    frames, durations = assemble_frames(image)
    if not frames:
        image.close()
        shutil.copy2(path, target)
        return "copied", total, total
    frames[0].save(
        target,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=False,
    )
    return "assembled", len(frames), total


def main() -> None:
    if TARGET.exists():
        shutil.rmtree(TARGET)
    assembled = 0
    copied = 0
    for folder in FOLDERS:
        for path in sorted((SOURCE / folder).glob("*.gif")):
            outcome, kept, total = process(path, TARGET)
            if outcome == "assembled":
                assembled += 1
                print(f"{path.relative_to(SOURCE)}: {kept}/{total} frames")
            else:
                copied += 1
    print(f"assembled {assembled} GIFs, copied {copied} without a tab strip")


if __name__ == "__main__":
    main()
