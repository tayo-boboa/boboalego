from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    ASSISTANT_INTENTS,
    FACILITATION_MOVES,
    PEDAGOGICAL_INTENTS,
    load_content_ontology,
)

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"


class Session5OntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def slides(self) -> list:
        return [unit for unit in self.ontology.units if unit.unit_type == "slide"]

    def test_session_5_ontology_loads_with_version(self) -> None:
        self.assertEqual(self.ontology.schema_version, "1.0")
        self.assertTrue(self.ontology.program_purpose)

    def test_declares_guide_and_slides_sources(self) -> None:
        by_id = {source.source_id: source for source in self.ontology.sources}

        self.assertEqual(by_id["session-guide"].authority_role, "curriculum_authority")
        self.assertEqual(by_id["slides-5"].authority_role, "instructional_delivery")
        self.assertEqual(len(by_id["session-guide"].source_hash), 64)
        self.assertEqual(len(by_id["slides-5"].source_hash), 64)

    def test_session_5_has_two_guide_outcomes(self) -> None:
        sessions = [s for s in self.ontology.sessions if s.number == 5]

        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0].title, "Science Helpers")
        self.assertEqual(len(sessions[0].outcome_ids), 2)
        outcomes = {o.outcome_id: o for o in self.ontology.outcomes}
        for outcome_id in sessions[0].outcome_ids:
            self.assertIn(outcome_id, outcomes)
            self.assertEqual(outcomes[outcome_id].source_id, "session-guide")
            self.assertEqual(outcomes[outcome_id].review_state, "source_stated")
            self.assertEqual(outcomes[outcome_id].locator.get("page"), 18)

    def test_every_slide_has_one_complete_primary_intent(self) -> None:
        slides = self.slides()

        self.assertEqual(len(slides), 12)
        for unit in slides:
            intent = unit.pedagogical_intent
            self.assertIsNotNone(intent, unit.unit_id)
            assert intent is not None
            self.assertIn(intent.primary, PEDAGOGICAL_INTENTS, unit.unit_id)
            self.assertTrue(intent.what.strip(), unit.unit_id)
            self.assertTrue(intent.how.strip(), unit.unit_id)
            self.assertTrue(intent.sequence_role.strip(), unit.unit_id)
            self.assertTrue(intent.learner_action.strip(), unit.unit_id)

    def test_every_slide_links_to_outcome_or_declares_no_direct_outcome(self) -> None:
        outcome_ids = {outcome.outcome_id for outcome in self.ontology.outcomes}

        for unit in self.slides():
            intent = unit.pedagogical_intent
            assert intent is not None
            if intent.no_direct_outcome:
                self.assertTrue(
                    intent.no_direct_outcome_rationale.strip(), unit.unit_id
                )
                self.assertEqual(intent.outcome_ids, (), unit.unit_id)
            else:
                self.assertTrue(intent.outcome_ids, unit.unit_id)
                self.assertLessEqual(set(intent.outcome_ids), outcome_ids, unit.unit_id)

    def test_review_state_is_explicit_for_every_slide(self) -> None:
        for unit in self.slides():
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)

    def test_assistant_intents_are_separate_and_valid(self) -> None:
        for unit in self.slides():
            intent = unit.pedagogical_intent
            assert intent is not None
            self.assertLessEqual(set(unit.assistant_intents), ASSISTANT_INTENTS)
            self.assertNotIn(intent.primary, ASSISTANT_INTENTS, unit.unit_id)

    def test_explicit_timing_is_source_stated_and_estimates_are_absent(self) -> None:
        by_id = {unit.unit_id: unit for unit in self.slides()}

        self.assertEqual(by_id["slides-5#s04"].timing.get("source_stated_seconds"), 600)
        self.assertEqual(by_id["slides-5#s11"].timing.get("source_stated_seconds"), 600)
        for unit in self.slides():
            self.assertIn("source_stated_seconds", unit.timing, unit.unit_id)
            self.assertIn("estimate_seconds", unit.timing, unit.unit_id)
            self.assertIsNone(unit.timing.get("estimate_seconds"), unit.unit_id)

    def test_slides_preserve_source_order(self) -> None:
        slide_numbers = sorted(int(unit.locator["slide"]) for unit in self.slides())

        self.assertEqual(slide_numbers, list(range(1, 13)))

    def test_each_slide_has_its_own_stable_id(self) -> None:
        unit_ids = [unit.unit_id for unit in self.slides()]

        self.assertEqual(len(unit_ids), len(set(unit_ids)))
        for unit in self.slides():
            self.assertIn("slides-5#s", unit.unit_id)
            self.assertEqual(unit.source_id, "slides-5")

    def test_facilitation_policy_is_present_and_grounded(self) -> None:
        policy = self.ontology.facilitation

        self.assertIsNotNone(policy)
        assert policy is not None
        self.assertEqual(policy.stance, "facilitator")
        self.assertTrue(policy.moves)
        self.assertTrue(policy.avoid)
        self.assertEqual(policy.evidence.get("source_id"), "session-guide")
        self.assertLessEqual(set(policy.moves), FACILITATION_MOVES)

    def test_every_slide_declares_facilitation_moves(self) -> None:
        for unit in self.slides():
            self.assertTrue(unit.facilitation_moves, unit.unit_id)
            self.assertLessEqual(
                set(unit.facilitation_moves), FACILITATION_MOVES, unit.unit_id
            )


if __name__ == "__main__":
    unittest.main()
