from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    load_content_ontology,
    release_content_batch,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
BAG7_PATH = REPO_ROOT / "data" / "ontology" / "bag7-selection-rationales.json"


def write_ontology(raw: dict) -> Path:
    directory = Path(tempfile.mkdtemp())
    path = directory / "ontology.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def reviewed_audience_ontology() -> Path:
    raw = json.loads(ONTOLOGY_PATH.read_text(encoding="utf-8"))
    raw["schema_version"] = "1.1"
    for source in raw["sources"]:
        source["audience"] = "mixed" if source["kind"] == "guide" else "learner"
    return write_ontology(raw)


class Session5AndBag7BatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bag7 = load_vocabulary(BAG7_PATH)
        cls.legacy = load_content_ontology(ONTOLOGY_PATH)
        cls.reviewed = load_content_ontology(reviewed_audience_ontology())

    def test_1_0_session_5_still_loads_with_unknown_audience(self) -> None:
        self.assertEqual(self.legacy.schema_version, "1.0")
        self.assertEqual(
            {source.audience for source in self.legacy.sources},
            {"unknown"},
        )

    def test_legacy_session_5_is_child_ineligible_but_course_usable(self) -> None:
        child = release_content_batch(
            self.legacy,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )
        self.assertEqual(child.eligible, ())
        excluded = {record.record_id: record for record in child.excluded}
        self.assertEqual(excluded["slides-5#s01"].reason_code, "audience_unknown")

        course = release_content_batch(
            self.legacy,
            consumer="course_authoring",
            vocabulary=self.bag7,
        )
        course_ids = {record.record_id for record in course.eligible}
        self.assertIn("slides-5#s01", course_ids)
        self.assertIn("occ:bag7:step01.1-tan-2x8-plate", course_ids)

    def test_reviewed_audience_releases_bag7_part_and_rationale_records(self) -> None:
        batch = release_content_batch(
            self.reviewed,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )

        by_type: dict[str, set[str]] = {}
        for record in batch.eligible:
            by_type.setdefault(record.record_type, set()).add(record.record_id)
        self.assertEqual(len(by_type["part_occurrence"]), 12)
        self.assertEqual(len(by_type["function_claim"]), 10)
        self.assertEqual(len(by_type["selection_rationale"]), 10)
        self.assertTrue(
            all(record.audience in {"learner", "mixed"} for record in batch.eligible)
        )
        self.assertFalse(
            any(
                record.reason_code == "audience_disallowed"
                for record in batch.excluded
            )
        )

    def test_bag7_step_session_use_and_evidence_survive_release(self) -> None:
        batch = release_content_batch(
            self.reviewed,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )

        occurrence = next(
            record
            for record in batch.eligible
            if record.record_id == "occ:bag7:step01.1-tan-2x8-plate"
        )
        step = "build-text-2#p012-step01.1-lift-research-device"
        self.assertEqual(
            occurrence.session_ids,
            self.bag7.session_ids_for_step(step),
        )
        self.assertEqual(occurrence.locator["source_id"], "build-text-2")

        rationale = next(
            record
            for record in batch.eligible
            if record.record_type == "selection_rationale"
        )
        self.assertEqual(rationale.claim_type, "source_stated")
        self.assertIn("step", rationale.provenance["evidence"])

    def test_release_is_deterministic_for_unchanged_snapshots(self) -> None:
        first = release_content_batch(
            self.reviewed,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )
        second = release_content_batch(
            self.reviewed,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )

        self.assertEqual(first, second)

    def test_t041_can_read_approved_motor_step_records(self) -> None:
        batch = release_content_batch(
            self.reviewed,
            consumer="child_game_suggestion",
            vocabulary=self.bag7,
        )
        by_id = {record.record_id: record for record in batch.eligible}

        occurrence = by_id["occ:bag7:step12.1-electric-motor"]
        rationale = by_id["rat:bag7:step12.1-electric-motor"]
        function = by_id["fn:bag7:step12.1-electric-motor"]

        self.assertEqual(occurrence.session_ids, ("session-5",))
        self.assertEqual(occurrence.claim_type, None)
        self.assertEqual(rationale.claim_type, "source_stated")
        self.assertEqual(rationale.review_state, "source_stated")
        self.assertEqual(rationale.provenance["evidence"]["page"], 14)
        self.assertEqual(function.claim_type, "source_stated")
        self.assertEqual(function.provenance["occurrence_id"], occurrence.record_id)
        self.assertEqual(
            {record.record_type for record in (occurrence, rationale, function)},
            {"part_occurrence", "selection_rationale", "function_claim"},
        )


if __name__ == "__main__":
    unittest.main()
