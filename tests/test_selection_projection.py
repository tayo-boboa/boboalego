from __future__ import annotations

import json
import math
import re
import sys
import tempfile
import unittest
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.retrieval import Index  # noqa: E402
from bioglow.vocabulary.projection import (  # noqa: E402
    project_selection_rationales,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402

PILOT_PATH = REPO_ROOT / "data" / "ontology" / "bag7-selection-rationales.json"
CHUNKS_PATH = REPO_ROOT / "data" / "chunks" / "build-text-2.jsonl"
MOTOR_STEP = "build-text-2#p014-step12.1-lift-research-device"
PLATE_STEP = "build-text-2#p012-step01.1-lift-research-device"
PIN_STEP = "build-text-2#p016-step30-lift-research-device"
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


def production_chunks() -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class SelectionProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not PILOT_PATH.is_file():
            raise unittest.SkipTest("Bag 7 pilot data is not present")
        cls.registry = load_vocabulary(PILOT_PATH)
        cls.original = production_chunks()
        cls.projected = project_selection_rationales(cls.registry, cls.original)
        cls.by_id = {chunk["chunk_id"]: chunk for chunk in cls.projected}
        cls.original_by_id = {chunk["chunk_id"]: chunk for chunk in cls.original}

    def test_projection_preserves_order_and_chunk_ids(self) -> None:
        self.assertEqual(
            [chunk["chunk_id"] for chunk in self.projected],
            [chunk["chunk_id"] for chunk in self.original],
        )

    def test_projection_is_deterministic(self) -> None:
        again = project_selection_rationales(self.registry, self.original)

        self.assertEqual(again, self.projected)

    def test_motor_rationale_is_projected_into_its_build_step(self) -> None:
        chunk = self.by_id[MOTOR_STEP]

        self.assertIn("powers the lift research device", chunk["text"])
        self.assertIn("rat:bag7:step12.1-electric-motor", chunk["text"])
        self.assertIn("fn:bag7:step12.1-electric-motor", chunk["text"])
        self.assertIn(
            "rat:bag7:step12.1-electric-motor", chunk["selection_rationale_ids"]
        )
        self.assertIn(
            "fn:bag7:step12.1-electric-motor",
            chunk["selection_function_claim_ids"],
        )
        self.assertEqual(chunk["selection_session_ids"], ["session-5"])
        self.assertEqual(chunk["selection_evidence_locators"][0]["page"], 14)

    def test_platform_rationale_keeps_its_outcome_link(self) -> None:
        chunk = self.by_id["build-text-2#p015-step23.1-lift-research-device"]

        self.assertEqual(chunk["selection_outcome_ids"], ["outcome-5-1"])
        self.assertIn("outcome-5-1", chunk["text"])

    def test_projection_keeps_original_text_and_source_fields(self) -> None:
        for chunk_id, original in self.original_by_id.items():
            projected = self.by_id[chunk_id]
            self.assertTrue(
                projected["text"].startswith(original["text"]), chunk_id
            )
            for field in (
                "chunk_id",
                "doc_id",
                "source_path",
                "page",
                "step",
                "approved",
                "visibility",
                "age_band",
            ):
                self.assertEqual(projected[field], original[field], chunk_id)

    def test_steps_without_a_rationale_are_unchanged(self) -> None:
        for chunk_id in (PLATE_STEP, PIN_STEP):
            self.assertEqual(self.by_id[chunk_id], self.original_by_id[chunk_id])
            self.assertNotIn("selection_rationale_ids", self.by_id[chunk_id])

    def test_unreviewed_rationale_is_not_projected(self) -> None:
        seed = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
        motor = next(
            rationale
            for rationale in seed["selection_rationales"]
            if rationale["rationale_id"] == "rat:bag7:step12.1-electric-motor"
        )
        motor["review_state"] = "needs_review"

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "seed.json"
            path.write_text(json.dumps(seed), encoding="utf-8")
            registry = load_vocabulary(path)
            projected = project_selection_rationales(registry, self.original)

        chunk = next(item for item in projected if item["chunk_id"] == MOTOR_STEP)
        self.assertEqual(chunk, self.original_by_id[MOTOR_STEP])
        self.assertNotIn("rat:bag7:step12.1-electric-motor", chunk["text"])
        self.assertNotIn("selection_rationale_ids", chunk)

    def test_fts_retrieval_finds_the_motor_rationale_step(self) -> None:
        chunk = self.by_id[MOTOR_STEP]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
            root = Path(temp_dir)
            index = Index(
                db_path=root / "bioglow.sqlite3",
                chroma_dir=root / "chroma",
                embedder=FakeEmbedder(),
            )
            index.build([chunk])

            hits = index.fts_search("powers")

        self.assertEqual([hit.chunk_id for hit in hits], [MOTOR_STEP])
        self.assertEqual(hits[0].metadata["doc_id"], "build-text-2")


if __name__ == "__main__":
    unittest.main()
