from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

FILES = {
    "intro": REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3-v1.3.json",
    "mid": REPO_ROOT / "data" / "ontology" / "sessions-4-6-7-v1.3.json",
    "late": REPO_ROOT / "data" / "ontology" / "sessions-8-10-v1.3.json",
    "session5": REPO_ROOT / "data" / "ontology" / "session-5-v1.4.json",
}


class ActivityUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontologies = {
            name: load_content_ontology(path) for name, path in FILES.items()
        }
        cls.activities = [
            unit
            for ontology in cls.ontologies.values()
            for unit in ontology.units
            if unit.unit_type == "activity"
            and unit.unit_id.startswith("activity-")
        ]
        cls.by_id = {activity.unit_id: activity for activity in cls.activities}
        cls.build_map = json.loads(
            (REPO_ROOT / "data" / "ontology" / "build-session-map.json").read_text(
                encoding="utf-8"
            )
        )
        cls.s5_build_steps = {
            unit.unit_id
            for unit in cls.ontologies["session5"].units
            if unit.unit_type == "build_step"
        }

    def test_every_session_has_activities(self) -> None:
        for session in range(1, 11):
            session_id = f"session-{session}"
            self.assertTrue(
                any(
                    activity.session_id == session_id
                    for activity in self.activities
                ),
                session_id,
            )

    def test_activity_shape(self) -> None:
        for activity in self.activities:
            self.assertEqual(activity.activity_kind, "curriculum_task")
            self.assertIn(activity.activity_role, {"activity", "challenge"})
            self.assertIsNotNone(activity.sequence, activity.unit_id)
            self.assertTrue((activity.title or "").strip(), activity.unit_id)
            self.assertTrue(activity.source_unit_ids, activity.unit_id)
            self.assertTrue(activity.tasks, activity.unit_id)
            self.assertIn(
                activity.notebook_locator_status,
                {"present", "absent_in_source", "not_extracted"},
            )
            self.assertIn(
                activity.source_status,
                {"explicit_tasks", "video_reference", "lesson_reference", "inferred_candidate"},
            )
            self.assertEqual(activity.review_state, "needs_review", activity.unit_id)
            for task in activity.tasks:
                self.assertTrue(task.get("task_id"), activity.unit_id)
                self.assertTrue(task.get("text"), activity.unit_id)

    def test_session_6_relations(self) -> None:
        activity_1 = self.by_id["activity-6-1"]
        activity_2 = self.by_id["activity-6-2"]
        challenge = self.by_id["activity-6-3"]

        self.assertEqual(activity_1.required_build_steps, ())
        self.assertEqual(activity_2.required_build_steps, tuple(
            step_id
            for step_id, entry in self.build_map["steps"].items()
            if entry["bag"] == 8
        ))
        self.assertEqual(len(activity_2.related_build_steps), 41)
        self.assertEqual(challenge.required_build_steps, ())
        self.assertEqual(len(challenge.related_build_steps), 13)
        self.assertIn(
            ("9-13", "slides-6"),
            {(bag["range"], bag["source_id"]) for bag in activity_1.bag_references},
        )

    def test_session_5_relations(self) -> None:
        activity_1 = self.by_id["activity-5-1"]
        activity_2 = self.by_id["activity-5-2"]
        self.assertEqual(len(activity_1.required_build_steps), 8)
        self.assertEqual(activity_2.required_build_steps, ())
        self.assertEqual(len(activity_2.related_build_steps), 8)
        self.assertTrue(set(activity_1.required_build_steps) <= self.s5_build_steps)

    def test_session_7_is_self_directed(self) -> None:
        for activity_id in ("activity-7-1", "activity-7-2", "activity-7-3"):
            activity = self.by_id[activity_id]
            self.assertEqual(activity.required_build_steps, ())
            self.assertEqual(len(activity.related_build_steps), 21)

    def test_session_3_and_4_video_references_need_transcripts(self) -> None:
        self.assertEqual(self.by_id["activity-3-1"].transcript_status, "needs_transcript")
        self.assertEqual(self.by_id["activity-4-1"].transcript_status, "needs_transcript")

    def test_session_10_inferred_candidates(self) -> None:
        activity_1 = self.by_id["activity-10-1"]
        activity_2 = self.by_id["activity-10-2"]
        self.assertEqual(activity_1.source_status, "inferred_candidate")
        self.assertEqual(activity_2.source_status, "inferred_candidate")
        self.assertEqual(activity_1.notebook_locator_status, "present")

    def test_build_references_resolve(self) -> None:
        for activity in self.activities:
            if activity.session_id == "session-5":
                available = self.s5_build_steps
            else:
                available = set(self.build_map["steps"]) | set(
                    self.build_map["planned_steps"]
                )
            for reference in (
                activity.required_build_steps + activity.related_build_steps
            ):
                self.assertIn(reference, available, activity.unit_id)

    def test_source_units_resolve(self) -> None:
        for name, ontology in self.ontologies.items():
            unit_ids = {unit.unit_id for unit in ontology.units}
            for activity in ontology.units:
                if activity.unit_type != "activity" or not activity.unit_id.startswith(
                    "activity-"
                ):
                    continue
                for source_id in activity.source_unit_ids:
                    self.assertIn(source_id, unit_ids, f"{name}:{activity.unit_id}")


if __name__ == "__main__":
    unittest.main()
