"""PaddleOCR PP-StructureV3 worker. Runs inside the ``docker/ocr`` image."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bioglow.ingest.ocr_worker import parse_paddle_blocks


def main(argv: list[str] | None = None) -> int:
    from paddleocr import PPStructureV3
    from PIL import Image

    parser = argparse.ArgumentParser(description="PaddleOCR PP-StructureV3 worker")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pages", required=True, help="comma-separated page numbers")
    args = parser.parse_args(argv)

    # Build instructions need layout detection + text only. Disable the heavy
    # table/formula/chart/seal sub-models and use the mobile OCR models so the
    # whole pipeline fits in a small Docker Desktop memory budget.
    pipeline = PPStructureV3(
        use_table_recognition=False,
        use_formula_recognition=False,
        use_chart_recognition=False,
        use_seal_recognition=False,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="PP-OCRv5_mobile_rec",
    )
    args.output.mkdir(parents=True, exist_ok=True)
    for page in [int(part) for part in args.pages.split(",") if part.strip()]:
        image = args.input / f"page-{page}.png"
        with Image.open(image) as opened:
            width_px, height_px = opened.size
        result = pipeline.predict(input=str(image))
        first = result[0] if isinstance(result, (list, tuple)) and result else result
        blocks = parse_paddle_blocks(first)
        (args.output / f"page-{page}.json").write_text(
            json.dumps(
                {
                    "page": page,
                    "width_px": width_px,
                    "height_px": height_px,
                    "blocks": blocks,
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"page {page}: {len(blocks)} blocks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
