"""Generate the committed source manifest."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.manifest import build_manifest, write_manifest  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build data/manifest.json from the source tree.")
    parser.add_argument("--source", type=Path, default=None, help="source directory")
    parser.add_argument("--out", type=Path, default=None, help="output manifest path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = Settings.from_env()
    source = args.source or settings.source_dir
    output = args.out or (settings.data_dir / "manifest.json")

    manifest = build_manifest(source)
    write_manifest(manifest, output)

    stats = manifest["stats"]
    print(f"wrote {output}")
    print(f"  files: {stats['file_count']}")
    print(f"  bytes: {stats['total_bytes']}")
    print(f"  duplicate groups: {stats['duplicate_group_count']}")
    for kind, bucket in stats["by_kind"].items():
        print(f"  {kind}: {bucket['count']} files, {bucket['bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
