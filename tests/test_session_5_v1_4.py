from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402


class Session5V14Tests(unittest.TestCase):
    def test_schema_1_4_batch(self) -> None:
        ontology = load_content_ontology(
            REPO_ROOT / "data" / "ontology" / "session-5-v1.4.json"
        )

        self.assertEqual(ontology.schema_version, "1.4")
        self.assertEqual(len(ontology.units), 345)
        self.assertEqual(len(ontology.sources), 11)
        self.assertEqual(len(ontology.sessions[0].session_arc), 35)

        core = [unit for unit in ontology.units if unit.session_id == "session-5"]
        supplemental = [unit for unit in ontology.units if unit.session_id is None]
        self.assertEqual(len(core), 38)
        self.assertEqual(len(supplemental), 307)
        for unit in supplemental:
            self.assertEqual(unit.sessionless_reason, "supplemental")

        self.assertFalse(
            any(
                source.source_id.startswith("XLR-") and "-S" in source.source_id
                for source in ontology.sources
            )
        )
        activities = [
            unit for unit in ontology.units if unit.unit_type == "activity"
        ]
        supplemental_activities = [
            unit
            for unit in activities
            if unit.activity_kind == "supplemental_activity"
        ]
        curriculum_activities = [
            unit
            for unit in activities
            if unit.activity_kind == "curriculum_task"
        ]
        self.assertEqual(len(supplemental_activities), 24)
        self.assertEqual(len(curriculum_activities), 2)

    def test_session_5_1_0_still_loads(self) -> None:
        ontology = load_content_ontology(
            REPO_ROOT / "data" / "ontology" / "session-5.json"
        )
        self.assertEqual(ontology.schema_version, "1.0")
        self.assertEqual(len(ontology.units), 36)


class CorpusRegisterTests(unittest.TestCase):
    def test_register(self) -> None:
        register = json.loads(
            (
                REPO_ROOT / "data" / "ontology" / "grades-2-5-corpus-register.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(register["register_id"], "grades-2-5-corpus")
        self.assertEqual(len(register["families"]), 61)
        self.assertEqual(len(register["aliases"]), 9)
        self.assertEqual(len(register["shared_build_sources"]), 2)
        self.assertEqual(register["summary"]["total_lessons"], 70)

        for family in register["families"]:
            self.assertEqual(family["source_layer"], "supplemental")
            self.assertEqual(family["rights_state"], "pending")
            self.assertEqual(family["approval_state"], "candidate")
            self.assertEqual(family["review_state"], "needs_review")
        for book in register["shared_build_sources"]:
            self.assertEqual(book["storage"], "private_cache")
            self.assertEqual(book["rights_state"], "pending")


class ExtendedLearningRegisterTests(unittest.TestCase):
    def test_74_sources_with_17_pending(self) -> None:
        register = json.loads(
            (
                REPO_ROOT
                / "data"
                / "ontology"
                / "extended-learning-source-register.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(len(register["sources"]), 74)
        new_sources = [
            source
            for source in register["sources"]
            if int(source["source_id"].split("-")[1]) >= 58
        ]
        self.assertEqual(len(new_sources), 17)
        for source in new_sources:
            self.assertEqual(source["rights_state"], "pending")
            self.assertEqual(source["approval_state"], "candidate")
            self.assertEqual(source["review_state"], "needs_review")


if __name__ == "__main__":
    unittest.main()
