"""Turn scanned build-book pages into source-located step records.

T-009 consumes the T-008 page JSON (reading-order blocks with PDF-point
bounding boxes) and the rendered page PNG, detects step numbers and Book/Bag
markers, and crops each step region with its adjacent diagram. OCR and page
locators are preserved in a typed record; diagram OCR alone does not invent
part identities or relations, and no vision model is required for ingestion.
"""

from __future__ import annotations

import base64
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from bioglow.config import Settings
from bioglow.ingest.digit_glyphs import digit_templates
from bioglow.ingest.ocr_worker import OCR_PAGE_SCHEMA_VERSION
from bioglow.ingest.pdf import DOC_IDS
from bioglow.ingest.step_records import StepRecord, parse_text_steps, parse_visual_page

CAPTION_PROMPT = (
    "Describe this LEGO building instruction step for a young child. "
    "Say which parts are used (colour, shape, approximate count), where they "
    "go, and what action to take. Only describe what you can see. "
    "Do not invent parts, colours, numbers, or steps."
)

# Step markers are standalone integers 1-99 or circled ①–⑳. Paddle's `number`
# layout blocks are treated as printed page numbers; diagram labels are read
# from word-level spans in image blocks.
STEP_NUMBER_PATTERN = re.compile(r"^(?:step\s*)?(\d{1,2})\.?$", re.IGNORECASE)
BOOK_BAG_PATTERN = re.compile(r"\b(book|bag)\s*(\d+)\b", re.IGNORECASE)

FOOTER_TOP = 0.96
HEADER_BOTTOM = 0.06

_SESSION_MAP_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "ontology"
    / "build-session-map.json"
)


@lru_cache(maxsize=1)
def _load_session_map() -> dict[str, str]:
    """Load the single build-to-session map, or an empty map when absent."""
    if not _SESSION_MAP_PATH.is_file():
        return {}
    data = json.loads(_SESSION_MAP_PATH.read_text(encoding="utf-8"))
    lookup: dict[str, str] = {}
    for key, value in (data.get("steps") or {}).items():
        lookup[key] = str(value["session_id"])
    for key, value in (data.get("planned_steps") or {}).items():
        lookup[key] = str(value["session_id"])
    for key, value in (data.get("visual_steps") or {}).items():
        lookup[key] = str(value)
    return lookup

_CIRCLED = {chr(0x2460 + offset): number for offset, number in enumerate(range(1, 21))}


@dataclass(frozen=True)
class StepRegion:
    step: int | None
    bbox: list[float]
    ocr_text: str
    book: int | None
    bag: int | None


def _step_number(text: str) -> int | None:
    stripped = text.strip()
    if stripped in _CIRCLED:
        return _CIRCLED[stripped]
    match = STEP_NUMBER_PATTERN.match(stripped)
    if not match:
        return None
    number = int(match.group(1))
    return number if 1 <= number <= 99 else None


def _is_step_marker(block: dict[str, Any], width: float, height: float) -> int | None:
    """Return an explicit figure-title/circled step marker, never a page number."""
    text = str(block.get("text", "")).strip()
    number = _step_number(text)
    if number is None:
        return None
    bbox = list(block.get("bbox", [0, 0, 0, 0]))
    _, y0, _, y1 = (float(value) for value in bbox)
    block_type = block.get("type")
    if text in _CIRCLED:
        if HEADER_BOTTOM * height < y1 and y0 < FOOTER_TOP * height:
            return number
        return None
    if block_type == "number":
        # In these books Paddle classifies the printed page number as `number`.
        return None
    if block_type in {"figure_title", "paragraph_title"} or block_type == "text":
        center_x = (float(bbox[0]) + float(bbox[2])) / 2
        top_left_text_marker = (
            block_type == "text" and center_x < width * 0.18
        )
        if (
            y1 < height * 0.90
            and y0 >= HEADER_BOTTOM * height
            and (
                center_x < width * 0.82
                if block_type in {"figure_title", "paragraph_title"}
                else top_left_text_marker
            )
            and y1 - y0 >= max(8.0, height * 0.018)
        ):
            return number
    return None


def _is_content_block(block: dict[str, Any], width: float, height: float) -> bool:
    """Whether a block belongs in a step region (not a header/footer)."""
    if block.get("type") in {"footer", "header"}:
        return False
    bbox = list(block.get("bbox", [0, 0, 0, 0]))
    _, y0, _, y1 = (float(value) for value in bbox)
    if block.get("type") == "number" and y0 >= height * 0.85:
        return False
    return not (y0 >= FOOTER_TOP * height or y1 <= HEADER_BOTTOM * height)


