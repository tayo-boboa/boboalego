from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.build_steps import build_record_chunks  # noqa: E402
from bioglow.ingest.step_records import StepRecord  # noqa: E402

MAP_PATH = REPO_ROOT / "data" / "ontology" / "build-session-map.json"
BOOK2_PATH = REPO_ROOT / "data" / "ontology" / "book2-build-ontology.json"


class BuildSessionMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.map = json.loads(MAP_PATH.read_text(encoding="utf-8"))

    def test_coverage(self) -> None:
        coverage = self.map["coverage"]
        self.assertEqual(coverage["book1_steps"], 109)
        self.assertEqual(coverage["book2_steps"], 213)
        self.assertEqual(coverage["tree_steps"], 109)
        self.assertEqual(coverage["animal_steps"], 159)
        self.assertEqual(coverage["bag7_steps"], 41)
        self.assertEqual(coverage["bag8_steps"], 13)
        self.assertEqual(coverage["pilot_links"], 12)
        self.assertEqual(coverage["planned_session_3_steps"], 28)
        self.assertEqual(coverage["planned_session_4_steps"], 21)

    def test_every_step_has_a_session(self) -> None:
        for step_id, entry in self.map["steps"].items():
            self.assertTrue(entry["session_id"], step_id)
            self.assertIn(entry["session_id"], {
                "session-1",
                "session-2",
                "session-5",
                "session-6",
            })

    def test_pilot_links_are_preserved_and_flagged(self) -> None:
        self.assertEqual(len(self.map["pilot_links"]), 12)
        for link in self.map["pilot_links"]:
            self.assertEqual(link["session_id"], "session-5")
            if link["step_id"] not in self.map["steps"]:
                self.assertIn(link["step_id"], self.map["pilot_unresolved"])

    def test_planned_session_3_and_4_steps(self) -> None:
        planned = self.map["planned_steps"]
        session3 = [
            step_id
            for step_id, entry in planned.items()
            if entry["session_id"] == "session-3"
        ]
        session4 = [
            step_id
            for step_id, entry in planned.items()
            if entry["session_id"] == "session-4"
        ]
        self.assertEqual(len(session3), 28)
        self.assertEqual(len(session4), 21)

    def test_activity_relations(self) -> None:
        relations = {item["activity_id"]: item for item in self.map["activity_relations"]}
        self.assertEqual(relations["activity-6-1"]["required_build_steps"], [])
        self.assertEqual(len(relations["activity-6-2"]["required_build_steps"]), 13)
        self.assertEqual(len(relations["activity-6-2"]["related_build_steps"]), 41)
        self.assertEqual(relations["activity-7-1"]["required_build_steps"], [])
        self.assertTrue(relations["activity-7-1"]["self_directed"])

    def test_discrepancy_is_flagged(self) -> None:
        discrepancy = self.map["discrepancies"][0]
        self.assertEqual(discrepancy["guide"], "9-12")
        self.assertEqual(discrepancy["slide"], "9-13")
        self.assertEqual(discrepancy["resolution"], "flagged_not_resolved")

    def test_book2_coverage_reason_is_corrected(self) -> None:
        book2 = json.loads(BOOK2_PATH.read_text(encoding="utf-8"))
        reason = next(
            entry["reason"]
            for entry in book2["coverage"]
            if entry["source_kind"] == "build"
        )
        self.assertIn("213 total", reason)
        self.assertIn("41 Bag 7", reason)

    def test_real_build_chunk_gets_the_session(self) -> None:
        record = StepRecord(
            doc_id="build-text-2",
            source_path="Session Material/text.pdf",
            source_hash="abc123",
            page=16,
            step=1,
            substep="1",
            sub_build="Hub and Sensor Frame",
            ocr_text="Place the frame.",
        )
        chunk = build_record_chunks([record], doc_type="pdf")[0]
        self.assertEqual(chunk["session"], "session-6")

    def test_unknown_build_chunk_stays_unassigned(self) -> None:
        record = StepRecord(
            doc_id="build-text-2",
            source_path="Session Material/text.pdf",
            source_hash="abc123",
            page=99,
            step=99,
            substep=None,
            sub_build="Unknown",
            ocr_text="Unknown step.",
        )
        chunk = build_record_chunks([record], doc_type="pdf")[0]
        self.assertIsNone(chunk["session"])

    def test_visual_steps_map(self) -> None:
        self.assertEqual(
            self.map["visual_steps"].get("build-visual-2#p055-step01"),
            "session-6",
        )


if __name__ == "__main__":
    unittest.main()
