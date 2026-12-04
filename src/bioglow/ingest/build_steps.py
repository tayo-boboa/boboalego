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
from pathlib import Path
from typing import Any, Protocol

from bioglow.config import Settings
from bioglow.ingest.step_records import StepRecord, parse_text_steps, parse_visual_page

CAPTION_PROMPT = (
    "Describe this LEGO building instruction step for a young child. "
    "Say which parts are used (colour, shape, approximate count), where they "
    "go, and what action to take. Only describe what you can see. "
    "Do not invent parts, colours, numbers, or steps."
)

# A step number is a standalone integer 1-99 near the left/top margin, or a
# circled number 1-20 (which has no margin requirement in the spec).
STEP_NUMBER_PATTERN = re.compile(r"^(?:step\s*)?(\d{1,2})\.?$", re.IGNORECASE)
BOOK_BAG_PATTERN = re.compile(r"\b(book|bag)\s*(\d+)\b", re.IGNORECASE)

# Paddle's layout model labels step numbers with the "number" type. These
# build books print the step number in the page's lower corner (~0.90 of
# height); page numbers sit lower still in the footer strip (~0.98) and must be
# excluded.
STEP_BAND_TOP = 0.70
FOOTER_TOP = 0.96
HEADER_BOTTOM = 0.06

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
    """Return the step number if ``block`` is a step-number marker, else None.

    Paddle's layout model labels step numbers with the ``number`` type and
    prints them in the page's lower corner; the footer strip holds page numbers
    and must be excluded. Circled numbers (①–⑳) are markers by the spec.
    Standalone plain integers are *not* markers: part-list pages use the same
    shape for part counts ("1×", "2×", a bare "2"), so position alone cannot
    tell them apart from step numbers.
    """
    text = str(block.get("text", "")).strip()
    number = _step_number(text)
    if number is None:
        return None
    bbox = list(block.get("bbox", [0, 0, 0, 0]))
    _, y0, _, y1 = (float(value) for value in bbox)
    if block.get("type") == "number":
        if STEP_BAND_TOP * height <= y0 and y1 <= FOOTER_TOP * height:
            return number
        return None
    if text in _CIRCLED:
        if HEADER_BOTTOM * height < y1 and y0 < FOOTER_TOP * height:
            return number
        return None
    return None


def _is_content_block(block: dict[str, Any], width: float, height: float) -> bool:
    """Whether a block belongs in a step region (not a header/footer)."""
    if block.get("type") in {"footer", "header"}:
        return False
    bbox = list(block.get("bbox", [0, 0, 0, 0]))
    _, y0, _, y1 = (float(value) for value in bbox)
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

    marker_indices: list[int] = []
    for index, block in enumerate(blocks):
        if _is_step_marker(block, width, height) is not None:
            marker_indices.append(index)

    content = [block for block in blocks if _is_content_block(block, width, height)]

    if not marker_indices:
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
) -> list[dict[str, Any]]:
    """Build one captioned chunk per step region for a scanned page."""
    from bioglow.ingest.chunk import _chunk

    doc_id = str(page["doc_id"])
    page_number = int(page["page"])
    chunks: list[dict[str, Any]] = []
    for region, caption, crop_path in zip(regions, captions, crop_paths, strict=True):
        chunks.append(
            _chunk(
                chunk_id=_chunk_id(doc_id, page_number, region.step),
                doc_id=doc_id,
                source_path=source_path,
                doc_type="pdf_scanned",
                title=_title(region, page_number),
                session=None,
                page=page_number,
                bbox=region.bbox,
                step=region.step,
                crop_path=crop_path,
                text=merge_text(region.ocr_text, caption),
                sha256=sha256,
            )
        )
    return chunks


def build_record_chunks(
    records: list[StepRecord], *, doc_type: str
) -> list[dict[str, Any]]:
    """Create retrievable chunks from typed records using deterministic text."""
    from bioglow.ingest.chunk import _chunk

    chunks: list[dict[str, Any]] = []
    for record in records:
        title = f"Step {record.step}" if record.step is not None else f"Page {record.page}"
        if record.book is not None:
            title += f" · Book {record.book}"
        if record.bag is not None:
            title += f" · Bag {record.bag}"
        chunk = _chunk(
            chunk_id=record.record_id,
            doc_id=record.doc_id,
            source_path=record.source_path,
            doc_type=doc_type,
            title=title,
            session=None,
            page=record.page,
            bbox=record.bbox,
            step=record.step,
            crop_path=record.crop_path,
            text=record.to_dict()["text"],
            sha256=record.source_hash,
        )
        chunk["build_schema_version"] = record.to_dict()["schema_version"]
        chunks.append(chunk)
    return chunks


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
        page = {**page, "source_path": source_path}
        page_number = int(page["page"])
        page_png = page_dir / f"page-{page_number}.png"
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
    text_doc_id = "build-text-1"
    text_pages_path = raw_dir / text_doc_id / "pages.json"
    text_source = next(
        (
            entry
            for entry in manifest.get("files", [])
            if entry.get("kind") == "pdf"
            and str(entry.get("path", "")).endswith(
                "biglow-buidling-instrction-Text-1.pdf"
            )
        ),
        None,
    )
    text_available = text_source is not None

    if args.doc:
        selected_ids = {item.strip() for item in args.doc.split(",") if item.strip()}
        known = {document.doc_id for document in available}
        if text_source is not None:
            known.add(text_doc_id)
        unknown = selected_ids - known
        if unknown:
            print(f"error: unknown document(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        selected = [document for document in available if document.doc_id in selected_ids]
        selected_text = text_doc_id in selected_ids
    else:
        selected = available
        selected_text = text_available

    if not selected and not selected_text:
        print("error: no build documents found", file=sys.stderr)
        return 2

    failures = 0
    if selected_text:
        try:
            if text_source is None:
                raise ValueError("build-text-1 is missing from the source manifest")
            text_document = json.loads(text_pages_path.read_text(encoding="utf-8"))
            text_document["source_path"] = str(text_source["path"])
            summary = run_text_document(
                text_document,
                raw_dir=raw_dir,
                chunks_dir=resolved.data_dir / "chunks",
                source_hash=str(text_source["sha256"]),
            )
            print(
                f"{text_doc_id}: {summary.pages} pages, {summary.records} records, "
                f"{summary.steps} steps, {summary.unresolved_records} records needing review"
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
            print(
                f"{document.doc_id}: {summary.pages} pages, {summary.records} records, "
                f"{summary.steps} steps, {summary.unresolved_records} records needing review, "
                f"{len(summary.flagged_pages)} flagged"
            )
        except Exception as exc:  # keep going so every document is reported
            failures += 1
            print(f"{document.doc_id}: {exc}", file=sys.stderr)
    return 1 if failures else 0
