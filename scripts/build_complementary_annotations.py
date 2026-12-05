from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bioglow.complementary_annotations import (  # noqa: E402
    build_complementary_annotations,
    write_complementary_annotations,
)
from bioglow.ingest.ocr_worker import DockerOcrRunner  # noqa: E402
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER = ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
OUTPUT = ROOT / "data" / "ontology" / "complementary-page-annotations.json"
CACHE = ROOT / "data" / "cache" / "complementary"
DEFAULT_SOURCE_CACHE = (
    Path(os.environ.get("TEMP", "C:/Users/temi_/AppData/Local/Temp"))
    / "opencode"
    / "boboalego-snapshots"
)

# Filenames captured during the T-076 first-pass review. They are private cache
# inputs only; nothing here is committed.
SNAPSHOT_FILES = {
    "XLR-001-S001": "rainforest.bin",
    "XLR-002-S001": "wwf-guide.bin",
    "XLR-003-S001": "pbs.bin",
    "XLR-004-S001": "exploratorium.bin",
    "XLR-004-S002": "exploratorium-snacks.bin",
    "XLR-005-S001": "btc.bin",
    "XLR-005-S002": "btc-courses.bin",
    "XLR-006-S001": "iop.bin",
    "XLR-006-S002": "iop-pdf.bin",
}

BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
)
EDGE_CHANNEL = "msedge"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_verified(source: Path, destination: Path, expected: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    if _sha256(destination) != expected:
        raise SystemExit(f"hash changed for {source}")


def _download(url: str, destination: Path, expected: str) -> None:
    import urllib.request

    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request) as response:
        destination.write_bytes(response.read())
    if _sha256(destination) != expected:
        raise SystemExit(f"downloaded hash mismatch for {url}")


def _prepare_html_pdf(html_path: Path, url: str, destination: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit(
            "Playwright is required to prepare HTML snapshots; "
            "install it with `pip install playwright`."
        ) from exc
    text = html_path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<base[^>]*>", "", text, flags=re.IGNORECASE)
    tag = f'<base href="{url}">'
    if re.search(r"<head[^>]*>", text, re.IGNORECASE):
        text = re.sub(r"(<head[^>]*>)", r"\1" + tag, text, count=1, flags=re.IGNORECASE)
    else:
        text = tag + text
    html_path.write_text(text, encoding="utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=EDGE_CHANNEL, headless=True)
        context = browser.new_context(
            user_agent=BROWSER_USER_AGENT,
            viewport={"width": 1440, "height": 900},
        )
        page = context.new_page()
        try:
            page.goto(
                html_path.resolve().as_uri(),
                wait_until="networkidle",
                timeout=90000,
            )
            height = int(page.evaluate("document.documentElement.scrollHeight"))
            for offset in range(0, height, 700):
                page.evaluate(f"window.scrollTo(0,{offset})")
                page.wait_for_timeout(100)
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_timeout(1000)
            page.pdf(
                path=str(destination),
                format="A4",
                print_background=True,
                prefer_css_page_size=False,
            )
        finally:
            browser.close()
    if not destination.is_file():
        raise SystemExit(f"HTML print failed for {html_path.name}")


def prepare(
    register_path: Path,
    source_cache: Path,
    cache: Path,
    *,
    force: bool = False,
) -> dict[str, Path]:
    register = load_source_register(register_path)
    snapshots = {snapshot.snapshot_id: snapshot for snapshot in register.snapshots}
    prepared: dict[str, Path] = {}
    for snapshot_id in sorted(snapshots):
        snapshot = snapshots[snapshot_id]
        filename = SNAPSHOT_FILES.get(snapshot_id)
        snapshot_dir = cache / snapshot_id
        is_pdf = bool(
            filename and filename.endswith(".bin") and snapshot.media_type == "application/pdf"
        )
        raw_path = snapshot_dir / ("raw.pdf" if is_pdf else "raw.html")
        if filename:
            source = source_cache / filename
            if not raw_path.is_file() or _sha256(raw_path) != snapshot.content_hash:
                if source.is_file():
                    _copy_verified(source, raw_path, snapshot.content_hash)
                else:
                    _download(snapshot.url, raw_path, snapshot.content_hash)
        elif not raw_path.is_file():
            _download(snapshot.url, raw_path, snapshot.content_hash)
        pdf_path = snapshot_dir / "prepared.pdf"
        if snapshot.media_type == "application/pdf":
            if not pdf_path.is_file() or _sha256(pdf_path) != snapshot.content_hash:
                shutil.copyfile(raw_path, pdf_path)
        else:
            html_path = snapshot_dir / "prepared.html"
            if not html_path.is_file() or force:
                shutil.copyfile(raw_path, html_path)
            if not pdf_path.is_file() or force:
                _prepare_html_pdf(html_path, snapshot.url, pdf_path)
        prepared[snapshot_id] = pdf_path
        print(f"{snapshot_id}: {pdf_path.relative_to(ROOT).as_posix()}")
    return prepared


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-cache",
        type=Path,
        default=DEFAULT_SOURCE_CACHE,
        help="Directory holding the T-076 .bin snapshots",
    )
    parser.add_argument(
        "--skip-prepare",
        action="store_true",
        help="Reuse prepared PDFs already in the private cache",
    )
    parser.add_argument(
        "--force-prepare",
        action="store_true",
        help="Re-render HTML snapshots even when prepared PDFs exist",
    )
    parser.add_argument("--no-ocr", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    register = load_source_register(REGISTER)
    if args.skip_prepare:
        prepared = {
            snapshot.snapshot_id: CACHE / snapshot.snapshot_id / "prepared.pdf"
            for snapshot in register.snapshots
        }
    else:
        prepared = prepare(REGISTER, args.source_cache, CACHE, force=args.force_prepare)
    batch = build_complementary_annotations(
        register,
        prepared,
        CACHE,
        root=ROOT,
        ocr_runner=None if args.no_ocr else DockerOcrRunner(image="bioglow-ocr:latest"),
    )
    write_complementary_annotations(batch, args.output)
    summary = batch.summary
    print(
        f"wrote {args.output.relative_to(ROOT).as_posix()}: "
        f"{summary['page_layer_count']} pages, "
        f"{summary['image_asset_count']} assets, "
        f"{summary['description_count']} descriptions, "
        f"{summary['region_count']} regions"
    )


if __name__ == "__main__":
    main()
