"""Canonical part-image extraction and deterministic display variants."""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image, ImageFilter


_VARIANT_TARGETS = {
    "thumb": 128,
    "card": 256,
    "detail": 512,
    "large_512": 512,
    "xl_1024": 1024,
}


@dataclass(frozen=True)
class _Placement:
    page_number: int
    rect: pymupdf.Rect
    xref: int
    smask: int
    width_px: int
    height_px: int


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _placements(page: pymupdf.Page, page_number: int) -> list[_Placement]:
    placements: list[_Placement] = []
    seen: set[tuple[int, float, float, float, float]] = set()
    for image_info in page.get_images(full=True):
        xref, smask, width_px, height_px = (
            int(image_info[0]),
            int(image_info[1]),
            int(image_info[2]),
            int(image_info[3]),
        )
        for rect in page.get_image_rects(xref):
            key = (xref, rect.x0, rect.y0, rect.x1, rect.y1)
            if key in seen:
                continue
            seen.add(key)
            placements.append(
                _Placement(
                    page_number=page_number,
                    rect=rect,
                    xref=xref,
                    smask=smask,
                    width_px=width_px,
                    height_px=height_px,
                )
            )
    return sorted(placements, key=lambda item: (round(item.rect.x0, 1), item.rect.y0))


def _match_placement(
    placements: list[_Placement],
    *,
    expected_width_pt: float,
    expected_height_pt: float,
    used: set[tuple[int, float, float, float, float]],
) -> _Placement:
    candidates: list[tuple[float, _Placement]] = []
    for placement in placements:
        rect = placement.rect
        key = (placement.xref, rect.x0, rect.y0, rect.x1, rect.y1)
        if key in used:
            continue
        width_error = abs(rect.width - expected_width_pt)
        height_error = abs(rect.height - expected_height_pt)
        if width_error <= 0.35 and height_error <= 0.35:
            candidates.append((width_error + height_error, placement))
    if not candidates:
        raise ValueError(
            "No unused embedded image matches the inventory crop size "
            f"{expected_width_pt:.2f}×{expected_height_pt:.2f} pt."
        )
    return min(candidates, key=lambda item: item[0])[1]


def _extract_pixmap(document: pymupdf.Document, placement: _Placement) -> pymupdf.Pixmap:
    pixmap = pymupdf.Pixmap(document, placement.xref)
    if placement.smask:
        mask = pymupdf.Pixmap(document, placement.smask)
        pixmap = pymupdf.Pixmap(pixmap, mask)
    if pixmap.colorspace is None or pixmap.colorspace.n != 3:
        pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
    return pixmap


