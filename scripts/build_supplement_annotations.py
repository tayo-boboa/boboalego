"""Extract supplementary build images and derive page-level annotations."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.supplement_images import (  # noqa: E402
    build_supplement_annotations,
    write_supplement_annotations,
)

DEFAULT_OUTPUT = (
    REPO_ROOT / "data" / "ontology" / "supplement-build-annotations.json"
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    document = build_supplement_annotations()
    write_supplement_annotations(document, args.output)
    summary = document["summary"]
    print(
        f"wrote {args.output}: {summary['records']} records "
        f"({summary['tier_1_records']} tier 1, {summary['tier_2_records']} tier 2), "
        f"{summary['tier_3_sources']} tier 3 sources, "
        f"{summary['tier_3_media']} tier 3 media files"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
