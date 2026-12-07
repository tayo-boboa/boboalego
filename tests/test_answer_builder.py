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

from bioglow.answer_builder import (  # noqa: E402
    ANSWER_THRESHOLD,
    CANDIDATE_THRESHOLD,
    answer_question,
    load_answer_bundle,
)
from bioglow.retrieval import Index  # noqa: E402
from bioglow.supplement_index import build_part_candidate_chunks  # noqa: E402

PARTS = REPO_ROOT / "data" / "ontology" / "supplement-build-parts.json"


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


def chunk(
    chunk_id: str,
    text: str,
    *,
    visibility: str = "kid",
    review_state: str = "reviewed",
    rights: str = "provided",
    supplemental: bool = False,
    session_id: str | None = "session-6",
    unit_id: str | None = None,
) -> dict[str, object]:
    return {
        "chunk_id": chunk_id,
        "doc_id": chunk_id.split("#", 1)[0],
        "source_path": "",
        "doc_type": "pdf",
        "title": text,
        "session": None,
        "session_id": session_id,
        "sessionless_reason": "supplemental" if supplemental else None,
        "text": text,
        "visibility": visibility,
        "approved": True,
        "age_band": "all",
        "rights_status": rights,
        "embedding_model": "fake-embedder",
        "unit_id": unit_id or chunk_id,
        "source_id": "XLR-001" if supplemental else "core",
        "source_kind": "supplemental" if supplemental else "core",
        "authority_role": "supplemental" if supplemental else "core",
        "review_state": review_state,
        "approval_state": "candidate",
        "supplement_kind": "lesson" if supplemental else None,
    }


class SessionSixGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.outcomes = answer_question("What are the Session 6 outcomes?")
        cls.activity_one = answer_question("What does Session 6 Activity 1 ask?")
        cls.activity_two = answer_question("What does Session 6 Activity 2 build?")
        cls.sensor = answer_question(
            "Which image shows the sensor attached in Session 6?"
        )
        cls.parts = answer_question("Which parts does step 5.2 use in Session 6?")
        cls.base = answer_question(
            "What base model does the frame attach to in Session 6?"
        )
        cls.jobs = answer_question("Which jobs are discussed in Session 6?")
        cls.negative = answer_question(
            "What are the steps to build the tree in Session 6?"
        )

    def test_outcomes(self) -> None:
        self.assertEqual(self.outcomes.status, "answered")
        self.assertEqual(
            {citation for claim in self.outcomes.claims for citation in claim.citations},
            {"outcome-6-1", "outcome-6-2", "session-6"},
        )

    def test_activity_one_has_empty_required_build(self) -> None:
        self.assertEqual(self.activity_one.status, "answered")
        self.assertIn("activity-6-1", self.activity_one.coach_text)
        self.assertEqual(len(self.activity_one.claims), 7)
        self.assertTrue(all(claim.citations for claim in self.activity_one.claims))

    def test_activity_two_builds_the_thirteen_bag_eight_steps(self) -> None:
        self.assertEqual(self.activity_two.status, "answered")
        step_citations = {
            citation
            for claim in self.activity_two.claims
            for citation in claim.citations
            if citation.startswith("build-text-2#p016-step")
            or citation.startswith("build-text-2#p017-step")
        }
        self.assertEqual(len(self.activity_two.claims), 13)
        self.assertEqual(len(step_citations), 13)
        self.assertIn("build-text-2#p016-step01.1-hub-and-sensor-frame", step_citations)
        self.assertIn("build-text-2#p017-step07.2-hub-and-sensor-frame", step_citations)

    def test_sensor_visual_resolves_to_step_seven(self) -> None:
        self.assertEqual(self.sensor.status, "answered")
        citations = {
            citation for claim in self.sensor.claims for citation in claim.citations
        }
        self.assertIn("build-text-2#p017-step07.1-hub-and-sensor-frame", citations)
        self.assertIn("build-text-2#p017-step07.2-hub-and-sensor-frame", citations)
        self.assertIn("build-visual-2#p059-step07", citations)
        self.assertNotIn("build-visual-2#p058-step06", citations)

    def test_parts_for_step_five_two(self) -> None:
        self.assertEqual(self.parts.status, "answered")
        text = self.parts.coach_text
        self.assertIn("light gray 1x6 brick", text)
        self.assertIn("build-text-2#p017-step05.2-hub-and-sensor-frame", text)
        self.assertIn(
            "build-text-2#p017-step05.2-hub-and-sensor-frame#part01", text
        )

    def test_related_base_model_is_boxed_as_not_required(self) -> None:
        self.assertEqual(self.base.status, "answered")
        text = self.base.coach_text
        self.assertIn("Related build — not required", text)
        self.assertIn("Bag 7 — Lift Research Device", text)
        self.assertIn("activity-6-2", text)

    def test_jobs_resolve_to_the_two_career_slides(self) -> None:
        self.assertEqual(self.jobs.status, "answered")
        text = self.jobs.coach_text
        self.assertIn("Wildlife Biologist", text)
        self.assertIn("Conservation Scientist", text)
        self.assertIn("slides-6#s11", text)
        self.assertIn("slides-6#s12", text)

    def test_negative_refuses_and_lists_cross_session_nearest_units(self) -> None:
        self.assertEqual(self.negative.status, "refused")
        self.assertIn("Not in the sources.", self.negative.coach_text)
        self.assertIn("Nearest units:", self.negative.coach_text)
        self.assertIn("cross-session", self.negative.coach_text)
        self.assertTrue(any(item.cross_session for item in self.negative.nearest_units))
        tree_ids = {
            citation
            for item in self.negative.nearest_units
            for citation in item.citations
        }
        self.assertTrue(
            any(unit_id.startswith("build-text-1#") for unit_id in tree_ids)
        )

    def test_every_coach_claim_has_a_citation(self) -> None:
        for result in (
            self.outcomes,
            self.activity_one,
            self.activity_two,
            self.sensor,
            self.parts,
            self.base,
            self.jobs,
        ):
            self.assertTrue(result.claims)
            for claim in result.claims:
                self.assertTrue(claim.citations)

    def test_child_hides_ids_but_internal_record_keeps_them(self) -> None:
        child = answer_question(
            "What does Session 6 Activity 2 build?", audience="child"
        )
        self.assertEqual(child.status, "answered")
        self.assertNotIn("`", child.child_text)
        self.assertNotIn("build-text-2#", child.child_text)
        record = child.internal_record
        self.assertTrue(record["claims"])
        self.assertTrue(
            any(
                citation.startswith("build-text-2#")
                for claim in record["claims"]
                for citation in claim["citations"]
            )
        )

    def test_needs_review_activity_is_coach_only(self) -> None:
        child = answer_question("What does Session 6 Activity 1 ask?", audience="child")
        self.assertEqual(child.status, "answered")
        self.assertEqual(child.child_text, "Not in the sources for this audience.")
        self.assertTrue(all(claim.coach_only for claim in child.claims))


class ThresholdAndSupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(cls.tmp.name)
        cls.index = Index(
            db_path=root / "db.sqlite3",
            chroma_dir=root / "chroma",
            embedder=FakeEmbedder(),
        )
        cls.index.build(
            [
                chunk("core#1", "rainforest canopy observation lesson"),
                chunk(
                    "core#2",
                    "volcano rocks and soil",
                    session_id="session-2",
                ),
                chunk(
                    "XLR-001#lesson",
                    "rainforest canopy extension lesson",
                    visibility="coach",
                    rights="pending",
                    supplemental=True,
                    session_id=None,
                ),
            ]
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_answer_and_candidate_thresholds(self) -> None:
        self.assertGreater(ANSWER_THRESHOLD, CANDIDATE_THRESHOLD)
        answered = answer_question(
            "rainforest canopy", audience="coach", index=self.index
        )
        self.assertEqual(answered.status, "answered")
        self.assertGreaterEqual(answered.confidence, ANSWER_THRESHOLD)

        candidates = answer_question(
            "rainforest volcano", audience="coach", index=self.index
        )
        self.assertEqual(candidates.status, "candidates")
        self.assertGreaterEqual(candidates.confidence, CANDIDATE_THRESHOLD)
        self.assertLess(candidates.confidence, ANSWER_THRESHOLD)
        self.assertTrue(len(candidates.candidates) >= 2)

    def test_refusal_below_threshold(self) -> None:
        refused = answer_question(
            "submarine glacier", audience="coach", index=self.index
        )
        self.assertEqual(refused.status, "refused")
        self.assertIn("Not in the sources.", refused.coach_text)

    def test_supplements_are_labelled_and_core_first(self) -> None:
        result = answer_question(
            "rainforest canopy",
            audience="coach",
            index=self.index,
            include_supplements=True,
        )
        self.assertEqual(result.status, "answered")
        labels = [claim.supplemental for claim in result.claims]
        self.assertIn(True, labels)
        self.assertLess(labels.index(False), labels.index(True))
        self.assertTrue(
            any("Supplement:" in claim.text for claim in result.claims)
        )

    def test_child_excludes_supplements(self) -> None:
        result = answer_question(
            "rainforest canopy", audience="child", index=self.index
        )
        self.assertEqual(result.status, "answered")
        self.assertTrue(all(not claim.supplemental for claim in result.claims))
        self.assertNotIn("XLR-001", result.child_text)

    def test_coach_only_supplement_is_not_in_child_text(self) -> None:
        supplement = answer_question(
            "rainforest canopy extension",
            audience="child",
            index=self.index,
        )
        self.assertNotIn("XLR-001", supplement.child_text)


class SubstitutionAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = load_answer_bundle()

    def test_coach_substitution_requires_confirmation(self) -> None:
        result = answer_question(
            "What can replace 3001?", audience="coach", bundle=self.bundle
        )
        self.assertEqual(result.status, "answered")
        claim_types = [claim.claim_type for claim in result.claims]
        self.assertIn("part_suggestion", claim_types)
        self.assertIn("replacement_part", claim_types)
        self.assertEqual(claim_types[-1], "substitution_confirmation")
        self.assertTrue(
            all(
                claim.citations == ("part-card:3001#substitutes",)
                for claim in result.claims
            )
        )
        self.assertTrue(any("curriculum first" in claim.text for claim in result.claims))
        self.assertIn("Check with your coach", result.claims[-1].text)
        for claim in result.claims:
            self.assertTrue(claim.child_safe)
            self.assertFalse(claim.coach_only)
            self.assertEqual(claim.review_state, "needs_review")
            self.assertEqual(claim.rights_status, "pending")

    def test_child_substitution_suggests_curriculum_first(self) -> None:
        result = answer_question(
            "What can replace 3001?", audience="child", bundle=self.bundle
        )
        self.assertEqual(result.status, "answered")
        self.assertNotEqual(
            result.child_text, "Not in the sources for this audience."
        )
        self.assertIn("curriculum first", result.child_text)
        self.assertIn("replacement", result.child_text)
        self.assertNotIn("Supplement:", result.child_text)
        self.assertNotIn("pending", result.child_text)
        first_replacement = result.child_text.find("If you don't have")
        first_curriculum = result.child_text.find("curriculum first")
        self.assertGreaterEqual(first_curriculum, 0)
        self.assertLess(first_curriculum, first_replacement)
        self.assertTrue(all(claim.child_safe for claim in result.claims))
        self.assertTrue(all(not claim.coach_only for claim in result.claims))

    def test_unknown_part_does_not_invent_a_substitute(self) -> None:
        result = answer_question(
            "What can replace 99999999?", audience="coach", bundle=self.bundle
        )
        self.assertTrue(
            all(
                claim.claim_type != "substitution_option"
                for claim in result.claims
            )
        )

    def test_child_can_get_a_build_part_list(self) -> None:
        result = answer_question(
            "What parts does The Fast Lane page 1 need?",
            audience="child",
            bundle=self.bundle,
        )
        self.assertEqual(result.status, "answered")
        self.assertIn("fast-lane#part-001", result.coach_text)
        self.assertIn("67351", result.child_text)
        self.assertIn("SPIKE hub", result.child_text)
        self.assertNotIn("pending", result.child_text)
        self.assertNotIn("Supplement:", result.child_text)
        self.assertTrue(all(claim.child_safe for claim in result.claims))
        self.assertTrue(all(not claim.coach_only for claim in result.claims))


class SidecarRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(cls.tmp.name)
        parts = json.loads(PARTS.read_text(encoding="utf-8"))
        cls.chunks = [
            chunk
            for chunk in build_part_candidate_chunks(parts)
            if chunk["build_id"] == "fast-lane"
            and "hub" in str(chunk["text"]).lower()
        ]
        cls.index = Index(
            db_path=root / "db.sqlite3",
            chroma_dir=root / "chroma",
            embedder=FakeEmbedder(),
        )
        cls.index.build(cls.chunks)
        cls.bundle = load_answer_bundle()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_semantic_part_chunk_is_answerable(self) -> None:
        result = answer_question(
            "SPIKE hub",
            audience="coach",
            index=self.index,
            include_supplements=True,
            bundle=self.bundle,
        )
        self.assertEqual(result.status, "answered")
        self.assertIn("fast-lane#part-001", result.coach_text)
        self.assertTrue(any(claim.supplemental for claim in result.claims))


if __name__ == "__main__":
    unittest.main()
