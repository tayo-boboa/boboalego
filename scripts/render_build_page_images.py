"""Render page images for build sources that have a PDF but no page PNGs.

Ten sources in the registry ship a building-instruction PDF yet had no
``data/media/supplement-builds/<dir>/page-N.png`` files, so the page index and
the step-crop pipeline skipped them. This script renders every page of those
PDFs at the corpus dpi (150, matching the existing images) and records a
manifest with sizes and hashes.

It is idempotent: a build that already has a ``page-1`` image is left alone
unless ``--force`` is passed.

Run::

    python scripts/render_build_page_images.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.build_media import BUILD_MEDIA_DIR, media_dir  # noqa: E402
from bioglow.ingest.ocr_worker import render_pages  # noqa: E402

REGISTRY = ROOT / "data" / "ontology" / "supplement-build-registry.json"
OUT = ROOT / "data" / "ontology" / "build-page-media.json"
SOURCE_ROOT = ROOT / "docs" / "source"
DPI = 150


def _pdf_index() -> dict[str, Path]:
    return {path.name.lower(): path for path in SOURCE_ROOT.rglob("*.pdf")}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-render builds that already have pages"
    )
    parser.add_argument("--dpi", type=int, default=DPI)
    args = parser.parse_args()

    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    pdfs = _pdf_index()

    rendered_builds = []
    skipped = []
    missing_pdf = []

    for build in registry["builds"]:
        build_id = build["build_id"]
        if build_id not in BUILD_MEDIA_DIR:
            missing_pdf.append(
                {"build_id": build_id, "reason": "no media directory mapping"}
            )
            continue
        directory = media_dir(build_id)
        existing = sorted(directory.glob("page-*.png"))
        if existing and not args.force:
            skipped.append(build_id)
            continue

        source_name = (build.get("source_pdf") or "").strip().lower()
        source_pdf = pdfs.get(source_name)
        if source_pdf is None:
            missing_pdf.append(
                {"build_id": build_id, "reason": f"source PDF not found: {source_name}"}
            )
            continue

        pages = render_pages(source_pdf, build_id, directory, dpi=args.dpi)
        rendered_builds.append(
            {
                "build_id": build_id,
                "source_pdf": source_pdf.relative_to(ROOT).as_posix(),
                "media_dir": directory.relative_to(ROOT).as_posix(),
                "dpi": args.dpi,
                "page_count": len(pages),
                "pages": [
                    {
                        "page": page.page,
                        "path": page.png_path.relative_to(ROOT).as_posix(),
                        "width_px": page.width_px,
                        "height_px": page.height_px,
                        "sha256": _sha256(page.png_path),
                    }
                    for page in pages
                ],
            }
        )
        print(f"rendered {build_id}: {len(pages)} pages from {source_pdf.name}")

    document = {
        "artifact_id": "build-page-media",
        "schema_version": "1.0",
        "dpi": args.dpi,
        "summary": {
            "rendered_builds": len(rendered_builds),
            "skipped_builds": len(skipped),
            "missing_pdf": len(missing_pdf),
            "rendered_pages": sum(b["page_count"] for b in rendered_builds),
        },
        "rendered": rendered_builds,
        "skipped": skipped,
        "missing_pdf": missing_pdf,
    }

    if OUT.is_file():
        previous = json.loads(OUT.read_text(encoding="utf-8"))
        # Keep earlier runs' records so the manifest covers every source, not
        # only the builds rendered in this invocation.
        by_id = {b["build_id"]: b for b in previous.get("rendered", [])}
        by_id.update({b["build_id"]: b for b in rendered_builds})
        document["rendered"] = sorted(by_id.values(), key=lambda b: b["build_id"])
        document["summary"]["rendered_builds"] = len(document["rendered"])
        document["summary"]["rendered_pages"] = sum(
            b["page_count"] for b in document["rendered"]
        )

    OUT.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    summary = document["summary"]
    print(
        f"wrote {OUT.relative_to(ROOT)}: rendered={summary['rendered_builds']} "
        f"pages={summary['rendered_pages']} skipped={summary['skipped_builds']} "
        f"missing_pdf={summary['missing_pdf']}"
    )
    for item in missing_pdf:
        print(f"  missing: {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
