"""Build or rebuild the Chroma + FTS5 index from ``data/chunks/*.jsonl``.

Chunks are projected from the canonical ontology and the build-to-session map
before indexing. Existing vectors are reused when the chunk text is unchanged,
so a metadata-only projection rebuild never needs the embedding model.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.config import Settings  # noqa: E402
from bioglow.index_projection import (  # noqa: E402
    derive_index_status,
    project_chunks,
    write_index_status,
)
from bioglow.ingest.chunk import EMBEDDING_MODEL  # noqa: E402
from bioglow.ingest.embed import FastEmbedEmbedder  # noqa: E402
from bioglow.retrieval import Index  # noqa: E402


class _NoEmbedder:
    """Placeholder until a missing vector actually needs the model."""

    model_name = EMBEDDING_MODEL

    def embed_documents(self, texts: object) -> list[list[float]]:
        raise RuntimeError("no embeddings were supplied")

    def embed_query(self, text: str) -> list[float]:
        raise RuntimeError("no embeddings were supplied")


def load_chunks(chunks_dir: Path) -> list[dict[str, object]]:
    chunks: list[dict[str, object]] = []
    for path in sorted(chunks_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def _embeddings_for(
    index: Index,
    chunks: list[dict[str, object]],
    *,
    reuse: bool,
) -> list[list[float]] | None:
    if not reuse:
        index.embedder = FastEmbedEmbedder()
        return None
    ids = [str(chunk["chunk_id"]) for chunk in chunks]
    stored = index.embeddings_by_id(ids)
    missing = [chunk for chunk in chunks if str(chunk["chunk_id"]) not in stored]
    if missing:
        embedder = FastEmbedEmbedder()
        vectors = embedder.embed_documents([str(chunk["text"]) for chunk in missing])
        for chunk, vector in zip(missing, vectors, strict=True):
            stored[str(chunk["chunk_id"])] = vector
        index.embedder = embedder
    return [stored[str(chunk["chunk_id"])] for chunk in chunks]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Index BIOGLOW chunks.")
    parser.add_argument("--chunks", type=Path, default=None)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--chroma", type=Path, default=None)
    parser.add_argument("--status", type=Path, default=None)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument(
        "--no-project",
        action="store_true",
        help="index raw chunks without ontology projection",
    )
    parser.add_argument(
        "--no-reuse-embeddings",
        action="store_true",
        help="embed every chunk instead of reusing stored vectors",
    )
    parser.add_argument(
        "--no-status",
        action="store_true",
        help="do not rewrite the derived status file",
    )
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    chunks_dir = args.chunks or (settings.data_dir / "chunks")
    chunks = load_chunks(chunks_dir)
    if not args.no_project:
        chunks = project_chunks(chunks)
    index = Index(
        db_path=args.db or settings.db_path,
        chroma_dir=args.chroma or settings.chroma_dir,
        embedder=_NoEmbedder(),
    )
    embeddings = _embeddings_for(
        index,
        chunks,
        reuse=not args.no_reuse_embeddings,
    )
    stats = (
        index.rebuild(chunks, embeddings=embeddings)
        if args.rebuild
        else index.build(chunks, embeddings=embeddings)
    )
    print(
        f"{'rebuilt' if args.rebuild else 'indexed'} {stats.chunks} chunks "
        f"(vector={stats.vector_count}, fts={stats.fts_count}, "
        f"duplicate_vectors={stats.duplicate_vectors})"
    )
    status_path = args.status or (settings.data_dir / "status" / "index.json")
    if not args.no_status:
        write_index_status(status_path, derive_index_status(index))
        print(f"status: {status_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
