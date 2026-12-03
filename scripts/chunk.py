"""Chunk extracted records into data/chunks/{doc_id}.jsonl."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.chunk import chunk_all  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chunk extracted documents.")
    parser.add_argument("--raw", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--manifest", type=Path, default=None)
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    raw = args.raw or (settings.data_dir / "raw")
    out = args.out or (settings.data_dir / "chunks")
    manifest = args.manifest or (settings.data_dir / "manifest.json")

    summaries = chunk_all(raw, out, manifest)
    total = sum(summary["chunks"] for summary in summaries)
    print(f"chunked {len(summaries)} documents into {total} chunks")
    for summary in summaries:
        print(f"  {summary['doc_id']}: {summary['chunks']} chunks ({summary['doc_type']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
