from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_chunks import (  # noqa: E402
    ComplementaryChunkError,
    build_complementary_chunks,
    write_complementary_chunks,
)
from bioglow.complementary_review import (  # noqa: E402
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
EVIDENCE_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)
ANNOTATIONS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-page-annotations.json"
)


class ComplementaryChunkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)
        cls.evidence = load_review_evidence(
            EVIDENCE_PATH, cls.register, cls.units
        )
        cls.applied_register, cls.applied_units = apply_review_evidence(
            cls.register, cls.units, cls.evidence
        )
        cls.chunks = build_complementary_chunks(
            cls.applied_register, cls.applied_units, cls.evidence
        )
        cls.by_id = {chunk["chunk_id"]: chunk for chunk in cls.chunks}

    def test_builds_one_chunk_for_every_approved_unit(self) -> None:
        self.assertEqual(len(self.chunks), 63)
        self.assertEqual(
            [chunk["chunk_id"] for chunk in self.chunks],
            sorted(chunk["chunk_id"] for chunk in self.chunks),
        )
        self.assertEqual(
            {chunk["unit_id"] for chunk in self.chunks},
            {unit.unit_id for unit in self.applied_units.units},
        )

    def test_chunk_contract_for_animal_adaptations_unit(self) -> None:
        chunk = self.by_id["XLR-002-U008#c01"]
        self.assertEqual(chunk["doc_id"], "XLR-002-U008")
        self.assertEqual(chunk["unit_id"], "XLR-002-U008")
        self.assertEqual(chunk["source_id"], "XLR-002")
        self.assertEqual(chunk["snapshot_id"], "XLR-002-S001")
        self.assertEqual(chunk["source_path"], "")
        self.assertTrue(str(chunk["source_url"]).startswith("https://"))
        self.assertEqual(chunk["doc_type"], "web")
        self.assertEqual(chunk["visibility"], "kid")
        self.assertEqual(chunk["age_band"], "3-5")
        self.assertEqual(chunk["source_age"], "3-5")
        self.assertEqual(chunk["rights_status"], "pending")
        self.assertIs(chunk["approved"], True)
        self.assertEqual(chunk["authority_role"], "supplemental")
        self.assertEqual(chunk["approval_state"], "approved")
        self.assertEqual(chunk["review_state"], "reviewed")
        self.assertIn("materials", chunk["text"].casefold())
        self.assertIn("Animal Adaptations", chunk["text"])

    def test_visibility_and_age_mapping(self) -> None:
        coach = next(
            chunk for chunk in self.chunks if chunk["visibility"] == "coach"
        )
        self.assertTrue(coach["chunk_id"])
        all_ages = [
            chunk for chunk in self.chunks if chunk["age_band"] == "all"
        ]
        self.assertTrue(all_ages)
        self.assertEqual(
            {chunk["source_age"] for chunk in all_ages},
            {"5-12", "6-12", "7-12"},
        )
        raw = self.by_id["XLR-002-U008#c01"]
        self.assertEqual(raw["age_band"], "3-5")

    def test_text_excludes_page_annotation_text(self) -> None:
        annotations = json.loads(
            ANNOTATIONS_PATH.read_text(encoding="utf-8")
        )
        visible = [
            item["short_description"]
            for item in annotations["descriptions"]
        ]
        for chunk in self.chunks:
            self.assertNotIn("Page about", chunk["text"])
            for text in visible:
                self.assertNotIn(text, chunk["text"])

    def test_candidate_units_are_rejected(self) -> None:
        first = replace(
            self.applied_units.units[0], approval_state="candidate"
        )
        units = replace(
            self.applied_units,
            units=(first, *self.applied_units.units[1:]),
        )
        with self.assertRaises(ComplementaryChunkError):
            build_complementary_chunks(
                self.applied_register, units, self.evidence
            )

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chunks.jsonl"
            write_complementary_chunks(self.chunks, path)
            first = path.read_bytes()
            write_complementary_chunks(self.chunks, path)
            self.assertEqual(first, path.read_bytes())
            self.assertEqual(len(first.splitlines()), 63)


if __name__ == "__main__":
    unittest.main()
