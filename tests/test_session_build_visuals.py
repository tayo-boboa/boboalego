from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

S3 = REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3-v1.3.json"
S4 = REPO_ROOT / "data" / "ontology" / "sessions-4-6-7-v1.3.json"


class SessionBuildVisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontologies = {
            "S3": load_content_ontology(S3),
            "S4": load_content_ontology(S4),
        }
        cls.units = {
            key: {unit.unit_id: unit for unit in ontology.units}
            for key, ontology in cls.ontologies.items()
        }

    def test_page_counts(self) -> None:
        for key, pages, source in (
            ("S3", 28, "build-s3-animal-alarm"),
            ("S4", 21, "build-s4-treehouse-camp"),
        ):
            diagrams = [
                unit
                for unit in self.ontologies[key].units
                if unit.unit_type == "diagram" and unit.source_id == source
            ]
            steps = [
                unit
                for unit in self.ontologies[key].units
                if unit.unit_type == "build_step" and unit.source_id == source
            ]
            links = [
                link
                for link in self.ontologies[key].visual_context_links
                if link.build_step_id.startswith(source + "#")
            ]
            self.assertEqual(len(diagrams), pages, key)
            self.assertEqual(len(steps), pages, key)
            self.assertEqual(len(links), pages, key)
            self.assertEqual(
                {unit.source_page for unit in diagrams},
                set(range(1, pages + 1)),
                key,
            )

    def test_every_diagram_is_derived_and_reviewed(self) -> None:
        for key, source in (
            ("S3", "build-s3-animal-alarm"),
            ("S4", "build-s4-treehouse-camp"),
        ):
            for unit in self.ontologies[key].units:
                if unit.unit_type != "diagram" or unit.source_id != source:
                    continue
                self.assertEqual(unit.review_state, "needs_review", unit.unit_id)
                self.assertEqual(unit.approval_state, "candidate", unit.unit_id)
                self.assertEqual(unit.rights_status, "provided", unit.unit_id)
                self.assertEqual(unit.audience, "learner", unit.unit_id)
                self.assertTrue(unit.what_it_shows, unit.unit_id)
                self.assertEqual(unit.diagram_type, "build_step", unit.unit_id)
                self.assertEqual(unit.visual_role, "process", unit.unit_id)
                self.assertEqual(
                    unit.parts_unknown_reason,
                    "part_identity_not_source_stated",
                    unit.unit_id,
                )
                self.assertEqual(len(unit.uses), 2, unit.unit_id)
                for use in unit.uses:
                    self.assertTrue(use.get("surrounding_description"), unit.unit_id)
                    self.assertTrue(use.get("explanation"), unit.unit_id)
                    self.assertTrue(use["source_ref"]["source_id"], unit.unit_id)
                inference = unit.uses[0]["derived_inference"]
                self.assertEqual(inference["claim_type"], "derived")
                self.assertEqual(inference["confidence"], 0.30)
                for field in ("placement", "action", "intended_outcome"):
                    self.assertTrue(inference[field], unit.unit_id)
                self.assertTrue(inference["limitations"], unit.unit_id)

    def test_diagram_parents_are_build_steps(self) -> None:
        for key, source in (
            ("S3", "build-s3-animal-alarm"),
            ("S4", "build-s4-treehouse-camp"),
        ):
            units = self.units[key]
            for unit in self.ontologies[key].units:
                if unit.unit_type != "diagram" or unit.source_id != source:
                    continue
                parent = units[unit.parent_id]
                self.assertEqual(parent.unit_type, "build_step", unit.unit_id)
                self.assertIn(unit.unit_id, {
                    link.visual_unit_id
                    for link in self.ontologies[key].visual_context_links
                    if link.build_step_id == parent.unit_id
                })

    def test_every_planned_step_has_a_visual_link(self) -> None:
        for key, source in (
            ("S3", "build-s3-animal-alarm"),
            ("S4", "build-s4-treehouse-camp"),
        ):
            linked = {
                link.build_step_id
                for link in self.ontologies[key].visual_context_links
                if link.build_step_id.startswith(source + "#")
            }
            steps = {
                unit.unit_id
                for unit in self.ontologies[key].units
                if unit.unit_type == "build_step" and unit.source_id == source
            }
            self.assertEqual(linked, steps, key)

    def test_outline_shows_the_diagrams(self) -> None:
        three = (REPO_ROOT / "docs" / "outline" / "session-3.md").read_text(
            encoding="utf-8"
        )
        four = (REPO_ROOT / "docs" / "outline" / "session-4.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("build-s3-animal-alarm#p001-step01#diagram", three)
        self.assertIn("build-s4-treehouse-camp#p001-step01#diagram", four)
        self.assertNotIn("no visual record", three)
        self.assertNotIn("no visual record", four)


if __name__ == "__main__":
    unittest.main()
