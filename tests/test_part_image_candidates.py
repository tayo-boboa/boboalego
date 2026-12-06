from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

ARTIFACT = REPO_ROOT / "data" / "ontology" / "part-image-candidates.json"
BUILD_ONTOLOGIES = (
    REPO_ROOT / "data" / "ontology" / "book1-build-ontology.json",
    REPO_ROOT / "data" / "ontology" / "book2-build-ontology.json",
)


class PartImageCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        cls.occurrences = cls.data["occurrences"]
        cls.concept_ids = {
            concept["concept_id"] for concept in cls.data["concepts"]
        }
        cls.element_ids = {
            element["element_id"] for element in cls.data["inventory"]
        }
        cls.visual_ids: set[str] = set()
        for path in BUILD_ONTOLOGIES:
            cls.visual_ids |= {
                unit.unit_id for unit in load_content_ontology(path).units
            }

    def test_reconciliation(self) -> None:
        reconciliation = self.data["reconciliation"]
        self.assertEqual(reconciliation["text_concepts"], 112)
        self.assertEqual(reconciliation["semantic_supplement"], 10)
        self.assertEqual(reconciliation["total_concepts"], 122)
        self.assertEqual(reconciliation["inventory_elements"], 277)
        self.assertEqual(reconciliation["pieces"], 761)

    def test_every_occurrence_is_candidate_or_queued(self) -> None:
        self.assertEqual(len(self.occurrences), 465)
        for occurrence in self.occurrences:
            self.assertIn(occurrence["status"], {"candidate", "queued"})
            self.assertEqual(occurrence["review_state"], "needs_review")
            if occurrence["status"] == "queued":
                self.assertTrue(occurrence["reason"], occurrence["occurrence_id"])

    def test_candidate_links_have_step_visual_and_inventory_image(self) -> None:
        candidates = [
            occurrence
            for occurrence in self.occurrences
            if occurrence["status"] == "candidate"
        ]
        self.assertTrue(candidates)
        for occurrence in candidates:
            self.assertTrue(occurrence["step_visual_id"], occurrence["occurrence_id"])
            self.assertTrue(
                occurrence["element_candidates"], occurrence["occurrence_id"]
            )
            for element in occurrence["element_candidates"]:
                self.assertTrue(element["element_id"], occurrence["occurrence_id"])
                self.assertTrue(element["image"], occurrence["occurrence_id"])
                self.assertGreater(element["confidence"], 0.0)

    def test_all_candidate_ids_resolve(self) -> None:
        for occurrence in self.occurrences:
            if occurrence["step_visual_id"] is not None:
                self.assertIn(
                    occurrence["step_visual_id"],
                    self.visual_ids,
                    occurrence["occurrence_id"],
                )
            for concept in occurrence["concept_candidates"]:
                self.assertIn(
                    concept["concept_id"],
                    self.concept_ids,
                    occurrence["occurrence_id"],
                )
            for element in occurrence["element_candidates"]:
                self.assertIn(
                    element["element_id"],
                    self.element_ids,
                    occurrence["occurrence_id"],
                )

    def test_every_candidate_has_a_step_visual(self) -> None:
        candidates = [
            occurrence
            for occurrence in self.occurrences
            if occurrence["status"] == "candidate"
        ]
        for occurrence in candidates:
            self.assertIn(
                occurrence["step_visual_id"],
                self.visual_ids,
                occurrence["occurrence_id"],
            )

    def test_inventory_images_exist(self) -> None:
        for element in self.data["inventory"]:
            image = element.get("image")
            if not image:
                continue
            relative = image.split("parts/", 1)[-1]
            self.assertTrue(
                (REPO_ROOT / "data" / "media" / "build" / "parts" / relative).exists(),
                element["element_id"],
            )

    def test_methods_are_scored(self) -> None:
        methods = self.data["summary"]["methods"]
        self.assertEqual(methods["exact_sha256"], 0)
        self.assertEqual(methods["perceptual_hash"], 0)
        self.assertGreater(methods["attribute_colour_aspect"], 0)

    def test_no_link_is_approved(self) -> None:
        for occurrence in self.occurrences:
            self.assertEqual(occurrence["review_state"], "needs_review")

    def test_review_queue_covers_every_inventory_element(self) -> None:
        queue = self.data["review_queue"]
        elements = {
            item["record_id"]
            for item in queue
            if item["record_kind"] == "inventory_element"
        }
        self.assertEqual(elements, {
            item["element_id"] for item in self.data["inventory"]
        })
        self.assertGreaterEqual(len(queue), 277)

    def test_no_substitutes_before_review(self) -> None:
        substitutes = self.data["substitutes"]
        self.assertEqual(substitutes["status"], "unavailable_until_reviewed")
        self.assertEqual(substitutes["suggestions"], [])


if __name__ == "__main__":
    unittest.main()
