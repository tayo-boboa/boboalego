"""Supplementary build-instruction extraction and derived page annotations.

Tier 1 and Tier 2 are the five supplementary LEGO building-instruction PDFs.
Every page becomes a page-level derived record: placement, action, outcome,
parts, confidence, evidence, limitations, and review state. Tier 3 is the nine
ELR sources whose image layers are still missing; they are extraction-only or
recorded as ``not_extracted`` with a reason. Nothing is approved or released.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bioglow.ingest.ocr_worker import render_pages

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "docs" / "source" / "First-Inspires" / "First-Inspires"
EXTRACTED_DIR = SOURCE_DIR / "Extended-Learning-Resources"
MEDIA_SUBDIR = Path("data") / "media" / "supplement-builds"
TIER3_MEDIA_SUBDIR = Path("data") / "media" / "supplement-images"
ARTIFACT_ID = "supplement-build-annotations"
SCHEMA_VERSION = "1.0"

PART_COUNT_PATTERN = re.compile(r"\b(\d{1,3})\s*[xX]\b")
INTEGER_PATTERN = re.compile(r"\b(\d{1,3})\b")

SELECTION_RULE = {
    "tier_1": (
        "Supplementary SPIKE Essential building instructions that extend a "
        "ten-session theme. Every page gets a derived page-level record."
    ),
    "tier_2": (
        "A related BricQ Motion building instruction. Every page gets a derived "
        "page-level record."
    ),
    "tier_3": (
        "Supplement images not required for a session activity. Extracted as "
        "separate files where possible, otherwise recorded as not_extracted."
    ),
    "part_identity": (
        "Part counts printed on the page are preserved as count tokens. Part "
        "identity and candidate IDs stay unknown until reviewed."
    ),
    "review": "Every derived record is needs_review; no record is approved.",
    "rights": "Every record stays rights_status=pending and is coach-only.",
}


@dataclass(frozen=True)
class SupplementBuildSource:
    source_id: str
    tier: str
    title: str
    path: Path
    lesson_source_id: str
    lesson_path: Path


BUILD_SOURCES: tuple[SupplementBuildSource, ...] = (
    SupplementBuildSource(
        source_id="ELR-060",
        tier="tier_1",
        title="High-Tech Playground",
        path=EXTRACTED_DIR / "High-Tech-Playground-Instructions.pdf",
        lesson_source_id="ELR-059",
        lesson_path=EXTRACTED_DIR / "High-Tech Playground-lesson.pdf",
    ),
    SupplementBuildSource(
        source_id="ELR-062",
        tier="tier_1",
        title="Literary Randomizer",
        path=EXTRACTED_DIR / "Literary-Randomizer-building-instructions.pdf",
        lesson_source_id="ELR-061",
        lesson_path=EXTRACTED_DIR / "Literary-Randomizer-lesson.pdf",
    ),
    SupplementBuildSource(
        source_id="ELR-064",
        tier="tier_1",
        title="Trash Monster Machine",
        path=EXTRACTED_DIR / "Trash-Monster-Machine-building-Instructions.pdf",
        lesson_source_id="ELR-063",
        lesson_path=EXTRACTED_DIR / "Trash-Monster-Machine-lesson.pdf",
    ),
    SupplementBuildSource(
        source_id="ELR-066",
        tier="tier_1",
        title="Winning Goal",
        path=EXTRACTED_DIR / "Winning-Goal-building-instructions.pdf",
        lesson_source_id="ELR-065",
        lesson_path=EXTRACTED_DIR / "Winning-Goal-Lesson.pdf",
    ),
    SupplementBuildSource(
        source_id="ELR-068",
        tier="tier_2",
        title="Weightlifter",
        path=ROOT / "data" / "cache" / "corpus" / "weight-lifter-buidling-instructions.pdf",
        lesson_source_id="ELR-067",
        lesson_path=EXTRACTED_DIR / "BricQ Motion Lessons - Weightlifter _ lesson.pdf",
    ),
)

TIER3_SOURCES: tuple[tuple[str, str, Path], ...] = (
    (
        "ELR-002",
        "pptx",
        EXTRACTED_DIR / "family-engagement-acitivities-slides.pptx",
    ),
    ("ELR-019", "xlsx", EXTRACTED_DIR / "game_Soduko-Grids-5Easy.xlsx"),
    ("ELR-020", "xlsx", EXTRACTED_DIR / "game_Soduko-Grids-Easy.xlsx"),
    ("ELR-022", "xlsx", EXTRACTED_DIR / "game_Soduko-Layouts-5Difficult.xlsx"),
    ("ELR-023", "xlsx", EXTRACTED_DIR / "game_Soduko-Layouts-5Easy.xlsx"),
    ("ELR-025", "xlsx", EXTRACTED_DIR / "game_Soduko-Soduko Grids-Dificult.xlsx"),
    ("ELR-028", "xlsx", EXTRACTED_DIR / "game_Soduko-Template4-A4.xlsx"),
    ("ELR-031", "pptx", EXTRACTED_DIR / "Six-Brick-6B-Crossing-the-BLine.pptx"),
    (
        "ELR-051",
        "xlsx",
        EXTRACTED_DIR / "Six-Brick-Spatial-Working-Mem-HV.xlsx",
    ),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize_instruction_text(text: str) -> str:
    return " ".join(str(text).split())


def parse_step_number(text: str) -> int | None:
    normalized = normalize_instruction_text(text)
    if not normalized:
        return None
    lowered = normalized.lower()
    if any(marker in lowered for marker in (".indd", " am", " pm")):
        return None
    numbers = [int(value) for value in INTEGER_PATTERN.findall(normalized)]
    if len(numbers) != 1:
        return None
    value = numbers[0]
    return value if 1 <= value <= 99 else None


def parse_part_counts(text: str) -> tuple[str, ...]:
    return tuple(f"{value}x" for value in PART_COUNT_PATTERN.findall(text))


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _derived(value: str) -> dict[str, Any]:
    return {"value": value, "claim_type": "derived", "review_state": "needs_review"}


def _page_use(
    *,
    source_id: str,
    page: int,
    title: str,
    surrounding: str,
    explanation: str,
) -> dict[str, Any]:
    return {
        "use_id": f"{source_id}#p{page:03d}-build",
        "source_id": source_id,
        "locator": {"page": page},
        "surrounding_description": surrounding,
        "explanation": explanation,
        "source_ref": {
            "source_id": source_id,
            "locator": {"page": page},
            "span": surrounding[:200],
        },
    }


def derive_page_record(
    source: SupplementBuildSource,
    *,
    page: int,
    text: str,
    image_path: str,
    image_sha256: str,
    width: float,
    height: float,
    lesson_text: str,
) -> dict[str, Any]:
    """Derive one page-level build record. Every inferred field is flagged."""
    normalized = normalize_instruction_text(text)
    step = parse_step_number(normalized)
    part_counts = parse_part_counts(normalized)
    title = source.title
    limitations = [
        "Page-level record; step segmentation is not source-stated.",
        "Part identity and candidate IDs are not source-stated.",
        "Placement, action, and outcome are derived and need review.",
    ]
    if step is None:
        limitations.append(
            "The printed step number could not be separated from page text."
        )
    surrounding = (
        f"Page {page} of the {title} building instructions."
        + (f" Printed page text: {normalized}" if normalized else "")
    )
    lesson_surrounding = (
        f"Lesson plan for {title}: {normalize_instruction_text(lesson_text)[:300]}"
        if lesson_text.strip()
        else f"Lesson plan for {title}."
    )
    records_use = _page_use(
        source_id=source.source_id,
        page=page,
        title=title,
        surrounding=surrounding,
        explanation=(
            "Shows the parts and assembly state for this page. Placement, "
            "action, and outcome are derived from the page order and image, "
            "not source-stated."
        ),
    )
    lesson_use = {
        "use_id": f"{source.source_id}#p{page:03d}-lesson",
        "source_id": source.lesson_source_id,
        "locator": {"page": 1},
        "surrounding_description": lesson_surrounding,
        "explanation": f"Pairs the page with the {title} lesson plan.",
        "source_ref": {
            "source_id": source.lesson_source_id,
            "locator": {"page": 1},
            "span": lesson_surrounding[:200],
        },
    }
    return {
        "record_id": f"{source.source_id}#p{page:03d}",
        "unit_id": f"{source.source_id}#p{page:03d}",
        "unit_type": "build_step",
        "source_id": source.source_id,
        "tier": source.tier,
        "title": title,
        "locator": {
            "page": page,
            "bbox": [0.0, 0.0, width, height],
            "chunk_id": f"{source.source_id}#p{page:03d}",
        },
        "source_page": page,
        "crop_path": image_path,
        "image_sha256": image_sha256,
        "bounds": {"x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0},
        "step": step,
        "step_status": "source_stated" if step is not None else "not_source_stated",
        "what_it_shows": f"Building instruction page {page} for {title}.",
        "diagram_type": "build_step",
        "visual_role": "process",
        "part_labels": [],
        "part_candidate_ids": [],
        "part_count_tokens": list(part_counts),
        "parts_unknown_reason": "part_identity_not_source_stated",
        "part_candidates_unknown_reason": "no_part_labels_to_match",
        "placement": _derived(
            "Use the orientation shown on the page; the exact placement is derived."
        ),
        "action": _derived(
            "Assemble the parts shown on this page in the order shown; the exact "
            "action is derived."
        ),
        "intended_outcome": _derived(
            f"Advance the {title} build shown in the instruction sequence."
        ),
        "confidence": 0.30,
        "evidence": [
            {
                "kind": "page_image",
                "source_id": source.source_id,
                "locator": {"page": page},
                "sha256": image_sha256,
            },
            {
                "kind": "page_text",
                "source_id": source.source_id,
                "locator": {"page": page},
                "span": normalized[:300],
            },
        ],
        "limitations": limitations,
        "claim_type": "derived",
        "review_state": "needs_review",
        "approval_state": "candidate",
        "rights_status": "pending",
        "audience": "coach",
        "uses": [records_use, lesson_use],
    }


def _lesson_text(path: Path) -> str:
    if not path.is_file():
        return ""
    import pymupdf

    document = pymupdf.open(path)  # type: ignore[no-untyped-call]
    try:
        return " ".join(document.load_page(0).get_text("text").split())  # type: ignore[no-untyped-call]
    finally:
        document.close()  # type: ignore[no-untyped-call]


def extract_build_source(
    source: SupplementBuildSource,
    *,
    root: Path = ROOT,
    media_root: Path = MEDIA_SUBDIR,
    dpi: int = 120,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not source.path.is_file():
        return [], {
            "source_id": source.source_id,
            "tier": source.tier,
            "title": source.title,
            "status": "not_extracted",
            "reason": "source file is not present in this checkout",
            "records": 0,
            "rights_status": "pending",
            "review_state": "needs_review",
        }
    out_dir = root / media_root / source.source_id
    rendered = render_pages(source.path, source.source_id, out_dir, dpi=dpi)
    lesson = _lesson_text(source.lesson_path)
    records = []
    import pymupdf

    document = pymupdf.open(source.path)  # type: ignore[no-untyped-call]
    try:
        for page in rendered:
            text = document.load_page(page.page - 1).get_text("text")  # type: ignore[no-untyped-call]
            records.append(
                derive_page_record(
                    source,
                    page=page.page,
                    text=text,
                    image_path=_relative(page.png_path, root),
                    image_sha256=sha256_file(page.png_path),
                    width=page.width,
                    height=page.height,
                    lesson_text=lesson,
                )
            )
    finally:
        document.close()  # type: ignore[no-untyped-call]
    return records, {
        "source_id": source.source_id,
        "tier": source.tier,
        "title": source.title,
        "path": _relative(source.path, root),
        "status": "extracted",
        "page_count": len(rendered),
        "records": len(records),
        "rights_status": "pending",
        "review_state": "needs_review",
    }


def extract_pptx_media(
    source_id: str,
    path: Path,
    *,
    root: Path = ROOT,
    media_root: Path = TIER3_MEDIA_SUBDIR,
) -> dict[str, Any]:
    if not path.is_file():
        return {
            "source_id": source_id,
            "status": "not_extracted",
            "reason": "source file is not present in this checkout",
            "media": [],
        }
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    out_dir = root / media_root / source_id
    out_dir.mkdir(parents=True, exist_ok=True)
    media: list[dict[str, Any]] = []
    presentation = Presentation(str(path))
    for slide_number, slide in enumerate(presentation.slides, start=1):
        for index, shape in enumerate(slide.shapes, start=1):
            if shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
                continue
            image = shape.image
            suffix = f".{image.ext}" if image.ext else ".bin"
            target = out_dir / f"slide-{slide_number:02d}-media-{index:02d}{suffix}"
            target.write_bytes(image.blob)
            media.append(
                {
                    "media_id": f"{source_id}#slide{slide_number:02d}-media{index:02d}",
                    "slide": slide_number,
                    "owner": getattr(shape, "name", None),
                    "locator": {
                        "slide": slide_number,
                        "bbox": [
                            int(getattr(shape, "left", 0) or 0),
                            int(getattr(shape, "top", 0) or 0),
                            int(getattr(shape, "width", 0) or 0),
                            int(getattr(shape, "height", 0) or 0),
                        ],
                    },
                    "path": _relative(target, root),
                    "sha256": hashlib.sha256(image.blob).hexdigest(),
                    "size": len(image.blob),
                }
            )
    return {
        "source_id": source_id,
        "status": "extraction_only" if media else "not_extracted",
        "reason": None if media else "no embedded picture shapes found",
        "media_count": len(media),
        "media": media,
        "rights_status": "pending",
        "review_state": "needs_review",
    }


def extract_xlsx_images(
    source_id: str,
    path: Path,
    *,
    root: Path = ROOT,
    media_root: Path = TIER3_MEDIA_SUBDIR,
) -> dict[str, Any]:
    if not path.is_file():
        return {
            "source_id": source_id,
            "status": "not_extracted",
            "reason": "source file is not present in this checkout",
            "media": [],
        }
    from openpyxl import load_workbook  # type: ignore[import-untyped]

    out_dir = root / media_root / source_id
    out_dir.mkdir(parents=True, exist_ok=True)
    media: list[dict[str, Any]] = []
    workbook = load_workbook(path, read_only=False, data_only=False)
    try:
        for sheet in workbook.worksheets:
            for index, image in enumerate(getattr(sheet, "_images", []), start=1):
                data = image._data()  # noqa: SLF001 - openpyxl exposes no public bytes API
                suffix = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".bin"
                target = out_dir / f"{sheet.title}-image-{index:02d}{suffix}"
                target.write_bytes(data)
                anchor = getattr(image, "anchor", None)
                anchor_start = getattr(anchor, "_from", None)
                anchor_value = (
                    f"{getattr(anchor_start, 'col', 0)},{getattr(anchor_start, 'row', 0)}"
                    if anchor_start is not None
                    else type(anchor).__name__ if anchor is not None else ""
                )
                media.append(
                    {
                        "media_id": f"{source_id}#{sheet.title}-image{index:02d}",
                        "sheet": sheet.title,
                        "locator": {
                            "sheet": sheet.title,
                            "anchor": anchor_value,
                        },
                        "path": _relative(target, root),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "size": len(data),
                    }
                )
    finally:
        workbook.close()
    return {
        "source_id": source_id,
        "status": "extraction_only" if media else "not_extracted",
        "reason": (
            None
            if media
            else "XLSX has no embedded image layer; the grid is cell layout"
        ),
        "media_count": len(media),
        "media": media,
        "rights_status": "pending",
        "review_state": "needs_review",
    }


def build_supplement_annotations(
    *,
    root: Path = ROOT,
    media_root: Path = MEDIA_SUBDIR,
    tier3_media_root: Path = TIER3_MEDIA_SUBDIR,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    for source in BUILD_SOURCES:
        source_records, summary = extract_build_source(
            source, root=root, media_root=media_root
        )
        records.extend(source_records)
        sources.append(summary)

    tier3: list[dict[str, Any]] = []
    for source_id, kind, path in TIER3_SOURCES:
        if kind == "pptx":
            tier3.append(
                extract_pptx_media(
                    source_id, path, root=root, media_root=tier3_media_root
                )
            )
        else:
            tier3.append(
                extract_xlsx_images(
                    source_id, path, root=root, media_root=tier3_media_root
                )
            )

    tier_counts: dict[str, int] = {}
    for record in records:
        tier_counts[record["tier"]] = tier_counts.get(record["tier"], 0) + 1
    tier3_media = sum(item.get("media_count", 0) for item in tier3)
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_id": ARTIFACT_ID,
        "selection_rule": SELECTION_RULE,
        "sources": sources,
        "tier_3_sources": tier3,
        "records": sorted(records, key=lambda item: item["record_id"]),
        "summary": {
            "tier_1_records": tier_counts.get("tier_1", 0),
            "tier_2_records": tier_counts.get("tier_2", 0),
            "tier_3_sources": len(tier3),
            "tier_3_media": tier3_media,
            "records": len(records),
            "sources": len(sources),
            "approved_records": 0,
            "rights_approved_records": 0,
        },
        "boundaries": {
            "approval": "No record is approved.",
            "rights": "Every record stays pending; nothing is released.",
            "review": "Every derived field is needs_review.",
            "redistribution": "not_allowed",
        },
    }


def write_supplement_annotations(document: dict[str, Any], path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
