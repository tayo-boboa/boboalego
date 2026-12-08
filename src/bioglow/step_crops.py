"""Split a rendered build-instruction page into one image per authored step.

The corpus mixes three page styles:

- single-page white layouts with steps stacked vertically;
- two-page spreads with a central gutter and steps on each page;
- coloured single-page layouts whose "empty" space is not white.

A page can hold several steps, and one step can span pages. The page-to-step
index says how many panels a page should yield; this module splits the image
into that many panels using background-aware recursive XY cuts, then trims each
panel to its content. It is deterministic and never invents content.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

FOOTER_FRAC = 0.90
BORDER_FRAC = 0.015
BACKGROUND_TOLERANCE = 14
EMPTY_THRESHOLD = 0.98
MIN_GAP_FRAC = 0.012
THIN_BRIDGE_FRAC = 0.006
MARK_BOTTOM_FRAC = 0.80
MARK_TOP_FRAC = 0.94
MARK_OUTER_FRAC = 0.12
# Most step layouts start with a pale-blue requirement strip. The strip colour
# is stable across the book sources, so it is a reliable anchor for step bands
# on two-page spreads, where a plain XY-cut can slice through a step.
REQUIREMENT_SWATCH = (177, 214, 243)
STRIP_TOLERANCE = 18
STRIP_ROW_FRAC = 0.05
STRIP_ROW_MAX = 0.65
STRIP_MIN_HEIGHT_FRAC = 0.012


@dataclass(frozen=True)
class Crop:
    image: Image.Image
    bbox: tuple[int, int, int, int]


def _as_array(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("RGB")).astype(int)


def background_color(array: np.ndarray) -> np.ndarray:
    if array.size == 0 or array.shape[0] < 2 or array.shape[1] < 2:
        return np.array([255, 255, 255])
    ring = np.concatenate(
        [
            array[:3].reshape(-1, array.shape[2]),
            array[-3:].reshape(-1, array.shape[2]),
            array[:, :3].reshape(-1, array.shape[2]),
            array[:, -3:].reshape(-1, array.shape[2]),
        ]
    )
    values, counts = np.unique(ring, axis=0, return_counts=True)
    return values[counts.argmax()]


def _background_mask(img: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    array = _as_array(img)
    background = background_color(array)
    empty = np.abs(array - background).max(axis=2) <= BACKGROUND_TOLERANCE
    return array, empty


def strip_corner_marks(img: Image.Image) -> Image.Image:
    """Erase isolated page numbers in the bottom outer corners.

    Printed page numbers sit in the bottom margin, inside the content bounding
    box, so a plain bottom-band crop keeps them. Small ink blobs in an outer
    corner are erased; large model parts that reach the corner are kept.
    """
    array, empty = _background_mask(img)
    ink = ~empty
    height, width = ink.shape
    y0 = int(height * MARK_BOTTOM_FRAC)
    y1 = int(height * MARK_TOP_FRAC)
    outer = int(width * MARK_OUTER_FRAC)
    background = background_color(array)
    changed = array.copy()
    max_area = int(width * height * 0.002)
    max_width = int(width * 0.06)
    max_height = int(height * 0.05)

    for x0, x1 in ((0, outer), (width - outer, width)):
        band = ink[y0:y1, x0:x1]
        visited = np.zeros_like(band, dtype=bool)
        ys_all, xs_all = np.where(band)
        for start_y, start_x in zip(ys_all.tolist(), xs_all.tolist(), strict=False):
            if visited[start_y, start_x]:
                continue
            stack = [(start_y, start_x)]
            visited[start_y, start_x] = True
            component: list[tuple[int, int]] = []
            min_x = max_x = start_x
            min_y = max_y = start_y
            while stack:
                cy, cx = stack.pop()
                component.append((cy, cx))
                if cx < min_x:
                    min_x = cx
                if cx > max_x:
                    max_x = cx
                if cy < min_y:
                    min_y = cy
                if cy > max_y:
                    max_y = cy
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if (
                        0 <= ny < band.shape[0]
                        and 0 <= nx < band.shape[1]
                        and band[ny, nx]
                        and not visited[ny, nx]
                    ):
                        visited[ny, nx] = True
                        stack.append((ny, nx))
            if (
                len(component) <= max_area
                and max_x - min_x + 1 <= max_width
                and max_y - min_y + 1 <= max_height
            ):
                for cy, cx in component:
                    changed[y0 + cy, x0 + cx] = background

    if np.array_equal(changed, array):
        return img
    return Image.fromarray(changed.astype("uint8"), "RGB")


def strip_header_banner(img: Image.Image) -> Image.Image:
    """Remove a solid full-width brand banner across the top of a page.

    Some sources print a teal LEGO Education strip above the build. It is
    uniform and spans the page, unlike a requirement strip (which is narrow)
    or a model (which is multi-coloured), so a run of rows dominated by one
    non-background colour can be erased safely.
    """
    array, empty = _background_mask(img)
    ink = ~empty
    height, width = ink.shape
    limit = int(height * 0.20)
    if limit < 4:
        return img
    row_ink = ink[:limit].mean(axis=1)
    banner = row_ink >= 0.60
    if not banner[: max(2, int(height * 0.01))].any():
        return img
    end = 0
    while end < limit and banner[end]:
        end += 1
    if end < max(6, int(height * 0.02)):
        return img
    background = background_color(array)
    changed = array.copy()
    changed[:end] = background
    return Image.fromarray(changed.astype("uint8"), "RGB")



def content_box(
    img: Image.Image,
    *,
    footer_frac: float = FOOTER_FRAC,
    border_frac: float = BORDER_FRAC,
) -> tuple[int, int, int, int]:
    _, empty = _background_mask(img)
    ink = ~empty
    height, width = ink.shape
    ink[: int(height * border_frac), :] = False
    ink[:, : int(width * border_frac)] = False
    ink[:, int(width * (1 - border_frac)) :] = False
    ink[int(height * footer_frac) :, :] = False
    ys, xs = np.where(ink)
    if len(xs) == 0:
        return (0, 0, width, int(height * footer_frac))
    pad = max(2, int(min(width, height) * 0.004))
    return (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(width, int(xs.max()) + 1 + pad),
        min(height, int(ys.max()) + 1 + pad),
    )


def _runs(mask: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, value in enumerate(mask):
        if value and start is None:
            start = index
        elif not value and start is not None:
            if index - start >= min_len:
                runs.append((start, index))
            start = None
    if start is not None and len(mask) - start >= min_len:
        runs.append((start, len(mask)))
    return runs


def _merge_thin(runs: list[tuple[int, int]], bridge: int) -> list[tuple[int, int]]:
    if not runs:
        return runs
    merged = [list(runs[0])]
    for start, end in runs[1:]:
        if start - merged[-1][1] <= bridge:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def find_gap(img: Image.Image) -> tuple[str, int, int] | None:
    if img.width < 16 or img.height < 16:
        return None
    _, empty = _background_mask(img)
    height, width = empty.shape
    column = empty.mean(axis=0)
    row = empty.mean(axis=1)
    bridge = max(3, int(max(width, height) * THIN_BRIDGE_FRAC))
    vertical = _merge_thin(
        _runs(column >= EMPTY_THRESHOLD, max(6, int(width * MIN_GAP_FRAC))), bridge
    )
    horizontal = _merge_thin(
        _runs(row >= EMPTY_THRESHOLD, max(6, int(height * MIN_GAP_FRAC))), bridge
    )

    candidates: list[tuple[str, tuple[int, int]]] = []
    if vertical:
        candidates.append(("v", max(vertical, key=lambda run: run[1] - run[0])))
    if horizontal:
        candidates.append(("h", max(horizontal, key=lambda run: run[1] - run[0])))
    if not candidates:
        return None

    # A landscape page is often a two-page spread. Its binding gutter sits near
    # the centre and is a full-height empty band, but a page margin can be wider,
    # so "largest empty run" would split off the margin instead. Prefer a wide
    # central vertical band whenever one exists.
    if vertical and width / height >= 1.15:
        central = [
            run
            for run in vertical
            if 0.36 * width <= (run[0] + run[1]) / 2 <= 0.64 * width
            and (run[1] - run[0]) >= 0.02 * width
        ]
        if central:
            start, end = max(central, key=lambda run: run[1] - run[0])
            return "v", start, end

    if len(candidates) == 2:
        vertical_run = next((c for c in candidates if c[0] == "v"), None)
        if vertical_run and width / height >= 1.15:
            centre = (vertical_run[1][0] + vertical_run[1][1]) / 2
            if 0.38 * width <= centre <= 0.62 * width:
                axis, (start, end) = vertical_run
                return axis, start, end

    axis, (start, end) = max(
        candidates,
        key=lambda c: (c[1][1] - c[1][0]) / (width if c[0] == "v" else height),
    )
    return axis, start, end


def natural_leaves(img: Image.Image, depth: int = 0) -> list[Image.Image]:
    if img.width < 24 or img.height < 24:
        return []
    if depth > 8:
        return [trim(img)]
    gap = find_gap(img)
    if gap is None:
        return [trim(img)]
    axis, start, end = gap
    width, height = img.size
    if axis == "v":
        parts = natural_leaves(img.crop((0, 0, start, height)), depth + 1) + natural_leaves(
            img.crop((end, 0, width, height)), depth + 1
        )
    else:
        parts = natural_leaves(img.crop((0, 0, width, start)), depth + 1) + natural_leaves(
            img.crop((0, end, width, height)), depth + 1
        )
    return [part for part in parts if part.width >= 24 and part.height >= 24]


def trim(img: Image.Image, pad: int = 6) -> Image.Image:
    _, empty = _background_mask(img)
    ink = ~empty
    if not ink.any():
        return img
    ys, xs = np.where(ink)
    return img.crop(
        (
            max(0, int(xs.min()) - pad),
            max(0, int(ys.min()) - pad),
            min(img.width, int(xs.max()) + 1 + pad),
            min(img.height, int(ys.max()) + 1 + pad),
        )
    )


def _split(img: Image.Image, n: int, depth: int = 0) -> list[Image.Image]:
    if n <= 0 or img.width < 24 or img.height < 24:
        return []
    if n == 1:
        return [trim(img)]
    gap = find_gap(img)
    if gap is None:
        return [trim(img)]
    axis, start, end = gap
    width, height = img.size
    if axis == "v":
        first, second = img.crop((0, 0, start, height)), img.crop((end, 0, width, height))
    else:
        first, second = img.crop((0, 0, width, start)), img.crop((0, end, width, height))
    area_first = max(1, first.width * first.height)
    area_second = max(1, second.width * second.height)
    capacity_first = len(natural_leaves(first))
    capacity_second = len(natural_leaves(second))
    if capacity_first == 0 and capacity_second == 0:
        return [trim(img)]
    if capacity_first == 0:
        return _split(second, n, depth + 1)
    if capacity_second == 0:
        return _split(first, n, depth + 1)

    raw_first = round(n * area_first / (area_first + area_second))
    n_first = max(1, min(n - 1, raw_first, capacity_first))
    n_second = n - n_first
    if n_second > capacity_second:
        n_second = capacity_second
        n_first = n - n_second
    if n_first > capacity_first:
        n_first = capacity_first
        n_second = n - n_first
    parts = _split(first, n_first, depth + 1) + _split(second, n_second, depth + 1)
    return [part for part in parts if part.width >= 24 and part.height >= 24]


def split_page(img: Image.Image, expected_steps: int) -> list[Image.Image]:
    """Return ``expected_steps`` panels in reading order (best effort)."""
    return [crop.image for crop in split_page_with_boxes(img, expected_steps)]


def _trim_box(item: Crop, pad: int = 6) -> Crop:
    img, box = item.image, item.bbox
    _, empty = _background_mask(img)
    ink = ~empty
    if not ink.any():
        return item
    ys, xs = np.where(ink)
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(img.width, int(xs.max()) + 1 + pad)
    y1 = min(img.height, int(ys.max()) + 1 + pad)
    return Crop(
        image=img.crop((x0, y0, x1, y1)),
        bbox=(box[0] + x0, box[1] + y0, box[0] + x1, box[1] + y1),
    )


def _split_boxes(item: Crop, n: int, depth: int = 0) -> list[Crop]:
    img, box = item.image, item.bbox
    if n <= 0 or img.width < 24 or img.height < 24:
        return []
    if n == 1:
        return [_trim_box(item)]
    gap = find_gap(img)
    if gap is None:
        return [_trim_box(item)]
    axis, start, end = gap
    width, height = img.size
    if axis == "v":
        first = Crop(
            image=img.crop((0, 0, start, height)),
            bbox=(box[0], box[1], box[0] + start, box[3]),
        )
        second = Crop(
            image=img.crop((end, 0, width, height)),
            bbox=(box[0] + end, box[1], box[2], box[3]),
        )
    else:
        first = Crop(
            image=img.crop((0, 0, width, start)),
            bbox=(box[0], box[1], box[2], box[1] + start),
        )
        second = Crop(
            image=img.crop((0, end, width, height)),
            bbox=(box[0], box[1] + end, box[2], box[3]),
        )
    area_first = max(1, first.image.width * first.image.height)
    area_second = max(1, second.image.width * second.image.height)
    capacity_first = len(natural_leaves(first.image))
    capacity_second = len(natural_leaves(second.image))
    if capacity_first == 0 and capacity_second == 0:
        return [_trim_box(item)]
    if capacity_first == 0:
        return _split_boxes(second, n, depth + 1)
    if capacity_second == 0:
        return _split_boxes(first, n, depth + 1)

    raw_first = round(n * area_first / (area_first + area_second))
    n_first = max(1, min(n - 1, raw_first, capacity_first))
    n_second = n - n_first
    if n_second > capacity_second:
        n_second = capacity_second
        n_first = n - n_second
    if n_first > capacity_first:
        n_first = capacity_first
        n_second = n - n_first
    parts = _split_boxes(first, n_first, depth + 1) + _split_boxes(second, n_second, depth + 1)
    return [part for part in parts if part.image.width >= 24 and part.image.height >= 24]


def _find_gutter(img: Image.Image) -> tuple[int, int] | None:
    """Return the central binding gutter of a two-page spread, if any."""
    if img.width / img.height < 1.15:
        return None
    _, empty = _background_mask(img)
    width, height = empty.shape[1], empty.shape[0]
    bridge = max(3, int(max(width, height) * THIN_BRIDGE_FRAC))
    vertical = _merge_thin(
        _runs(empty.mean(axis=0) >= EMPTY_THRESHOLD, max(6, int(width * MIN_GAP_FRAC))),
        bridge,
    )
    central = [
        run
        for run in vertical
        if 0.36 * width <= (run[0] + run[1]) / 2 <= 0.64 * width
        and (run[1] - run[0]) >= 0.02 * width
    ]
    if not central:
        return None
    return max(central, key=lambda run: run[1] - run[0])


def _strip_bands(img: Image.Image) -> list[tuple[int, int]]:
    """Return the pale-blue requirement strips as row bands."""
    array = _as_array(img)
    target = np.array(REQUIREMENT_SWATCH)
    mask = np.abs(array - target).max(axis=2) <= STRIP_TOLERANCE
    rows = mask.mean(axis=1)
    # A page whose whole background is the swatch colour would match every row;
    # a requirement strip covers only part of a half-page width.
    strip_rows = (rows >= STRIP_ROW_FRAC) & (rows <= STRIP_ROW_MAX)
    runs = _runs(strip_rows, max(2, int(img.height * 0.006)))
    return [
        (start, end)
        for start, end in runs
        if end - start >= img.height * STRIP_MIN_HEIGHT_FRAC
    ]


def _band_x_span(
    region: Crop, y0: int, y1: int, strip_x0: int, strip_x1: int
) -> tuple[int, int]:
    """Clip a band to the ink columns around its requirement strip.

    A spread can carry a bleed image from the previous step at the outer page
    edge. It lies beside the current step, not inside it, so keep only the
    column run that overlaps the strip and drop distant runs.
    """
    _, empty = _background_mask(region.image)
    ink = ~empty
    has_ink = ink[y0:y1].any(axis=0)
    width = region.image.width
    bridge = max(4, int(width * 0.05))
    runs = _merge_thin(_runs(has_ink, 1), bridge)
    if not runs:
        return 0, width

    def overlap(run: tuple[int, int]) -> int:
        return max(0, min(run[1], strip_x1 + 1) - max(run[0], strip_x0))

    best = max(runs, key=overlap)
    if overlap(best) == 0:
        return 0, width
    pad = max(4, int(width * 0.01))
    return max(0, best[0] - pad), min(width, best[1] + pad)


def _strip_band_crops(region: Crop, bands: list[tuple[int, int]]) -> list[Crop]:
    """Cut a page half at its requirement strips, one step per band."""
    height = region.image.height
    width = region.image.width
    margin = max(2, int(height * 0.01))
    array = _as_array(region.image)
    swatch = np.abs(array - np.array(REQUIREMENT_SWATCH)).max(axis=2) <= STRIP_TOLERANCE
    crops: list[Crop] = []
    for index, (top, bottom) in enumerate(bands):
        y0 = max(0, top - margin)
        y1 = height if index + 1 >= len(bands) else max(y0 + 1, bands[index + 1][0] - margin)
        strip_cols = np.where(swatch[top:bottom].any(axis=0))[0]
        if len(strip_cols):
            x0, x1 = _band_x_span(region, y0, y1, int(strip_cols.min()), int(strip_cols.max()))
        else:
            x0, x1 = 0, width
        band = Crop(
            image=region.image.crop((x0, y0, x1, y1)),
            bbox=(
                region.bbox[0] + x0,
                region.bbox[1] + y0,
                region.bbox[0] + x1,
                region.bbox[1] + y1,
            ),
        )
        crops.append(_trim_box(band))
    return crops


def _has_content(region: Crop) -> bool:
    _, empty = _background_mask(region.image)
    return float((~empty).mean()) >= 0.01


def _split_spread(
    prepared: Image.Image, box: tuple[int, int, int, int], expected: int
) -> list[Crop] | None:
    """Split a two-page spread into one band per step, using strip anchors.

    A plain XY-cut on a spread can slice a step in half or split off the page
    margin, so when the gutter and the requirement strips are both present the
    strips define the step bands directly. Returns ``None`` when the evidence is
    incomplete, so the caller can fall back to the generic splitter.
    """
    if expected < 2:
        return None
    work = prepared.crop(box)
    gutter = _find_gutter(work)
    if gutter is None:
        return None
    start, end = gutter
    left = Crop(
        image=work.crop((0, 0, start, work.height)),
        bbox=(box[0], box[1], box[0] + start, box[3]),
    )
    right = Crop(
        image=work.crop((end, 0, work.width, work.height)),
        bbox=(box[0] + end, box[1], box[2], box[3]),
    )
    left_bands = _strip_bands(left.image)
    right_bands = _strip_bands(right.image)
    if len(left_bands) + len(right_bands) == expected:
        return _strip_band_crops(left, left_bands) + _strip_band_crops(right, right_bands)
    # A finishing step may show one big cutaway with no requirement strip. When
    # one side carries no strip but does carry content, treat it as one band.
    if len(left_bands) + len(right_bands) == expected - 1:
        if not right_bands and not left_bands:
            return None
        if not right_bands and _has_content(right):
            return _strip_band_crops(left, left_bands) + [_trim_box(right)]
        if not left_bands and _has_content(left):
            return [_trim_box(left)] + _strip_band_crops(right, right_bands)
    return None


def split_page_with_boxes(img: Image.Image, expected_steps: int) -> list[Crop]:
    """Return crops with their bounding boxes in the original page pixels."""
    expected = max(1, expected_steps)
    prepared = strip_header_banner(strip_corner_marks(img))
    box = content_box(prepared)
    spread = _split_spread(prepared, box, expected)
    if spread is not None:
        return spread
    return _split_boxes(Crop(image=prepared.crop(box), bbox=box), expected)

