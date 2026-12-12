"""Export, list, or prune assistance datasets (ADR-0025).

Authoritative local CLI; the coach endpoint calls the same module.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.assistance_export import (  # noqa: E402
    DATASET_ROOT,
    ExportError,
    build_dataset,
    list_datasets,
    prune_datasets,
)
from bioglow.config import Settings  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export assistance traces as a dataset."
    )
    parser.add_argument("--dataset-root", default=str(DATASET_ROOT))
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--prune", action="store_true")
    parser.add_argument("--older-than", type=int, default=None)
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--harness")
    parser.add_argument("--status")
    args = parser.parse_args(argv)

    root = Path(args.dataset_root)

    if args.list:
        print(json.dumps(list_datasets(root), indent=2))
        return 0

    if args.prune:
        if args.older_than is None:
            print("--prune requires --older-than DAYS", file=sys.stderr)
            return 2
        if not args.confirm:
            print(
                "Refusing to prune without --confirm.", file=sys.stderr
            )
            return 2
        removed = prune_datasets(
            root, older_than_days=args.older_than, confirm=True
        )
        print(json.dumps({"removed": removed}, indent=2))
        return 0

    settings = Settings.from_env()
    from bioglow.coach_traces import TraceFilters

    try:
        result = build_dataset(
            settings.data_dir / "assistance-traces.sqlite3",
            output_root=root,
            filters=TraceFilters(
                harness=args.harness, status=args.status
            ),
            retention_days=settings.chat_retention_days,
        )
    except ExportError as error:
        print(f"export failed: {error}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "path": str(result.directory),
                "record_count": result.manifest["record_count"],
                "record_hash_root": result.manifest["record_hash_root"],
                "contains_content": result.manifest["contains_content"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