def _union_bbox(blocks: list[dict[str, Any]]) -> list[float]:
    return [
        min(float(block["bbox"][0]) for block in blocks),
        min(float(block["bbox"][1]) for block in blocks),
        max(float(block["bbox"][2]) for block in blocks),
        max(float(block["bbox"][3]) for block in blocks),
    ]


def _join_text(blocks: list[dict[str, Any]]) -> str:
    return "\n".join(
        " ".join(str(block["text"]).split()) for block in blocks if str(block["text"]).strip()
    )


def _book_bag(text: str) -> tuple[int | None, int | None]:
    book: int | None = None
    bag: int | None = None
    for match in BOOK_BAG_PATTERN.finditer(text):
        value = int(match.group(2))
        if match.group(1).lower() == "book" and book is None:
            book = value
        elif match.group(1).lower() == "bag" and bag is None:
            bag = value
    return book, bag


def _span_step_number(
    span: dict[str, Any], page_width: float, page_height: float
) -> int | None:
    """Recognize large standalone step numerals inside diagram image blocks."""
    text = str(span.get("text", "")).strip()
    number = _step_number(text)
    if number is None:
        return None
    bbox = [float(value) for value in span.get("bbox", [0, 0, 0, 0])]
    if len(bbox) < 4:
        return None
    x0, y0, x1, y1 = bbox[:4]
    minimum_height = max(8.0, page_height * 0.028)
    center_x = (x0 + x1) / 2
    if (
        y1 - y0 < minimum_height
        or y1 >= page_height * 0.90
        or center_x >= page_width * 0.82
    ):
        return None
    if float(span.get("confidence", 0.0) or 0.0) < 0.80:
        return None
    return number


def _span_regions(
    blocks: list[dict[str, Any]],
    *,
    width: float,
    height: float,
    book: int | None,
    bag: int | None,
) -> list[StepRegion]:
    """Split image-layout blocks when OCR has word boxes for large step labels."""
    markers_by_block: dict[int, list[tuple[int, int, list[float]]]] = {}
    marker_count = 0
    for block_index, block in enumerate(blocks):
        if block.get("type") != "image":
            continue
        markers: list[tuple[int, int, list[float]]] = []
        for span_index, span in enumerate(block.get("spans", [])):
            number = _span_step_number(span, width, height)
            if number is not None:
                markers.append(
                    (
                        span_index,
                        number,
                        [float(value) for value in span["bbox"]],
                    )
                )
        if markers:
            markers_by_block[block_index] = markers
            marker_count += len(markers)

    if marker_count == 0:
        return []

    regions: list[StepRegion] = []
    for block_index, markers in sorted(markers_by_block.items()):
        block = blocks[block_index]
        block_bbox = [float(value) for value in block.get("bbox", [0, 0, width, height])]
        centers = [
            ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
            for _, _, bbox in markers
        ]
        x_spread = max((center[0] for center in centers), default=0.0) - min(
            (center[0] for center in centers), default=0.0
        )
        y_spread = max((center[1] for center in centers), default=0.0) - min(
            (center[1] for center in centers), default=0.0
        )
        horizontal = len(markers) > 1 and x_spread > y_spread * 1.5
        marker_order = sorted(
            markers,
            key=lambda item: (
                (item[2][0] + item[2][2]) / 2
                if horizontal
                else (item[2][1] + item[2][3]) / 2
            ),
        )
        marker_centers = [
            (bbox[0] + bbox[2]) / 2 if horizontal else (bbox[1] + bbox[3]) / 2
            for _, _, bbox in marker_order
        ]
        lower_bound = block_bbox[0] if horizontal else block_bbox[1]
        upper_bound = block_bbox[2] if horizontal else block_bbox[3]
        boundaries = [lower_bound]
        boundaries.extend(
            (first + second) / 2
            for first, second in zip(marker_centers, marker_centers[1:], strict=False)
        )
        boundaries.append(upper_bound)
        all_marker_indexes = {span_index for span_index, _, _ in markers}
        spans = list(block.get("spans", []))

        for marker_index, (_, step, _) in enumerate(marker_order):
            start = boundaries[marker_index]
            end = boundaries[marker_index + 1]
            if horizontal:
                region_bbox = [start, block_bbox[1], end, block_bbox[3]]
            else:
                region_bbox = [block_bbox[0], start, block_bbox[2], end]
            region_text: list[str] = []
            for index, span in enumerate(spans):
                if index in all_marker_indexes:
                    continue
                bbox = [float(value) for value in span.get("bbox", [0, 0, 0, 0])]
                if len(bbox) < 4:
                    continue
                center_x = (bbox[0] + bbox[2]) / 2
                center_y = (bbox[1] + bbox[3]) / 2
                if (
                    region_bbox[0] <= center_x <= region_bbox[2]
                    and region_bbox[1] <= center_y <= region_bbox[3]
                ):
                    text = " ".join(str(span.get("text", "")).split())
                    if text:
                        region_text.append(text)
            regions.append(
                StepRegion(
                    step=step,
                    bbox=region_bbox,
                    ocr_text="\n".join(region_text),
                    book=book,
                    bag=bag,
                )
            )
    return regions


