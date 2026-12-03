"""Build or rebuild the Chroma + FTS5 index from ``data/chunks/*.jsonl``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.embed import FastEmbedEmbedder  # noqa: E402
from bioglow.retrieval import Index  # noqa: E402


def load_chunks(chunks_dir: Path) -> list[dict[str, object]]:
    chunks: list[dict[str, object]] = []
    for path in sorted(chunks_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Index BIOGLOW chunks.")
    parser.add_argument("--chunks", type=Path, default=None)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--chroma", type=Path, default=None)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    chunks_dir = args.chunks or (settings.data_dir / "chunks")
    chunks = load_chunks(chunks_dir)
    index = Index(
        db_path=args.db or settings.db_path,
        chroma_dir=args.chroma or settings.chroma_dir,
        embedder=FastEmbedEmbedder(),
    )
    stats = index.rebuild(chunks) if args.rebuild else index.build(chunks)
    print(
        f"{'rebuilt' if args.rebuild else 'indexed'} {stats.chunks} chunks "
        f"(vector={stats.vector_count}, fts={stats.fts_count}, "
        f"duplicate_vectors={stats.duplicate_vectors})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
