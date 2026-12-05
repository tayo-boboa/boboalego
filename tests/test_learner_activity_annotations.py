from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.learner_activity_annotations import (  # noqa: E402
    LearnerActivityAnnotationError,
    build_learner_activity_annotations,
    load_learner_activity_annotations,
    write_learner_activity_annotations,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
ANNOTATION_PATH = (
    REPO_ROOT / "data" / "ontology" / "learner-activity-semantic-units.json"
)
RESEARCH_PATH = (
    REPO_ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


class LearnerActivityAnnotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.raw = json.loads(ANNOTATION_PATH.read_text(encoding="utf-8"))
        cls.batch = load_learner_activity_annotations(
            ANNOTATION_PATH, cls.register
        )

    def load_modified(self, raw: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_learner_activity_annotations(path, self.register)

    def test_covers_all_optional_learner_resources(self) -> None:
        self.assertEqual(len(self.batch.coverage), 38)
        self.assertEqual(len(self.batch.units), 274)
        self.assertEqual(
            sum(1 for unit in self.batch.units if unit.unit_type == "activity"),
            184,
        )
        self.assertEqual(
            {unit.bioglow_alignment for unit in self.batch.units},
            {"not_established"},
        )

    def test_semantic_fields_are_present_and_not_guide_aligned(self) -> None:
        for unit in self.batch.units:
            self.assertTrue(unit.what)
            self.assertTrue(unit.how)
            self.assertTrue(unit.sequence_role)
            self.assertTrue(unit.learner_action or unit.coach_action)
            self.assertEqual(unit.review_state, "needs_review")
            self.assertNotIn("comparative_only", unit.bioglow_alignment)
            for value in unit.controlled_intent_values:
                self.assertIn(
                    value,
                    {
                        "orient_recall",
                        "define_explain",
                        "prompt_discussion",
                        "demonstrate",
                        "build_code",
                        "practice_apply",
                        "design_create",
                        "reflect_share",
                        "logistics_safety_cleanup",
                    },
                )

    def test_materials_age_time_safety_only_contain_source_values(self) -> None:
        for unit in self.batch.units:
            for value in (
                unit.materials,
                unit.time,
                unit.age,
                unit.safety,
                unit.accessibility,
            ):
                self.assertTrue(value is None or bool(value.strip()), unit.unit_id)
        self.assertGreaterEqual(
            sum(1 for unit in self.batch.units if unit.materials is None),
            1,
        )

    def test_source_locators_extraction_and_visual_review_are_preserved(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        for unit in self.batch.units:
            source = by_id[unit.source_id]
            self.assertEqual(unit.source_path, source.path)
            self.assertEqual(unit.sha256, source.sha256)
            self.assertEqual(unit.extraction_method, source.extraction_method)
            self.assertEqual(
                unit.visual_review_status, source.visual_review_status
            )
            self.assertTrue(unit.source_locator)
            self.assertEqual(unit.evidence.exact_locator, unit.source_locator)

    def test_no_ocr_or_image_layer_annotation_is_created(self) -> None:
        for unit in self.raw["units"]:
            self.assertNotIn("regions", unit)
            self.assertNotIn("image_layers", unit)
            self.assertNotIn("ocr_blocks", unit)
            self.assertNotIn("crop_layers", unit)
        self.assertNotIn("regions", self.raw)
        self.assertNotIn("image_layers", self.raw)

    def test_loader_rejects_image_layer_scope_creep(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["image_layers"] = [{"layer": 1}]
        with self.assertRaises(LearnerActivityAnnotationError):
            self.load_modified(raw)

    def test_rejects_unknown_source_and_duplicate_units(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["source_id"] = "ELR-999"
        with self.assertRaises(LearnerActivityAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["units"].append(copy.deepcopy(raw["units"][0]))
        with self.assertRaises(LearnerActivityAnnotationError):
            self.load_modified(raw)

    def test_rejects_guide_alignment_leak(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["bioglow_alignment"] = "comparative_only"
        with self.assertRaises(LearnerActivityAnnotationError):
            self.load_modified(raw)

    def test_rebuild_is_deterministic_and_manifest_unchanged(self) -> None:
        manifest_before = MANIFEST_PATH.read_bytes()
        first = build_learner_activity_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )
        second = build_learner_activity_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )
        self.assertEqual(first.units, second.units)
        self.assertEqual(first.coverage, second.coverage)
        self.assertEqual(MANIFEST_PATH.read_bytes(), manifest_before)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            write_learner_activity_annotations(self.batch, path)
            first = path.read_bytes()
            write_learner_activity_annotations(self.batch, path)
            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
