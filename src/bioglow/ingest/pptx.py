"""Extract slide text from the session decks.

One record per slide: title, body bullets, speaker notes, and slide number.
Chunking and token splitting belong to T-005.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pptx import Presentation

DOC_ID_PATTERN = re.compile(r"session-slides-(\d+|intro)\.pptx$", re.IGNORECASE)


def doc_id_for(path: Path) -> str:
    match = DOC_ID_PATTERN.search(path.name)
    if match:
        return f"slides-{match.group(1).lower()}"
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def _text_frames(slide: Any) -> list[list[str]]:
    frames: list[list[str]] = []
    for shape in slide.shapes:
        if not getattr(shape, "has_text_frame", False):
            continue
        paragraphs = [
            paragraph.text.strip()
            for paragraph in shape.text_frame.paragraphs
            if paragraph.text.strip()
        ]
        if paragraphs:
            frames.append(paragraphs)
    return frames


def _deck_title(frames_by_slide: list[list[list[str]]], doc_id: str) -> str:
    if not frames_by_slide or not frames_by_slide[0]:
        return doc_id
    title = " | ".join(frames_by_slide[0][0])
    if " | " in title:
        return title.rsplit(" | ", 1)[1]
    return title


def _title(
    slide_number: int, frames: list[list[str]], deck_title: str
) -> tuple[str, int, int]:
    """Return (title, frame index, paragraphs consumed from that frame)."""
    if not frames:
        return f"{deck_title} — slide {slide_number}", -1, 0
    if slide_number == 1:
        return " | ".join(frames[0]), 0, len(frames[0])
    return frames[0][0], 0, 1


def _bullets(frames: list[list[str]], title_frame: int, consumed: int) -> list[str]:
    bullets: list[str] = []
    for index, paragraphs in enumerate(frames):
        start = consumed if index == title_frame else 0
        bullets.extend(paragraphs[start:])
    return bullets


def _notes(slide: Any) -> str:
    if not slide.has_notes_slide:
        return ""
    text: str = slide.notes_slide.notes_text_frame.text
    return text.strip()


def _slide_text(title: str, bullets: list[str], notes: str) -> str:
    parts = [title, *bullets]
    if notes:
        parts.append(notes)
    return "\n".join(part for part in parts if part)


def extract_pptx(path: Path, doc_id: str, source_label: str) -> dict[str, Any]:
    presentation = Presentation(str(path))
    frames_by_slide = [_text_frames(slide) for slide in presentation.slides]
    deck_title = _deck_title(frames_by_slide, doc_id)

    slides: list[dict[str, Any]] = []
    for slide_number, (slide, frames) in enumerate(
        zip(presentation.slides, frames_by_slide, strict=True), start=1
    ):
        title, title_frame, consumed = _title(slide_number, frames, deck_title)
        bullets = _bullets(frames, title_frame, consumed)
        notes = _notes(slide)
        slides.append(
            {
                "slide": slide_number,
                "title": title,
                "bullets": bullets,
                "notes": notes,
                "text": _slide_text(title, bullets, notes),
            }
        )

    return {
        "doc_id": doc_id,
        "source_path": source_label,
        "slide_count": len(slides),
        "extracted_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "slides": slides,
    }


def _normalized_records(document: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for slide in document["slides"]:
        records.append(
            {
                "record_id": f"{document['doc_id']}#s{slide['slide']:02d}",
                "doc_id": document["doc_id"],
                "source_path": document["source_path"],
                "slide": slide["slide"],
                "title": slide["title"],
                "bullets": slide["bullets"],
                "notes": slide["notes"],
                "text": slide["text"],
            }
        )
    return records


def extract_all_pptx(source_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
    source_dir = source_dir.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    for path in sorted(source_dir.rglob("*.pptx")):
        doc_id = doc_id_for(path)
        source_label = path.relative_to(source_dir).as_posix()
        record = extract_pptx(path, doc_id, source_label)
        destination = out_dir / doc_id / "slides.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        records = _normalized_records(record)
        (out_dir / doc_id / "records.jsonl").write_text(
            "".join(
                json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
                for item in records
            ),
            encoding="utf-8",
        )
        summaries.append(
            {
                "doc_id": doc_id,
                "slides": record["slide_count"],
                "records": len(records),
                "output": str(destination),
            }
        )
    return summaries
