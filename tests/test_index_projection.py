from __future__ import annotations

import json
import math
import re
import sys
import tempfile
import unittest
import zlib
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.index_projection import (  # noqa: E402
    chunk_id_hash,
    default_projection_ontology,
    derive_index_status,
    load_index_status,
    project_chunks,
    status_divergence,
    validate_projection,
    write_index_status,
)
from bioglow.retrieval import Index  # noqa: E402

CHUNKS_DIR = REPO_ROOT / "data" / "chunks"
LIVE_DB = REPO_ROOT / "data" / "bioglow.sqlite3"
LIVE_CHROMA = REPO_ROOT / "data" / "chroma"
LIVE_STATUS = REPO_ROOT / "data" / "status" / "index.json"


class FakeEmbedder:
    model_name = "fake-embedder"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * 8
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vector[zlib.crc32(word.encode("utf-8")) % 8] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def load_chunks() -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for path in sorted(CHUNKS_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


@contextmanager
def open_index() -> Iterator[Index]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        yield Index(
            db_path=root / "bioglow.sqlite3",
            chroma_dir=root / "chroma",
            embedder=FakeEmbedder(),
        )


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.chunks = load_chunks()
        cls.ontology = default_projection_ontology()
        cls.projected = project_chunks(cls.chunks, ontology=cls.ontology)
        cls.by_id = {chunk["chunk_id"]: chunk for chunk in cls.projected}

    def test_projection_is_clean(self) -> None:
        self.assertTrue(self.projected)
        self.assertEqual(validate_projection(self.projected, ontology=self.ontology), [])

    def test_every_session_is_present(self) -> None:
        present = {
            chunk["session_id"]
            for chunk in self.projected
            if chunk.get("session_id")
        }
        self.assertEqual(set(self.ontology.session_ids), present)

    def test_build_steps_carry_the_map_session(self) -> None:
        expected = {
            "build-text-1#p002-step01.1": "session-1",
            "build-text-2#p016-step01.1-hub-and-sensor-frame": "session-6",
            "build-text-2#p012-step01.1-lift-research-device": "session-5",
            "build-visual-2#p055-step01": "session-6",
            "build-visual-1#p001-step01": "session-1",
        }
        for chunk_id, session_id in expected.items():
            self.assertEqual(
                self.by_id[chunk_id]["session_id"], session_id, chunk_id
            )

    def test_bag8_visual_chunks_carry_typed_records(self) -> None:
        chunk = self.by_id["build-visual-2#p055-step01"]
        self.assertEqual(chunk["unit_type"], "diagram")
        self.assertEqual(chunk["unit_id"], "build-visual-2#p055-step01")
        self.assertEqual(chunk["visual_role"], "process")
        self.assertEqual(chunk["diagram_type"], "build_step")
        self.assertTrue(chunk["what_it_shows"])
        self.assertTrue(chunk["part_labels"])
        self.assertEqual(len(chunk["visual_units"]), 1)
        visual = chunk["visual_units"][0]
        self.assertEqual(visual["unit_id"], "build-visual-2#p055-step01")
        self.assertEqual(visual["what_it_shows"], chunk["what_it_shows"])

    def test_slide_regions_are_projected_as_typed_records(self) -> None:
        chunk = self.by_id["slides-5#s03#c01"]
        self.assertEqual(chunk["session_id"], "session-5")
        region_ids = sorted(
            visual["unit_id"] for visual in chunk["visual_units"]
        )
        self.assertEqual(
            region_ids,
            [
                "slides-5#s03#r-lift-photo",
                "slides-5#s03#r-rainforest-globe",
            ],
        )
        for visual in chunk["visual_units"]:
            self.assertEqual(visual["unit_type"], "region")
            self.assertTrue(visual["visual_role"])
            self.assertTrue(visual["what_it_shows"])

    def test_activity_units_are_projected(self) -> None:
        chunk = self.by_id["slides-1#s05#c01"]
        self.assertIn("activity-1-1", chunk["unit_ids"])
        self.assertIn("slides-1#s05", chunk["unit_ids"])
        self.assertTrue(
            any(unit_id.startswith("slides-1#media-") for unit_id in chunk["unit_ids"])
        )
        self.assertEqual(chunk["activity_kind"], "curriculum_task")

    def test_projection_is_deterministic(self) -> None:
        again = project_chunks(
            list(reversed(self.chunks)),
            ontology=self.ontology,
        )
        self.assertEqual(again, self.projected)

    def test_chunk_id_hash_is_order_independent(self) -> None:
        ids = [chunk["chunk_id"] for chunk in self.projected]
        self.assertEqual(chunk_id_hash(ids), chunk_id_hash(reversed(ids)))
        self.assertEqual(len(chunk_id_hash(ids)), 64)

    def test_nothing_is_sessionless_without_a_reason(self) -> None:
        for chunk in self.projected:
            if not chunk.get("session_id"):
                self.assertTrue(
                    chunk.get("sessionless_reason"), chunk["chunk_id"]
                )


class StatusTests(unittest.TestCase):
    def test_status_is_derived_from_the_live_index(self) -> None:
        with open_index() as index:
            index.build(
                [
                    {
                        "chunk_id": "unit#a",
                        "doc_id": "unit",
                        "source_path": "",
                        "doc_type": "pdf",
                        "title": "A",
                        "session": None,
                        "session_id": "session-1",
                        "text": "alpha",
                        "visibility": "kid",
                        "approved": True,
                        "age_band": "all",
                        "embedding_model": "fake-embedder",
                    },
                    {
                        "chunk_id": "unit#b",
                        "doc_id": "unit",
                        "source_path": "",
                        "doc_type": "pdf",
                        "title": "B",
                        "session": None,
                        "session_id": "session-2",
                        "text": "beta",
                        "visibility": "kid",
                        "approved": True,
                        "age_band": "all",
                        "embedding_model": "fake-embedder",
                    },
                ]
            )
            status = derive_index_status(index)

        self.assertEqual(status["chunks"], 2)
        self.assertEqual(status["vector_count"], 2)
        self.assertEqual(status["fts_count"], 2)
        self.assertEqual(status["chunk_id_hash"], chunk_id_hash(["unit#a", "unit#b"]))
        self.assertEqual(status["embedding_model"], "fake-embedder")
        self.assertEqual(status_divergence(status, status), [])

    def test_divergence_is_reported(self) -> None:
        expected = {
            "chunk_id_hash": "a" * 64,
            "chunks": 2,
            "vector_count": 2,
            "fts_count": 2,
            "duplicate_vectors": 0,
            "embedding_model": "fake-embedder",
        }
        actual = {**expected, "chunks": 3, "chunk_id_hash": "b" * 64}
        problems = status_divergence(expected, actual)
        self.assertTrue(any(problem.startswith("chunks:") for problem in problems))
        self.assertTrue(
            any(problem.startswith("chunk_id_hash:") for problem in problems)
        )

    def test_status_round_trip(self) -> None:
        status = {
            "schema_version": "1",
            "chunk_id_hash": chunk_id_hash(["unit#a"]),
            "chunks": 1,
            "vector_count": 1,
            "fts_count": 1,
            "duplicate_vectors": 0,
            "embedding_model": "fake-embedder",
            "ids": ["unit#a"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.json"
            write_index_status(path, status)
            self.assertEqual(load_index_status(path), status)


@unittest.skipUnless(
    LIVE_DB.is_file() and LIVE_CHROMA.is_dir() and LIVE_STATUS.is_file(),
    "live index and status are not present",
)
class LiveStatusTests(unittest.TestCase):
    def test_stored_status_matches_the_live_database(self) -> None:
        index = Index(
            db_path=LIVE_DB,
            chroma_dir=LIVE_CHROMA,
            embedder=FakeEmbedder(),
        )
        actual = derive_index_status(index)
        problems = status_divergence(load_index_status(LIVE_STATUS), actual)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(actual["chunks"], 1713)
        self.assertEqual(len(actual["ids"]), actual["chunks"])


if __name__ == "__main__":
    unittest.main()
