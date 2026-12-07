from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

ARTIFACT = REPO_ROOT / "data" / "ontology" / "book-build-visual-records.json"
BOOKS = (
    REPO_ROOT / "data" / "ontology" / "book1-build-ontology.json",
    REPO_ROOT / "data" / "ontology" / "book2-build-ontology.json",
)


class BookBuildVisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        cls.ontologies = [load_content_ontology(path) for path in BOOKS]
        cls.units = {
            unit.unit_id: unit
            for ontology in cls.ontologies
            for unit in ontology.units
        }

    def test_every_link_target_is_a_diagram(self) -> None:
        targets = set(self.data["visual_target_ids"])
        self.assertEqual(len(targets), 187)
        for ontology in self.ontologies:
            for link in ontology.visual_context_links:
                unit = self.units[link.visual_unit_id]
                self.assertIn(unit.unit_type, {"diagram", "region"}, unit.unit_id)
                self.assertIn(unit.unit_id, targets)

    def test_summary_and_gaps(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["visual_targets"], 187)
        self.assertEqual(summary["diagram_targets"], 187)
        self.assertEqual(summary["page_targets_remaining"], 0)
        self.assertEqual(summary["extraction_only"], 18)
        self.assertEqual(summary["step_gaps"], 8)
        self.assertEqual(summary["rights_approved"], 0)
        self.assertTrue(self.data["step_gaps"])
        self.assertTrue(self.data["extraction_only_unit_ids"])

    def test_every_promoted_diagram_has_fields_and_uses(self) -> None:
        for visual_id in self.data["visual_target_ids"]:
            unit = self.units[visual_id]
            self.assertEqual(unit.review_state, "needs_review", visual_id)
            self.assertIn(unit.approval_state, {"candidate", "approved"}, visual_id)
            self.assertEqual(unit.rights_status, "provided", visual_id)
            self.assertEqual(unit.diagram_type, "build_step", visual_id)
            self.assertEqual(unit.visual_role, "process", visual_id)
            self.assertTrue(unit.what_it_shows, visual_id)
            self.assertTrue(unit.visual_message, visual_id)
            self.assertIsNotNone(unit.parent_id, visual_id)
            self.assertIn(self.units[unit.parent_id].unit_type, {"build_step"}, visual_id)
            self.assertTrue(unit.part_labels or unit.parts_unknown_reason, visual_id)
            self.assertGreaterEqual(len(unit.uses), 2, visual_id)
            for use in unit.uses:
                self.assertTrue(use.get("surrounding_description"), visual_id)
                self.assertTrue(use.get("explanation"), visual_id)
                self.assertTrue(use["source_ref"]["source_id"], visual_id)

    def test_parts_and_crop_paths_are_present(self) -> None:
        with_parts = 0
        for visual_id in self.data["visual_target_ids"]:
            unit = self.units[visual_id]
            if unit.part_labels:
                with_parts += 1
                self.assertTrue(unit.part_labels, visual_id)
            else:
                self.assertEqual(
                    unit.parts_unknown_reason,
                    "part_identity_not_source_stated",
                    visual_id,
                )
            if unit.crop_path:
                self.assertTrue(Path(unit.crop_path).is_file(), unit.crop_path)
        self.assertGreater(with_parts, 100)

    def test_outline_build_visuals_still_resolve(self) -> None:
        six = (REPO_ROOT / "docs" / "outline" / "session-6.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("build-visual-2#p055-step01", six)
        one = (REPO_ROOT / "docs" / "outline" / "session-1.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("build-visual-1#p001-step01", one)

    def test_boundaries_are_explicit(self) -> None:
        self.assertEqual(
            self.data["boundaries"]["review"],
            "Every promoted diagram is needs_review.",
        )
        self.assertEqual(self.data["summary"]["rights_approved"], 0)


if __name__ == "__main__":
    unittest.main()
