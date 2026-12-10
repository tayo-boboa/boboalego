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

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "book2-build-ontology.json"
VOCABULARY_PATH = REPO_ROOT / "data" / "ontology" / "book2-build-occurrences.json"

BAG7_STEPS = {
    "build-text-2#p012-step01.1-lift-research-device",
    "build-text-2#p013-step05.1.2-lift-research-device",
    "build-text-2#p013-step06.1-lift-research-device",
    "build-text-2#p013-step10.2-lift-research-device",
    "build-text-2#p014-step11.1-lift-research-device",
    "build-text-2#p014-step12.1-lift-research-device",
    "build-text-2#p014-step13.1.1-lift-research-device",
    "build-text-2#p014-step14-lift-research-device",
    "build-text-2#p015-step18.1-lift-research-device",
    "build-text-2#p015-step23.1-lift-research-device",
    "build-text-2#p016-step30-lift-research-device",
    "build-text-2#p016-step31-lift-research-device",
}


class Book2BuildOntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.units = {unit.unit_id: unit for unit in cls.ontology.units}

    def test_all_non_pilot_steps_are_covered_and_pilot_steps_are_referenced(self) -> None:
        steps = {
            unit.unit_id
            for unit in self.ontology.units
            if unit.unit_type == "build_step"
        }
        self.assertEqual(len(steps), 213)
        self.assertFalse(steps & BAG7_STEPS)
        coverage = {entry.source_kind: entry for entry in self.ontology.coverage}
        self.assertEqual(coverage["build"].status, "covered")
        self.assertIn("Bag 7", coverage["build"].reason)
        self.assertIn("12", coverage["build"].reason)
        self.assertEqual(len(coverage["build"].unit_ids), 213)

    def test_visual_pages_keep_page_and_sub_build_locators(self) -> None:
        visuals = [
            unit
            for unit in self.ontology.units
            if unit.unit_type in {"page", "diagram"}
            and unit.source_id == "build-visual-2"
        ]
        self.assertEqual(len(visuals), 136)
        flagged_pages = {4, 14, 46, 47, 48, 49, 55, 57, 58}
        for unit in visuals:
            self.assertIn("page", unit.locator, unit.unit_id)
            self.assertIn("sub_build", unit.locator, unit.unit_id)
            approved = (
                unit.unit_type == "diagram"
                or unit.locator["page"] in flagged_pages
            )
            expected = "reviewed" if approved else "source_stated"
            self.assertEqual(unit.review_state, expected, unit.unit_id)
            if approved:
                self.assertEqual(unit.approval_state, "approved", unit.unit_id)

    def test_links_are_sub_build_aware_and_keep_both_locators(self) -> None:
        self.assertGreaterEqual(len(self.ontology.visual_context_links), 200)
        for link in self.ontology.visual_context_links:
            self.assertEqual(link.context_kind, "instruction_derived")
            visual = self.units[link.visual_unit_id]
            step = self.units[link.build_step_id]
            self.assertEqual(
                link.visual_locator["sub_build"],
                step.locator["sub_build"],
            )
            self.assertEqual(
                visual.locator["sub_build"],
                step.locator["sub_build"],
            )
            self.assertTrue(link.build_locator.get("page"))
            self.assertTrue(link.visual_locator.get("page"))

    def test_some_links_are_reviewed_and_ambiguous_ones_need_review(self) -> None:
        states = {link.review_state for link in self.ontology.visual_context_links}
        self.assertEqual(states, {"reviewed", "needs_review"})
        self.assertTrue(
            any(
                link.visual_locator["page"] in {46, 47, 48, 49}
                and link.review_state == "needs_review"
                for link in self.ontology.visual_context_links
            )
        )

    def test_eligible_records_pass_through_batch_boundary(self) -> None:
        batch = release_content_batch(
            self.ontology, consumer="child_game_suggestion"
        )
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
                record.record_type == "visual_context_link"
                and record.review_state == "reviewed"
                for record in batch.eligible
            )
        )
        self.assertTrue(
            any(
                record.record_type == "visual_context_link"
                and record.reason_code == "claim_not_approved"
                for record in batch.excluded
            )
        )


class Book2BuildOccurrenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = load_vocabulary(VOCABULARY_PATH)
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def test_occurrences_only_cover_non_pilot_steps(self) -> None:
        self.assertGreaterEqual(len(self.registry.occurrences), 150)
        steps = {
            unit.unit_id
            for unit in self.ontology.units
            if unit.unit_type == "build_step"
        }
        for occurrence in self.registry.occurrences:
            self.assertIn(occurrence.step, steps, occurrence.occurrence_id)
            self.assertFalse(
                occurrence.occurrence_id.startswith("occ:bag7:"),
                occurrence.occurrence_id,
            )
            self.assertEqual(
                occurrence.provenance.get("source_id"), "build-text-2"
            )
            self.assertIn("page", occurrence.provenance)

    def test_unresolved_identity_and_source_counts_are_preserved(self) -> None:
        unresolved = [
            occurrence
            for occurrence in self.registry.occurrences
            if occurrence.concept_id is None
        ]
        grouped = [
            occurrence
            for occurrence in self.registry.occurrences
            if occurrence.quantity > 1
        ]
        self.assertTrue(unresolved)
        self.assertTrue(grouped)
        for occurrence in unresolved:
            self.assertTrue(occurrence.attributes.get("source_label"))
            self.assertIn("span", occurrence.provenance)
        for occurrence in grouped:
            self.assertEqual(
                occurrence.quantity, occurrence.attributes["count"]
            )

    def test_function_claims_remain_attached(self) -> None:
        self.assertTrue(self.registry.function_claims)
        occurrences = self.registry.occurrence_by_id
        for claim in self.registry.function_claims:
            occurrence = occurrences[claim.occurrence_id]
            self.assertEqual(claim.step, occurrence.step)
            self.assertEqual(claim.claim_type, "source_stated")
            self.assertEqual(claim.evidence.get("source_id"), "build-text-2")

    def test_no_invented_selection_rationales(self) -> None:
        self.assertEqual(self.registry.selection_rationales, ())

    def test_vocabulary_records_release_through_the_batch_seam(self) -> None:
        batch = release_content_batch(
            self.ontology,
            consumer="child_game_suggestion",
            vocabulary=self.registry,
        )
        types = {record.record_type for record in batch.eligible}
        self.assertIn("part_occurrence", types)
        self.assertIn("function_claim", types)


if __name__ == "__main__":
    unittest.main()
