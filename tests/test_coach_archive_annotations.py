from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    CoachArchiveAnnotationBatch,
    CoachArchiveAnnotationError,
    build_coach_archive_annotations,
    load_coach_archive_annotations,
    write_coach_archive_annotations,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
ANNOTATION_PATH = (
    REPO_ROOT / "data" / "ontology" / "coach-archive-semantic-units.json"
)
RESEARCH_PATH = (
    REPO_ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"

ARCHIVED_IDS = {f"ELR-{number:03d}" for number in range(3, 17)}


class CoachArchiveAnnotationLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.raw = json.loads(ANNOTATION_PATH.read_text(encoding="utf-8"))
        cls.batch = load_coach_archive_annotations(ANNOTATION_PATH, cls.register)

    def load_modified(self, raw: dict) -> CoachArchiveAnnotationBatch:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_coach_archive_annotations(path, self.register)

    def test_loads_expected_coach_and_archive_batch(self) -> None:
        self.assertIsInstance(self.batch, CoachArchiveAnnotationBatch)
        self.assertEqual(len(self.batch.sources), 17)
        self.assertEqual(len(self.batch.units), 246)
        self.assertEqual(
            sum(1 for unit in self.batch.units if unit.unit_type == "mentor_practice"),
            16,
        )
        self.assertEqual(
            sum(
                1
                for unit in self.batch.units
                if unit.unit_type == "archived_coach_session"
            ),
            66,
        )
        self.assertNotIn(
            "unit_group", {unit.unit_type for unit in self.batch.units}
        )

    def test_archived_units_are_comparative_only(self) -> None:
        archived = [
            unit for unit in self.batch.units if unit.source_id in ARCHIVED_IDS
        ]
        self.assertEqual(len(archived), 220)
        for unit in archived:
            self.assertEqual(unit.bioglow_alignment, "comparative_only")
            self.assertEqual(unit.review_state, "needs_review")
            self.assertFalse(hasattr(unit, "outcome_ids"))
            self.assertFalse(hasattr(unit, "session_ids"))

    def test_coach_units_are_not_child_facing(self) -> None:
        mentor = [
            unit
            for unit in self.batch.units
            if unit.unit_type == "mentor_practice"
        ]
        self.assertTrue(mentor)
        for unit in mentor:
            self.assertEqual(unit.audience.controlled_value, "coach")
            self.assertEqual(unit.bioglow_alignment, "not_established")
            self.assertNotEqual(unit.review_state, "reviewed")

    def test_every_unit_preserves_source_locator_and_hash(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        for unit in self.batch.units:
            source = by_id[unit.source_id]
            self.assertEqual(unit.source_path, source.path)
            self.assertEqual(unit.sha256, source.sha256)
            self.assertTrue(unit.source_locator)
            self.assertTrue(unit.evidence.text_or_paraphrase)
            self.assertEqual(unit.evidence.exact_locator, unit.source_locator)

    def test_visual_review_and_rights_stay_pending(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        for unit in self.batch.units:
            self.assertEqual(
                unit.visual_review_status,
                by_id[unit.source_id].visual_review_status,
            )
            self.assertEqual(unit.review_state, "needs_review")
        for source in self.register.sources:
            self.assertNotEqual(source.approval_state, "approved")

    def test_rejects_unknown_source(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["source_id"] = "ELR-999"
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_modified(raw)

    def test_rejects_duplicate_unit_ids(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"].append(copy.deepcopy(raw["units"][0]))
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_modified(raw)

    def test_rejects_invalid_controlled_intent(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["controlled_intent_values"] = ["not_an_intent"]
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_modified(raw)

    def test_rejects_archive_alignment_leak(self) -> None:
        raw = copy.deepcopy(self.raw)
        archive = next(
            unit for unit in raw["units"] if unit["source_id"] in ARCHIVED_IDS
        )
        archive["bioglow_alignment"] = "not_established"
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_modified(raw)

    def test_rejects_missing_source_coverage(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["coverage"].pop()
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_modified(raw)

    def test_rebuild_is_deterministic_and_register_unchanged(self) -> None:
        register_before = REGISTER_PATH.read_bytes()

        first = build_coach_archive_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )
        second = build_coach_archive_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )

        self.assertEqual(first.units, second.units)
        self.assertEqual(first.coverage, second.coverage)
        self.assertEqual(REGISTER_PATH.read_bytes(), register_before)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            write_coach_archive_annotations(self.batch, path)
            first = path.read_bytes()
            write_coach_archive_annotations(self.batch, path)

            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
