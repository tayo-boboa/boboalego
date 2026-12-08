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

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "sessions-8-10.json"
SLIDE_SOURCES = ("slides-8", "slides-9", "slides-10")


class Sessions810OntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.sources = {source.source_id: source for source in cls.ontology.sources}

    def test_batch_loads_as_1_1_with_explicit_audiences(self) -> None:
        self.assertEqual(self.ontology.schema_version, "1.1")
        for source_id in SLIDE_SOURCES:
            self.assertEqual(self.sources[source_id].kind, "slides")
            self.assertEqual(self.sources[source_id].audience, "learner")
        self.assertEqual(self.sources["session-guide"].audience, "coach")
        self.assertEqual(
            self.sources["student-engineering-book"].audience, "learner"
        )
        for source_id in ("team-reviewing-flowchart", "team-scope-sequence"):
            self.assertEqual(self.sources[source_id].audience, "coach")

    def test_sessions_8_9_10_have_guide_outcomes(self) -> None:
        sessions = {session.number: session for session in self.ontology.sessions}
        self.assertEqual(set(sessions), {8, 9, 10})
        self.assertEqual(len(sessions[8].outcome_ids), 2)
        self.assertEqual(len(sessions[9].outcome_ids), 3)
        self.assertEqual(len(sessions[10].outcome_ids), 2)

        outcomes = {outcome.outcome_id: outcome for outcome in self.ontology.outcomes}
        for session in sessions.values():
            for outcome_id in session.outcome_ids:
                self.assertEqual(outcomes[outcome_id].source_id, "session-guide")
                self.assertEqual(outcomes[outcome_id].review_state, "reviewed")

    def test_every_slide_has_intent_and_outcome_or_explicit_no_direct(self) -> None:
        slide_units = [unit for unit in self.ontology.units if unit.unit_type == "slide"]
        self.assertEqual(len(slide_units), 34)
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

    def test_notebook_page_units_split_page_22_and_23(self) -> None:
        units = {unit.unit_id: unit for unit in self.ontology.units}
        p022 = units["student-engineering-book#p022"]
        p023 = units["student-engineering-book#p023"]
        self.assertEqual(p022.locator["page"], 22)
        self.assertEqual(p022.locator["page_span"], [22, 24])
        self.assertEqual(p022.pedagogical_intent.outcome_ids, ("outcome-8-1",))
        self.assertEqual(p023.locator["page"], 23)
        self.assertEqual(p023.locator["page_span"], [22, 24])
        self.assertEqual(p023.pedagogical_intent.outcome_ids, ("outcome-8-2",))
        self.assertIn("Requirements", p023.pedagogical_intent.what)

    def test_gaps_and_partial_coverage_are_explicit(self) -> None:
        coverage = {entry.source_kind: entry for entry in self.ontology.coverage}

        self.assertEqual(coverage["transcript"].status, "unavailable")
        self.assertEqual(coverage["build"].status, "not_applicable")
        self.assertEqual(coverage["vision"].status, "needs_review")
        self.assertEqual(coverage["link"].status, "needs_review")
        self.assertIn("outside this batch", coverage["slides"].reason)
        self.assertIn("page 23", coverage["notebook"].reason.lower())
        self.assertEqual(
            [unit for unit in self.ontology.units if unit.unit_type in {"region", "diagram"}],
            [],
        )


class Sessions810ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def test_child_release_excludes_team_planning_material(self) -> None:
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
            {"slides-8", "slides-9", "slides-10", "student-engineering-book"},
        )
        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(
            excluded["team-reviewing-flowchart#p001"].reason_code,
            "audience_disallowed",
        )

    def test_course_release_includes_coach_planning_units(self) -> None:
        batch = release_content_batch(
            self.ontology, consumer="course_authoring"
        )

        by_id = {record.record_id: record for record in batch.eligible}
        self.assertIn("team-reviewing-flowchart#p001", by_id)
        self.assertIn("team-scope-sequence#p001", by_id)
        self.assertEqual(by_id["team-scope-sequence#p001"].audience, "coach")
        self.assertIn("slides-9#s07", by_id)

    def test_each_session_source_is_independently_releasable(self) -> None:
        expected = {"slides-8": 12, "slides-9": 11, "slides-10": 11}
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

    def test_release_does_not_claim_complete_corpus(self) -> None:
        batch = release_content_batch(self.ontology, consumer="course_authoring")
        coverage = {entry.source_kind: entry for entry in batch.coverage}

        self.assertIn("outside this batch", coverage["slides"].reason)
        self.assertEqual(coverage["transcript"].status, "unavailable")
        self.assertEqual(coverage["vision"].status, "needs_review")


if __name__ == "__main__":
    unittest.main()
