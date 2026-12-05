from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_coach_archive_annotations,
)
from bioglow.content_ontology import load_content_ontology  # noqa: E402
from bioglow.crosswalks import (  # noqa: E402
    CrosswalkError,
    load_crosswalks,
    write_crosswalks,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "coach-archive-semantic-units.json"
)
ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"


def write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class CrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        register = load_source_register(REGISTER_PATH)
        cls.units = load_coach_archive_annotations(UNITS_PATH, register)
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.unit = cls.units.units[0]
        cls.session = cls.ontology.sessions[0]
        cls.outcome = cls.ontology.outcomes[0]

    def crosswalks(self) -> dict:
        return {
            "schema_version": "1.0",
            "crosswalk_register_id": "complementary-crosswalks",
            "content_ontology_schema_version": self.ontology.schema_version,
            "semantic_units_annotation_id": self.units.annotation_id,
            "crosswalks": [
                {
                    "crosswalk_id": "XW-001",
                    "unit_id": self.unit.unit_id,
                    "session_id": self.session.session_id,
                    "outcome_ids": [self.outcome.outcome_id],
                    "claim_type": "source_stated",
                    "review_state": "needs_review",
                    "approval_state": "candidate",
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                    "evidence": {
                        "source_id": self.unit.source_id,
                        "snapshot_id": self.unit.snapshot_id,
                        "locator": {"page": 1},
                        "quote_or_paraphrase": "Source evidence.",
                        "review_state": "needs_review",
                    },
                }
            ],
        }

    def load(self, payload: dict, units=None):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "crosswalks.json", payload)
            return load_crosswalks(
                path, self.ontology, units or self.units
            )

    def test_loads_candidate_crosswalk(self) -> None:
        loaded = self.load(self.crosswalks())
        self.assertEqual(len(loaded.crosswalks), 1)
        crosswalk = loaded.crosswalks[0]
        self.assertEqual(crosswalk.crosswalk_id, "XW-001")
        self.assertEqual(crosswalk.unit_id, self.unit.unit_id)
        self.assertEqual(crosswalk.session_id, self.session.session_id)
        self.assertEqual(crosswalk.outcome_ids, (self.outcome.outcome_id,))
        self.assertEqual(crosswalk.approval_state, "candidate")
        self.assertEqual(loaded.summary["crosswalk_count"], 1)

    def test_rejects_dangling_unit_session_and_outcome(self) -> None:
        cases = (
            ("unit_id", "UNKNOWN-UNIT"),
            ("session_id", "S99"),
            ("outcome_ids", ["OUT-UNKNOWN"]),
        )
        for field, value in cases:
            with self.subTest(field=field):
                raw = self.crosswalks()
                raw["crosswalks"][0][field] = value
                with self.assertRaises(CrosswalkError):
                    self.load(raw)

    def test_no_direct_outcome_is_explicit(self) -> None:
        raw = self.crosswalks()
        raw["crosswalks"][0]["session_id"] = None
        raw["crosswalks"][0]["outcome_ids"] = []
        raw["crosswalks"][0]["no_direct_outcome"] = True
        raw["crosswalks"][0]["no_direct_outcome_rationale"] = "No evidence."
        loaded = self.load(raw)
        self.assertTrue(loaded.crosswalks[0].no_direct_outcome)

        raw = self.crosswalks()
        raw["crosswalks"][0]["no_direct_outcome"] = True
        with self.assertRaises(CrosswalkError):
            self.load(raw)

    def test_approved_crosswalk_requires_reviewed_unit_and_evidence(self) -> None:
        raw = self.crosswalks()
        raw["crosswalks"][0]["approval_state"] = "approved"
        raw["crosswalks"][0]["review_state"] = "reviewed"
        raw["crosswalks"][0]["evidence"]["review_state"] = "reviewed"
        with self.assertRaises(CrosswalkError):
            self.load(raw)

        approved_unit = replace(
            self.unit, approval_state="approved", review_state="reviewed"
        )
        approved_units = replace(self.units, units=(approved_unit,))
        loaded = self.load(raw, approved_units)
        self.assertEqual(loaded.crosswalks[0].approval_state, "approved")

    def test_rejects_duplicate_crosswalk_ids(self) -> None:
        raw = self.crosswalks()
        raw["crosswalks"].append(copy.deepcopy(raw["crosswalks"][0]))
        with self.assertRaises(CrosswalkError):
            self.load(raw)

    def test_write_is_deterministic_and_reloads(self) -> None:
        loaded = self.load(self.crosswalks())
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = Path(temp_dir) / "first.json"
            second_path = Path(temp_dir) / "second.json"
            write_crosswalks(loaded, first_path)
            write_crosswalks(loaded, second_path)
            self.assertEqual(first_path.read_bytes(), second_path.read_bytes())
            reloaded = load_crosswalks(
                first_path, self.ontology, self.units
            )
        self.assertEqual(reloaded.crosswalks, loaded.crosswalks)


if __name__ == "__main__":
    unittest.main()
