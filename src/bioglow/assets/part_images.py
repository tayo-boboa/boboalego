"""Canonical part-image extraction and deterministic display variants."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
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
    for image_info in page.get_images(full=True):  # type: ignore[no-untyped-call]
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
    pixmap = pymupdf.Pixmap(document, placement.xref)  # type: ignore[no-untyped-call]
    if placement.smask:
        mask = pymupdf.Pixmap(document, placement.smask)  # type: ignore[no-untyped-call]
        pixmap = pymupdf.Pixmap(pixmap, mask)  # type: ignore[no-untyped-call]
    if pixmap.colorspace is None or pixmap.colorspace.n != 3:
        pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)  # type: ignore[no-untyped-call]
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

    source_hash = _sha256(source_pdf)
    document = pymupdf.open(source_pdf)  # type: ignore[no-untyped-call]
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
            pixmap.save(image_path)  # type: ignore[no-untyped-call]
            ppi_x = placement.width_px * 72 / rect.width
            ppi_y = placement.height_px * 72 / rect.height
            results.append(
                {
                    "asset_id": f"part-image:{element_id}",
                    "element_id": element_id,
                    "project_id": "bioglow-core",
                    "quantity": int(row["quantity"]),
                    "instruction_page": page_number,
                    "bbox_pt": [
                        round(rect.x0, 2),
                        round(rect.y0, 2),
                        round(rect.x1, 2),
                        round(rect.y1, 2),
                    ],
                    "native_px": [pixmap.width, pixmap.height],
                    "source_ppi": round((ppi_x + ppi_y) / 2, 2),
                    "source_hash": source_hash,
                    "image_path": image_path.relative_to(output_dir).as_posix(),
                    "sha256": _sha256(image_path),
                    "method": "native_pdf_extract",
                    "doc_id": "build-visual-2",
                    "claim_type": "source_stated",
                }
            )
    finally:
        document.close()  # type: ignore[no-untyped-call]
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


def select_part_image(asset: dict[str, Any], *, purpose: str) -> dict[str, Any]:
    """Select an asset variant without exposing enlarged/generated pixels as evidence."""
    if purpose not in {"identification", "colour", "qa", "display"}:
        raise ValueError(f"Unknown part image purpose: {purpose}")
    variants = [
        variant
        for variant in asset.get("variants", [])
        if not variant.get("is_enriched", False)
    ]
    if purpose in {"identification", "colour", "qa"}:
        safe = [variant for variant in variants if float(variant.get("scale", 1)) <= 4]
        if safe:
            return max(
                safe,
                key=lambda variant: (
                    int(variant.get("output_px", 0)),
                    str(variant.get("variant", "")),
                ),
            )
        return {
            "variant": "native",
            "path": asset["image_path"],
            "scale": 1.0,
            "is_enriched": False,
            "claim_type": "source_stated",
            "method": "native_pdf_extract",
        }

    named_large = next(
        (variant for variant in variants if variant.get("variant") == "large_512"),
        None,
    )
    if named_large is not None:
        return dict(named_large)
    display_candidates = [
        variant for variant in variants if float(variant.get("scale", 1)) <= 8
    ]
    if display_candidates:
        return max(
            display_candidates,
            key=lambda variant: (
                int(variant.get("output_px", 0)),
                str(variant.get("variant", "")),
            ),
        )
    return {
        "variant": "native",
        "path": asset["image_path"],
        "scale": 1.0,
        "is_enriched": False,
        "claim_type": "source_stated",
        "method": "native_pdf_extract",
    }


def remove_part_image_variants(output_dir: Path, element_id: str) -> bool:
    """Remove only generated variants for a part, preserving its native source."""
    if not element_id.isdigit():
        raise ValueError("element_id must contain only digits.")
    output_dir = Path(output_dir)
    manifest_path = output_dir / "_manifest.json"
    if not manifest_path.is_file():
        return False
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    part = next(
        (item for item in manifest.get("parts", []) if item.get("element_id") == element_id),
        None,
    )
    if part is None:
        return False

    root = output_dir.resolve()
    part_dir = (root / element_id).resolve()
    native_path = (output_dir / str(part["image_path"])).resolve()
    variant_paths: list[Path] = []
    for variant in part.get("variants", []):
        variant_path = (output_dir / str(variant["path"])).resolve()
        try:
            variant_path.relative_to(root)
        except ValueError as exc:
            raise ValueError("Variant path escapes the asset output directory.") from exc
        try:
            variant_path.relative_to(part_dir)
        except ValueError as exc:
            raise ValueError("Variant path belongs to a different part.") from exc
        if variant_path == native_path or variant_path.name == "native.png":
            raise ValueError("A variant path cannot target a native source image.")
        variant_paths.append(variant_path)
    for variant_path in variant_paths:
        variant_path.unlink(missing_ok=True)
    part["variants"] = []
    manifest["counts"]["variants"] = sum(
        len(item.get("variants", [])) for item in manifest.get("parts", [])
    )
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return True


def build_part_image_assets(
    inventory_csv: Path,
    source_pdf: Path,
    output_dir: Path,
    *,
    include_xl: bool = False,
) -> dict[str, Any]:
    """Extract native part images, build default variants, and write a manifest."""
    inventory_csv = Path(inventory_csv)
    source_pdf = Path(source_pdf)
    output_dir = Path(output_dir)
    source_hash = _sha256(source_pdf)
    parts = extract_part_assets(inventory_csv, source_pdf, output_dir)
    variant_names = ["thumb", "card", "detail", "large_512"]
    if include_xl:
        variant_names.append("xl_1024")

    variant_count = 0
    for part in parts:
        variants: list[dict[str, Any]] = []
        for variant_name in variant_names:
            variant_path = output_dir / part["element_id"] / f"{variant_name}.png"
            variant = generate_variant(
                output_dir / part["image_path"],
                variant_name,
                variant_path,
            )
            variant["path"] = variant_path.relative_to(output_dir).as_posix()
            variants.append(variant)
            variant_count += 1
        part["variants"] = variants

    manifest: dict[str, Any] = {
        "schema_version": "1.0",
        "project_id": "bioglow-core",
        "method": "native extraction; Lanczos variants; mild unsharp for large display",
        "sources": {
            "inventory_csv": {
                "filename": inventory_csv.name,
                "sha256": _sha256(inventory_csv),
            },
            "source_pdf": {
                "filename": source_pdf.name,
                "sha256": source_hash,
                "doc_id": "build-visual-2",
            },
        },
        "counts": {
            "parts": len(parts),
            "pieces": sum(part["quantity"] for part in parts),
            "variants": variant_count,
        },
        "parts": parts,
    }
    manifest_path = output_dir / "_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def run_cli(argv: list[str] | None = None) -> int:
    """Build part-image assets from the inventory CSV and source PDF."""
    repo_root = Path(__file__).resolve().parents[3]
    source_dir = (
        repo_root
        / "docs/source/First-Inspires/First-Inspires/Session Material"
    )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inventory-csv",
        type=Path,
        default=source_dir / "LEGO-part-inventory.csv",
    )
    parser.add_argument(
        "--source-pdf",
        type=Path,
        default=source_dir / "biglow-buidling-instrction-visual-2.pdf",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_root / "data/media/parts",
    )
    parser.add_argument(
        "--include-xl",
        action="store_true",
        help="also generate optional 1024 px display variants",
    )
    args = parser.parse_args(argv)
    manifest = build_part_image_assets(
        args.inventory_csv,
        args.source_pdf,
        args.output_dir,
        include_xl=args.include_xl,
    )
    print(f"wrote {args.output_dir / '_manifest.json'}")
    print(
        f"  parts={manifest['counts']['parts']} "
        f"pieces={manifest['counts']['pieces']} "
        f"variants={manifest['counts']['variants']}"
    )
    return 0
