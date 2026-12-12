"""Convert session PPTX decks to PDF and render full slide pages.

Requires LibreOffice's ``soffice`` on the host. The rendered pages live under
``data/media/deck-slides`` and are served by the session API; the source PPTX
remains the authority.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pymupdf

from bioglow.config import REPO_ROOT

SOURCE = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Team-Curricullum"
    / "Session-Slides"
)
PDF_DIR = REPO_ROOT / "data" / "media" / "deck-pdfs"
IMAGE_DIR = REPO_ROOT / "data" / "media" / "deck-slides"


def soffice() -> Path:
    candidates = (
        Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
        Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("LibreOffice soffice.exe was not found")


def deck_id(pptx: Path) -> str:
    name = pptx.stem
    prefix = "fll-explore-bioglow-session-slides-"
    if not name.startswith(prefix):
        raise ValueError(f"unexpected deck filename: {pptx.name}")
    return f"slides-{name.removeprefix(prefix)}"


def convert(pptx: Path, binary: Path) -> Path:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            str(binary),
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(PDF_DIR),
            str(pptx),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    pdf = PDF_DIR / f"{pptx.stem}.pdf"
    if not pdf.is_file():
        raise RuntimeError(f"LibreOffice did not create {pdf}: {result.stderr}")
    return pdf


def render(pdf: Path, deck: str, dpi: int) -> int:
    target = IMAGE_DIR / deck
    target.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open(pdf)
    try:
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(dpi=dpi)
            pixmap.save(target / f"slide-{index:02d}.png")
        return document.page_count
    finally:
        document.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dpi", type=int, default=150)
    args = parser.parse_args()
    binary = soffice()
    decks = sorted(SOURCE.glob("fll-explore-bioglow-session-slides-*.pptx"))
    for pptx in decks:
        deck = deck_id(pptx)
        pdf = convert(pptx, binary)
        count = render(pdf, deck, args.dpi)
        print(f"{deck}: {count} slides")


if __name__ == "__main__":
    main()