def _scale_point_box(
    bbox: list[float],
    *,
    width: float,
    height: float,
    width_px: int,
    height_px: int,
) -> tuple[int, int, int, int]:
    x_scale = width_px / width if width else 1.0
    y_scale = height_px / height if height else 1.0
    return (
        round(float(bbox[0]) * x_scale),
        round(float(bbox[1]) * y_scale),
        round(float(bbox[2]) * x_scale),
        round(float(bbox[3]) * y_scale),
    )


def crop_region(
    page_png: Path,
    page: dict[str, Any],
    region: StepRegion,
    out_path: Path,
    *,
    padding: int = 16,
) -> Path:
    """Crop a step region from the rendered page, scaling PDF points to pixels."""
    from PIL import Image

    width_px = int(page["width_px"])
    height_px = int(page["height_px"])
    left, top, right, bottom = _scale_point_box(
        region.bbox,
        width=float(page["width"]),
        height=float(page["height"]),
        width_px=width_px,
        height_px=height_px,
    )
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(width_px, right + padding)
    bottom = min(height_px, bottom + padding)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(page_png) as image:
        image.convert("RGB").crop((left, top, right, bottom)).save(out_path)
    return out_path


def _normalized_glyph(
    image: Any, bbox: tuple[int, int, int, int]
) -> Any | None:
    import numpy as np

    x0, y0, x1, y1 = bbox
    glyph = image.crop((x0, y0, x1 + 1, y1 + 1)).point(
        lambda value: 255 if value < 100 else 0
    )
    bounds = glyph.getbbox()
    if bounds is None:
        return None
    glyph = glyph.crop(bounds)
    return np.array(glyph.resize((40, 60))) > 128


def _classify_digit(glyph: Any) -> tuple[str, float] | None:
    if glyph is None:
        return None
    scores = sorted(
        (
            (float((glyph == template).mean()), digit)
            for digit, template in digit_templates().items()
        ),
        reverse=True,
    )
    if not scores or scores[0][0] < 0.70:
        return None
    score, digit = scores[0]
    return digit, score


