"""Render and OCR the scanned build books.

The host renders pages with PyMuPDF and delegates the PaddleOCR pass to the
Docker worker. No Paddle dependency is installed on the host.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, cast

from bioglow.config import Settings

OCR_PAGE_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class RenderedPage:
    page: int
    png_path: Path
    width: float
    height: float
    width_px: int
    height_px: int
    dpi: int


def render_pages(
    pdf_path: Path,
    doc_id: str,
    out_dir: Path,
    *,
    dpi: int = 300,
) -> list[RenderedPage]:
    """Render every page to ``page-{n}.png`` and report both pixel and point size."""
    import pymupdf

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[RenderedPage] = []
    document = pymupdf.open(pdf_path)  # type: ignore[no-untyped-call]
    try:
        for number, page in enumerate(document, start=1):  # type: ignore[arg-type, var-annotated]
            pixmap = page.get_pixmap(dpi=dpi)
            png_path = out_dir / f"page-{number}.png"
            pixmap.save(png_path)
            rendered.append(
                RenderedPage(
                    page=number,
                    png_path=png_path,
                    width=float(page.rect.width),
                    height=float(page.rect.height),
                    width_px=int(pixmap.width),
                    height_px=int(pixmap.height),
                    dpi=dpi,
                )
            )
    finally:
        document.close()  # type: ignore[no-untyped-call]
    return rendered


def _is_improbable_ocr_span(
    text: str, confidence: float, block_type: str = "text"
) -> bool:
    """Reject tiny inspection artifacts in diagram/header OCR blocks."""
    if block_type not in {"header", "image"}:
        return False
    if re.fullmatch(r"0{4,}", text) or re.fullmatch(r"[18]{5,}", text):
        return True
    if confidence < 0.50 and re.fullmatch(r"[A-Za-z]", text):
        return True
    if confidence < 0.50 and re.fullmatch(r"[Oo]{1,2}", text):
        return True
    return bool(confidence < 0.35 and re.fullmatch(r"\d+", text))


def normalize_page(
    blocks: Sequence[Mapping[str, Any]],
    *,
    doc_id: str,
    source_path: str,
    page: int,
    width: float,
    height: float,
    width_px: int,
    height_px: int,
    dpi: int,
    threshold: float = 0.80,
) -> dict[str, Any]:
    """Turn raw OCR blocks into the stored page record.

    Blocks arrive in the model's reading order and are kept in that order.
    Bounding boxes are scaled from rendered pixels back to PDF points so
    citations and the text-PDF extractor share one coordinate space.
    Confidence is weighted by text length, so empty diagram boxes do not
    drag a text page's mean down.
    """
    x_scale = width / width_px if width_px else 0.0
    y_scale = height / height_px if height_px else 0.0
    normalized: list[dict[str, Any]] = []
    texts: list[str] = []
    weighted = 0.0
    weight = 0

    for order, block in enumerate(blocks):
        text = " ".join(str(block.get("text", "")).split())
        confidence = float(block.get("confidence", 0.0) or 0.0)
        x0, y0, x1, y1 = (float(value) for value in block.get("bbox", [0, 0, 0, 0]))
        normalized_block: dict[str, Any] = {
            "order": order,
            "bbox": [
                round(x0 * x_scale, 2),
                round(y0 * y_scale, 2),
                round(x1 * x_scale, 2),
                round(y1 * y_scale, 2),
            ],
            "text": text,
            "confidence": round(confidence, 4),
            "type": str(block.get("type", "text")),
        }
        spans: list[dict[str, Any]] = []
        for span in block.get("spans", []):
            try:
                sx0, sy0, sx1, sy1 = (float(value) for value in span["bbox"])
                span_confidence = float(span.get("confidence", 0.0) or 0.0)
            except (KeyError, TypeError, ValueError):
                continue
            span_text = " ".join(str(span.get("text", "")).split())
            if not span_text or _is_improbable_ocr_span(
                span_text,
                span_confidence,
                str(block.get("type", "text")),
            ):
                continue
            spans.append(
                {
                    "text": span_text,
                    "bbox": [
                        round(sx0 * x_scale, 2),
                        round(sy0 * y_scale, 2),
                        round(sx1 * x_scale, 2),
                        round(sy1 * y_scale, 2),
                    ],
                    "confidence": round(span_confidence, 4),
                }
            )
        if spans:
            normalized_block["spans"] = spans
        normalized.append(normalized_block)
        if text:
            texts.append(text)
            weighted += confidence * len(text)
            weight += len(text)

    mean_confidence = round(weighted / weight, 4) if weight else 0.0
    flags: list[str] = []
    if not texts:
        flags.append("no_text")
    if mean_confidence < threshold:
        flags.append("low_confidence")

    return {
        "schema_version": OCR_PAGE_SCHEMA_VERSION,
        "doc_id": doc_id,
        "source_path": source_path,
        "page": page,
        "width": width,
        "height": height,
        "width_px": width_px,
        "height_px": height_px,
        "dpi": dpi,
        "blocks": normalized,
        "text": "\n".join(texts),
        "mean_confidence": mean_confidence,
        "low_confidence": "low_confidence" in flags,
        "flags": flags,
    }


def parse_paddle_blocks(payload: Any) -> list[dict[str, Any]]:
    """Convert a PaddleOCR PP-StructureV3 result to raw reading-order blocks.

    PaddleOCR 3.x returns layout blocks in ``parsing_res_list`` (LayoutBlock
    objects with ``bbox``/``content``/``label`` attributes, or their serialized
    ``block_bbox``/``block_content``/``block_label`` form). Per-block
    confidence is not on the layout block; it is mapped back from the word-level
    ``overall_ocr_res`` (``rec_texts``/``rec_scores``/``rec_boxes``) by bbox
    containment. Word text, boxes, and scores are also retained as ``spans`` so
    downstream step detection can distinguish large diagram numerals from
    small part-count labels. A flattened result (no layout blocks) falls back
    to the word list directly.
    """
    data = _unwrap_payload(payload)
    ordered: list[tuple[Any, dict[str, Any]]] = []
    for index, item in enumerate(_as_sequence(data.get("parsing_res_list"))):
        bbox = _first_field(item, "bbox", "block_bbox")
        if bbox is None:
            continue
        order = _first_field(item, "order_index", "block_order")
        ordered.append(
            (
                order if order is not None else index,
                {
                    "bbox": [float(value) for value in bbox],
                    "text": str(_first_field(item, "content", "block_content") or ""),
                    "confidence": 0.0,
                    "type": str(_first_field(item, "label", "block_label") or "text"),
                },
            )
        )

    if not ordered:
        return _flat_ocr_blocks(data)

    ordered.sort(key=lambda pair: pair[0])
    blocks = [block for _, block in ordered]

    ocr = data.get("overall_ocr_res")
    if isinstance(ocr, Mapping):
        texts = _as_sequence(ocr.get("rec_texts"))
        scores = _as_sequence(ocr.get("rec_scores"))
        boxes = _as_sequence(ocr.get("rec_boxes"))
        for block in blocks:
            block["spans"] = _block_spans(block["bbox"], texts, scores, boxes)
            block["confidence"] = _block_confidence(block["bbox"], texts, scores, boxes)

    return blocks


def _block_spans(
    bbox: list[float],
    texts: list[Any],
    scores: list[Any],
    boxes: list[Any],
) -> list[dict[str, Any]]:
    """Keep OCR word boxes inside a layout block for later fine-grained parsing."""
    bx0, by0, bx1, by1 = bbox
    spans: list[dict[str, Any]] = []
    for text, score, box in zip(texts, scores, boxes, strict=False):
        try:
            word_bbox = [float(value) for value in box]
            confidence = float(score)
        except (TypeError, ValueError):
            continue
        if len(word_bbox) < 4:
            continue
        center_x = (word_bbox[0] + word_bbox[2]) / 2
        center_y = (word_bbox[1] + word_bbox[3]) / 2
        text_value = str(text).strip()
        if text_value and bx0 <= center_x <= bx1 and by0 <= center_y <= by1:
            spans.append(
                {
                    "text": text_value,
                    "bbox": word_bbox[:4],
                    "confidence": confidence,
                }
            )
    return spans


def _flat_ocr_blocks(data: Mapping[str, Any]) -> list[dict[str, Any]]:
    ocr = data.get("overall_ocr_res")
    if not isinstance(ocr, Mapping):
        ocr = data
    texts = _as_sequence(ocr.get("rec_texts"))
    scores = _as_sequence(ocr.get("rec_scores"))
    boxes = _as_sequence(ocr.get("rec_boxes"))
    blocks: list[dict[str, Any]] = []
    for text, score, box in zip(texts, scores, boxes, strict=False):
        blocks.append(
            {
                "bbox": [float(value) for value in box],
                "text": str(text),
                "confidence": float(score),
                "type": "text",
            }
        )
    return blocks


def _first_field(item: Any, *names: str) -> Any:
    for name in names:
        value = _field(item, name)
        if value is not None:
            return value
    return None


def _block_confidence(
    bbox: list[float],
    texts: list[Any],
    scores: list[Any],
    boxes: list[Any],
) -> float:
    """Length-weighted mean of the word scores whose box falls inside ``bbox``."""
    bx0, by0, bx1, by1 = bbox
    weighted = 0.0
    weight = 0
    for text, score, box in zip(texts, scores, boxes, strict=False):
        try:
            parts = [float(value) for value in box]
        except (TypeError, ValueError):
            continue
        if len(parts) < 4:
            continue
        center_x = (parts[0] + parts[2]) / 2
        center_y = (parts[1] + parts[3]) / 2
        if not (bx0 <= center_x <= bx1 and by0 <= center_y <= by1):
            continue
        length = len(str(text).strip())
        if length:
            weighted += float(score) * length
            weight += length
    return round(weighted / weight, 4) if weight else 0.0


def _unwrap_payload(payload: Any) -> dict[str, Any]:
    if isinstance(payload, Mapping):
        nested = payload.get("res")
        if isinstance(nested, Mapping):
            return dict(nested)
        return dict(payload)
    data = getattr(payload, "json", None)
    if callable(data):
        data = data()
    if isinstance(data, Mapping):
        return _unwrap_payload(data)
    return {}


def _field(item: Any, name: str) -> Any:
    if isinstance(item, Mapping):
        return item.get(name)
    return getattr(item, name, None)


def _as_sequence(value: Any) -> list[Any]:
    if isinstance(value, (list, tuple)):
        return list(value)
    if value is None or isinstance(value, (str, bytes, Mapping)):
        return []
    # numpy arrays and other iterables duck-type to a list without an import.
    try:
        return list(value)
    except TypeError:
        return []


class OcrRunner(Protocol):
    def __call__(
        self, image_paths: Sequence[Path]
    ) -> Mapping[int, Sequence[Mapping[str, Any]]]:
        """Return raw OCR blocks keyed by 1-based page number."""


@dataclass(frozen=True)
class OcrSummary:
    doc_id: str
    source_path: str
    page_count: int
    processed: int
    skipped: int
    flagged_pages: list[int]
    mean_confidence: float
    summary_path: Path


def run_ocr(
    pdf_path: Path,
    doc_id: str,
    source_path: str,
    raw_dir: Path,
    *,
    runner: OcrRunner,
    dpi: int = 300,
    threshold: float = 0.80,
    force: bool = False,
    now: Callable[[], datetime] | None = None,
) -> OcrSummary:
    """Render, OCR, and store one ``page-{n}.json`` per page plus ``ocr.json``."""
    rendered = render_pages(pdf_path, doc_id, raw_dir, dpi=dpi)
    pending = [
        page
        for page in rendered
        if force or not _page_is_current(raw_dir / f"page-{page.page}.json", page)
    ]

    if pending:
        blocks_by_page = runner([page.png_path for page in pending])
        for page in pending:
            if page.page not in blocks_by_page:
                raise RuntimeError(
                    f"OCR runner returned no result for page {page.page}"
                )
            record = normalize_page(
                blocks_by_page[page.page],
                doc_id=doc_id,
                source_path=source_path,
                page=page.page,
                width=page.width,
                height=page.height,
                width_px=page.width_px,
                height_px=page.height_px,
                dpi=dpi,
                threshold=threshold,
            )
            (raw_dir / f"page-{page.page}.json").write_text(
                json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    records = [
        _load_page(raw_dir / f"page-{page.page}.json") for page in rendered
    ]
    flagged_pages = [int(record["page"]) for record in records if record["low_confidence"]]
    mean_confidence = (
        round(sum(float(record["mean_confidence"]) for record in records) / len(records), 4)
        if records
        else 0.0
    )
    timestamp = (now or (lambda: datetime.now(UTC)))().isoformat(timespec="seconds")
    summary_path = raw_dir / "ocr.json"
    summary_path.write_text(
        json.dumps(
            {
                "doc_id": doc_id,
                "source_path": source_path,
                "page_count": len(rendered),
                "dpi": dpi,
                "threshold": threshold,
                "processed_at": timestamp,
                "mean_confidence": mean_confidence,
                "flagged_pages": flagged_pages,
                "pages": [
                    {
                        "page": record["page"],
                        "mean_confidence": record["mean_confidence"],
                        "low_confidence": record["low_confidence"],
                        "blocks": len(record["blocks"]),
                        "flags": record["flags"],
                    }
                    for record in records
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return OcrSummary(
        doc_id=doc_id,
        source_path=source_path,
        page_count=len(rendered),
        processed=len(pending),
        skipped=len(rendered) - len(pending),
        flagged_pages=flagged_pages,
        mean_confidence=mean_confidence,
        summary_path=summary_path,
    )


def _page_is_current(path: Path, rendered: RenderedPage) -> bool:
    if not path.is_file():
        return False
    try:
        record = _load_page(path)
    except (json.JSONDecodeError, OSError):
        return False
    return (
        record.get("schema_version") == OCR_PAGE_SCHEMA_VERSION
        and
        record.get("page") == rendered.page
        and record.get("dpi") == rendered.dpi
        and record.get("width_px") == rendered.width_px
        and record.get("height_px") == rendered.height_px
    )


def _load_page(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


CommandRunner = Callable[[Sequence[str], Path], None]


def _run_subprocess(command: Sequence[str], output_dir: Path) -> None:
    subprocess.run(list(command), check=True)


class DockerOcrRunner:
    """Run the PaddleOCR container and read its per-page block JSON."""

    def __init__(
        self,
        *,
        image: str = "bioglow-ocr:latest",
        command_runner: CommandRunner | None = None,
    ) -> None:
        self.image = image
        self._run = command_runner or _run_subprocess

    def build_command(
        self,
        input_dir: Path,
        output_dir: Path,
        pages: Sequence[int],
    ) -> list[str]:
        return [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{Path(input_dir).resolve()}:/input:ro",
            "-v",
            f"{Path(output_dir).resolve()}:/output",
            # Persist the Paddle model weights across runs so they are not
            # re-downloaded for every document.
            "-v",
            "bioglow-paddlex-cache:/root/.paddlex",
            self.image,
            "--input",
            "/input",
            "--output",
            "/output",
            "--pages",
            ",".join(str(page) for page in pages),
        ]

    def __call__(
        self, image_paths: Sequence[Path]
    ) -> Mapping[int, Sequence[Mapping[str, Any]]]:
        paths = list(image_paths)
        if not paths:
            return {}
        input_dir = paths[0].parent
        pages = [_page_number(path) for path in paths]
        with tempfile.TemporaryDirectory(prefix="bioglow-ocr-") as tmp:
            output_dir = Path(tmp)
            self._run(self.build_command(input_dir, output_dir, pages), output_dir)
            blocks: dict[int, list[Mapping[str, Any]]] = {}
            for page in pages:
                payload = _load_page(output_dir / f"page-{page}.json")
                blocks[page] = list(payload.get("blocks", []))
        return blocks


def _page_number(path: Path) -> int:
    return int(path.stem.rsplit("-", 1)[1])


# Mirrors bioglow.ingest.pdf.DOC_IDS. Kept local so the Docker worker can
# import this module without pulling in PyMuPDF.
SCANNED_DOC_IDS = {
    "biglow-buidling-instrction-visual-1.pdf": "build-visual-1",
    "biglow-buidling-instrction-visual-2.pdf": "build-visual-2",
}


@dataclass(frozen=True)
class ScannedDocument:
    doc_id: str
    source_path: str
    sha256: str
    pdf_path: Path


def scanned_documents(settings: Settings) -> list[ScannedDocument]:
    manifest_path = settings.data_dir / "manifest.json"
    manifest = cast(
        dict[str, Any], json.loads(manifest_path.read_text(encoding="utf-8"))
    )
    documents: list[ScannedDocument] = []
    for entry in sorted(manifest.get("files", []), key=lambda item: str(item["path"])):
        if entry.get("kind") != "pdf_scanned":
            continue
        source_path = str(entry["path"])
        pdf_path = settings.source_dir / source_path
        documents.append(
            ScannedDocument(
                _scanned_doc_id(pdf_path),
                source_path,
                str(entry.get("sha256", "")),
                pdf_path,
            )
        )
    return documents


def _scanned_doc_id(path: Path) -> str:
    if path.name in SCANNED_DOC_IDS:
        return SCANNED_DOC_IDS[path.name]
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def run_cli(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
    runner: OcrRunner | None = None,
) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Render and OCR the scanned build books."
    )
    parser.add_argument("--doc", default=None, help="comma-separated document IDs")
    parser.add_argument("--all", action="store_true", help="process every scanned book")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--force", action="store_true", help="re-OCR existing pages")
    parser.add_argument(
        "--render-only", action="store_true", help="render PNGs without running OCR"
    )
    parser.add_argument("--image", default="bioglow-ocr:latest")
    args = parser.parse_args(argv)

    resolved = settings or Settings.from_env()
    try:
        available = scanned_documents(resolved)
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: cannot read manifest: {exc}", file=sys.stderr)
        return 2

    if args.doc:
        selected_ids = {item.strip() for item in args.doc.split(",") if item.strip()}
        known = {document.doc_id for document in available}
        unknown = selected_ids - known
        if unknown:
            print(
                f"error: unknown document(s): {', '.join(sorted(unknown))}",
                file=sys.stderr,
            )
            return 2
        selected = [
            document for document in available if document.doc_id in selected_ids
        ]
    else:
        selected = available

    if not selected:
        print("error: no scanned documents found", file=sys.stderr)
        return 2

    ocr_runner = runner or DockerOcrRunner(image=args.image)
    failures = 0
    for document in selected:
        raw_dir = resolved.data_dir / "raw" / document.doc_id
        try:
            if args.render_only:
                pages = render_pages(
                    document.pdf_path, document.doc_id, raw_dir, dpi=args.dpi
                )
                print(f"{document.doc_id}: {len(pages)} pages rendered")
            else:
                summary = run_ocr(
                    document.pdf_path,
                    document.doc_id,
                    document.source_path,
                    raw_dir,
                    runner=ocr_runner,
                    dpi=args.dpi,
                    threshold=args.threshold,
                    force=args.force,
                )
                print(
                    f"{document.doc_id}: {summary.page_count} pages, "
                    f"{summary.processed} processed, {summary.skipped} skipped, "
                    f"{len(summary.flagged_pages)} flagged"
                )
        except Exception as exc:  # keep going so every document is reported
            failures += 1
            print(f"{document.doc_id}: {exc}", file=sys.stderr)
    return 1 if failures else 0
