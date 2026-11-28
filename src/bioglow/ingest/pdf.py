"""Extract page-structured text from the text-layer PDFs.

The scanned build books are handled by the OCR worker (T-008/T-009).
The multimedia-connections PDF is a duplicate alias of the index page and is
skipped so the corpus has one canonical copy.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf

DOC_IDS = {
    "bioglow-Team-Session-Guide.pdf": "session-guide",
    "bioglow-student-engineering-book.pdf": "student-engineering-book",
    "biglow-buidling-instrction-Text-1.pdf": "build-text-1",
    "scope-sequence-fle-30-hour-option.pdf": "scope-sequence",
    "fll-explore-bioglow-reviewing-flowchart.pdf": "reviewing-flowchart",
    "Supporting-Material-Index-Page.pdf": "index-page",
}

SKIP_FILENAMES = {
    "fll-explore-bioglow-multimedia-connections.pdf",
    "biglow-buidling-instrction-visual-1.pdf",
    "biglow-buidling-instrction-visual-2.pdf",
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
    lines: list[TextLine]


@dataclass(frozen=True)
class PageRecord:
    doc_id: str
    source_path: str
    page: int
    width: float
    height: float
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
    return path.name in SKIP_FILENAMES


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


def _repeated_texts(pages: list[list[dict[str, Any]]], heights: list[float]) -> set[str]:
    counts: dict[str, int] = {}
    for blocks, height in zip(pages, heights):
        seen: set[str] = set()
        for block in blocks:
            _, y0, _, y1 = block["bbox"]
            if y1 <= height * 0.15 or y0 >= height * 0.85:
                seen.add(normalize_repeated(block["text"]))
        for text in seen:
            counts[text] = counts.get(text, 0) + 1
    threshold = max(2, int(len(pages) * 0.6))
    return {text for text, count in counts.items() if count >= threshold and text}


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


def extract_pdf(path: Path, doc_id: str, source_label: str) -> dict[str, Any]:
    document = pymupdf.open(path)
    raw_pages: list[list[dict[str, Any]]] = []
    heights: list[float] = []
    try:
        for page in document:
            raw_pages.append(_raw_blocks(page))
            heights.append(float(page.rect.height))
        repeated = _repeated_texts(raw_pages, heights)
        pages: list[PageRecord] = []
        for index, page in enumerate(document, start=1):
            removed: list[str] = []
            blocks: list[TextBlock] = []
            page_blocks = raw_pages[index - 1]
            max_size = max((block["font_size"] for block in page_blocks), default=0.0)
            for block_index, block in enumerate(page_blocks):
                text = block["text"]
                _, y0, _, y1 = block["bbox"]
                in_margin = y1 <= page.rect.height * 0.15 or y0 >= page.rect.height * 0.85
                if in_margin and normalize_repeated(text) in repeated:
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
                blocks.append(
                    TextBlock(
                        block_id=f"{doc_id}#p{index:03d}#b{block_index:02d}",
                        text=text,
                        bbox=block["bbox"],
                        font_size=block["font_size"],
                        bold=block["bold"],
                        is_heading=is_heading,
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
                    blocks=blocks,
                    tables=_tables(page),
                    removed_repeated=removed,
                )
            )
    finally:
        document.close()

    return {
        "doc_id": doc_id,
        "source_path": source_label,
        "page_count": len(pages),
        "extracted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pages": [
            {
                **asdict(page),
                "blocks": [asdict(block) for block in page.blocks],
            }
            for page in pages
        ],
    }


def extract_all(source_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    source_dir = source_dir.resolve()
    out_dir = out_dir.resolve()
    summaries: list[dict[str, Any]] = []
    for path in sorted(source_dir.rglob("*.pdf")):
        if should_skip(path):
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
        summaries.append(
            {
                "doc_id": doc_id,
                "pages": record["page_count"],
                "blocks": sum(len(page["blocks"]) for page in record["pages"]),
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
    return summaries
