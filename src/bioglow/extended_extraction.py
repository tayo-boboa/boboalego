"""Extraction, OCR, and image-layer batch for approved extended sources (T-068).

The host has no PaddleOCR/PowerPoint renderer available. This module therefore
uses native text plus injected OCR, renders PDF page images, and records
PPTX/XLSX image-layer gaps explicitly rather than fabricating them.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from bioglow.ingest.ocr_worker import normalize_page, render_pages
from bioglow.manifest import sha256_file
from bioglow.source_register import RegisteredSource, SourceRegister

SCHEMA_VERSION = "1.0"
EXTRACTION_ID = "extended-learning-extraction"
MIN_NATIVE_TEXT_CHARS = 20
TEXT_METHODS = frozenset({"native", "ocr", "none"})
OCR_STATUSES = frozenset(
    {"not_required", "not_run", "complete", "partial", "unavailable", "not_applicable"}
)
IMAGE_LAYER_STATUSES = frozenset({"extracted", "partial", "not_extracted"})


class ExtendedExtractionError(ValueError):
    """Raised when an extraction batch fails validation."""


OcrRunner = Callable[
    [Sequence[Path]], Mapping[int, Sequence[Mapping[str, Any]]]
]


@dataclass(frozen=True)
class ExtractedLayer:
    layer_id: str
    source_id: str
    page: int | None
    locator: dict[str, Any]
    text: str
    text_method: str
    ocr_text: str | None
    ocr_confidence: float | None
    image_path: str | None
    image_sha256: str | None
    width: float | None
    height: float | None
    review_state: str


@dataclass(frozen=True)
class ExtractedSource:
    source_id: str
    path: str
    sha256: str
    format: str
    text_extraction_status: str
    ocr_status: str
    image_layer_status: str
    page_count: int
    text_page_count: int
    ocr_page_count: int
    image_layer_count: int
    layer_ids: tuple[str, ...]
    failure_reason: str | None


@dataclass(frozen=True)
class ExtendedExtractionBatch:
    schema_version: str
    extraction_id: str
    source_register_id: str
    scope: str
    sources: tuple[ExtractedSource, ...]
    layers: tuple[ExtractedLayer, ...]
    summary: dict[str, Any]


def _summary(
    sources: Sequence[ExtractedSource], layers: Sequence[ExtractedLayer]
) -> dict[str, Any]:
    return {
        "source_count": len(sources),
        "layer_count": len(layers),
        "text_native_layers": sum(
            1 for layer in layers if layer.text_method == "native"
        ),
        "text_ocr_layers": sum(
            1 for layer in layers if layer.text_method == "ocr"
        ),
        "text_missing_layers": sum(
            1 for layer in layers if layer.text_method == "none"
        ),
        "ocr_not_run_sources": sum(
            1 for source in sources if source.ocr_status == "not_run"
        ),
        "ocr_not_required_sources": sum(
            1 for source in sources if source.ocr_status == "not_required"
        ),
        "image_layers_extracted": sum(
            1 for layer in layers if layer.image_path is not None
        ),
        "sources_without_image_layers": sum(
            1 for source in sources if source.image_layer_status == "not_extracted"
        ),
        "reviewed_layers": sum(
            1 for layer in layers if layer.review_state == "reviewed"
        ),
    }


def _root_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _pdf_source(
    source: RegisteredSource,
    root: Path,
    media_root: Path,
    *,
    ocr_runner: OcrRunner | None,
    dpi: int,
) -> tuple[ExtractedSource, list[ExtractedLayer]]:
    import pymupdf

    source_path = root / source.path
    out_dir = media_root / source.source_id
    rendered = render_pages(source_path, source.source_id, out_dir, dpi=dpi)
    document = pymupdf.open(source_path)  # type: ignore[no-untyped-call]
    texts: list[str] = []
    try:
        for page_number in range(document.page_count):
            page = document.load_page(page_number)  # type: ignore[no-untyped-call]
            texts.append(" ".join(page.get_text("text").split()))
    finally:
        document.close()  # type: ignore[no-untyped-call]
    pending = [
        page
        for page in rendered
        if len(texts[page.page - 1]) < MIN_NATIVE_TEXT_CHARS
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
                doc_id=source.source_id,
                source_path=source.path,
                page=page.page,
                width=page.width,
                height=page.height,
                width_px=page.width_px,
                height_px=page.height_px,
                dpi=page.dpi,
            )
    layers: list[ExtractedLayer] = []
    for page in rendered:
        native = texts[page.page - 1]
        ocr = ocr_pages.get(page.page)
        if ocr is not None:
            text = str(ocr.get("text", ""))
            method = "ocr" if text else "none"
            ocr_text = text or None
            confidence = float(ocr.get("mean_confidence", 0.0)) if text else None
        elif len(native) >= MIN_NATIVE_TEXT_CHARS:
            text = native
            method = "native"
            ocr_text = None
            confidence = None
        else:
            text = native
            method = "none"
            ocr_text = None
            confidence = None
        image_path = _root_relative(page.png_path, root)
        layers.append(
            ExtractedLayer(
                layer_id=f"{source.source_id}#p{page.page:03d}",
                source_id=source.source_id,
                page=page.page,
                locator={
                    "page": page.page,
                    "layer": "page",
                    "bbox": [0.0, 0.0, page.width, page.height],
                },
                text=text,
                text_method=method,
                ocr_text=ocr_text,
                ocr_confidence=confidence,
                image_path=image_path,
                image_sha256=sha256_file(page.png_path),
                width=page.width,
                height=page.height,
                review_state="needs_review",
            )
        )
    if not pending:
        ocr_status = "not_required"
    elif ocr_runner is None:
        ocr_status = "not_run"
    elif len(ocr_pages) == len(pending):
        ocr_status = "complete"
    elif ocr_pages:
        ocr_status = "partial"
    else:
        ocr_status = "unavailable"
    text_status = (
        "complete"
        if all(
            len(text) >= MIN_NATIVE_TEXT_CHARS or (index + 1) in ocr_pages
            for index, text in enumerate(texts)
        )
        else "partial"
    )
    record = ExtractedSource(
        source_id=source.source_id,
        path=source.path,
        sha256=source.sha256,
        format=source.format,
        text_extraction_status=text_status,
        ocr_status=ocr_status,
        image_layer_status="extracted",
        page_count=len(rendered),
        text_page_count=sum(1 for text in texts if text),
        ocr_page_count=len(ocr_pages),
        image_layer_count=len(rendered),
        layer_ids=tuple(layer.layer_id for layer in layers),
        failure_reason=(
            "OCR runner unavailable for low-text pages"
            if ocr_status == "not_run"
            else None
        ),
    )
    return record, layers


def _slides_source(
    source: RegisteredSource, root: Path
) -> tuple[ExtractedSource, list[ExtractedLayer]]:
    from pptx import Presentation

    presentation = Presentation(str(root / source.path))
    layers: list[ExtractedLayer] = []
    for number, slide in enumerate(presentation.slides, start=1):
        parts = []
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                value = " ".join(shape.text_frame.text.split())
                if value:
                    parts.append(value)
        layers.append(
            ExtractedLayer(
                layer_id=f"{source.source_id}#slide{number:03d}",
                source_id=source.source_id,
                page=None,
                locator={"slide": number, "layer": "slide"},
                text=" ".join(parts),
                text_method="native" if parts else "none",
                ocr_text=None,
                ocr_confidence=None,
                image_path=None,
                image_sha256=None,
                width=None,
                height=None,
                review_state="needs_review",
            )
        )
    record = ExtractedSource(
        source_id=source.source_id,
        path=source.path,
        sha256=source.sha256,
        format=source.format,
        text_extraction_status="complete" if layers else "partial",
        ocr_status="not_applicable",
        image_layer_status="not_extracted",
        page_count=len(layers),
        text_page_count=sum(1 for layer in layers if layer.text),
        ocr_page_count=0,
        image_layer_count=0,
        layer_ids=tuple(layer.layer_id for layer in layers),
        failure_reason="PPTX renderer unavailable; slide image layers not extracted",
    )
    return record, layers


def _workbook_source(
    source: RegisteredSource, root: Path
) -> tuple[ExtractedSource, list[ExtractedLayer]]:
    from openpyxl import load_workbook  # type: ignore[import-untyped]

    workbook = load_workbook(root / source.path, read_only=True, data_only=True)
    layers: list[ExtractedLayer] = []
    try:
        for sheet in workbook.worksheets:
            values = []
            for row in sheet.iter_rows(values_only=True):
                for value in row:
                    if value is not None and str(value).strip():
                        values.append(str(value).strip())
            layers.append(
                ExtractedLayer(
                    layer_id=f"{source.source_id}#sheet-{sheet.title}",
                    source_id=source.source_id,
                    page=None,
                    locator={"sheet": sheet.title, "layer": "sheet"},
                    text=" ".join(values),
                    text_method="native" if values else "none",
                    ocr_text=None,
                    ocr_confidence=None,
                    image_path=None,
                    image_sha256=None,
                    width=None,
                    height=None,
                    review_state="needs_review",
                )
            )
    finally:
        workbook.close()
    record = ExtractedSource(
        source_id=source.source_id,
        path=source.path,
        sha256=source.sha256,
        format=source.format,
        text_extraction_status="complete" if layers else "partial",
        ocr_status="not_applicable",
        image_layer_status="not_extracted",
        page_count=len(layers),
        text_page_count=sum(1 for layer in layers if layer.text),
        ocr_page_count=0,
        image_layer_count=0,
        layer_ids=tuple(layer.layer_id for layer in layers),
        failure_reason="XLSX has no image renderer/layer extraction in this batch",
    )
    return record, layers


def build_extended_extraction(
    register: SourceRegister,
    root: Path,
    media_root: Path,
    *,
    ocr_runner: OcrRunner | None = None,
    dpi: int = 150,
) -> ExtendedExtractionBatch:
    """Extract approved sources into text/image layers and an OCR report."""
    root = Path(root)
    approved = [
        source
        for source in register.sources
        if source.approval_state == "approved_for_processing"
    ]
    if not approved:
        raise ExtendedExtractionError("No approved-for-processing sources in register.")
    sources: list[ExtractedSource] = []
    layers: list[ExtractedLayer] = []
    for source in approved:
        if not (root / source.path).is_file():
            raise ExtendedExtractionError(
                f"Source file missing for {source.source_id!r}"
            )
        if sha256_file(root / source.path) != source.sha256:
            raise ExtendedExtractionError(
                f"Source hash changed for {source.source_id!r}"
            )
        if source.format == "pdf":
            record, unit_layers = _pdf_source(
                source,
                root,
                media_root,
                ocr_runner=ocr_runner,
                dpi=dpi,
            )
        elif source.format == "pptx":
            record, unit_layers = _slides_source(source, root)
        elif source.format == "xlsx":
            record, unit_layers = _workbook_source(source, root)
        else:
            raise ExtendedExtractionError(
                f"Unsupported format for {source.source_id!r}"
            )
        sources.append(record)
        layers.extend(unit_layers)
    layers_tuple = tuple(sorted(layers, key=lambda layer: layer.layer_id))
    sources_tuple = tuple(sorted(sources, key=lambda source: source.source_id))
    return ExtendedExtractionBatch(
        schema_version=SCHEMA_VERSION,
        extraction_id=EXTRACTION_ID,
        source_register_id=register.register_id,
        scope="approved extended-learning resources",
        sources=sources_tuple,
        layers=layers_tuple,
        summary=_summary(sources_tuple, layers_tuple),
    )


def load_extended_extraction(
    path: Path, register: SourceRegister
) -> ExtendedExtractionBatch:
    """Load and validate an extraction batch against the approved register."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ExtendedExtractionError("Extraction batch must be an object.")
    problems: list[str] = []
    if str(raw.get("schema_version", "")) != SCHEMA_VERSION:
        problems.append("unexpected schema_version")
    if str(raw.get("extraction_id", "")) != EXTRACTION_ID:
        problems.append("unexpected extraction_id")
    if str(raw.get("source_register_id", "")) != register.register_id:
        problems.append("source_register_id does not match the register")
    by_id = {source.source_id: source for source in register.sources}
    source_items = [
        item for item in raw.get("sources", []) if isinstance(item, dict)
    ]
    layers_items = [
        item for item in raw.get("layers", []) if isinstance(item, dict)
    ]
    sources: list[ExtractedSource] = []
    for item in source_items:
        source_id = str(item.get("source_id", ""))
        source = by_id.get(source_id)
        if source is None:
            problems.append(f"source {source_id!r}: not in register")
            continue
        if source.approval_state != "approved_for_processing":
            problems.append(f"source {source_id!r}: not approved for processing")
        if str(item.get("sha256", "")) != source.sha256:
            problems.append(f"source {source_id!r}: hash mismatch")
        ocr_status = str(item.get("ocr_status", ""))
        if ocr_status not in OCR_STATUSES:
            problems.append(f"source {source_id!r}: invalid OCR status")
        image_status = str(item.get("image_layer_status", ""))
        if image_status not in IMAGE_LAYER_STATUSES:
            problems.append(f"source {source_id!r}: invalid image-layer status")
        sources.append(
            ExtractedSource(
                source_id=source_id,
                path=str(item.get("path", "")),
                sha256=str(item.get("sha256", "")),
                format=str(item.get("format", "")),
                text_extraction_status=str(
                    item.get("text_extraction_status", "")
                ),
                ocr_status=ocr_status,
                image_layer_status=image_status,
                page_count=int(item.get("page_count") or 0),
                text_page_count=int(item.get("text_page_count") or 0),
                ocr_page_count=int(item.get("ocr_page_count") or 0),
                image_layer_count=int(item.get("image_layer_count") or 0),
                layer_ids=tuple(str(value) for value in item.get("layer_ids", [])),
                failure_reason=(
                    str(item["failure_reason"])
                    if item.get("failure_reason") is not None
                    else None
                ),
            )
        )
    layers: list[ExtractedLayer] = []
    for item in layers_items:
        layer_id = str(item.get("layer_id", ""))
        source_id = str(item.get("source_id", ""))
        if source_id not in by_id:
            problems.append(f"layer {layer_id!r}: unknown source")
        method = str(item.get("text_method", ""))
        if method not in TEXT_METHODS:
            problems.append(f"layer {layer_id!r}: invalid text_method")
        confidence = item.get("ocr_confidence")
        if confidence is not None and not 0 <= float(confidence) <= 1:
            problems.append(f"layer {layer_id!r}: OCR confidence out of range")
        if any(key in item for key in ("visual_message", "visual_role", "regions")):
            problems.append(f"layer {layer_id!r}: visual interpretation not allowed")
        if str(item.get("review_state", "")) != "needs_review":
            problems.append(f"layer {layer_id!r}: must remain needs_review")
        image_path = item.get("image_path")
        if image_path is not None and Path(str(image_path)).suffix != ".png":
            problems.append(f"layer {layer_id!r}: image layer must be PNG")
        layers.append(
            ExtractedLayer(
                layer_id=layer_id,
                source_id=source_id,
                page=(int(item["page"]) if item.get("page") is not None else None),
                locator=dict(item.get("locator") or {}),
                text=str(item.get("text", "")),
                text_method=method,
                ocr_text=(
                    str(item["ocr_text"])
                    if item.get("ocr_text") is not None
                    else None
                ),
                ocr_confidence=(
                    float(confidence) if confidence is not None else None
                ),
                image_path=str(image_path) if image_path is not None else None,
                image_sha256=(
                    str(item["image_sha256"])
                    if item.get("image_sha256") is not None
                    else None
                ),
                width=(
                    float(item["width"]) if item.get("width") is not None else None
                ),
                height=(
                    float(item["height"]) if item.get("height") is not None else None
                ),
                review_state=str(item.get("review_state", "")),
            )
        )
    seen: set[str] = set()
    for layer in layers:
        if layer.layer_id in seen:
            problems.append(f"duplicate layer_id {layer.layer_id!r}")
        seen.add(layer.layer_id)
    expected_sources = {source.source_id for source in approved_sources(register)}
    if {source.source_id for source in sources} != expected_sources:
        problems.append("source coverage does not match approved register")
    if problems:
        raise ExtendedExtractionError("; ".join(problems))
    sources_tuple = tuple(sorted(sources, key=lambda item: item.source_id))
    layers_tuple = tuple(sorted(layers, key=lambda item: item.layer_id))
    return ExtendedExtractionBatch(
        schema_version=str(raw.get("schema_version", "")),
        extraction_id=str(raw.get("extraction_id", "")),
        source_register_id=str(raw.get("source_register_id", "")),
        scope=str(raw.get("scope", "")),
        sources=sources_tuple,
        layers=layers_tuple,
        summary=_summary(sources_tuple, layers_tuple),
    )


def approved_sources(register: SourceRegister) -> list[RegisteredSource]:
    return [
        source
        for source in register.sources
        if source.approval_state == "approved_for_processing"
    ]


def extraction_to_dict(batch: ExtendedExtractionBatch) -> dict[str, Any]:
    return {
        "schema_version": batch.schema_version,
        "extraction_id": batch.extraction_id,
        "source_register_id": batch.source_register_id,
        "scope": batch.scope,
        "sources": [asdict(source) for source in batch.sources],
        "layers": [asdict(layer) for layer in batch.layers],
        "summary": batch.summary,
    }


def write_extended_extraction(
    batch: ExtendedExtractionBatch, path: Path
) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(
        json.dumps(
            extraction_to_dict(batch),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
