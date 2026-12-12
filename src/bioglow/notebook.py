"""Render engineering-notebook pages locally for the session board."""

from __future__ import annotations

from pathlib import Path

import pymupdf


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
    document = pymupdf.open(source_pdf)  # type: ignore[no-untyped-call]
    try:
        if page > document.page_count:
            raise ValueError("notebook page is outside the document")
        pixmap = document[page - 1].get_pixmap(dpi=dpi)
        cache_dir.mkdir(parents=True, exist_ok=True)
        pixmap.save(target)  # type: ignore[no-untyped-call]
    finally:
        document.close()  # type: ignore[no-untyped-call]
    return target
