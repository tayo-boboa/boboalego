from __future__ import annotations

import contextlib
import math
import os
import re
import sys
import tempfile
import unittest
import zlib
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.embed import FastEmbedEmbedder  # noqa: E402
from bioglow.retrieval import Index, IndexFilters  # noqa: E402

DIMENSIONS = 16


class FakeEmbedder:
    """Token-bucket vectors: overlapping words score higher, no model download."""

    model_name = "fake-embedder"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * DIMENSIONS
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vector[zlib.crc32(word.encode("utf-8")) % DIMENSIONS] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def chunk(
    chunk_id: str,
    text: str,
    *,
    session: int | None = 1,
    visibility: str = "kid",
    doc_id: str = "session-guide",
    **overrides: Any,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "chunk_id": chunk_id,
        "doc_id": doc_id,
        "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
        "source_url": None,
        "doc_type": "pdf",
        "title": text.split()[0],
        "session": session,
        "page": 1,
        "slide": None,
        "step": None,
        "row": None,
        "sheet": None,
        "bbox": [50.0, 50.0, 550.0, 120.0],
        "crop_path": None,
        "text": text,
        "age_band": "all",
        "visibility": visibility,
        "rights_status": "provided",
        "approved": True,
        "retrieved_at": None,
        "sha256": "1d75a04a887f" + "0" * 52,
        "embedding_model": "bge-small-en-v1.5",
        "chunker_version": "1",
    }
    record.update(overrides)
    return record


class CountingEmbedder(FakeEmbedder):
    def __init__(self) -> None:
        self.document_calls = 0

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        self.document_calls += 1
        return super().embed_documents(texts)


@contextlib.contextmanager
def open_index(embedder: FakeEmbedder | None = None) -> Iterator[Index]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        yield Index(
            db_path=root / "bioglow.sqlite3",
            chroma_dir=root / "chroma",
            embedder=embedder or FakeEmbedder(),
        )


CHUNKS = [
    chunk(
        "guide#p001#c01",
        "Session 1: Canopy Connections. The children explore the rainforest canopy.",
    ),
    chunk(
        "guide#p002#c01",
        "Session 2: Creature Creators. Teams build an animal with special features.",
        session=2,
    ),
    chunk(
        "coach#p003#c01",
        "Coach notes about creature creators and assessment checkpoints.",
        session=2,
        visibility="coach",
        doc_id="coach-notes",
    ),
]


