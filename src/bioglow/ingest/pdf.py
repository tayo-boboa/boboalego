"""Extract page-structured text from the text-layer PDFs.

The scanned build books are handled by the OCR worker (T-008/T-009).
The multimedia-connections PDF is a duplicate alias of the index page and is
skipped so the corpus has one canonical copy.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pymupdf

DOC_IDS = {
    "bioglow-Team-Session-Guide.pdf": "session-guide",
    "bioglow-student-engineering-book.pdf": "student-engineering-book",
    "biglow-buidling-instrction-Text-1.pdf": "build-text-1",
    "bioglow-building-instrction-Text-2.pdf": "build-text-2",
    "scope-sequence-fle-30-hour-option.pdf": "scope-sequence",
    "fll-explore-bioglow-reviewing-flowchart.pdf": "reviewing-flowchart",
    "Supporting-Material-Index-Page.pdf": "index-page",
    "fll-explore-bioglow-multimedia-connections.pdf": "multimedia-connections",
    "biglow-buidling-instrction-visual-1.pdf": "build-visual-1",
    "biglow-buidling-instrction-visual-2.pdf": "build-visual-2",
}

SKIP_REASONS: dict[str, dict[str, Any]] = {
    "fll-explore-bioglow-multimedia-connections.pdf": {
        "reason": "duplicate_alias",
        "canonical_doc_id": "index-page",
    },
    "biglow-buidling-instrction-visual-1.pdf": {
        "reason": "deferred_scanned",
        "tickets": ("T-008", "T-009"),
    },
    "biglow-buidling-instrction-visual-2.pdf": {
        "reason": "deferred_scanned",
        "tickets": ("T-008", "T-009"),
    },
}

HEADING_PATTERN = re.compile(
    r"^(session\s+\d+|activity\s+\d+|build\s+\d+|bag\s+\d+|step\s+\d+|"
    r"challenge|share|clean\s*up|key vocabulary|introduction|career connection|"
    r"explore story|team model|team poster|core values|engineering notebook|"
    r"materials|session planning)\b",
    re.IGNORECASE,
)

BOLD_FLAG = 16


@dataclass(frozen=True)
class TextLine:
    text: str
    bbox: list[float]
    font_size: float
    bold: bool


@dataclass(frozen=True)
class TextBlock:
    block_id: str
    text: str
    bbox: list[float]
    font_size: float
    bold: bool
    is_heading: bool
    is_table: bool
    table_index: int | None
    lines: list[TextLine]


@dataclass(frozen=True)
class PageRecord:
    doc_id: str
    source_path: str
    page: int
    width: float
    height: float
    bbox: list[float]
    blocks: list[TextBlock]
    tables: list[dict[str, Any]]
    removed_repeated: list[str]


def normalize_repeated(text: str) -> str:
    """Normalize page numbers so repeated headers/footers collapse."""
    return re.sub(r"\d+", "#", " ".join(text.split())).lower()


def doc_id_for(path: Path) -> str:
    if path.name in DOC_IDS:
        return DOC_IDS[path.name]
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def should_skip(path: Path) -> bool:
    return path.name in SKIP_REASONS


def _raw_blocks(page: pymupdf.Page) -> list[dict[str, Any]]:
    data = page.get_text("dict")
    blocks: list[dict[str, Any]] = []
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        lines: list[dict[str, Any]] = []
        sizes: list[float] = []
        bold = False
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            text = "".join(span.get("text", "") for span in spans).strip()
            if not text:
                continue
            line_sizes = [float(span.get("size", 0.0)) for span in spans]
            line_bold = any(int(span.get("flags", 0)) & BOLD_FLAG for span in spans)
            sizes.extend(line_sizes)
            bold = bold or line_bold
            lines.append(
                {
                    "text": text,
                    "bbox": [float(value) for value in line.get("bbox", (0, 0, 0, 0))],
                    "font_size": max(line_sizes) if line_sizes else 0.0,
                    "bold": line_bold,
                }
            )
        text = "\n".join(line["text"] for line in lines)
        if not text:
            continue
        blocks.append(
            {
                "text": text,
                "bbox": [float(value) for value in block.get("bbox", (0, 0, 0, 0))],
                "font_size": max(sizes) if sizes else 0.0,
                "bold": bold,
                "lines": lines,
            }
        )
    return blocks


def _repeat_threshold(page_count: int) -> int:
    """More than 60% of pages, but never a single page."""
    return max(2, int(page_count * 0.6) + 1)


def _contains_page_number(text: str, page_number: int) -> bool:
    return re.search(rf"(?<!\d){page_number}(?!\d)", text) is not None


def _repeated_texts(pages: list[list[dict[str, Any]]], heights: list[float]) -> set[str]:
    counts: dict[str, int] = {}
    for blocks, height in zip(pages, heights, strict=True):
        seen: set[str] = set()
        for block in blocks:
            _, y0, _, y1 = block["bbox"]
            if y1 <= height * 0.15 or y0 >= height * 0.85:
                seen.add(normalize_repeated(block["text"]))
        for text in seen:
            counts[text] = counts.get(text, 0) + 1
    threshold = _repeat_threshold(len(pages))
    return {text for text, count in counts.items() if count >= threshold and text}


def _has_page_number_footers(
    pages: list[list[dict[str, Any]]], heights: list[float]
) -> bool:
    """Detect alternating footer templates that carry the current page number."""
    pages_with_footer = 0
    for page_number, (blocks, height) in enumerate(
        zip(pages, heights, strict=True), start=1
    ):
        if any(
            block["bbox"][1] >= height * 0.85
            and _contains_page_number(block["text"], page_number)
            for block in blocks
        ):
            pages_with_footer += 1
    return pages_with_footer >= _repeat_threshold(len(pages))


def _tables(page: pymupdf.Page) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    try:
        finder = page.find_tables()
    except Exception:
        return found
    for table in getattr(finder, "tables", []):
        try:
            rows = table.extract()
        except Exception:
            continue
        found.append({"bbox": [float(value) for value in table.bbox], "rows": rows})
    return found


def _intersection_area(first: list[float], second: list[float]) -> float:
    x0 = max(first[0], second[0])
    y0 = max(first[1], second[1])
    x1 = min(first[2], second[2])
    y1 = min(first[3], second[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def _table_membership(
    block_bbox: list[float], tables: list[dict[str, Any]]
) -> tuple[bool, int | None]:
    block_area = max(0.0, block_bbox[2] - block_bbox[0]) * max(
        0.0, block_bbox[3] - block_bbox[1]
    )
    if block_area <= 0:
        return False, None

    center_x = (block_bbox[0] + block_bbox[2]) / 2
    center_y = (block_bbox[1] + block_bbox[3]) / 2
    best_index: int | None = None
    best_ratio = 0.0
    for index, table in enumerate(tables):
        table_bbox = table["bbox"]
        ratio = _intersection_area(block_bbox, table_bbox) / block_area
        if (
            table_bbox[0] <= center_x <= table_bbox[2]
            and table_bbox[1] <= center_y <= table_bbox[3]
        ):
            ratio = max(ratio, 0.5)
        if ratio > best_ratio:
            best_ratio = ratio
            best_index = index
    if best_ratio >= 0.5:
        return True, best_index
    return False, None


def extract_pdf(path: Path, doc_id: str, source_label: str) -> dict[str, Any]:
    document = pymupdf.open(path)
    raw_pages: list[list[dict[str, Any]]] = []
    heights: list[float] = []
    try:
        for page in document:
            raw_pages.append(_raw_blocks(page))
            heights.append(float(page.rect.height))
        repeated = _repeated_texts(raw_pages, heights)
        page_number_footers = _has_page_number_footers(raw_pages, heights)
        pages: list[PageRecord] = []
        for index, page in enumerate(document, start=1):
            removed: list[str] = []
            blocks: list[TextBlock] = []
            page_blocks = raw_pages[index - 1]
            tables = _tables(page)
            max_size = max((block["font_size"] for block in page_blocks), default=0.0)
            for block_index, block in enumerate(page_blocks):
                text = block["text"]
                _, y0, _, y1 = block["bbox"]
                in_margin = y1 <= page.rect.height * 0.15 or y0 >= page.rect.height * 0.85
                page_number_footer = (
                    page_number_footers
                    and y0 >= page.rect.height * 0.85
                    and _contains_page_number(text, index)
                )
                if in_margin and (
                    normalize_repeated(text) in repeated or page_number_footer
                ):
                    removed.append(text)
                    continue
                is_heading = any(
                    HEADING_PATTERN.match(line["text"])
                    or (
                        len(line["text"]) <= 120
                        and line["font_size"] >= max_size - 1.5
                    )
                    for line in block["lines"]
                )
                is_table, table_index = _table_membership(block["bbox"], tables)
                blocks.append(
                    TextBlock(
                        block_id=f"{doc_id}#p{index:03d}#b{block_index:02d}",
                        text=text,
                        bbox=block["bbox"],
                        font_size=block["font_size"],
                        bold=block["bold"],
                        is_heading=is_heading,
                        is_table=is_table,
                        table_index=table_index,
                        lines=[
                            TextLine(
                                text=line["text"],
                                bbox=line["bbox"],
                                font_size=line["font_size"],
                                bold=line["bold"],
                            )
                            for line in block["lines"]
                        ],
                    )
                )
            pages.append(
                PageRecord(
                    doc_id=doc_id,
                    source_path=source_label,
                    page=index,
                    width=float(page.rect.width),
                    height=float(page.rect.height),
                    bbox=[
                        0.0,
                        0.0,
                        float(page.rect.width),
                        float(page.rect.height),
                    ],
                    blocks=blocks,
                    tables=tables,
                    removed_repeated=removed,
                )
            )
    finally:
        document.close()

    return {
        "doc_id": doc_id,
        "source_path": source_label,
        "page_count": len(pages),
        "extracted_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "pages": [
            {
                **asdict(page),
                "blocks": [asdict(block) for block in page.blocks],
            }
            for page in pages
        ],
    }


def normalized_records(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten page blocks into deterministic, locator-bearing records."""
    records: list[dict[str, Any]] = []
    for page in document["pages"]:
        for block in page["blocks"]:
            records.append(
                {
                    "record_id": block["block_id"],
                    "doc_id": document["doc_id"],
                    "source_path": document["source_path"],
                    "page": page["page"],
                    "page_width": page["width"],
                    "page_height": page["height"],
                    "bbox": block["bbox"],
                    "text": block["text"],
                    "is_heading": block["is_heading"],
                    "is_table": block["is_table"],
                    "table_index": block["table_index"],
                    "font_size": block["font_size"],
                    "bold": block["bold"],
                }
            )
    return records


