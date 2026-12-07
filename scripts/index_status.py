"""Write or verify the derived index status against the live database."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.index_projection import (  # noqa: E402
    derive_index_status,
    load_index_status,
    status_divergence,
    write_index_status,
)
from bioglow.ingest.chunk import EMBEDDING_MODEL  # noqa: E402
from bioglow.retrieval import Index  # noqa: E402


class _NoEmbedder:
    """The status reader never embeds; fail loudly if it is asked to."""

    model_name = EMBEDDING_MODEL

    def embed_documents(self, texts: object) -> list[list[float]]:
        raise RuntimeError("status derivation must not embed")

    def embed_query(self, text: str) -> list[float]:
        raise RuntimeError("status derivation must not embed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Derive or check index status.")
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--chroma", type=Path, default=None)
    parser.add_argument("--status", type=Path, default=None)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if not (args.write or args.check):
        parser.error("choose --write or --check")

    settings = Settings.from_env()
    status_path = args.status or (settings.data_dir / "status" / "index.json")
    index = Index(
        db_path=args.db or settings.db_path,
        chroma_dir=args.chroma or settings.chroma_dir,
        embedder=_NoEmbedder(),
    )
    actual = derive_index_status(index)
    if args.write:
        write_index_status(status_path, actual)
        print(
            f"wrote {status_path}: {actual['chunks']} chunks, "
            f"hash {actual['chunk_id_hash'][:12]}"
        )
    if args.check:
        if not status_path.is_file():
            print(f"error: missing status file {status_path}", file=sys.stderr)
            return 1
        problems = status_divergence(load_index_status(status_path), actual)
        if problems:
            print("status divergence:", file=sys.stderr)
            for problem in problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print(f"status matches the live database: {actual['chunks']} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
