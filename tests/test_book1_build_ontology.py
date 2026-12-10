from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    load_content_ontology,
    release_content_batch,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "book1-build-ontology.json"
VOCABULARY_PATH = REPO_ROOT / "data" / "ontology" / "book1-build-occurrences.json"


class Book1BuildOntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.units = {unit.unit_id: unit for unit in cls.ontology.units}

    def test_all_book1_steps_have_locators_and_coverage(self) -> None:
        steps = [
            unit for unit in self.ontology.units if unit.unit_type == "build_step"
        ]
        self.assertEqual(len(steps), 109)
        for unit in steps:
            self.assertEqual(unit.source_id, "build-text-1", unit.unit_id)
            self.assertIn("page", unit.locator, unit.unit_id)
            self.assertIn("step", unit.locator, unit.unit_id)
            self.assertIn("chunk_id", unit.locator, unit.unit_id)

        coverage = {entry.source_kind: entry for entry in self.ontology.coverage}
        self.assertEqual(coverage["build"].status, "covered")
        self.assertEqual(len(coverage["build"].unit_ids), 109)

    def test_visual_pages_are_source_located_and_approved(self) -> None:
        visuals = [
            unit
            for unit in self.ontology.units
            if unit.source_id == "build-visual-1"
            and unit.unit_type in {"page", "diagram"}
        ]
        self.assertEqual(len(visuals), 69)
        promoted = [unit for unit in visuals if unit.unit_type == "diagram"]
        self.assertEqual(len(promoted), 66)
        for unit in visuals:
            self.assertIn("page", unit.locator, unit.unit_id)
            self.assertIn("chunk_id", unit.locator, unit.unit_id)
        for unit in promoted:
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)
            self.assertEqual(unit.approval_state, "approved", unit.unit_id)
            # Approval does not erase the OCR quality flag on the source page.
            self.assertEqual(unit.ocr_quality, "flagged", unit.unit_id)
            self.assertTrue(unit.what_it_shows, unit.unit_id)
            self.assertTrue(unit.part_labels or unit.parts_unknown_reason, unit.unit_id)
        for unit in [item for item in visuals if item.unit_type == "page"]:
            self.assertIn(
                unit.review_state, {"source_stated", "reviewed"}, unit.unit_id
            )

    def test_links_keep_both_locators_and_correct_context_kind(self) -> None:
        self.assertGreaterEqual(len(self.ontology.visual_context_links), 109)
        for link in self.ontology.visual_context_links:
            self.assertEqual(link.context_kind, "instruction_derived")
            self.assertTrue(link.visual_locator.get("page"))
            self.assertTrue(link.build_locator.get("step"))
            self.assertIn(link.visual_unit_id, self.units)
            self.assertIn(link.build_step_id, self.units)
            self.assertIn(
                self.units[link.visual_unit_id].unit_type,
                {"diagram", "region"},
            )
            self.assertEqual(
                self.units[link.build_step_id].unit_type,
                "build_step",
            )

    def test_ambiguous_step_links_remain_needs_review(self) -> None:
        needs_review = [
            link
            for link in self.ontology.visual_context_links
            if link.review_state == "needs_review"
        ]
        self.assertTrue(needs_review)
        self.assertTrue(
            any("p033" in link.visual_unit_id for link in needs_review)
        )

    def test_approved_pages_and_reviewed_links_pass_the_public_boundary(self) -> None:
        batch = release_content_batch(
            self.ontology, consumer="child_game_suggestion"
        )
        record_types = {record.record_type for record in batch.eligible}
        self.assertIn("content_unit", record_types)
        self.assertIn("visual_context_link", record_types)
        self.assertEqual(
            sum(
                1
                for record in batch.eligible
                if record.record_type == "content_unit"
            ),
            len(self.ontology.units),
        )
        self.assertTrue(
            any(
                record.record_id.startswith("build-text-1#")
                for record in batch.eligible
            )
        )
        ambiguous = [
            record
            for record in batch.excluded
            if record.record_type == "visual_context_link"
            and record.reason_code == "claim_not_approved"
        ]
        self.assertTrue(ambiguous)
        self.assertTrue(any("p033" in record.record_id for record in ambiguous))


class Book1BuildOccurrenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = load_vocabulary(VOCABULARY_PATH)
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def test_occurrences_are_actual_uses_with_source_locators(self) -> None:
        self.assertGreaterEqual(len(self.registry.occurrences), 100)
        steps = {
            unit.unit_id
            for unit in self.ontology.units
            if unit.unit_type == "build_step"
        }
        for occurrence in self.registry.occurrences:
            self.assertIn(occurrence.step, steps, occurrence.occurrence_id)
            self.assertGreaterEqual(occurrence.quantity, 1)
            self.assertEqual(
                occurrence.provenance.get("source_id"), "build-text-1"
            )
            self.assertIn("page", occurrence.provenance)
            self.assertIn(
                occurrence.review_state, {"source_stated", "needs_review"}
            )

    def test_unresolved_concept_identity_does_not_drop_occurrences(self) -> None:
        unresolved = [
            occurrence
            for occurrence in self.registry.occurrences
            if occurrence.concept_id is None
        ]
        self.assertTrue(unresolved)
        for occurrence in unresolved:
            self.assertTrue(occurrence.attributes.get("source_label"))
            self.assertTrue(occurrence.provenance.get("step"))

    def test_function_claims_and_actions_stay_on_their_steps(self) -> None:
        self.assertTrue(self.registry.function_claims)
        occurrences = self.registry.occurrence_by_id
        for claim in self.registry.function_claims:
            occurrence = occurrences[claim.occurrence_id]
            self.assertEqual(claim.step, occurrence.step)
            self.assertTrue(claim.role)
            self.assertEqual(claim.evidence.get("source_id"), "build-text-1")

    def test_repeated_parts_use_source_supported_counts(self) -> None:
        grouped = [
            occurrence
            for occurrence in self.registry.occurrences
            if occurrence.quantity > 1
        ]
        self.assertTrue(grouped)
        for occurrence in grouped:
            self.assertIn("count", occurrence.attributes)
            self.assertGreater(occurrence.quantity, 1)

    def test_rationales_only_cite_explicit_source_purpose(self) -> None:
        for rationale in self.registry.selection_rationales:
            self.assertEqual(rationale.claim_type, "source_stated")
            self.assertEqual(rationale.review_state, "source_stated")
            self.assertIn("span", rationale.evidence)
            self.assertTrue(rationale.evidence["span"].strip())
            self.assertTrue(rationale.no_direct_outcome)

    def test_vocabulary_records_release_through_the_batch_seam(self) -> None:
        batch = release_content_batch(
            self.ontology,
            consumer="child_game_suggestion",
            vocabulary=self.registry,
        )
        types = {record.record_type for record in batch.eligible}
        self.assertIn("part_occurrence", types)
        self.assertIn("function_claim", types)
        if self.registry.selection_rationales:
            self.assertIn("selection_rationale", types)


if __name__ == "__main__":
    unittest.main()
