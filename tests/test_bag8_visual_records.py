from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

BOOK2 = REPO_ROOT / "data" / "ontology" / "book2-build-ontology.json"


class Bag8VisualRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(BOOK2)
        cls.units = {unit.unit_id: unit for unit in cls.ontology.units}
        cls.records = [
            "build-visual-2#p054-step08",
            "build-visual-2#p055-step01",
            "build-visual-2#p055-step02",
            "build-visual-2#p055-step03",
            "build-visual-2#p056-step04",
            "build-visual-2#p057-step05",
            "build-visual-2#p058-step06",
            "build-visual-2#p059-step07",
        ]

    def test_eight_diagram_records(self) -> None:
        for unit_id in self.records:
            unit = self.units[unit_id]
            self.assertEqual(unit.unit_type, "diagram", unit_id)
            self.assertIsNotNone(unit.parent_id, unit_id)
            self.assertIsNotNone(unit.bounds, unit_id)
            self.assertTrue(unit.what_it_shows, unit_id)
            self.assertTrue(unit.visual_message, unit_id)
            self.assertEqual(len(unit.uses), 2, unit_id)
            self.assertEqual(unit.review_state, "reviewed", unit_id)
            self.assertEqual(unit.approval_state, "approved", unit_id)
            self.assertEqual(unit.rights_status, "provided", unit_id)
            # Part identity is still unreviewed, even though the page is approved.
            self.assertEqual(unit.parts_unknown_reason, "unreviewed", unit_id)
            self.assertTrue(unit.part_labels, unit_id)

    def test_page_54_is_the_parts_page(self) -> None:
        unit = self.units["build-visual-2#p054-step08"]
        self.assertEqual(unit.diagram_type, "part_callout")
        self.assertEqual(unit.visual_role, "example")
        self.assertIsNone(unit.locator.get("step"))
        self.assertIn("hub", unit.what_it_shows.lower())
        self.assertIn("sensor", unit.what_it_shows.lower())

    def test_steps_are_build_step_diagrams(self) -> None:
        for unit_id in self.records[1:]:
            unit = self.units[unit_id]
            self.assertEqual(unit.diagram_type, "build_step", unit_id)
            self.assertEqual(unit.visual_role, "process", unit_id)

    def test_wrong_bag7_page_54_link_is_gone(self) -> None:
        links = [
            link
            for link in self.ontology.visual_context_links
            if link.visual_unit_id == "build-visual-2#p054-step08"
        ]
        self.assertEqual(links, [])

    def test_bag8_step_links_resolve_to_diagrams(self) -> None:
        bag8_links = [
            link
            for link in self.ontology.visual_context_links
            if "hub-and-sensor-frame" in link.build_step_id
        ]
        self.assertEqual(len(bag8_links), 13)
        for link in bag8_links:
            self.assertIn(link.visual_unit_id, self.units)
            self.assertEqual(self.units[link.visual_unit_id].unit_type, "diagram")

    def test_every_use_has_context_and_reference(self) -> None:
        for unit_id in self.records:
            for use in self.units[unit_id].uses:
                self.assertTrue(use.get("surrounding_description"), unit_id)
                self.assertTrue(use.get("source_ref"), unit_id)
                self.assertTrue(use["source_ref"].get("source_id"), unit_id)


if __name__ == "__main__":
    unittest.main()
