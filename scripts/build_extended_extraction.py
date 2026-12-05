"""Build the approved extended-resource extraction/OCR/image-layer report (T-068)."""

from __future__ import annotations

import argparse
from pathlib import Path

from bioglow.extended_extraction import (
    build_extended_extraction,
    write_extended_extraction,
)
from bioglow.ingest.ocr_worker import DockerOcrRunner
from bioglow.source_register import load_source_register

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data" / "ontology" / "extended-learning-source-register.json"
OUTPUT = ROOT / "data" / "ontology" / "extended-learning-extraction.json"
MEDIA = ROOT / "data" / "media" / "extended-learning"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ocr",
        choices=("docker", "none"),
        default="docker",
        help="Use the existing PaddleOCR Docker worker, or record OCR gaps.",
    )
    parser.add_argument(
        "--image",
        default="bioglow-ocr:latest",
        help="Docker OCR image tag to use.",
    )
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--media", type=Path, default=MEDIA)
    args = parser.parse_args(argv)
    register = load_source_register(REGISTER)
    runner = (
        DockerOcrRunner(image=args.image) if args.ocr == "docker" else None
    )
    batch = build_extended_extraction(
        register,
        ROOT,
        args.media.resolve(),
        ocr_runner=runner,
        dpi=args.dpi,
    )
    write_extended_extraction(batch, args.output.resolve())
    print(f"wrote {args.output} ({len(batch.layers)} layers)")


if __name__ == "__main__":
    main()