def extract_part_assets(
    inventory_csv: Path,
    source_pdf: Path,
    output_dir: Path,
) -> list[dict[str, Any]]:
    """Extract native embedded inventory rasters and return source-located rows.

    CSV source dimensions are the placed crop dimensions at 200 dpi. The PDF
    embeds the same artwork at its native resolution, commonly 400 ppi.
    """
    inventory_csv = Path(inventory_csv)
    source_pdf = Path(source_pdf)
    output_dir = Path(output_dir)

    with inventory_csv.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    required = {
        "element_id",
        "quantity",
        "instruction_page",
        "original_width_px",
        "original_height_px",
    }
    if not rows:
        raise ValueError("Part inventory CSV contains no rows.")
    if not required.issubset(rows[0]):
        missing = sorted(required.difference(rows[0]))
        raise ValueError(f"Part inventory CSV is missing columns: {', '.join(missing)}")

    element_ids = [str(row["element_id"]).strip() for row in rows]
    if any(not element_id for element_id in element_ids):
        raise ValueError("Part inventory contains an empty element_id.")
    if len(set(element_ids)) != len(element_ids):
        raise ValueError("Part inventory contains duplicate element_id values.")

    document = pymupdf.open(source_pdf)
    page_placements: dict[int, list[_Placement]] = {}
    used: dict[int, set[tuple[int, float, float, float, float]]] = {}
    results: list[dict[str, Any]] = []
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        for row in rows:
            element_id = str(row["element_id"]).strip()
            page_number = int(row["instruction_page"])
            if page_number < 1 or page_number > document.page_count:
                raise ValueError(
                    f"Inventory page {page_number} for {element_id} is outside the PDF."
                )
            expected_width_pt = int(row["original_width_px"]) * 72 / 200
            expected_height_pt = int(row["original_height_px"]) * 72 / 200
            if page_number not in page_placements:
                page_placements[page_number] = _placements(
                    document[page_number - 1], page_number
                )
                used[page_number] = set()
            placement = _match_placement(
                page_placements[page_number],
                expected_width_pt=expected_width_pt,
                expected_height_pt=expected_height_pt,
                used=used[page_number],
            )
            rect = placement.rect
            used[page_number].add(
                (placement.xref, rect.x0, rect.y0, rect.x1, rect.y1)
            )

            asset_dir = output_dir / element_id
            asset_dir.mkdir(parents=True, exist_ok=True)
            image_path = asset_dir / "native.png"
            pixmap = _extract_pixmap(document, placement)
            pixmap.save(image_path)
            ppi_x = placement.width_px * 72 / rect.width
            ppi_y = placement.height_px * 72 / rect.height
            results.append(
                {
                    "element_id": element_id,
                    "quantity": int(row["quantity"]),
                    "instruction_page": page_number,
                    "bbox_pt": [round(value, 2) for value in rect],
                    "native_px": [pixmap.width, pixmap.height],
                    "source_ppi": round((ppi_x + ppi_y) / 2, 2),
                    "image_path": image_path.relative_to(output_dir).as_posix(),
                    "sha256": _sha256(image_path),
                    "method": "native_pdf_extract",
                    "doc_id": "build-visual-2",
                    "claim_type": "source_stated",
                }
            )
    finally:
        document.close()
    return results


def generate_variant(
    source_path: Path,
    variant: str,
    output_path: Path,
) -> dict[str, Any]:
    """Create one deterministic square display variant from a native source."""
    if variant not in _VARIANT_TARGETS:
        raise ValueError(f"Unknown part image variant: {variant}")
    source_path = Path(source_path)
    output_path = Path(output_path)
    target_px = _VARIANT_TARGETS[variant]

    with Image.open(source_path) as source_image:
        native = source_image.convert("RGB")
    source_width, source_height = native.size
    source_max = max(source_width, source_height)
    output_px = target_px
    if variant == "detail":
        output_px = min(target_px, max(1, round(source_max * 4)))
    scale = output_px / source_max
    resized_size = (
        max(1, round(source_width * scale)),
        max(1, round(source_height * scale)),
    )
    resized = native.resize(resized_size, Image.Resampling.LANCZOS)
    method = "lanczos"
    if variant in {"large_512", "xl_1024"} and scale > 1.0:
        resized = resized.filter(
            ImageFilter.UnsharpMask(radius=1.0, percent=140, threshold=2)
        )
        method = "lanczos+unsharp"

    square = Image.new("RGB", (output_px, output_px), (255, 255, 255))
    square.paste(
        resized,
        ((output_px - resized.width) // 2, (output_px - resized.height) // 2),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    square.save(output_path, format="PNG", optimize=True)

    flags: list[str] = []
    if source_max < 100:
        flags.append("low_source_resolution")
    if scale > 4:
        flags.append("enlarged_beyond_4x")
    label_required = scale > 8 and variant in {"large_512", "xl_1024"}
    quality = (
        "enlarged_beyond_4x"
        if scale > 4
        else "low_source_resolution"
        if source_max < 100
        else "ok"
    )
    return {
        "variant": variant,
        "path": output_path.as_posix(),
        "target_px": target_px,
        "output_px": output_px,
        "scale": round(scale, 3),
        "method": method,
        "is_enriched": False,
        "claim_type": "derived",
        "quality": quality,
        "flags": flags,
        "display_label_required": label_required,
        "source_native_px": [source_width, source_height],
        "bytes": output_path.stat().st_size,
        "sha256": _sha256(output_path),
    }
