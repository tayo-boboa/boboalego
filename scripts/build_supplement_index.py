"""Build the coach-only supplement chunks and their index manifest."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.supplement_index import (  # noqa: E402
    DEFAULT_CHUNKS,
    DEFAULT_MANIFEST,
    build_supplement_index,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args(argv)

    manifest = build_supplement_index(
        chunk_path=args.chunks,
        manifest_path=args.manifest,
    )
    summary = manifest["summary"]
    print(
        f"wrote {args.chunks} and {args.manifest}: "
        f"{summary['total_chunks']} chunks "
        f"({summary['lesson_chunks']} lesson, {summary['phase_chunks']} phase, "
        f"{summary['task_chunks']} task, {summary['tip_chunks']} tip, "
        f"{summary['build_activity_chunks']} build activity), "
        f"{summary['aliases_linked']}/{summary['aliases']} aliases linked"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