def _skip_entry(path: Path, source_dir: Path) -> dict[str, Any]:
    details = SKIP_REASONS[path.name]
    entry: dict[str, Any] = {
        "doc_id": doc_id_for(path),
        "source_path": path.relative_to(source_dir).as_posix(),
        "skipped": True,
        "reason": details["reason"],
    }
    if "canonical_doc_id" in details:
        entry["canonical_doc_id"] = details["canonical_doc_id"]
    if "tickets" in details:
        entry["tickets"] = list(details["tickets"])
    return entry


def extract_all(source_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    source_dir = source_dir.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for path in sorted(source_dir.rglob("*.pdf")):
        if should_skip(path):
            skipped.append(_skip_entry(path, source_dir))
            continue
        doc_id = doc_id_for(path)
        source_label = path.relative_to(source_dir).as_posix()
        record = extract_pdf(path, doc_id, source_label)
        destination = out_dir / doc_id / "pages.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        records = normalized_records(record)
        records_destination = out_dir / doc_id / "records.jsonl"
        records_destination.write_text(
            "".join(
                json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
                for item in records
            ),
            encoding="utf-8",
        )
        summaries.append(
            {
                "doc_id": doc_id,
                "pages": record["page_count"],
                "blocks": len(records),
                "records": len(records),
                "headings": sum(
                    1
                    for page in record["pages"]
                    for block in page["blocks"]
                    if block["is_heading"]
                ),
                "tables": sum(len(page["tables"]) for page in record["pages"]),
                "output": str(destination),
            }
        )
    (out_dir / "skipped.json").write_text(
        json.dumps({"documents": skipped}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summaries
