"""Render engineering-notebook pages locally for the session board."""

from __future__ import annotations

from pathlib import Path

import fitz  # type: ignore[import-untyped]


def render_pdf_page(
    source_pdf: Path,
    cache_dir: Path,
    page: int,
    *,
    dpi: int = 150,
) -> Path:
    """Render one PDF page to a cached PNG and return its path."""
    if page < 1:
        raise ValueError("PDF page must be positive")
    dpi = max(72, min(300, dpi))
    target = cache_dir / f"page-{page}-{dpi}.png"
    if target.is_file():
        return target
    if not source_pdf.is_file():
        raise FileNotFoundError(source_pdf)
    document = fitz.open(source_pdf)
    try:
        if page > document.page_count:
            raise ValueError("notebook page is outside the document")
        pixmap = document[page - 1].get_pixmap(dpi=dpi)
        cache_dir.mkdir(parents=True, exist_ok=True)
        pixmap.save(target)
    finally:
        document.close()
    return target
