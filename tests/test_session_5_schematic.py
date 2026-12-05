from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
SCHEMATIC_PATH = (
    REPO_ROOT / "docs" / "spec" / "diagrams" / "0014-session-5-visual-regions.md"
)


class Session5SchematicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)
        cls.text = SCHEMATIC_PATH.read_text(encoding="utf-8")

    def test_every_source_and_outcome_is_documented(self) -> None:
        for source in self.ontology.sources:
            self.assertIn(source.source_id, self.text, source.source_id)
        for outcome in self.ontology.outcomes:
            self.assertIn(outcome.outcome_id, self.text, outcome.outcome_id)

    def test_every_visual_unit_is_documented(self) -> None:
        visual_units = [
            unit
            for unit in self.ontology.units
            if unit.unit_type in {"region", "diagram"}
        ]
        self.assertTrue(visual_units)
        for unit in visual_units:
            self.assertIn(unit.unit_id, self.text, unit.unit_id)

    def test_schematic_separates_pedagogical_and_assistant_intent(self) -> None:
        self.assertIn("pedagogical intent", self.text.lower())
        self.assertIn("assistant request intent", self.text.lower())

    def test_schematic_keeps_region_overlay_separate_from_source_media(self) -> None:
        lowered = self.text.lower()
        self.assertIn("overlay", lowered)
        self.assertIn("unchanged", lowered)
        self.assertIn("pptx", lowered)


if __name__ == "__main__":
    unittest.main()