def _image_step_markers(
    page: dict[str, Any],
) -> list[tuple[int, list[float]]]:
    """Recover large printed step numerals that layout OCR dropped."""
    import numpy as np
    from PIL import Image

    image_path = page.get("image_path")
    if not isinstance(image_path, str):
        return []
    path = Path(image_path)
    if not path.is_file():
        return []

    image = Image.open(path).convert("L")
    full_width, full_height = image.size
    if full_width == 0 or full_height == 0:
        image.close()
        return []
    scale = 2
    reduced = image.resize(
        (full_width // scale, full_height // scale),
        Image.Resampling.LANCZOS,
    )

    pixels = np.array(reduced)
    reduced_height, reduced_width = pixels.shape
    x_limit = int(reduced_width * 0.75)
    y_limit = int(reduced_height * 0.90)
    mask = pixels[:y_limit, :x_limit] < 100
    visited = np.zeros_like(mask, dtype=bool)
    glyphs: list[tuple[str, float, tuple[int, int, int, int]]] = []

    for y in range(y_limit):
        for x in range(x_limit):
            if not mask[y, x] or visited[y, x]:
                continue
            stack = [(y, x)]
            visited[y, x] = True
            points: list[tuple[int, int]] = []
            while stack:
                current_y, current_x = stack.pop()
                points.append((current_y, current_x))
                for next_y, next_x in (
                    (current_y - 1, current_x),
                    (current_y + 1, current_x),
                    (current_y, current_x - 1),
                    (current_y, current_x + 1),
                ):
                    if (
                        0 <= next_y < y_limit
                        and 0 <= next_x < x_limit
                        and mask[next_y, next_x]
                        and not visited[next_y, next_x]
                    ):
                        visited[next_y, next_x] = True
                        stack.append((next_y, next_x))
            if len(points) < 50:
                continue
            ys = [point[0] for point in points]
            xs = [point[1] for point in points]
            y0, y1 = min(ys), max(ys)
            x0, x1 = min(xs), max(xs)
            height = y1 - y0 + 1
            width = x1 - x0 + 1
            if (
                height < 30
                or height > 55
                or width > 60
                or y0 < reduced_height * 0.05
                or y1 >= reduced_height * 0.93
            ):
                continue
            classified = _classify_digit(
                _normalized_glyph(
                    image,
                    (x0 * scale, y0 * scale, x1 * scale, y1 * scale),
                )
            )
            if classified is None:
                continue
            digit, confidence = classified
            glyphs.append((digit, confidence, (y0, x0, y1, x1)))

    glyphs.sort(key=lambda item: ((item[2][0] + item[2][2]) / 2, item[2][1]))
    groups: list[list[tuple[str, float, tuple[int, int, int, int]]]] = []
    for glyph in glyphs:
        if not groups:
            groups.append([glyph])
            continue
        previous = groups[-1][-1]
        vertical_overlap = min(glyph[2][2], previous[2][2]) - max(
            glyph[2][0], previous[2][0]
        )
        minimum_height = min(
            glyph[2][2] - glyph[2][0], previous[2][2] - previous[2][0]
        )
        same_row = vertical_overlap >= minimum_height * 0.50
        gap = max(0, max(glyph[2][1], previous[2][1]) - min(glyph[2][3], previous[2][3]))
        if same_row and gap <= (glyph[2][2] - glyph[2][0]) * 0.60:
            groups[-1].append(glyph)
        else:
            groups.append([glyph])

    markers: list[tuple[int, list[float]]] = []
    x_scale = float(page.get("width", full_width)) / full_width
    y_scale = float(page.get("height", full_height)) / full_height
    for group in groups:
        if len(group) > 2:
            continue
        group.sort(key=lambda item: item[2][1])
        text = "".join(item[0] for item in group)
        if not text.isdigit():
            continue
        number = int(text)
        if not 1 <= number <= 99:
            continue
        marker_x0 = float(min(item[2][1] for item in group)) * scale * x_scale
        marker_y0 = float(min(item[2][0] for item in group)) * scale * y_scale
        marker_x1 = float(max(item[2][3] for item in group)) * scale * x_scale
        marker_y1 = float(max(item[2][2] for item in group)) * scale * y_scale
        markers.append((number, [marker_x0, marker_y0, marker_x1, marker_y1]))
    image.close()
    return markers


def _image_step_regions(
    markers: list[tuple[int, list[float]]],
    blocks: list[dict[str, Any]],
    *,
    width: float,
    height: float,
    book: int | None,
    bag: int | None,
) -> list[StepRegion]:
    """Build source-shaped regions around image-detected step markers."""
    content_blocks = [
        block for block in blocks if _is_content_block(block, width, height)
    ]
    ordered = sorted(
        markers,
        key=lambda item: ((item[1][0] + item[1][2]) / 2, (item[1][1] + item[1][3]) / 2),
    )
    columns: list[list[tuple[int, list[float]]]] = []
    for marker in ordered:
        center_x = (marker[1][0] + marker[1][2]) / 2
        if (
            columns
            and center_x
            - ((columns[-1][-1][1][0] + columns[-1][-1][1][2]) / 2)
            <= width * 0.18
        ):
            columns[-1].append(marker)
        else:
            columns.append([marker])

    column_centers = [
        sum((marker[1][0] + marker[1][2]) / 2 for marker in column) / len(column)
        for column in columns
    ]
    boundaries = [0.0]
    boundaries.extend(
        (first + second) / 2
        for first, second in zip(column_centers, column_centers[1:], strict=False)
    )
    boundaries.append(width)

    regions: list[StepRegion] = []
    for column_index, column in enumerate(columns):
        column.sort(key=lambda marker: (marker[1][1] + marker[1][3]) / 2)
        y_boundaries = [0.0]
        y_boundaries.extend(
            (first[1][1] + first[1][3] + second[1][1] + second[1][3]) / 4
            for first, second in zip(column, column[1:], strict=False)
        )
        y_boundaries.append(height)
        for marker_index, (step, _marker_bbox) in enumerate(column):
            region_bbox = [
                boundaries[column_index],
                y_boundaries[marker_index],
                boundaries[column_index + 1],
                y_boundaries[marker_index + 1],
            ]
            region_text: list[str] = []
            for block in content_blocks:
                for span in block.get("spans", []):
                    bbox = [float(value) for value in span.get("bbox", [0, 0, 0, 0])]
                    if len(bbox) < 4:
                        continue
                    center_x = (bbox[0] + bbox[2]) / 2
                    center_y = (bbox[1] + bbox[3]) / 2
                    if (
                        region_bbox[0] <= center_x <= region_bbox[2]
                        and region_bbox[1] <= center_y <= region_bbox[3]
                    ):
                        text = " ".join(str(span.get("text", "")).split())
                        if text:
                            region_text.append(text)
            regions.append(
                StepRegion(
                    step=step,
                    bbox=region_bbox,
                    ocr_text="\n".join(region_text),
                    book=book,
                    bag=bag,
                )
            )
    return regions


def detect_steps(page: dict[str, Any]) -> list[StepRegion]:
    """Detect step numbers and Book/Bag markers from one T-008 page record.

    Blocks arrive in reading order. A step region spans from its marker block
    to the block before the next marker (leading blocks before the first
    marker are folded into the first step). With no marker, one page-level
    ``step=None`` region covers the whole page.
    """
    blocks = list(page.get("blocks", []))
    width = float(page.get("width", 0.0))
    height = float(page.get("height", 0.0))

    page_text = " ".join(
        " ".join(str(block.get("text", "")).split()) for block in blocks
    )
    book, bag = _book_bag(page_text)
    image_markers = _image_step_markers(page)
    if image_markers:
        return _image_step_regions(
            image_markers,
            blocks,
            width=width,
            height=height,
            book=book,
            bag=bag,
        )

    marker_indices: list[int] = []
    for index, block in enumerate(blocks):
        if _is_step_marker(block, width, height) is not None:
            marker_indices.append(index)

    content = [block for block in blocks if _is_content_block(block, width, height)]

    if not marker_indices:
        span_regions = _span_regions(
            blocks,
            width=width,
            height=height,
            book=book,
            bag=bag,
        )
        if span_regions:
            return span_regions
        return [
            StepRegion(
                step=None,
                bbox=_union_bbox(content) if content else [0.0, 0.0, width, height],
                ocr_text=_join_text(content),
                book=book,
                bag=bag,
            )
        ]

    regions: list[StepRegion] = []
    for position, marker in enumerate(marker_indices):
        start = 0 if position == 0 else marker
        end = marker_indices[position + 1] if position + 1 < len(marker_indices) else len(blocks)
        region_blocks = [
            block for block in blocks[start:end] if _is_content_block(block, width, height)
        ]
        number = _step_number(str(blocks[marker].get("text", "")))
        regions.append(
            StepRegion(
                step=number,
                bbox=_union_bbox(region_blocks),
                ocr_text=_join_text(region_blocks),
                book=book,
                bag=bag,
            )
        )
    return regions


class VisionCaptioner(Protocol):
    def caption(self, image_path: Path) -> str:
        """Return a one-to-two sentence caption for a step crop."""


def _mime_for(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    return "image/png"


def _image_data_uri(path: Path) -> str:
    mime = _mime_for(path)
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{encoded}"


class OpenAIVisionCaptioner:
    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gpt-4o-mini",
        transport: Any = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._transport = transport

    def caption(self, image_path: Path) -> str:
        import httpx

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": CAPTION_PROMPT},
                        {"type": "image_url", "image_url": {"url": _image_data_uri(image_path)}},
                    ],
                }
            ],
            "temperature": 0,
            "max_tokens": 200,
        }
        with httpx.Client(transport=self._transport) as client:
            response = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
        return str(response.json()["choices"][0]["message"]["content"])


