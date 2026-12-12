"""Offline structural replay of an assistance dataset (ADR-0025).

Never calls a provider, opens a socket, or needs a key. Exit codes:
0 when no record fails, 1 when any record fails, 2 on a verification error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.assistance_export import (  # noqa: E402
    ExportError,
    replay_dataset,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Replay an assistance dataset offline."
    )
    parser.add_argument("--dataset", required=True)
    parser.add_argument(
        "--report-root", default=str(REPO_ROOT / "data" / "reports")
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="print the report without saving it",
    )
    args = parser.parse_args(argv)

    try:
        report = replay_dataset(
            Path(args.dataset),
            report_root=Path(args.report_root),
            write=not args.no_write,
        )
    except ExportError as error:
        print(f"replay failed: {error}", file=sys.stderr)
        return 2

    print(json.dumps(report["counts"], indent=2))
    print(f"records: {report['record_count']}")
    if report.get("report_path"):
        print(f"report: {report['report_path']}")
    return 1 if report["counts"]["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
