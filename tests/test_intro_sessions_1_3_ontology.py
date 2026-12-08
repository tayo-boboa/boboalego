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

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3.json"
SLIDE_SOURCES = ("slides-intro", "slides-1", "slides-2", "slides-3")


class IntroSessionsBatchOntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.sources = {source.source_id: source for source in cls.ontology.sources}
        cls.units = {unit.unit_id: unit for unit in cls.ontology.units}

    def test_batch_loads_as_1_1_with_explicit_audiences(self) -> None:
        self.assertEqual(self.ontology.schema_version, "1.1")
        for source_id in SLIDE_SOURCES:
            self.assertIn(source_id, self.sources)
            self.assertEqual(self.sources[source_id].kind, "slides")
            self.assertNotEqual(self.sources[source_id].audience, "unknown")

        self.assertEqual(self.sources["slides-intro"].audience, "coach")
        for source_id in ("slides-1", "slides-2", "slides-3"):
            self.assertEqual(self.sources[source_id].audience, "learner")
        self.assertEqual(
            self.sources["student-engineering-book"].audience, "learner"
        )
        for source_id in ("team-reviewing-flowchart", "team-scope-sequence"):
            self.assertEqual(self.sources[source_id].audience, "coach")

    def test_sessions_1_to_3_have_guide_outcomes(self) -> None:
        sessions = {session.number: session for session in self.ontology.sessions}
        self.assertEqual(set(sessions), {1, 2, 3})
        self.assertEqual(len(sessions[1].outcome_ids), 3)
        self.assertEqual(len(sessions[2].outcome_ids), 2)
        self.assertEqual(len(sessions[3].outcome_ids), 2)

        outcomes = {outcome.outcome_id: outcome for outcome in self.ontology.outcomes}
        for session in sessions.values():
            for outcome_id in session.outcome_ids:
                self.assertEqual(outcomes[outcome_id].source_id, "session-guide")
                self.assertEqual(outcomes[outcome_id].review_state, "reviewed")

    def test_every_slide_has_intent_and_outcome_or_explicit_no_direct(self) -> None:
        slide_units = [unit for unit in self.ontology.units if unit.unit_type == "slide"]
        self.assertEqual(len(slide_units), 52)
        outcome_ids = {outcome.outcome_id for outcome in self.ontology.outcomes}

        for unit in slide_units:
            intent = unit.pedagogical_intent
            self.assertIsNotNone(intent, unit.unit_id)
            assert intent is not None
            self.assertTrue(intent.primary, unit.unit_id)
            self.assertTrue(intent.what, unit.unit_id)
            self.assertTrue(intent.how, unit.unit_id)
            self.assertTrue(intent.sequence_role, unit.unit_id)
            self.assertTrue(intent.learner_action, unit.unit_id)
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)
            if intent.no_direct_outcome:
                self.assertEqual(intent.outcome_ids, (), unit.unit_id)
                self.assertTrue(intent.no_direct_outcome_rationale, unit.unit_id)
            else:
                self.assertTrue(intent.outcome_ids, unit.unit_id)
                self.assertLessEqual(set(intent.outcome_ids), outcome_ids, unit.unit_id)

    def test_intro_slides_are_coach_facing_with_no_invented_outcomes(self) -> None:
        intro = [
            unit
            for unit in self.ontology.units
            if unit.source_id == "slides-intro"
        ]
        self.assertEqual(len(intro), 14)
        for unit in intro:
            self.assertEqual(
                self.ontology.effective_audience(unit.unit_id),
                "coach",
                unit.unit_id,
            )
            intent = unit.pedagogical_intent
            assert intent is not None
            self.assertTrue(intent.no_direct_outcome, unit.unit_id)

    def test_notebook_and_team_units_keep_their_audiences(self) -> None:
        notebook = [
            unit
            for unit in self.ontology.units
            if unit.source_id == "student-engineering-book"
        ]
        team = [
            unit
            for unit in self.ontology.units
            if unit.source_id.startswith("team-")
        ]

        self.assertGreaterEqual(len(notebook), 4)
        self.assertGreaterEqual(len(team), 2)
        self.assertTrue(
            all(
                self.ontology.effective_audience(unit.unit_id) == "learner"
                for unit in notebook
            )
        )
        self.assertTrue(
            all(
                self.ontology.effective_audience(unit.unit_id) == "coach"
                for unit in team
            )
        )

    def test_notebook_page_units_split_page_8_and_9(self) -> None:
        p008 = self.units["student-engineering-book#p008"]
        p009 = self.units["student-engineering-book#p009"]
        self.assertEqual(p008.locator["page"], 8)
        self.assertEqual(p008.locator["page_span"], [8, 9])
        self.assertEqual(p008.pedagogical_intent.outcome_ids, ("outcome-1-1",))
        self.assertEqual(p009.locator["page"], 9)
        self.assertEqual(p009.locator["page_span"], [8, 9])
        self.assertEqual(p009.pedagogical_intent.outcome_ids, ("outcome-1-2",))
        self.assertIn("Build the tree model", p009.pedagogical_intent.what)

    def test_unavailable_and_review_sources_are_explicit(self) -> None:
        coverage = {entry.source_kind: entry for entry in self.ontology.coverage}

        self.assertEqual(coverage["transcript"].status, "unavailable")
        self.assertIn("transcript", coverage["transcript"].reason.lower())
        self.assertEqual(coverage["vision"].status, "needs_review")
        self.assertEqual(coverage["link"].status, "needs_review")
        self.assertEqual(coverage["build"].status, "not_applicable")
        self.assertIn("outside this batch", coverage["slides"].reason)
        self.assertEqual(
            [unit for unit in self.ontology.units if unit.unit_type in {"region", "diagram"}],
            [],
        )


class IntroSessionsBatchReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def test_child_release_keeps_learner_units_and_excludes_coach_material(self) -> None:
        batch = release_content_batch(
            self.ontology, consumer="child_game_suggestion"
        )

        by_source = {
            record.source_id
            for record in batch.eligible
            if record.record_type == "content_unit"
        }
        self.assertEqual(
            by_source,
            {"slides-1", "slides-2", "slides-3", "student-engineering-book"},
        )
        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["slides-intro#s01"].reason_code, "audience_disallowed")
        self.assertTrue(
            all(
                record.reason_code in {"audience_disallowed", "audience_unknown"}
                for record in batch.excluded
            )
        )

    def test_course_release_includes_coach_intro_and_team_units(self) -> None:
        batch = release_content_batch(
            self.ontology, consumer="course_authoring"
        )

        by_id = {record.record_id: record for record in batch.eligible}
        self.assertEqual(by_id["slides-intro#s01"].audience, "coach")
        self.assertIn("team-reviewing-flowchart#p001", by_id)
        self.assertIn("team-scope-sequence#p001", by_id)
        self.assertIn("slides-1#s01", by_id)

    def test_each_session_source_is_independently_releasable(self) -> None:
        expected = {
            "slides-intro": 14,
            "slides-1": 13,
            "slides-2": 13,
            "slides-3": 12,
        }
        for source_id, count in expected.items():
            with self.subTest(source_id=source_id):
                batch = release_content_batch(
                    self.ontology,
                    consumer="course_authoring",
                    source_ids=[source_id],
                )
                self.assertEqual(len(batch.eligible), count)
                self.assertEqual(
                    {entry.source_kind for entry in batch.coverage},
                    {"slides"},
                )

    def test_batch_release_is_not_claimed_as_complete_corpus(self) -> None:
        batch = release_content_batch(self.ontology, consumer="course_authoring")
        coverage = {entry.source_kind: entry for entry in batch.coverage}

        self.assertIn("outside this batch", coverage["slides"].reason)
        self.assertEqual(coverage["transcript"].status, "unavailable")
        self.assertEqual(coverage["vision"].status, "needs_review")


if __name__ == "__main__":
    unittest.main()
