"""Page, text-layer, image-asset, and visual-region annotations for the six
complementary source families (T-078).

The source bytes and rendered/extracted images stay in the git-ignored private
cache. This module stores only derived metadata: page locators, text-layer
block/span boxes, image asset hashes and boxes, and reviewed visual regions.
No source or unit is approved by this annotation layer.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from bioglow.complementary_visual_seeds import (
    DESCRIPTION_SEEDS,
    OMITTED_LAYER_IDS,
    OMITTED_LAYER_REASONS,
)
from bioglow.ingest.ocr_worker import OcrRunner, normalize_page, render_pages
from bioglow.manifest import sha256_file
from bioglow.source_register import Snapshot, SourceRegister

SCHEMA_VERSION = "1.0"
ANNOTATION_ID = "complementary-source-page-annotations"
MIN_NATIVE_TEXT_CHARS = 20
TEXT_METHODS = frozenset({"native", "ocr", "none"})
REVIEW_STATES = frozenset({"needs_review", "reviewed"})
DESCRIPTION_METHODS = frozenset({"visual_review"})
PRIVATE_CACHE_PREFIX = "data/cache/complementary"
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
MIN_ASSET_AREA_FRACTION = 0.005
MIN_ASSET_WIDTH_PX = 80
MIN_ASSET_HEIGHT_PX = 60

# Owner decision recorded for this annotation layer only. It does not approve a
# source, a unit, a child-facing release, or redistribution of the source file.
OWNER_DECISIONS = {
    "full_derived_text": True,
    "date": "2026-12-05",
    "reviewer": "owner",
    "scope": "nine complementary-source snapshots",
    "statement": (
        "Owner approved full derived text for this annotation layer. Source "
        "bytes, HTML responses, rendered pages, and extracted image assets stay "
        "in the private cache and are not committed."
    ),
}
STORAGE_POLICY = {
    "source_bytes": "private_cache",
    "html_snapshots": "private_cache",
    "page_images": "private_cache",
    "image_assets": "private_cache",
    "derived_text": "committed",
    "committed_media": False,
    "manifest_mutated": False,
    "source_approved": False,
    "unit_approved": False,
}


class ComplementaryAnnotationError(ValueError):
    """Raised when the complementary annotation batch fails validation."""


BBox = tuple[float, float, float, float]


@dataclass(frozen=True)
class TextSpan:
    text: str
    bbox: BBox
    confidence: float | None


@dataclass(frozen=True)
class TextBlock:
    order: int
    block_type: str
    bbox: BBox
    text: str
    confidence: float | None
    spans: tuple[TextSpan, ...]


@dataclass(frozen=True)
class PageLayer:
    layer_id: str
    snapshot_id: str
    source_id: str
    page: int
    locator: dict[str, Any]
    width: float
    height: float
    image_path: str
    image_sha256: str
    text_method: str
    text: str
    text_blocks: tuple[TextBlock, ...]
    review_state: str


@dataclass(frozen=True)
class ImageAsset:
    asset_id: str
    layer_id: str
    snapshot_id: str
    source_id: str
    page: int
    bbox: BBox
    bbox_normalized: BBox
    width_px: int
    height_px: int
    area_fraction: float
    image_sha256: str
    media_type: str
    image_path: str
    review_state: str


@dataclass(frozen=True)
class VisualDescription:
    description_id: str
    layer_id: str
    snapshot_id: str
    source_id: str
    page: int
    image_sha256: str
    locator: dict[str, Any]
    short_description: str
    elements: tuple[str, ...]
    method: str
    review_state: str


@dataclass(frozen=True)
class VisualRegion:
    region_id: str
    description_id: str
    layer_id: str
    snapshot_id: str
    source_id: str
    page: int
    asset_id: str | None
    asset_sha256: str | None
    label: str
    bbox: BBox
    bbox_normalized: BBox
    image_sha256: str
    locator: dict[str, Any]
    method: str
    review_state: str


@dataclass(frozen=True)
class SnapshotAnnotation:
    snapshot_id: str
    source_id: str
    media_type: str
    content_hash: str
    storage: str
    prepared_pdf_path: str
    prepared_pdf_sha256: str
    page_count: int


@dataclass(frozen=True)
class ComplementaryAnnotationBatch:
    schema_version: str
    annotation_id: str
    source_register_id: str
    scope: str
    storage_policy: dict[str, Any]
    owner_decisions: dict[str, Any]
    snapshots: tuple[SnapshotAnnotation, ...]
    layers: tuple[PageLayer, ...]
    assets: tuple[ImageAsset, ...]
    descriptions: tuple[VisualDescription, ...]
    regions: tuple[VisualRegion, ...]
    summary: dict[str, Any]


def _root_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _bbox(value: Sequence[Any]) -> BBox:
    if len(value) != 4:
        raise ComplementaryAnnotationError(f"bbox must have four values: {value!r}")
    return (
        round(float(value[0]), 2),
        round(float(value[1]), 2),
        round(float(value[2]), 2),
        round(float(value[3]), 2),
    )


def _normalized(bbox: BBox, width: float, height: float) -> BBox:
    return (
        round(bbox[0] / width, 6),
        round(bbox[1] / height, 6),
        round(bbox[2] / width, 6),
        round(bbox[3] / height, 6),
    )


def _normalized_bbox(value: Sequence[Any]) -> BBox:
    if len(value) != 4:
        raise ComplementaryAnnotationError(f"normalized bbox must have four values: {value!r}")
    return (
        round(float(value[0]), 6),
        round(float(value[1]), 6),
        round(float(value[2]), 6),
        round(float(value[3]), 6),
    )


def _clamp(bbox: BBox, width: float, height: float) -> BBox:
    x0 = round(max(0.0, min(width, bbox[0])), 2)
    y0 = round(max(0.0, min(height, bbox[1])), 2)
    x1 = round(max(0.0, min(width, bbox[2])), 2)
    y1 = round(max(0.0, min(height, bbox[3])), 2)
    if x1 <= x0:
        x1 = round(min(width, x0 + 0.01), 2)
    if y1 <= y0:
        y1 = round(min(height, y0 + 0.01), 2)
    return (x0, y0, x1, y1)


def _clamp_block(block: TextBlock, width: float, height: float) -> TextBlock:
    return TextBlock(
        order=block.order,
        block_type=block.block_type,
        bbox=_clamp(block.bbox, width, height),
        text=block.text,
        confidence=block.confidence,
        spans=tuple(
            TextSpan(
                text=span.text,
                bbox=_clamp(span.bbox, width, height),
                confidence=span.confidence,
            )
            for span in block.spans
        ),
    )


def _inside(bbox: BBox, width: float, height: float, tolerance: float = 0.5) -> bool:
    x0, y0, x1, y1 = bbox
    return (
        -tolerance <= x0 < x1 <= width + tolerance and -tolerance <= y0 < y1 <= height + tolerance
    )


def _native_blocks(page: Any) -> tuple[TextBlock, ...]:
    data = page.get_text("dict")
    blocks: list[TextBlock] = []
    for order, block in enumerate(data.get("blocks", [])):
        if int(block.get("type", 0)) != 0:
            continue
        spans: list[TextSpan] = []
        pieces: list[str] = []
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = " ".join(str(span.get("text", "")).split())
                if not text:
                    continue
                spans.append(
                    TextSpan(
                        text=text,
                        bbox=_bbox(span["bbox"]),
                        confidence=None,
                    )
                )
                pieces.append(text)
        if not pieces:
            continue
        blocks.append(
            TextBlock(
                order=order,
                block_type="text",
                bbox=_bbox(block["bbox"]),
                text=" ".join(pieces),
                confidence=None,
                spans=tuple(spans),
            )
        )
    return tuple(blocks)


def _ocr_blocks(record: Mapping[str, Any]) -> tuple[TextBlock, ...]:
    blocks: list[TextBlock] = []
    for raw in record.get("blocks", []):
        if not isinstance(raw, Mapping):
            continue
        spans: list[TextSpan] = []
        for span in raw.get("spans", []):
            if not isinstance(span, Mapping):
                continue
            spans.append(
                TextSpan(
                    text=" ".join(str(span.get("text", "")).split()),
                    bbox=_bbox(span["bbox"]),
                    confidence=round(float(span.get("confidence", 0.0)), 4),
                )
            )
        blocks.append(
            TextBlock(
                order=int(raw.get("order", len(blocks))),
                block_type=str(raw.get("type", "text")),
                bbox=_bbox(raw["bbox"]),
                text=" ".join(str(raw.get("text", "")).split()),
                confidence=round(float(raw.get("confidence", 0.0)), 4),
                spans=tuple(spans),
            )
        )
    return tuple(blocks)


def _asset_candidates(page: Any, width: float, height: float) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    seen: set[tuple[int, BBox]] = set()
    for info in page.get_image_info(xrefs=True):
        xref = int(info.get("xref") or 0)
        if xref <= 0:
            continue
        width_px = int(info.get("width") or 0)
        height_px = int(info.get("height") or 0)
        if width_px < MIN_ASSET_WIDTH_PX or height_px < MIN_ASSET_HEIGHT_PX:
            continue
        raw_bbox = _bbox(info["bbox"])
        bbox: BBox = (
            round(max(0.0, min(width, raw_bbox[0])), 2),
            round(max(0.0, min(height, raw_bbox[1])), 2),
            round(max(0.0, min(width, raw_bbox[2])), 2),
            round(max(0.0, min(height, raw_bbox[3])), 2),
        )
        if not _inside(bbox, width, height, tolerance=0.0):
            continue
        area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
        fraction = area / (width * height) if width and height else 0.0
        if fraction < MIN_ASSET_AREA_FRACTION:
            continue
        key = (xref, bbox)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(
            {
                "xref": xref,
                "bbox": bbox,
                "width_px": width_px,
                "height_px": height_px,
                "area_fraction": round(fraction, 6),
            }
        )
    candidates.sort(key=lambda item: (item["bbox"][1], item["bbox"][0]))
    return candidates


def _write_page_assets(
    document: Any,
    page: Any,
    layer_id: str,
    snapshot: Snapshot,
    page_number: int,
    width: float,
    height: float,
    assets_dir: Path,
    root: Path,
) -> tuple[ImageAsset, ...]:
    assets: list[ImageAsset] = []
    seen_hashes: set[str] = set()
    for index, candidate in enumerate(_asset_candidates(page, width, height), start=1):
        extracted = document.extract_image(candidate["xref"])
        raw = extracted.get("image")
        if not raw:
            continue
        digest = hashlib.sha256(raw).hexdigest()
        if digest in seen_hashes:
            continue
        seen_hashes.add(digest)
        extension = str(extracted.get("ext", "png")).lower()
        if extension not in {"png", "jpeg", "jpg", "bmp", "tiff", "gif", "webp"}:
            extension = "png"
        suffix = "jpg" if extension == "jpeg" else extension
        asset_path = assets_dir / f"page-{page_number:03d}-img{index:02d}.{suffix}"
        asset_path.write_bytes(raw)
        media_type = "image/jpeg" if suffix == "jpg" else f"image/{suffix}"
        bbox = candidate["bbox"]
        assets.append(
            ImageAsset(
                asset_id=f"{layer_id}#img{index:02d}",
                layer_id=layer_id,
                snapshot_id=snapshot.snapshot_id,
                source_id=snapshot.source_id,
                page=page_number,
                bbox=bbox,
                bbox_normalized=_normalized(bbox, width, height),
                width_px=int(candidate["width_px"]),
                height_px=int(candidate["height_px"]),
                area_fraction=float(candidate["area_fraction"]),
                image_sha256=digest,
                media_type=media_type,
                image_path=_root_relative(asset_path, root),
                review_state="needs_review",
            )
        )
    return tuple(assets)


def _build_layer(
    document: Any,
    page: Any,
    rendered: Any,
    snapshot: Snapshot,
    page_number: int,
    ocr_record: Mapping[str, Any] | None,
    pages_dir: Path,
    assets_dir: Path,
    root: Path,
) -> tuple[PageLayer, tuple[ImageAsset, ...]]:
    layer_id = f"{snapshot.snapshot_id}#p{page_number:03d}"
    width = float(page.rect.width)
    height = float(page.rect.height)
    native = _native_blocks(page)
    native_text = "\n".join(block.text for block in native if block.text)
    if ocr_record is not None:
        blocks = _ocr_blocks(ocr_record)
        text = str(ocr_record.get("text", ""))
        method = "ocr" if text else "none"
    elif len(native_text) >= MIN_NATIVE_TEXT_CHARS:
        blocks = native
        text = native_text
        method = "native"
    else:
        blocks = native
        text = native_text
        method = "none"
    blocks = tuple(_clamp_block(block, width, height) for block in blocks)
    image_path = _root_relative(rendered.png_path, root)
    assets = _write_page_assets(
        document,
        page,
        layer_id,
        snapshot,
        page_number,
        width,
        height,
        assets_dir,
        root,
    )
    layer = PageLayer(
        layer_id=layer_id,
        snapshot_id=snapshot.snapshot_id,
        source_id=snapshot.source_id,
        page=page_number,
        locator={
            "page": page_number,
            "layer": "page",
            "bbox": [0.0, 0.0, width, height],
        },
        width=width,
        height=height,
        image_path=image_path,
        image_sha256=sha256_file(rendered.png_path),
        text_method=method,
        text=text,
        text_blocks=blocks,
        review_state="needs_review",
    )
    return layer, assets


def _build_descriptions(
    layers: Mapping[str, PageLayer],
    assets: Mapping[str, ImageAsset],
    seeds: Mapping[str, Mapping[str, Any]],
) -> tuple[tuple[VisualDescription, ...], tuple[VisualRegion, ...]]:
    descriptions: list[VisualDescription] = []
    regions: list[VisualRegion] = []
    for layer_id in sorted(seeds):
        layer = layers.get(layer_id)
        if layer is None:
            raise ComplementaryAnnotationError(f"description seed {layer_id!r}: unknown layer")
        seed = seeds[layer_id]
        short = str(seed.get("short", "")).strip()
        elements = tuple(str(value) for value in seed.get("elements", ()))
        if not short:
            raise ComplementaryAnnotationError(
                f"description seed {layer_id!r}: missing short description"
            )
        if not elements:
            raise ComplementaryAnnotationError(f"description seed {layer_id!r}: missing elements")
        description_id = f"{layer_id}#desc"
        review_state = str(seed.get("review_state", "needs_review"))
        descriptions.append(
            VisualDescription(
                description_id=description_id,
                layer_id=layer_id,
                snapshot_id=layer.snapshot_id,
                source_id=layer.source_id,
                page=layer.page,
                image_sha256=layer.image_sha256,
                locator=dict(layer.locator),
                short_description=short,
                elements=elements,
                method="visual_review",
                review_state=review_state,
            )
        )
        for index, raw_region in enumerate(seed.get("regions", ()), start=1):
            asset_id = raw_region.get("asset_id")
            image_sha256 = raw_region.get("image_sha256")
            asset: ImageAsset | None = None
            if asset_id is not None:
                asset = assets.get(str(asset_id))
                if asset is None:
                    raise ComplementaryAnnotationError(
                        f"description seed {layer_id!r}: unknown asset {asset_id!r}"
                    )
                if asset.layer_id != layer_id:
                    raise ComplementaryAnnotationError(
                        f"description seed {layer_id!r}: asset {asset_id!r} "
                        "belongs to another layer"
                    )
            elif image_sha256 is not None:
                matches = [
                    item
                    for item in assets.values()
                    if item.layer_id == layer_id and item.image_sha256.startswith(str(image_sha256))
                ]
                if len(matches) != 1:
                    raise ComplementaryAnnotationError(
                        f"description seed {layer_id!r}: image hash "
                        f"{image_sha256!r} matched {len(matches)} assets"
                    )
                asset = matches[0]
            if asset is not None:
                asset_id = asset.asset_id
                bbox = _bbox(raw_region.get("bbox", asset.bbox))
                asset_sha256: str | None = asset.image_sha256
            else:
                bbox = _bbox(raw_region.get("bbox", ()))
                asset_sha256 = None
            if not _inside(bbox, layer.width, layer.height):
                raise ComplementaryAnnotationError(
                    f"description seed {layer_id!r}: region outside page"
                )
            label = str(raw_region.get("label", "")).strip()
            if not label:
                raise ComplementaryAnnotationError(
                    f"description seed {layer_id!r}: region missing label"
                )
            region_id = f"{layer_id}#r{index:03d}"
            regions.append(
                VisualRegion(
                    region_id=region_id,
                    description_id=description_id,
                    layer_id=layer_id,
                    snapshot_id=layer.snapshot_id,
                    source_id=layer.source_id,
                    page=layer.page,
                    asset_id=str(asset_id) if asset_id is not None else None,
                    asset_sha256=asset_sha256,
                    label=label,
                    bbox=bbox,
                    bbox_normalized=_normalized(bbox, layer.width, layer.height),
                    image_sha256=layer.image_sha256,
                    locator={
                        "page": layer.page,
                        "layer": "page",
                        "bbox": list(bbox),
                    },
                    method="visual_review",
                    review_state=review_state,
                )
            )
    return tuple(descriptions), tuple(regions)


def _summary(
    snapshots: Sequence[SnapshotAnnotation],
    layers: Sequence[PageLayer],
    assets: Sequence[ImageAsset],
    descriptions: Sequence[VisualDescription],
    regions: Sequence[VisualRegion],
    omitted_layer_ids: Sequence[str],
) -> dict[str, Any]:
    return {
        "snapshot_count": len(snapshots),
        "page_layer_count": len(layers),
        "native_text_layers": sum(1 for layer in layers if layer.text_method == "native"),
        "ocr_layers": sum(1 for layer in layers if layer.text_method == "ocr"),
        "text_missing_layers": sum(1 for layer in layers if layer.text_method == "none"),
        "text_block_count": sum(len(layer.text_blocks) for layer in layers),
        "text_span_count": sum(len(block.spans) for layer in layers for block in layer.text_blocks),
        "image_asset_count": len(assets),
        "unique_asset_hashes": len({asset.image_sha256 for asset in assets}),
        "described_layer_count": len(descriptions),
        "description_count": len(descriptions),
        "region_count": len(regions),
        "reviewed_descriptions": sum(1 for item in descriptions if item.review_state == "reviewed"),
        "needs_review_descriptions": sum(
            1 for item in descriptions if item.review_state == "needs_review"
        ),
        "omitted_layer_count": len(omitted_layer_ids),
        "omitted_layer_ids": list(omitted_layer_ids),
        "omitted_layer_reasons": {
            layer_id: OMITTED_LAYER_REASONS.get(layer_id, "explicitly omitted")
            for layer_id in omitted_layer_ids
        },
        "owner_full_text_override": bool(OWNER_DECISIONS.get("full_derived_text", False)),
    }


def replace_snapshot_annotations(
    batch: ComplementaryAnnotationBatch,
    replacement: ComplementaryAnnotationBatch,
    snapshot_id: str,
) -> ComplementaryAnnotationBatch:
    """Replace one snapshot's derived annotation records without touching peers.

    The replacement must contain exactly the named snapshot. Its source identity,
    snapshot hash, media type, storage policy, and page count must match the
    existing record; prepared-PDF and rendered-layer hashes may change when the
    local browser/rendering environment changes.
    """
    existing_snapshots = {
        item.snapshot_id: item for item in batch.snapshots
    }
    replacement_snapshots = [
        item for item in replacement.snapshots if item.snapshot_id == snapshot_id
    ]
    if snapshot_id not in existing_snapshots:
        raise ComplementaryAnnotationError(
            f"cannot replace unknown snapshot {snapshot_id!r}"
        )
    if len(replacement.snapshots) != 1 or len(replacement_snapshots) != 1:
        raise ComplementaryAnnotationError(
            "replacement batch must contain exactly the requested snapshot"
        )
    current = existing_snapshots[snapshot_id]
    new = replacement_snapshots[0]
    stable_fields = (
        "source_id",
        "media_type",
        "content_hash",
        "storage",
        "page_count",
    )
    changed = [
        field for field in stable_fields if getattr(current, field) != getattr(new, field)
    ]
    if changed:
        raise ComplementaryAnnotationError(
            f"snapshot {snapshot_id!r}: source identity changed in {changed}"
        )
    if replacement.source_register_id != batch.source_register_id:
        raise ComplementaryAnnotationError(
            "replacement source_register_id does not match the annotation batch"
        )
    groups = (
        ("layers", replacement.layers),
        ("assets", replacement.assets),
        ("descriptions", replacement.descriptions),
        ("regions", replacement.regions),
    )
    for label, records in groups:
        if any(item.snapshot_id != snapshot_id for item in records):
            raise ComplementaryAnnotationError(
                f"replacement {label} include another snapshot"
            )

    def retain_other(records: tuple[Any, ...]) -> tuple[Any, ...]:
        return tuple(item for item in records if item.snapshot_id != snapshot_id)

    snapshots = tuple(
        sorted(
            (
                *(
                    item
                    for item in batch.snapshots
                    if item.snapshot_id != snapshot_id
                ),
                new,
            ),
            key=lambda item: item.snapshot_id,
        )
    )
    layers = tuple(
        sorted(
            (*retain_other(batch.layers), *replacement.layers),
            key=lambda item: item.layer_id,
        )
    )
    assets = tuple(
        sorted(
            (*retain_other(batch.assets), *replacement.assets),
            key=lambda item: item.asset_id,
        )
    )
    descriptions = tuple(
        sorted(
            (*retain_other(batch.descriptions), *replacement.descriptions),
            key=lambda item: item.description_id,
        )
    )
    regions = tuple(
        sorted(
            (*retain_other(batch.regions), *replacement.regions),
            key=lambda item: item.region_id,
        )
    )
    for label, records, id_field in (
        ("layers", layers, "layer_id"),
        ("assets", assets, "asset_id"),
        ("descriptions", descriptions, "description_id"),
        ("regions", regions, "region_id"),
    ):
        ids = [str(getattr(item, id_field)) for item in records]
        if len(ids) != len(set(ids)):
            raise ComplementaryAnnotationError(
                f"replacement creates duplicate {label} IDs"
            )
    omitted = tuple(str(item) for item in batch.summary.get("omitted_layer_ids", ()))
    return replace(
        batch,
        snapshots=snapshots,
        layers=layers,
        assets=assets,
        descriptions=descriptions,
        regions=regions,
        summary=_summary(snapshots, layers, assets, descriptions, regions, omitted),
    )


def build_complementary_annotations(
    register: SourceRegister,
    prepared_pdfs: Mapping[str, Path],
    media_root: Path,
    *,
    root: Path,
    ocr_runner: OcrRunner | None = None,
    dpi: int = 150,
    seeds: Mapping[str, Mapping[str, Any]] | None = None,
    omitted_layer_ids: Sequence[str] | None = None,
) -> ComplementaryAnnotationBatch:
    """Build page/text/image/visual annotations for the registered snapshots."""
    import pymupdf

    root = Path(root)
    media_root = Path(media_root)
    registered = {snapshot.snapshot_id: snapshot for snapshot in register.snapshots}
    missing = sorted(set(registered) - set(prepared_pdfs))
    extra = sorted(set(prepared_pdfs) - set(registered))
    if missing or extra:
        raise ComplementaryAnnotationError(
            f"prepared PDF coverage mismatch missing={missing} extra={extra}"
        )
    snapshot_records: list[SnapshotAnnotation] = []
    layers: list[PageLayer] = []
    assets: list[ImageAsset] = []
    for snapshot_id in sorted(registered):
        snapshot = registered[snapshot_id]
        if snapshot.storage not in {"metadata_only", "private_cache"}:
            raise ComplementaryAnnotationError(
                f"snapshot {snapshot_id!r}: unsafe storage {snapshot.storage!r}"
            )
        pdf_path = Path(prepared_pdfs[snapshot_id])
        if not pdf_path.is_file():
            raise ComplementaryAnnotationError(f"prepared PDF missing for {snapshot_id!r}")
        pdf_sha256 = sha256_file(pdf_path)
        if snapshot.media_type == "application/pdf" and pdf_sha256 != snapshot.content_hash:
            raise ComplementaryAnnotationError(f"snapshot {snapshot_id!r}: PDF hash changed")
        snapshot_dir = media_root / snapshot_id
        pages_dir = snapshot_dir / "pages"
        assets_dir = snapshot_dir / "assets"
        shutil.rmtree(pages_dir, ignore_errors=True)
        shutil.rmtree(assets_dir, ignore_errors=True)
        assets_dir.mkdir(parents=True, exist_ok=True)
        rendered = render_pages(pdf_path, snapshot_id, pages_dir, dpi=dpi)
        document = pymupdf.open(pdf_path)  # type: ignore[no-untyped-call]
        try:
            native_text: list[str] = []
            for number in range(document.page_count):
                page = document.load_page(number)  # type: ignore[no-untyped-call]
                native_text.append(
                    "\n".join(block.text for block in _native_blocks(page) if block.text)
                )
            pending = [
                page for page in rendered if len(native_text[page.page - 1]) < MIN_NATIVE_TEXT_CHARS
            ]
            ocr_pages: dict[int, dict[str, Any]] = {}
            if pending and ocr_runner is not None:
                blocks = ocr_runner([page.png_path for page in pending])
                by_page = {page.page: page for page in rendered}
                for page_number, page_blocks in blocks.items():
                    page = by_page.get(int(page_number))
                    if page is None:
                        continue
                    ocr_pages[int(page_number)] = normalize_page(
                        page_blocks,
                        doc_id=snapshot_id,
                        source_path=_root_relative(pdf_path, root),
                        page=page.page,
                        width=page.width,
                        height=page.height,
                        width_px=page.width_px,
                        height_px=page.height_px,
                        dpi=page.dpi,
                    )
            for rendered_page in rendered:
                page = document.load_page(rendered_page.page - 1)  # type: ignore[no-untyped-call]
                layer, page_assets = _build_layer(
                    document,
                    page,
                    rendered_page,
                    snapshot,
                    rendered_page.page,
                    ocr_pages.get(rendered_page.page),
                    pages_dir,
                    assets_dir,
                    root,
                )
                layers.append(layer)
                assets.extend(page_assets)
        finally:
            document.close()  # type: ignore[no-untyped-call]
        snapshot_records.append(
            SnapshotAnnotation(
                snapshot_id=snapshot.snapshot_id,
                source_id=snapshot.source_id,
                media_type=snapshot.media_type,
                content_hash=snapshot.content_hash,
                storage=snapshot.storage,
                prepared_pdf_path=_root_relative(pdf_path, root),
                prepared_pdf_sha256=pdf_sha256,
                page_count=len(rendered),
            )
        )
    layers_tuple = tuple(sorted(layers, key=lambda item: item.layer_id))
    assets_tuple = tuple(sorted(assets, key=lambda item: item.asset_id))
    layer_map = {layer.layer_id: layer for layer in layers_tuple}
    asset_map = {asset.asset_id: asset for asset in assets_tuple}
    descriptions, regions = _build_descriptions(
        layer_map, asset_map, DESCRIPTION_SEEDS if seeds is None else seeds
    )
    omitted = tuple(OMITTED_LAYER_IDS if omitted_layer_ids is None else omitted_layer_ids)
    snapshots_tuple = tuple(sorted(snapshot_records, key=lambda item: item.snapshot_id))
    return ComplementaryAnnotationBatch(
        schema_version=SCHEMA_VERSION,
        annotation_id=ANNOTATION_ID,
        source_register_id=register.register_id,
        scope="nine complementary-source snapshots",
        storage_policy=dict(STORAGE_POLICY),
        owner_decisions=dict(OWNER_DECISIONS),
        snapshots=snapshots_tuple,
        layers=layers_tuple,
        assets=assets_tuple,
        descriptions=descriptions,
        regions=regions,
        summary=_summary(
            snapshots_tuple,
            layers_tuple,
            assets_tuple,
            descriptions,
            regions,
            omitted,
        ),
    )


def _parse_text_block(raw: Mapping[str, Any], layer_id: str, problems: list[str]) -> TextBlock:
    try:
        bbox = _bbox(raw["bbox"])
    except (KeyError, TypeError, ValueError, ComplementaryAnnotationError):
        bbox = (0.0, 0.0, 0.0, 0.0)
        problems.append(f"layer {layer_id!r}: bad text block bbox")
    spans: list[TextSpan] = []
    for span in raw.get("spans", []):
        if not isinstance(span, Mapping):
            continue
        try:
            spans.append(
                TextSpan(
                    text=str(span.get("text", "")),
                    bbox=_bbox(span["bbox"]),
                    confidence=(
                        round(float(span["confidence"]), 4)
                        if span.get("confidence") is not None
                        else None
                    ),
                )
            )
        except (KeyError, TypeError, ValueError, ComplementaryAnnotationError):
            problems.append(f"layer {layer_id!r}: bad text span")
    confidence = raw.get("confidence")
    return TextBlock(
        order=int(raw.get("order", 0)),
        block_type=str(raw.get("block_type", "text")),
        bbox=bbox,
        text=str(raw.get("text", "")),
        confidence=(round(float(confidence), 4) if confidence is not None else None),
        spans=tuple(spans),
    )


def load_complementary_annotations(
    path: Path, register: SourceRegister
) -> ComplementaryAnnotationBatch:
    """Load and validate the committed annotation artifact."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ComplementaryAnnotationError("Annotation batch must be an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("unexpected schema_version")
    if str(raw.get("annotation_id", "")) != ANNOTATION_ID:
        problems.append("unexpected annotation_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    storage_policy = raw.get("storage_policy")
    if not isinstance(storage_policy, dict):
        problems.append("missing storage policy")
    else:
        for key in (
            "committed_media",
            "manifest_mutated",
            "source_approved",
            "unit_approved",
        ):
            if storage_policy.get(key) is not False:
                problems.append(f"storage policy {key!r} must be false")
    owner_decisions = raw.get("owner_decisions")
    if not isinstance(owner_decisions, dict):
        problems.append("missing owner decisions")
    else:
        if owner_decisions.get("full_derived_text") is not True:
            problems.append("full derived text decision is not recorded")
        for key in ("reviewer", "date", "scope", "statement"):
            if not str(owner_decisions.get(key, "")).strip():
                problems.append(f"owner decisions missing {key}")
    registered = {snapshot.snapshot_id: snapshot for snapshot in register.snapshots}
    snapshot_items = [item for item in raw.get("snapshots", []) if isinstance(item, dict)]
    snapshots: list[SnapshotAnnotation] = []
    for item in snapshot_items:
        snapshot_id = str(item.get("snapshot_id", ""))
        registrable = registered.get(snapshot_id)
        if registrable is None:
            problems.append(f"snapshot {snapshot_id!r}: not in register")
            continue
        if str(item.get("source_id", "")) != registrable.source_id:
            problems.append(f"snapshot {snapshot_id!r}: source mismatch")
        if str(item.get("content_hash", "")) != registrable.content_hash:
            problems.append(f"snapshot {snapshot_id!r}: content hash mismatch")
        if str(item.get("media_type", "")) != registrable.media_type:
            problems.append(f"snapshot {snapshot_id!r}: media type mismatch")
        storage = str(item.get("storage", ""))
        if storage not in {"metadata_only", "private_cache"}:
            problems.append(f"snapshot {snapshot_id!r}: unsafe storage")
        prepared = str(item.get("prepared_pdf_path", ""))
        if not prepared.startswith(PRIVATE_CACHE_PREFIX):
            problems.append(f"snapshot {snapshot_id!r}: prepared PDF not private")
        snapshots.append(
            SnapshotAnnotation(
                snapshot_id=snapshot_id,
                source_id=str(item.get("source_id", "")),
                media_type=str(item.get("media_type", "")),
                content_hash=str(item.get("content_hash", "")),
                storage=storage,
                prepared_pdf_path=prepared,
                prepared_pdf_sha256=str(item.get("prepared_pdf_sha256", "")),
                page_count=int(item.get("page_count") or 0),
            )
        )
    layers: list[PageLayer] = []
    for item in raw.get("layers", []):
        if not isinstance(item, dict):
            continue
        layer_id = str(item.get("layer_id", ""))
        snapshot = registered.get(str(item.get("snapshot_id", "")))
        if snapshot is None:
            problems.append(f"layer {layer_id!r}: unknown snapshot")
            continue
        if str(item.get("source_id", "")) != snapshot.source_id:
            problems.append(f"layer {layer_id!r}: source mismatch")
        method = str(item.get("text_method", ""))
        if method not in TEXT_METHODS:
            problems.append(f"layer {layer_id!r}: invalid text_method")
        width = float(item.get("width") or 0.0)
        height = float(item.get("height") or 0.0)
        if width <= 0 or height <= 0:
            problems.append(f"layer {layer_id!r}: invalid page size")
        locator = dict(item.get("locator") or {})
        locator_bbox = locator.get("bbox")
        if not isinstance(locator_bbox, list) or len(locator_bbox) != 4:
            problems.append(f"layer {layer_id!r}: invalid locator bbox")
        image_path = str(item.get("image_path", ""))
        if not image_path.startswith(PRIVATE_CACHE_PREFIX):
            problems.append(f"layer {layer_id!r}: page image not private")
        image_sha256 = str(item.get("image_sha256", ""))
        if not HASH_RE.match(image_sha256):
            problems.append(f"layer {layer_id!r}: invalid image hash")
        blocks = tuple(
            _parse_text_block(block, layer_id, problems)
            for block in item.get("text_blocks", [])
            if isinstance(block, dict)
        )
        for block in blocks:
            if not _inside(block.bbox, width, height):
                problems.append(f"layer {layer_id!r}: text block outside page")
            if block.confidence is not None and not 0 <= block.confidence <= 1:
                problems.append(f"layer {layer_id!r}: block confidence out of range")
            for span in block.spans:
                if not _inside(span.bbox, width, height):
                    problems.append(f"layer {layer_id!r}: text span outside page")
                if span.confidence is not None and not 0 <= span.confidence <= 1:
                    problems.append(f"layer {layer_id!r}: span confidence out of range")
        if method == "ocr" and not blocks:
            problems.append(f"layer {layer_id!r}: OCR layer has no blocks")
        if method == "native" and any(block.confidence is not None for block in blocks):
            problems.append(f"layer {layer_id!r}: native block has OCR confidence")
        layers.append(
            PageLayer(
                layer_id=layer_id,
                snapshot_id=str(item.get("snapshot_id", "")),
                source_id=str(item.get("source_id", "")),
                page=int(item.get("page") or 0),
                locator=locator,
                width=width,
                height=height,
                image_path=image_path,
                image_sha256=image_sha256,
                text_method=method,
                text=str(item.get("text", "")),
                text_blocks=blocks,
                review_state=str(item.get("review_state", "")),
            )
        )
    layer_map = {layer.layer_id: layer for layer in layers}
    if len(layer_map) != len(layers):
        problems.append("duplicate layer_id")
    assets: list[ImageAsset] = []
    for item in raw.get("assets", []):
        if not isinstance(item, dict):
            continue
        asset_id = str(item.get("asset_id", ""))
        layer = layer_map.get(str(item.get("layer_id", "")))
        if layer is None:
            problems.append(f"asset {asset_id!r}: unknown layer")
            continue
        try:
            bbox = _bbox(item["bbox"])
            normalized = _normalized_bbox(item["bbox_normalized"])
        except (KeyError, TypeError, ValueError, ComplementaryAnnotationError):
            problems.append(f"asset {asset_id!r}: bad bbox")
            continue
        if not _inside(bbox, layer.width, layer.height):
            problems.append(f"asset {asset_id!r}: bbox outside page")
        expected = _normalized(bbox, layer.width, layer.height)
        if any(abs(a - b) > 1e-6 for a, b in zip(normalized, expected, strict=True)):
            problems.append(f"asset {asset_id!r}: normalized bbox mismatch")
        image_path = str(item.get("image_path", ""))
        if not image_path.startswith(PRIVATE_CACHE_PREFIX):
            problems.append(f"asset {asset_id!r}: asset image not private")
        if not HASH_RE.match(str(item.get("image_sha256", ""))):
            problems.append(f"asset {asset_id!r}: invalid image hash")
        assets.append(
            ImageAsset(
                asset_id=asset_id,
                layer_id=layer.layer_id,
                snapshot_id=layer.snapshot_id,
                source_id=layer.source_id,
                page=layer.page,
                bbox=bbox,
                bbox_normalized=normalized,
                width_px=int(item.get("width_px") or 0),
                height_px=int(item.get("height_px") or 0),
                area_fraction=float(item.get("area_fraction") or 0.0),
                image_sha256=str(item.get("image_sha256", "")),
                media_type=str(item.get("media_type", "")),
                image_path=image_path,
                review_state=str(item.get("review_state", "")),
            )
        )
    asset_map = {asset.asset_id: asset for asset in assets}
    if len(asset_map) != len(assets):
        problems.append("duplicate asset_id")
    descriptions: list[VisualDescription] = []
    for item in raw.get("descriptions", []):
        if not isinstance(item, dict):
            continue
        description_id = str(item.get("description_id", ""))
        layer = layer_map.get(str(item.get("layer_id", "")))
        if layer is None:
            problems.append(f"description {description_id!r}: unknown layer")
            continue
        if str(item.get("image_sha256", "")) != layer.image_sha256:
            problems.append(f"description {description_id!r}: image hash mismatch")
        if dict(item.get("locator") or {}) != layer.locator:
            problems.append(f"description {description_id!r}: locator mismatch")
        method = str(item.get("method", ""))
        if method not in DESCRIPTION_METHODS:
            problems.append(f"description {description_id!r}: invalid method")
        review_state = str(item.get("review_state", ""))
        if review_state not in REVIEW_STATES:
            problems.append(f"description {description_id!r}: invalid review state")
        if any(
            key in item for key in ("ocr_text", "bioglow_alignment", "outcome_ids", "session_ids")
        ):
            problems.append(f"description {description_id!r}: interpretation leak")
        elements = tuple(str(value) for value in item.get("elements", []))
        if not str(item.get("short_description", "")).strip() or not elements:
            problems.append(f"description {description_id!r}: incomplete description")
        descriptions.append(
            VisualDescription(
                description_id=description_id,
                layer_id=layer.layer_id,
                snapshot_id=layer.snapshot_id,
                source_id=layer.source_id,
                page=layer.page,
                image_sha256=str(item.get("image_sha256", "")),
                locator=dict(item.get("locator") or {}),
                short_description=str(item.get("short_description", "")),
                elements=elements,
                method=method,
                review_state=review_state,
            )
        )
    description_map = {item.description_id: item for item in descriptions}
    if len(description_map) != len(descriptions):
        problems.append("duplicate description_id")
    regions: list[VisualRegion] = []
    for item in raw.get("regions", []):
        if not isinstance(item, dict):
            continue
        region_id = str(item.get("region_id", ""))
        description = description_map.get(str(item.get("description_id", "")))
        if description is None:
            problems.append(f"region {region_id!r}: unknown description")
            continue
        layer = layer_map.get(description.layer_id)
        if layer is None:
            problems.append(f"region {region_id!r}: unknown layer")
            continue
        if str(item.get("layer_id", "")) != layer.layer_id:
            problems.append(f"region {region_id!r}: layer mismatch")
        region_asset_id = item.get("asset_id")
        region_asset_sha256 = item.get("asset_sha256")
        if region_asset_id is not None:
            asset = asset_map.get(str(region_asset_id))
            if asset is None:
                problems.append(f"region {region_id!r}: unknown asset")
            elif asset.layer_id != layer.layer_id:
                problems.append(f"region {region_id!r}: asset/layer mismatch")
            elif region_asset_sha256 is not None and str(region_asset_sha256) != asset.image_sha256:
                problems.append(f"region {region_id!r}: asset hash mismatch")
        elif region_asset_sha256 is not None:
            problems.append(f"region {region_id!r}: asset hash without asset id")
        try:
            bbox = _bbox(item["bbox"])
            normalized = _normalized_bbox(item["bbox_normalized"])
        except (KeyError, TypeError, ValueError, ComplementaryAnnotationError):
            problems.append(f"region {region_id!r}: bad bbox")
            continue
        if not _inside(bbox, layer.width, layer.height):
            problems.append(f"region {region_id!r}: bbox outside page")
        expected = _normalized(bbox, layer.width, layer.height)
        if any(abs(a - b) > 1e-6 for a, b in zip(normalized, expected, strict=True)):
            problems.append(f"region {region_id!r}: normalized bbox mismatch")
        if str(item.get("image_sha256", "")) != layer.image_sha256:
            problems.append(f"region {region_id!r}: image hash mismatch")
        if str(item.get("method", "")) != "visual_review":
            problems.append(f"region {region_id!r}: invalid method")
        if str(item.get("review_state", "")) not in REVIEW_STATES:
            problems.append(f"region {region_id!r}: invalid review state")
        if not str(item.get("label", "")).strip():
            problems.append(f"region {region_id!r}: missing label")
        regions.append(
            VisualRegion(
                region_id=region_id,
                description_id=description.description_id,
                layer_id=layer.layer_id,
                snapshot_id=layer.snapshot_id,
                source_id=layer.source_id,
                page=layer.page,
                asset_id=(str(region_asset_id) if region_asset_id is not None else None),
                asset_sha256=(
                    str(region_asset_sha256) if region_asset_sha256 is not None else None
                ),
                label=str(item.get("label", "")),
                bbox=bbox,
                bbox_normalized=normalized,
                image_sha256=str(item.get("image_sha256", "")),
                locator=dict(item.get("locator") or {}),
                method=str(item.get("method", "")),
                review_state=str(item.get("review_state", "")),
            )
        )
    if len({region.region_id for region in regions}) != len(regions):
        problems.append("duplicate region_id")
    expected_snapshots = set(registered)
    if {item.snapshot_id for item in snapshots} != expected_snapshots:
        problems.append("snapshot coverage does not match register")
    for record in snapshots:
        count = sum(1 for layer in layers if layer.snapshot_id == record.snapshot_id)
        if count != record.page_count:
            problems.append(f"snapshot {record.snapshot_id!r}: page coverage mismatch")
    for layer in layers:
        if layer.review_state != "needs_review":
            problems.append(f"layer {layer.layer_id!r}: must remain needs_review")
    missing_descriptions = {
        layer.layer_id
        for layer in layers
        if layer.text_method == "none"
        and layer.layer_id not in description_map
        and layer.layer_id not in set(OMITTED_LAYER_IDS)
    }
    if missing_descriptions:
        problems.append(f"text-missing layers without description: {sorted(missing_descriptions)}")
    if problems:
        raise ComplementaryAnnotationError("; ".join(problems))
    snapshots_tuple = tuple(sorted(snapshots, key=lambda item: item.snapshot_id))
    layers_tuple = tuple(sorted(layers, key=lambda item: item.layer_id))
    assets_tuple = tuple(sorted(assets, key=lambda item: item.asset_id))
    descriptions_tuple = tuple(sorted(descriptions, key=lambda item: item.description_id))
    regions_tuple = tuple(sorted(regions, key=lambda item: item.region_id))
    return ComplementaryAnnotationBatch(
        schema_version=str(raw.get("schema_version", "")),
        annotation_id=str(raw.get("annotation_id", "")),
        source_register_id=str(raw.get("source_register_id", "")),
        scope=str(raw.get("scope", "")),
        storage_policy=dict(raw.get("storage_policy") or {}),
        owner_decisions=dict(raw.get("owner_decisions") or {}),
        snapshots=snapshots_tuple,
        layers=layers_tuple,
        assets=assets_tuple,
        descriptions=descriptions_tuple,
        regions=regions_tuple,
        summary=_summary(
            snapshots_tuple,
            layers_tuple,
            assets_tuple,
            descriptions_tuple,
            regions_tuple,
            OMITTED_LAYER_IDS,
        ),
    )


def annotations_to_dict(batch: ComplementaryAnnotationBatch) -> dict[str, Any]:
    return {
        "schema_version": batch.schema_version,
        "annotation_id": batch.annotation_id,
        "source_register_id": batch.source_register_id,
        "scope": batch.scope,
        "storage_policy": batch.storage_policy,
        "owner_decisions": batch.owner_decisions,
        "snapshots": [asdict(item) for item in batch.snapshots],
        "layers": [asdict(item) for item in batch.layers],
        "assets": [asdict(item) for item in batch.assets],
        "descriptions": [asdict(item) for item in batch.descriptions],
        "regions": [asdict(item) for item in batch.regions],
        "summary": batch.summary,
    }


def write_complementary_annotations(batch: ComplementaryAnnotationBatch, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            annotations_to_dict(batch),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
