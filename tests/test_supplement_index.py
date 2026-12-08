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

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.retrieval import Index, IndexFilters, retrieve  # noqa: E402
from bioglow.supplement_index import (  # noqa: E402
    build_part_candidate_chunks,
    build_semantic_page_chunks,
    build_substitution_chunks,
    clean_markdown,
    parse_teacher_markdown,
    slugify,
    split_text,
)

REGISTER = REPO_ROOT / "data" / "ontology" / "grades-2-5-corpus-register.json"
MANIFEST = REPO_ROOT / "data" / "ontology" / "supplement-index.json"
ANNOTATIONS = REPO_ROOT / "data" / "ontology" / "supplement-build-annotations.json"
PAGES = REPO_ROOT / "data" / "ontology" / "supplement-build-pages.json"
PARTS = REPO_ROOT / "data" / "ontology" / "supplement-build-parts.json"
SUBSTITUTIONS = REPO_ROOT / "data" / "ontology" / "part-substitutions.json"
SAMPLE_MD = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Extended-Learning-Resources"
    / "lego-education-grades-2-5"
    / "teacher-lessons-md"
    / "dog-obstacle-course-lesson.md"
)


class MarkdownParsingTests(unittest.TestCase):
    def test_clean_markdown_drops_remote_media_and_urls(self) -> None:
        raw = "See ![picture](https://example.com/a.png) and [the guide](https://example.com/g)."
        cleaned = clean_markdown(raw)
        self.assertIn("[image omitted]", cleaned)
        self.assertIn("the guide", cleaned)
        self.assertNotIn("http", cleaned)
        self.assertNotIn("![", cleaned)

    def test_slug_and_split(self) -> None:
        self.assertEqual(slugify("1:1 Hybrid Learning"), "1-1-hybrid-learning")
        paragraphs = "\n\n".join("a" * 700 for _ in range(3))
        pieces = split_text(paragraphs, max_chars=1000)
        self.assertGreater(len(pieces), 1)
        self.assertTrue(all(len(piece) <= 700 for piece in pieces))

    def test_sample_lesson_yields_all_four_kinds(self) -> None:
        chunks = parse_teacher_markdown(
            SAMPLE_MD, family_id="CORPUS-999", source_path=str(SAMPLE_MD)
        )
        kinds = {chunk["supplement_kind"] for chunk in chunks}
        self.assertEqual(kinds, {"lesson", "phase", "task", "tip"})
        self.assertTrue(any(chunk["chunk_id"] == "CORPUS-999#lesson" for chunk in chunks))
        for chunk in chunks:
            self.assertEqual(chunk["visibility"], "kid")
            self.assertEqual(chunk["rights_status"], "provided")
            self.assertEqual(chunk["review_state"], "reviewed")
            self.assertEqual(chunk["approval_state"], "approved")
            self.assertIsNone(chunk["session_id"])
            self.assertEqual(chunk["sessionless_reason"], "supplemental")
            self.assertNotIn("http", chunk["text"])
            self.assertNotIn("![", chunk["text"])
        ids = [chunk["chunk_id"] for chunk in chunks]
        self.assertEqual(len(ids), len(set(ids)))
        texts = [chunk["text"] for chunk in chunks]
        self.assertEqual(len(texts), len(set(texts)))


class SupplementIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from bioglow.supplement_index import build_supplement_index

        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(cls.tmp.name)
        cls.chunk_path = root / "supplement-corpus.jsonl"
        cls.manifest_path = root / "supplement-index.json"
        cls.manifest = build_supplement_index(
            register_path=REGISTER,
            annotations_path=ANNOTATIONS,
            chunks_dir=root,
            chunk_path=cls.chunk_path,
            manifest_path=cls.manifest_path,
        )
        cls.chunks = [
            json.loads(line)
            for line in cls.chunk_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        cls.first_bytes = cls.chunk_path.read_bytes()
        cls.second_manifest = build_supplement_index(
            register_path=REGISTER,
            annotations_path=ANNOTATIONS,
            chunks_dir=root,
            chunk_path=cls.chunk_path,
            manifest_path=cls.manifest_path,
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_every_family_is_indexed(self) -> None:
        summary = self.manifest["summary"]
        self.assertEqual(summary["families"], 61)
        self.assertEqual(summary["families_indexed"], 61)
        self.assertEqual(summary["lesson_chunks"], 61)

    def test_all_chunk_kinds_exist(self) -> None:
        summary = self.manifest["summary"]
        self.assertGreater(summary["phase_chunks"], 0)
        self.assertGreater(summary["task_chunks"], 0)
        self.assertGreater(summary["tip_chunks"], 0)
        self.assertEqual(summary["build_activity_chunks"], 196)
        self.assertEqual(summary["build_semantic_chunks"], 1034)
        self.assertEqual(summary["part_candidate_chunks"], 1185)
        self.assertEqual(summary["part_substitution_chunks"], 30)
        self.assertEqual(summary["total_chunks"], len(self.chunks))

    def test_build_activity_chunks_match_derived_records(self) -> None:
        annotations = json.loads(ANNOTATIONS.read_text(encoding="utf-8"))
        expected = {
            f"{record['record_id']}#build" for record in annotations["records"]
        }
        actual = {
            chunk["chunk_id"]
            for chunk in self.chunks
            if chunk["supplement_kind"] == "build_activity"
        }
        self.assertEqual(actual, expected)

    def test_every_chunk_is_sessionless_child_facing_and_cleared(self) -> None:
        for chunk in self.chunks:
            self.assertIsNone(chunk["session"])
            self.assertIsNone(chunk["session_id"])
            self.assertEqual(chunk["sessionless_reason"], "supplemental")
            self.assertEqual(chunk["visibility"], "kid")
            self.assertEqual(chunk["rights_status"], "provided")
            self.assertEqual(chunk["source_kind"], "supplemental")
            self.assertEqual(chunk["authority_role"], "supplemental")
            self.assertEqual(chunk["approval_state"], "approved")
            self.assertEqual(chunk["review_state"], "reviewed")
            self.assertTrue(chunk["child_facing"])
            self.assertTrue(chunk["downloadable"])

    def test_no_remote_media_or_source_bytes(self) -> None:
        for chunk in self.chunks:
            self.assertNotIn("http", chunk["text"])
            self.assertNotIn("![", chunk["text"])

    def test_chunk_text_does_not_contradict_structured_fields(self) -> None:
        for chunk in self.chunks:
            text = chunk["text"]
            if chunk["review_state"] == "reviewed":
                self.assertNotIn("needs_review", text, chunk["chunk_id"])
            if chunk["rights_status"] == "provided":
                self.assertNotIn("rights: pending", text, chunk["chunk_id"])
            if chunk["visibility"] == "kid":
                self.assertNotIn("coach-only", text, chunk["chunk_id"])
            if chunk["supplement_kind"] == "part_substitution":
                self.assertNotIn("not approved", text, chunk["chunk_id"])

    def test_chunk_ids_and_texts_are_unique(self) -> None:
        ids = [chunk["chunk_id"] for chunk in self.chunks]
        texts = [chunk["text"] for chunk in self.chunks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(texts), len(set(texts)))

    def test_aliases_never_duplicate_primary_chunks(self) -> None:
        alias_ids = {alias["family_id"] for alias in self.manifest["aliases"]}
        primary_ids = {
            chunk["doc_id"]
            for chunk in self.chunks
            if chunk["doc_id"] not in alias_ids
        }
        self.assertTrue(alias_ids.isdisjoint(primary_ids))
        aliases = self.manifest["aliases"]
        self.assertEqual(len(aliases), 9)
        self.assertEqual(
            sum(1 for alias in aliases if alias["link_status"] == "linked"), 5
        )
        for alias in aliases:
            if alias["link_status"] != "linked":
                self.assertTrue(alias["reason"])
                self.assertTrue(alias["blocking_ticket"])

    def test_manifest_hash_matches_chunks(self) -> None:
        import hashlib

        ids = [chunk["chunk_id"] for chunk in self.chunks]
        expected = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()
        self.assertEqual(self.manifest["chunk_id_hash"], expected)

    def test_output_is_deterministic(self) -> None:
        self.assertEqual(self.chunk_path.read_bytes(), self.first_bytes)
        self.assertEqual(
            self.second_manifest["chunk_id_hash"], self.manifest["chunk_id_hash"]
        )
        self.assertEqual(
            self.second_manifest["summary"], self.manifest["summary"]
        )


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


class RetrievalBoundaryTests(unittest.TestCase):
    def test_supplements_are_coach_only_and_require_policy(self) -> None:
        core = {
            "chunk_id": "core#1",
            "doc_id": "core",
            "source_path": "",
            "doc_type": "pdf",
            "title": "Core",
            "session": 1,
            "session_id": "session-1",
            "text": "rainforest canopy core lesson",
            "visibility": "kid",
            "approved": True,
            "age_band": "all",
            "embedding_model": "fake-embedder",
        }
        supplement = {
            "chunk_id": "CORPUS-001#task-explore-01",
            "doc_id": "CORPUS-001",
            "source_path": "",
            "doc_type": "markdown",
            "title": "Dog Obstacle Course — Explore task 1",
            "session": None,
            "session_id": None,
            "sessionless_reason": "supplemental",
            "text": "rainforest canopy supplement build activity",
            "visibility": "coach",
            "approved": True,
            "age_band": "all",
            "embedding_model": "fake-embedder",
            "source_id": "CORPUS-001",
            "source_kind": "supplemental",
            "authority_role": "supplemental",
            "approval_state": "candidate",
            "review_state": "needs_review",
            "supplement_kind": "task",
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            index = Index(
                db_path=root / "db.sqlite3",
                chroma_dir=root / "chroma",
                embedder=FakeEmbedder(),
            )
            index.build([core, supplement])

            child = retrieve(index, "rainforest canopy")
            self.assertEqual([hit.chunk_id for hit in child], ["core#1"])

            coach_filter = IndexFilters(visibility="coach")
            raw = index.hybrid_search("rainforest canopy", filters=coach_filter)
            self.assertIn(
                "CORPUS-001#task-explore-01", {hit.chunk_id for hit in raw}
            )

            gated = retrieve(index, "rainforest canopy", filters=coach_filter)
            self.assertEqual(gated, [])

            allowed = retrieve(
                index,
                "rainforest canopy",
                filters=coach_filter,
                eligibility=lambda metadata: True,
            )
            self.assertTrue(allowed)
            self.assertTrue(allowed[0].supplemental)
            self.assertEqual(allowed[0].label, "supplemental")


class SemanticProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pages = json.loads(PAGES.read_text(encoding="utf-8"))
        cls.parts = json.loads(PARTS.read_text(encoding="utf-8"))
        cls.substitutions = json.loads(SUBSTITUTIONS.read_text(encoding="utf-8"))
        cls.page_chunks = build_semantic_page_chunks(cls.pages)
        cls.part_chunks = build_part_candidate_chunks(cls.parts)
        cls.substitution_chunks = build_substitution_chunks(cls.substitutions)

    def test_page_chunk_counts_and_identity(self) -> None:
        self.assertEqual(len(self.page_chunks), 1034)
        self.assertEqual(len({chunk["chunk_id"] for chunk in self.page_chunks}), 1034)
        record_ids = {
            chunk["record_id"]
            for chunk in self.page_chunks
        }
        expected = {
            page["record_id"]
            for build in self.pages["builds"]
            for page in build["pages"]
        }
        self.assertEqual(record_ids, expected)

    def test_part_chunks_cover_every_row(self) -> None:
        self.assertEqual(len(self.part_chunks), 1185)
        self.assertEqual(
            len({chunk["chunk_id"] for chunk in self.part_chunks}), 1185
        )
        for chunk in self.part_chunks:
            self.assertEqual(chunk["supplement_kind"], "part_candidate")
            self.assertTrue(chunk["build_id"])
            self.assertNotIn("coach-only", chunk["text"])
            self.assertNotIn("needs_review", chunk["text"])
            self.assertNotIn("rights: pending", chunk["text"])

    def test_substitution_chunks_are_child_choosable(self) -> None:
        self.assertEqual(len(self.substitution_chunks), 30)
        self.assertEqual(
            len({chunk["chunk_id"] for chunk in self.substitution_chunks}), 30
        )
        for chunk in self.substitution_chunks:
            self.assertEqual(chunk["supplement_kind"], "part_substitution")
            self.assertIn("The child chooses a substitute", chunk["text"])
            self.assertIn("No coach confirmation is required", chunk["text"])
            self.assertIn("Curriculum parts first", chunk["text"])
            self.assertNotIn("coach must confirm", chunk["text"])
            self.assertNotIn("not approved", chunk["text"])
            self.assertNotIn("coach-only", chunk["text"])

    def test_semantic_chunks_are_child_facing_and_cleared(self) -> None:
        for chunk in (
            *self.page_chunks,
            *self.part_chunks,
            *self.substitution_chunks,
        ):
            self.assertEqual(chunk["visibility"], "kid")
            self.assertEqual(chunk["review_state"], "reviewed")
            self.assertEqual(chunk["rights_status"], "provided")
            self.assertEqual(chunk["approval_state"], "approved")
            self.assertTrue(chunk["child_facing"])
            self.assertTrue(chunk["downloadable"])
            self.assertIsNone(chunk["session_id"])
            self.assertEqual(chunk["sessionless_reason"], "supplemental")

    def test_page_chunk_text_carries_semantics(self) -> None:
        chunk = next(
            chunk
            for chunk in self.page_chunks
            if chunk["record_id"] == "fast-lane#p001"
        )
        self.assertIn("Parts:", chunk["text"])
        self.assertIn("Orientation:", chunk["text"])
        self.assertIn("Verification:", chunk["text"])
        self.assertIn("Safety:", chunk["text"])


@unittest.skipUnless(MANIFEST.is_file(), "supplement index manifest is not present")
class StoredManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_stored_counts(self) -> None:
        summary = self.manifest["summary"]
        self.assertEqual(summary["families_indexed"], 61)
        self.assertEqual(summary["lesson_chunks"], 61)
        self.assertEqual(summary["build_activity_chunks"], 196)
        self.assertEqual(summary["build_semantic_chunks"], 1034)
        self.assertEqual(summary["part_candidate_chunks"], 1185)
        self.assertEqual(summary["part_substitution_chunks"], 30)
        self.assertEqual(summary["total_chunks"], 4604)
        self.assertTrue(summary["sessionless"])
        self.assertTrue(summary["child_facing"])
        self.assertFalse(summary["coach_only"])
        self.assertTrue(summary["rights_cleared"])
        self.assertFalse(summary["rights_pending"])
        self.assertTrue(summary["downloadable"])

    def test_stored_boundaries(self) -> None:
        boundaries = self.manifest["boundaries"]
        self.assertEqual(
            boundaries["rights"], "Every chunk is rights_status=provided."
        )
        self.assertEqual(boundaries["visibility"], "Every chunk is child-facing.")
        self.assertEqual(len(self.manifest["chunk_ids"]), 4604)


if __name__ == "__main__":
    unittest.main()
