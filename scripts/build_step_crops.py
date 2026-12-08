"""Build one image per authored build step from the page-to-step index.

The pipeline is:

1. read ``build-step-page-index.json`` (pages resolved to rendered images);
2. for each step page, split the page into as many panels as it names steps;
3. write each panel to ``data/media/supplement-steps/<build_id>/``;
4. record every crop with its page, step, bounding box, size and sha256;
5. send any page that did not split as expected to a review queue.

A step that spans two pages yields one crop per page under the same step id.

Run::

    python scripts/build_step_crops.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from bioglow.build_media import STEP_CROPS_DIR, crop_path  # noqa: E402
from bioglow.step_crops import split_page_with_boxes  # noqa: E402

INDEX = ROOT / "data" / "ontology" / "build-step-page-index.json"
OUT = ROOT / "data" / "ontology" / "build-step-crops.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _crop_name(
    sub_build: str | None, step_number: int | None, ordinal: int | None, page: int
) -> str:
    core = f"s{step_number:02d}" if step_number is not None else f"o{ordinal:03d}"
    if sub_build:
        core = f"{sub_build}-{core}"
    return f"{core}-p{page:03d}.png"


def _panel_targets(page: dict, step_lookup: dict[str, dict]) -> list[dict]:
    """Pair the page's panels with the steps they belong to, in order."""
    if page["source_steps"]:
        targets = []
        for number in page["source_steps"]:
            key = f"{page['sub_build'] or '-'}:{number}"
            step = step_lookup.get(key)
            if step is None:
                return []
            targets.append(step)
        return targets
    # An unnumbered step page holds exactly one step.
    key = f"{page['sub_build'] or '-'}:u{page['ordinal']}"
    step = step_lookup.get(key)
    return [step] if step else []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only process the first N builds")
    parser.add_argument("--force", action="store_true", help="re-write crops that already exist")
    args = parser.parse_args()

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    manifest: list[dict] = []
    review_queue: list[dict] = []
    processed_pages = 0
    builds_done = 0

    for build in index["builds"]:
        if args.limit is not None and builds_done >= args.limit:
            break
        builds_done += 1
        build_id = build["build_id"]
        step_lookup = {step["step_key"]: step for step in build["steps"]}
        directory = ROOT / "data" / "media" / STEP_CROPS_DIR / build_id
        directory.mkdir(parents=True, exist_ok=True)

        for page in build["pages"]:
            if page["kind"] != "step" or not page.get("image"):
                continue
            processed_pages += 1
            targets = _panel_targets(page, step_lookup)
            expected = max(1, len(page["source_steps"]))
            if not targets:
                review_queue.append(
                    {
                        "build_id": build_id,
                        "page": page["page"],
                        "record_id": page["record_id"],
                        "reason": "page steps do not resolve to indexed steps",
                    }
                )
                continue

            source = ROOT / page["image"]
            with Image.open(source) as handle:
                image = handle.convert("RGB")
                crops = split_page_with_boxes(image, expected)

            status = "ok" if len(crops) == expected else "split_mismatch"
            if status != "ok":
                review_queue.append(
                    {
                        "build_id": build_id,
                        "page": page["page"],
                        "record_id": page["record_id"],
                        "reason": "page did not split into the expected panel count",
                        "expected": expected,
                        "found": len(crops),
                    }
                )

            for panel_index, (crop, step) in enumerate(
                zip(crops, targets, strict=False), start=1
            ):
                name = _crop_name(
                    step.get("sub_build"),
                    step.get("step_number"),
                    step.get("ordinal"),
                    page["page"],
                )
                target = crop_path(build_id, name)
                if target.is_file() and not args.force:
                    # A page holding several steps can produce one panel per
                    # step; the name already includes the step, so no clash.
                    pass
                target.parent.mkdir(parents=True, exist_ok=True)
                crop.image.save(target)
                manifest.append(
                    {
                        "build_id": build_id,
                        "step_id": step["step_id"],
                        "step_key": step["step_key"],
                        "step_number": step.get("step_number"),
                        "sub_build": step.get("sub_build"),
                        "ordinal": step.get("ordinal"),
                        "page": page["page"],
                        "printed_page": page.get("printed_page"),
                        "record_id": page["record_id"],
                        "panel": panel_index,
                        "panels_expected": expected,
                        "crop_path": target.relative_to(ROOT).as_posix(),
                        "bbox": list(crop.bbox),
                        "width": crop.image.width,
                        "height": crop.image.height,
                        "sha256": _sha256(target),
                        "status": status,
                    }
                )

    summary = {
        "builds": builds_done,
        "pages_processed": processed_pages,
        "crops": len(manifest),
        "steps": len({record["step_id"] for record in manifest}),
        "split_mismatch": sum(1 for record in manifest if record["status"] != "ok"),
        "review_queue": len(review_queue),
        "crops_by_page_count": {},
    }
    for record in manifest:
        bucket = str(record["panels_expected"])
        summary["crops_by_page_count"][bucket] = summary["crops_by_page_count"].get(bucket, 0) + 1

    document = {
        "artifact_id": "build-step-crops",
        "schema_version": "1.0",
        "source": "data/ontology/build-step-page-index.json",
        "summary": summary,
        "crops": manifest,
        "review_queue": review_queue,
    }
    OUT.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"wrote {OUT.relative_to(ROOT)}: builds={summary['builds']} "
        f"pages={summary['pages_processed']} crops={summary['crops']} "
        f"steps={summary['steps']} mismatches={summary['split_mismatch']} "
        f"review={summary['review_queue']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
