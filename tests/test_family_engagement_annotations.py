from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.family_engagement_annotations import (  # noqa: E402
    FamilyEngagementAnnotationError,
    build_family_engagement_annotations,
    load_family_engagement_annotations,
    write_family_engagement_annotations,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
ANNOTATION_PATH = (
    REPO_ROOT / "data" / "ontology" / "family-engagement-semantic-units.json"
)
RESEARCH_PATH = (
    REPO_ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


class FamilyEngagementAnnotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.raw = json.loads(ANNOTATION_PATH.read_text(encoding="utf-8"))
        cls.batch = load_family_engagement_annotations(
            ANNOTATION_PATH, cls.register
        )

    def load_modified(self, raw: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_family_engagement_annotations(path, self.register)

    def test_covers_family_deck_and_discover_more_game(self) -> None:
        self.assertEqual(
            {item.source_id for item in self.batch.coverage},
            {"ELR-002", "ELR-018"},
        )
        self.assertEqual(len(self.batch.units), 28)
        self.assertEqual(
            sum(
                1
                for unit in self.batch.units
                if unit.unit_type == "family_engagement_unit"
            ),
            6,
        )
        self.assertEqual(
            sum(
                1
                for unit in self.batch.units
                if unit.unit_type == "family_game_task"
            ),
            11,
        )
        self.assertEqual(
            {unit.bioglow_alignment for unit in self.batch.units},
            {"not_established"},
        )

    def test_caregiver_audience_stays_unknown_and_never_mixed(self) -> None:
        for unit in self.batch.units:
            self.assertIsNone(unit.audience.controlled_value)
            self.assertIn("caregiver", unit.audience.inferred_audience.casefold())
            self.assertEqual(unit.audience.confidence, "high")
            self.assertEqual(
                unit.audience.review_state, "inferred_needs_owner_review"
            )

    def test_family_participation_is_optional_and_t041_bounded(self) -> None:
        for unit in self.batch.units:
            self.assertEqual(unit.review_state, "needs_review")
            self.assertTrue(unit.what)
            self.assertTrue(unit.how)
            self.assertTrue(unit.sequence_role)
            self.assertTrue(unit.learner_action or unit.coach_action)
            if unit.unit_type == "reference_or_navigation_section":
                continue
            application = unit.proposed_application.casefold()
            self.assertIn("optional", application, unit.unit_id)
            self.assertIn("t-041", application, unit.unit_id)

    def test_source_scoring_claims_remain_claims_and_not_t041_inputs(self) -> None:
        scoring_units = [
            unit
            for unit in self.batch.units
            if "score" in unit.what.casefold()
            or "point" in unit.what.casefold()
        ]
        self.assertGreaterEqual(len(scoring_units), 1)
        for unit in scoring_units:
            self.assertIn("t-041", unit.proposed_application.casefold())
            self.assertEqual(unit.source_id, "ELR-018")
        for unit in self.batch.units:
            self.assertNotIn("t041_eligible", unit.__dict__)
            self.assertNotIn("scoring", unit.__dict__)
            self.assertNotIn("points", unit.__dict__)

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
        deck = [u for u in self.batch.units if u.source_id == "ELR-002"]
        game = [u for u in self.batch.units if u.source_id == "ELR-018"]
        self.assertTrue(
            all(
                u.visual_review_status
                == "not_visually_reviewed_text_extraction_only"
                for u in deck
            )
        )
        self.assertTrue(
            all(u.visual_review_status == "visually_reviewed_both_pages" for u in game)
        )

    def test_loader_rejects_scoring_or_alignment_leak(self) -> None:
        for key, value in (
            ("scoring", {"points": 12}),
            ("t041_eligible", True),
            ("outcome_ids", ["OUT-001"]),
        ):
            raw = copy.deepcopy(self.raw)
            raw["units"][0][key] = value
            with self.assertRaises(FamilyEngagementAnnotationError):
                self.load_modified(raw)

    def test_loader_rejects_audience_or_source_leak(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["units"][0]["audience"]["controlled_value"] = "mixed"
        with self.assertRaises(FamilyEngagementAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["units"][0]["source_id"] = "ELR-999"
        with self.assertRaises(FamilyEngagementAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["units"].append(copy.deepcopy(raw["units"][0]))
        with self.assertRaises(FamilyEngagementAnnotationError):
            self.load_modified(raw)

    def test_rebuild_is_deterministic_and_manifest_unchanged(self) -> None:
        manifest_before = MANIFEST_PATH.read_bytes()
        first = build_family_engagement_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )
        second = build_family_engagement_annotations(
            REPO_ROOT, RESEARCH_PATH, self.register
        )
        self.assertEqual(first.units, second.units)
        self.assertEqual(first.coverage, second.coverage)
        self.assertEqual(MANIFEST_PATH.read_bytes(), manifest_before)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            write_family_engagement_annotations(self.batch, path)
            first = path.read_bytes()
            write_family_engagement_annotations(self.batch, path)
            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
