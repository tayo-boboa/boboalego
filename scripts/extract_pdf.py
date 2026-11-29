"""Extract text-layer PDFs into data/raw/{doc_id}/pages.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.pdf import extract_all  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract text-layer PDFs.")
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    source = args.source or settings.source_dir
    out = args.out or (settings.data_dir / "raw")

    summaries = extract_all(source, out)
    print(f"extracted {len(summaries)} documents")
    for summary in summaries:
        print(
            f"  {summary['doc_id']}: {summary['pages']} pages, "
            f"{summary['records']} records, {summary['headings']} headings, "
            f"{summary['tables']} tables"
        )
    skipped_path = out / "skipped.json"
    if skipped_path.is_file():
        skipped = json.loads(skipped_path.read_text(encoding="utf-8"))
        print(f"  skipped {len(skipped['documents'])} sources (see {skipped_path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