class GeminiVisionCaptioner:
    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gemini-2.0-flash",
        transport: Any = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._transport = transport

    def caption(self, image_path: Path) -> str:
        import httpx

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": CAPTION_PROMPT},
                        {
                            "inline_data": {
                                "mime_type": _mime_for(image_path),
                                "data": base64.b64encode(image_path.read_bytes()).decode(),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 200},
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        with httpx.Client(transport=self._transport) as client:
            response = client.post(url, params={"key": self.api_key}, json=payload)
            response.raise_for_status()
        return str(response.json()["candidates"][0]["content"]["parts"][0]["text"])


class FallbackCaptioner:
    def __init__(self, captioners: list[VisionCaptioner]) -> None:
        self.captioners = captioners

    def caption(self, image_path: Path) -> str:
        last: Exception | None = None
        for captioner in self.captioners:
            try:
                return captioner.caption(image_path)
            except Exception as exc:  # try the next provider on any failure
                last = exc
        raise RuntimeError("all vision captioners failed") from last


def _captioner_for(provider: str, settings: Settings) -> VisionCaptioner | None:
    model = os.environ.get("BIOGLOW_VISION_MODEL")
    if provider == "openai":
        if not settings.openai_api_key:
            return None
        return OpenAIVisionCaptioner(
            settings.openai_api_key, model=model or "gpt-4o-mini"
        )
    if provider == "gemini":
        if not settings.gemini_api_key:
            return None
        return GeminiVisionCaptioner(
            settings.gemini_api_key, model=model or "gemini-2.0-flash"
        )
    return None


def build_captioner(settings: Settings) -> VisionCaptioner:
    """Compose the captioner from ``settings`` (primary provider + fallback)."""
    primary = settings.llm_provider.lower()
    order = [primary] + [provider for provider in ("openai", "gemini") if provider != primary]
    captioners = [
        captioner
        for provider in order
        if (captioner := _captioner_for(provider, settings)) is not None
    ]
    if not captioners:
        raise ValueError(
            "no vision captioner configured: set OPENAI_API_KEY or GEMINI_API_KEY"
        )
    return captioners[0] if len(captioners) == 1 else FallbackCaptioner(captioners)


PLACEHOLDER_CAPTION = "Check the page image with your coach."


def merge_text(ocr_text: str, caption: str) -> str:
    """Merge OCR and vision caption into one chunk text with explicit labels."""
    parts: list[str] = []
    if ocr_text.strip():
        parts.append(f"[OCR]\n{ocr_text.strip()}")
    parts.append(f"[VISION]\n{caption.strip()}")
    return "\n".join(parts)


def _chunk_id(doc_id: str, page: int, step: int | None) -> str:
    if step is None:
        return f"{doc_id}#p{page:03d}"
    return f"{doc_id}#p{page:03d}-step{step:02d}"


def unique_chunk_ids(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the first ID stable and suffix later collisions deterministically."""
    counts: dict[str, int] = {}
    unique: list[dict[str, Any]] = []
    for chunk in chunks:
        base = str(chunk["chunk_id"])
        count = counts.get(base, 0) + 1
        counts[base] = count
        if count > 1:
            chunk = {**chunk, "chunk_id": f"{base}#c{count:02d}"}
        unique.append(chunk)
    return unique


def repair_chunk_ids(chunks_dir: Path) -> int:
    """Repair duplicate chunk IDs in existing JSONL files deterministically."""
    counts: dict[str, int] = {}
    changed = 0
    for path in sorted(Path(chunks_dir).glob("*.jsonl")):
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        updated: list[dict[str, Any]] = []
        file_changed = False
        for row in rows:
            base = str(row["chunk_id"])
            count = counts.get(base, 0) + 1
            counts[base] = count
            if count > 1:
                row = {**row, "chunk_id": f"{base}#c{count:02d}"}
                file_changed = True
                changed += 1
            updated.append(row)
        if file_changed:
            path.write_text(
                "".join(
                    json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                    for row in updated
                ),
                encoding="utf-8",
            )
    return changed


def _title(region: StepRegion, page_number: int) -> str:
    base = f"Step {region.step}" if region.step is not None else f"Page {page_number}"
    labels = [base]
    if region.book is not None:
        labels.append(f"Book {region.book}")
    if region.bag is not None:
        labels.append(f"Bag {region.bag}")
    return " · ".join(labels)


def build_step_chunks(
    page: dict[str, Any],
    regions: list[StepRegion],
    *,
    captions: list[str],
    crop_paths: list[str],
    source_path: str,
    sha256: str,
    session_map: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Build one captioned chunk per step region for a scanned page."""
    from bioglow.ingest.chunk import _chunk

    lookup = session_map if session_map is not None else _load_session_map()
    doc_id = str(page["doc_id"])
    page_number = int(page["page"])
    chunks: list[dict[str, Any]] = []
    for region, caption, crop_path in zip(regions, captions, crop_paths, strict=True):
        chunk_id = _chunk_id(doc_id, page_number, region.step)
        chunks.append(
            _chunk(
                chunk_id=chunk_id,
                doc_id=doc_id,
                source_path=source_path,
                doc_type="pdf_scanned",
                title=_title(region, page_number),
                session=lookup.get(chunk_id),
                session_id=lookup.get(chunk_id),
                page=page_number,
                bbox=region.bbox,
                step=region.step,
                crop_path=crop_path,
                text=merge_text(region.ocr_text, caption),
                sha256=sha256,
            )
        )
    return unique_chunk_ids(chunks)


def build_record_chunks(
    records: list[StepRecord],
    *,
    doc_type: str,
    session_map: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Create retrievable chunks from typed records using deterministic text."""
    from bioglow.ingest.chunk import _chunk

    lookup = session_map if session_map is not None else _load_session_map()
    chunks: list[dict[str, Any]] = []
    for record in records:
        title = f"Step {record.step}" if record.step is not None else f"Page {record.page}"
        if record.sub_build:
            title = f"{record.sub_build} · {title}"
        if record.book is not None:
            title += f" · Book {record.book}"
        if record.bag is not None:
            title += f" · Bag {record.bag}"
        record_text = str(record.to_dict()["text"]).strip() or title
        mapped_session = lookup.get(record.record_id)
        chunk = _chunk(
            chunk_id=record.record_id,
            doc_id=record.doc_id,
            source_path=record.source_path,
            doc_type=doc_type,
            title=title,
            session=mapped_session,
            session_id=mapped_session,
            page=record.page,
            bbox=record.bbox,
            step=record.step,
            crop_path=record.crop_path,
            text=record_text,
            sha256=record.source_hash,
        )
        chunk["build_schema_version"] = record.to_dict()["schema_version"]
        chunks.append(chunk)
    return unique_chunk_ids(chunks)


@dataclass(frozen=True)
class BuildStepSummary:
    doc_id: str
    pages: int
    records: int
    steps: int
    unresolved_records: int
    flagged_pages: list[int]
    chunks_path: Path
    steps_path: Path


def run_text_document(
    document: dict[str, Any],
    *,
    raw_dir: Path,
    chunks_dir: Path,
    source_hash: str,
) -> BuildStepSummary:
    """Write typed step records and retrieval chunks for the text build guide."""
    doc_id = str(document["doc_id"])
    records = parse_text_steps(document, source_hash=source_hash)
    steps_path = raw_dir / doc_id / "steps.json"
    steps_path.parent.mkdir(parents=True, exist_ok=True)
    steps_path.write_text(
        json.dumps(
            [record.to_dict() for record in records],
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunks = build_record_chunks(records, doc_type="pdf")
    chunks_path = chunks_dir / f"{doc_id}.jsonl"
    chunks_path.write_text(
        "".join(
            json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n"
            for chunk in chunks
        ),
        encoding="utf-8",
    )
    unresolved_pages = sorted(
        {record.page for record in records if record.review}
    )
    return BuildStepSummary(
        doc_id=doc_id,
        pages=int(document.get("page_count", 0)),
        records=len(records),
        steps=sum(record.step is not None for record in records),
        unresolved_records=sum(bool(record.review) for record in records),
        flagged_pages=unresolved_pages,
        chunks_path=chunks_path,
        steps_path=steps_path,
    )


def _relative_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _page_number(path: Path) -> int:
    return int(path.stem.rsplit("-", 1)[1])


def run_document(
    doc_id: str,
    *,
    raw_dir: Path,
    media_dir: Path,
    chunks_dir: Path,
    root: Path,
    source_path: str,
    sha256: str,
    padding: int = 16,
    limit: int | None = None,
) -> BuildStepSummary:
    """Convert T-008 page JSONs into typed records and page/crop assets."""
    page_dir = raw_dir / doc_id
    page_files = sorted(page_dir.glob("page-*.json"), key=lambda p: _page_number(p))
    if limit is not None:
        page_files = page_files[:limit]

    build_dir = media_dir / "build" / doc_id
    build_dir.mkdir(parents=True, exist_ok=True)
    chunks_dir.mkdir(parents=True, exist_ok=True)

    all_records: list[StepRecord] = []
    steps = 0
    flagged_pages: list[int] = []

    for page_file in page_files:
        page = json.loads(page_file.read_text(encoding="utf-8"))
        if page.get("schema_version") != OCR_PAGE_SCHEMA_VERSION:
            raise ValueError(
                f"OCR page schema v{OCR_PAGE_SCHEMA_VERSION} required for word-level "
                f"step detection; rerun scripts/ocr.py --all: {page_file}"
            )
        page = {**page, "source_path": source_path}
        page_number = int(page["page"])
        page_png = page_dir / f"page-{page_number}.png"
        page["image_path"] = str(page_png)
        page_media = build_dir / f"page-{page_number}.png"
        page_media.write_bytes(page_png.read_bytes())

        regions = detect_steps(page)
        crop_paths: list[str] = []
        for region in regions:
            if region.step is None:
                crop_file = page_media
            else:
                crop_file = build_dir / f"page-{page_number}-step-{region.step:02d}.png"
                crop_region(page_png, page, region, crop_file, padding=padding)
            crop_paths.append(_relative_posix(crop_file, root))

        steps += sum(1 for region in regions if region.step is not None)
        if page.get("low_confidence"):
            flagged_pages.append(page_number)
        all_records.extend(
            parse_visual_page(page, source_hash=sha256, crop_paths=crop_paths)
        )

    steps_path = page_dir / "steps.json"
    steps_path.write_text(
        json.dumps(
            [record.to_dict() for record in all_records],
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    all_chunks = build_record_chunks(all_records, doc_type="pdf_scanned")
    chunks_path = chunks_dir / f"{doc_id}.jsonl"
    chunks_path.write_text(
        "".join(
            json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n" for chunk in all_chunks
        ),
        encoding="utf-8",
    )

    return BuildStepSummary(
        doc_id=doc_id,
        pages=len(page_files),
        records=len(all_chunks),
        steps=steps,
        unresolved_records=sum(bool(record.review) for record in all_records),
        flagged_pages=flagged_pages,
        chunks_path=chunks_path,
        steps_path=steps_path,
    )


def run_cli(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
) -> int:
    import argparse
    import sys

    from bioglow.ingest.ocr_worker import scanned_documents

    parser = argparse.ArgumentParser(description="Build schema-first step records.")
    parser.add_argument("--doc", default=None, help="comma-separated document IDs")
    parser.add_argument("--all", action="store_true", help="process all build sources")
    parser.add_argument("--limit", type=int, default=None, help="pages per document")
    parser.add_argument("--padding", type=int, default=16, help="crop padding in pixels")
    args = parser.parse_args(argv)

    resolved = settings or Settings.from_env()
    try:
        available = scanned_documents(resolved)
        manifest_path = resolved.data_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: cannot read manifest: {exc}", file=sys.stderr)
        return 2

    raw_dir = resolved.data_dir / "raw"
    text_sources: list[tuple[str, dict[str, Any]]] = []
    for entry in manifest.get("files", []):
        if entry.get("kind") != "pdf":
            continue
        doc_id = DOC_IDS.get(Path(str(entry.get("path", ""))).name)
        if doc_id is not None and doc_id.startswith("build-text-"):
            text_sources.append((doc_id, entry))
    text_sources.sort(key=lambda item: item[0])
    text_ids = {doc_id for doc_id, _ in text_sources}

    if args.doc:
        selected_ids = {item.strip() for item in args.doc.split(",") if item.strip()}
        known = {document.doc_id for document in available} | text_ids
        unknown = selected_ids - known
        if unknown:
            print(f"error: unknown document(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        selected = [document for document in available if document.doc_id in selected_ids]
        selected_text_ids = text_ids & selected_ids
    else:
        selected = available
        selected_text_ids = set(text_ids)

    if not selected and not selected_text_ids:
        print("error: no build documents found", file=sys.stderr)
        return 2

    failures = 0
    for text_doc_id, text_source in text_sources:
        if text_doc_id not in selected_text_ids:
            continue
        try:
            text_pages_path = raw_dir / text_doc_id / "pages.json"
            if not text_pages_path.is_file():
                raise ValueError(
                    f"{text_doc_id} pages.json is missing; extract the PDF first"
                )
            text_document = json.loads(text_pages_path.read_text(encoding="utf-8"))
            text_document["source_path"] = str(text_source["path"])
            summary = run_text_document(
                text_document,
                raw_dir=raw_dir,
                chunks_dir=resolved.data_dir / "chunks",
                source_hash=str(text_source["sha256"]),
            )
            review_pages = ",".join(str(page) for page in summary.flagged_pages) or "none"
            print(
                f"{text_doc_id}: {summary.pages} pages, {summary.records} records, "
                f"{summary.steps} steps, {summary.unresolved_records} records needing review, "
                f"pages needing review: {review_pages}"
            )
        except Exception as exc:  # continue so each selected document is reported
            failures += 1
            print(f"{text_doc_id}: {exc}", file=sys.stderr)

    for document in selected:
        try:
            summary = run_document(
                document.doc_id,
                raw_dir=raw_dir,
                media_dir=resolved.media_dir,
                chunks_dir=resolved.data_dir / "chunks",
                root=resolved.root,
                source_path=document.source_path,
                sha256=document.sha256,
                padding=args.padding,
                limit=args.limit,
            )
            review_pages = ",".join(str(page) for page in summary.flagged_pages) or "none"
            print(
                f"{document.doc_id}: {summary.pages} pages, {summary.records} records, "
                f"{summary.steps} steps, {summary.unresolved_records} records needing review, "
                f"pages needing review: {review_pages}"
            )
        except Exception as exc:  # keep going so every document is reported
            failures += 1
            print(f"{document.doc_id}: {exc}", file=sys.stderr)
    return 1 if failures else 0