class BuildTests(unittest.TestCase):
    def test_build_puts_every_chunk_in_both_indexes(self) -> None:
        with open_index() as index:
            stats = index.build(CHUNKS)

            self.assertEqual(stats.chunks, 3)
            self.assertEqual(stats.vector_count, 3)
            self.assertEqual(stats.fts_count, 3)
            self.assertEqual(stats.duplicate_vectors, 0)
            self.assertEqual(
                index.chunk_ids(),
                ["coach#p003#c01", "guide#p001#c01", "guide#p002#c01"],
            )
            hits = index.fts_search("canopy")
            self.assertEqual([hit.chunk_id for hit in hits], ["guide#p001#c01"])

    def test_vector_search_returns_the_matching_chunk(self) -> None:
        with open_index() as index:
            index.build(CHUNKS)

            hits = index.vector_search("rainforest canopy", limit=2)

            self.assertEqual(hits[0].chunk_id, "guide#p001#c01")
            self.assertEqual(hits[0].metadata["session"], 1)
            self.assertEqual(hits[0].metadata["visibility"], "kid")

    def test_session_and_visibility_filters_apply_to_both_searches(self) -> None:
        with open_index() as index:
            index.build(CHUNKS)
            kid_session_two = IndexFilters(session=2, visibility="kid")

            vector_hits = index.vector_search("creature creators", filters=kid_session_two)
            lexical_hits = index.fts_search("creature creators", filters=kid_session_two)
            coach_hits = index.fts_search(
                "creature creators", filters=IndexFilters(visibility="coach")
            )

            self.assertEqual([hit.chunk_id for hit in vector_hits], ["guide#p002#c01"])
            self.assertEqual([hit.chunk_id for hit in lexical_hits], ["guide#p002#c01"])
            self.assertEqual([hit.chunk_id for hit in coach_hits], ["coach#p003#c01"])

    def test_rebuild_is_idempotent_and_drops_stale_chunks(self) -> None:
        with open_index() as index:
            first = index.build(CHUNKS)
            ids = index.chunk_ids()
            second = index.build(CHUNKS)

            self.assertEqual(index.chunk_ids(), ids)
            self.assertEqual(second.vector_count, first.vector_count)
            self.assertEqual(second.fts_count, first.fts_count)
            self.assertEqual(second.duplicate_vectors, 0)

            rebuilt = index.rebuild(CHUNKS[:1])

            self.assertEqual(rebuilt.chunks, 1)
            self.assertEqual(rebuilt.vector_count, 1)
            self.assertEqual(rebuilt.fts_count, 1)
            self.assertEqual(index.chunk_ids(), ["guide#p001#c01"])
            self.assertEqual(index.fts_search("creature"), [])

    def test_hits_expose_consistent_metadata_types(self) -> None:
        with open_index() as index:
            index.build(CHUNKS)

            for hits in (
                index.vector_search("creature creators"),
                index.fts_search("creature creators"),
            ):
                hit = next(hit for hit in hits if hit.chunk_id == "guide#p002#c01")
                self.assertEqual(hit.metadata["session"], 2)
                self.assertIs(hit.metadata["approved"], True)
                self.assertEqual(hit.metadata["visibility"], "kid")
                self.assertEqual(hit.metadata["age_band"], "all")

    def test_session_id_filter_and_projected_visual_metadata(self) -> None:
        visual = chunk(
            "guide#p004#c01",
            "Session 2 canopy visual lift platform team",
            session=None,
            session_id="session-2",
            unit_id="slides-2#s04",
            unit_type="slide",
            visual_role="example",
            what_it_shows="A lift platform under a rainforest canopy.",
            visual_units=[
                {
                    "unit_id": "slides-2#s04#r1",
                    "unit_type": "region",
                    "what_it_shows": "A lift platform under a rainforest canopy.",
                }
            ],
        )
        with open_index() as index:
            index.build([visual])
            filters = IndexFilters(session_id="session-2", visibility="kid")

            for hits in (
                index.vector_search("rainforest canopy", filters=filters),
                index.fts_search("rainforest canopy", filters=filters),
            ):
                self.assertEqual([hit.chunk_id for hit in hits], ["guide#p004#c01"])
                metadata = hits[0].metadata
                self.assertEqual(metadata["session_id"], "session-2")
                self.assertEqual(metadata["unit_id"], "slides-2#s04")
                self.assertEqual(metadata["what_it_shows"], visual["what_it_shows"])
                self.assertEqual(metadata["visual_units"], visual["visual_units"])

            self.assertEqual(
                index.fts_search("rainforest", filters=IndexFilters(session=2)),
                [],
            )

    def test_non_numeric_build_session_survives_both_indexes(self) -> None:
        record = chunk(
            "build#a",
            "Frame build step for the research device",
            session="session-6",
            session_id="session-6",
            doc_id="build-text-2",
        )
        with open_index() as index:
            index.build([record])
            vector_hits = index.vector_search("research device")
            lexical_hits = index.fts_search("research device")

        for hits in (vector_hits, lexical_hits):
            self.assertEqual(hits[0].metadata["session"], "session-6")
            self.assertEqual(hits[0].metadata["session_id"], "session-6")

    def test_rebuild_with_no_chunks_clears_both_indexes(self) -> None:
        with open_index() as index:
            index.build(CHUNKS)

            stats = index.rebuild([])

            self.assertEqual(
                (stats.chunks, stats.vector_count, stats.fts_count),
                (0, 0, 0),
            )
            self.assertEqual(index.chunk_ids(), [])
            self.assertEqual(index.fts_search("canopy"), [])
            self.assertEqual(index.vector_search("canopy"), [])

    def test_build_accepts_precomputed_embeddings(self) -> None:
        vectors = FakeEmbedder().embed_documents([str(record["text"]) for record in CHUNKS])
        embedder = CountingEmbedder()
        with open_index(embedder) as index:
            stats = index.build(CHUNKS, embeddings=vectors)

            self.assertEqual(embedder.document_calls, 0)
            self.assertEqual(stats.vector_count, 3)
            self.assertEqual(
                [hit.chunk_id for hit in index.vector_search("rainforest canopy", limit=1)],
                ["guide#p001#c01"],
            )

    def test_missing_legacy_visibility_and_age_band_use_safe_defaults(self) -> None:
        record = chunk("legacy#p001", "legacy link snapshot canopy")
        record.pop("visibility")
        record.pop("age_band")
        with open_index() as index:
            index.build([record])

            hits = index.fts_search(
                "canopy",
                filters=IndexFilters(visibility="coach", age_band="all"),
            )

        self.assertEqual([hit.chunk_id for hit in hits], ["legacy#p001"])
        self.assertEqual(hits[0].metadata["visibility"], "coach")
        self.assertEqual(hits[0].metadata["age_band"], "all")

    def test_fts_query_syntax_is_neutralised(self) -> None:
        with open_index() as index:
            index.build(CHUNKS)

            self.assertEqual(
                [hit.chunk_id for hit in index.fts_search('"canopy" OR (')],
                ["guide#p001#c01"],
            )
            self.assertEqual(index.fts_search("!!! ???"), [])


@unittest.skipUnless(
    os.environ.get("BIOGLOW_REAL_EMBEDDINGS") == "1",
    "set BIOGLOW_REAL_EMBEDDINGS=1 to download/run bge-small-en-v1.5",
)
class FastEmbedIntegrationTests(unittest.TestCase):
    def test_bge_small_returns_384_dimensions(self) -> None:
        embedder = FastEmbedEmbedder()

        vectors = embedder.embed_documents(["rainforest canopy", "creature creators"])

        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 384)
        self.assertEqual(len(embedder.embed_query("canopy")), 384)


if __name__ == "__main__":
    unittest.main()
