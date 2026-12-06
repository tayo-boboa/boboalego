from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    ContentOntologyError,
    load_content_ontology,
)

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
SLIDE_DECK_PATH = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Team-Curricullum"
    / "Session-Slides"
    / "fll-explore-bioglow-session-slides-5.pptx"
)
SLIDE_DECK_SHA256 = "95ea0ac4151b6e1c97c4b4485c8cf14f74c7996f7d29867d6362e718b3a389bf"


def read_ontology_json() -> dict:
    return json.loads(ONTOLOGY_PATH.read_text(encoding="utf-8"))


def load_modified_ontology(raw: dict):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "ontology.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        return load_content_ontology(path)


def region_unit(
    *,
    unit_id: str = "slides-5#s06#r-lift",
    unit_type: str = "region",
    parent_id: str = "slides-5#s06",
    source_id: str = "slides-5",
    slide: int = 6,
    role: str | None = "example",
    message: str | None = "The lift raises scientists.",
    bounds: dict | None = None,
    outcome_ids: list[str] | None = None,
) -> dict:
    if bounds is None:
        bounds = {"x": 0.68, "y": 0.31, "width": 0.27, "height": 0.59}
    return {
        "unit_id": unit_id,
        "unit_type": unit_type,
        "source_id": source_id,
        "parent_id": parent_id,
        "locator": {
            "slide": slide,
            "chunk_id": f"slides-5#s{slide:02d}#c01",
            "shape_name": "Picture 5",
            "bbox": bounds,
        },
        "pedagogical_intent": {
            "primary": "demonstrate",
            "secondary": [],
            "what": message or "Decorative visual.",
            "how": "Show a source visual.",
            "sequence_role": "Session visual support.",
            "learner_action": "Observe the visual.",
            "outcome_ids": outcome_ids or ["outcome-5-1"],
            "no_direct_outcome": False,
            "no_direct_outcome_rationale": None,
        }
        if role != "decorative"
        else None,
        "assistant_intents": [],
        "facilitation_moves": ["ask_open_ended_question"],
        "timing": {
            "source_stated_seconds": None,
            "estimate_seconds": None,
            "estimate_reviewer": None,
        },
        "review_state": "needs_review",
        "visual_role": role,
        "visual_message": message,
        "bounds": bounds,
    }


class Session5VisualRegionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def visual_units(self) -> list:
        return [
            unit
            for unit in self.ontology.units
            if unit.unit_type in {"region", "diagram"}
        ]

    def test_selected_session_5_visuals_are_source_located(self) -> None:
        regions = self.visual_units()

        self.assertGreaterEqual(len(regions), 5)
        for region in regions:
            self.assertIn(region.unit_type, {"region", "diagram"})
            self.assertIsNotNone(region.bounds, region.unit_id)
            self.assertIn("slide", region.locator, region.unit_id)
            self.assertIn("shape_name", region.locator, region.unit_id)
            self.assertIn("chunk_id", region.locator, region.unit_id)
            self.assertEqual(region.source_id, "slides-5")

    def test_regions_are_parented_to_slides_and_diagrams_to_regions(self) -> None:
        by_id = {unit.unit_id: unit for unit in self.ontology.units}

        for unit in self.visual_units():
            self.assertIsNotNone(unit.parent_id, unit.unit_id)
            parent = by_id[unit.parent_id]
            if unit.unit_type == "region":
                self.assertEqual(parent.unit_type, "slide", unit.unit_id)
            else:
                self.assertEqual(parent.unit_type, "region", unit.unit_id)
            self.assertEqual(
                unit.locator["slide"], parent.locator["slide"], unit.unit_id
            )

    def test_meaningful_visuals_have_reviewed_message_and_outcome_links(self) -> None:
        meaningful = [
            unit for unit in self.visual_units() if unit.visual_role != "decorative"
        ]
        self.assertTrue(meaningful)

        outcome_ids = {outcome.outcome_id for outcome in self.ontology.outcomes}
        for unit in meaningful:
            self.assertTrue(unit.visual_message.strip(), unit.unit_id)
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)
            intent = unit.pedagogical_intent
            self.assertIsNotNone(intent, unit.unit_id)
            assert intent is not None
            if intent.no_direct_outcome:
                self.assertTrue(intent.no_direct_outcome_rationale.strip(), unit.unit_id)
                self.assertEqual(intent.outcome_ids, (), unit.unit_id)
            else:
                self.assertTrue(intent.outcome_ids, unit.unit_id)
                self.assertLessEqual(set(intent.outcome_ids), outcome_ids, unit.unit_id)

    def test_decorative_visual_has_no_invented_message_or_outcomes(self) -> None:
        decorative = [
            unit for unit in self.visual_units() if unit.visual_role == "decorative"
        ]

        self.assertTrue(decorative)
        for unit in decorative:
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)
            self.assertIsNone(unit.visual_message, unit.unit_id)
            self.assertIsNone(unit.pedagogical_intent, unit.unit_id)

    def test_visual_bounds_match_source_lift_image(self) -> None:
        unit = next(
            item
            for item in self.visual_units()
            if item.unit_id == "slides-5#s03#r-lift-photo"
        )

        self.assertAlmostEqual(unit.bounds["x"], 0.745374, places=5)
        self.assertAlmostEqual(unit.bounds["y"], 0.176016, places=5)
        self.assertAlmostEqual(unit.bounds["width"], 0.170976, places=5)
        self.assertAlmostEqual(unit.bounds["height"], 0.303957, places=5)

    def test_visual_bounds_are_valid_after_public_loading(self) -> None:
        for unit in self.visual_units():
            bounds = unit.bounds
            self.assertGreater(bounds["width"], 0, unit.unit_id)
            self.assertGreater(bounds["height"], 0, unit.unit_id)
            self.assertGreaterEqual(bounds["x"], 0, unit.unit_id)
            self.assertGreaterEqual(bounds["y"], 0, unit.unit_id)
            self.assertLessEqual(bounds["x"] + bounds["width"], 1, unit.unit_id)
            self.assertLessEqual(bounds["y"] + bounds["height"], 1, unit.unit_id)

    def test_original_slide_deck_hash_is_unchanged(self) -> None:
        digest = hashlib.sha256(SLIDE_DECK_PATH.read_bytes()).hexdigest()

        self.assertEqual(digest, SLIDE_DECK_SHA256)

    def test_region_parent_must_be_a_slide(self) -> None:
        raw = read_ontology_json()
        region = region_unit(parent_id="notebook-5#p016#activity-1")
        raw["units"].append(region)

        with self.assertRaises(ContentOntologyError):
            load_modified_ontology(raw)

    def test_diagram_parent_can_be_a_slide(self) -> None:
        raw = read_ontology_json()
        diagram = region_unit(
            unit_id="slides-5#s06#d-lift-photo",
            unit_type="diagram",
            parent_id="slides-5#s06",
        )
        raw["units"].append(diagram)

        ontology = load_modified_ontology(raw)
        self.assertIn(
            "slides-5#s06#d-lift-photo",
            {unit.unit_id for unit in ontology.units},
        )

    def test_child_region_locator_must_match_parent_slide(self) -> None:
        raw = read_ontology_json()
        region = region_unit(slide=5)
        raw["units"].append(region)

        with self.assertRaises(ContentOntologyError):
            load_modified_ontology(raw)

    def test_meaningful_visual_requires_an_outcome_link(self) -> None:
        raw = read_ontology_json()
        region = region_unit(outcome_ids=[])
        region["pedagogical_intent"]["no_direct_outcome"] = False
        region["pedagogical_intent"]["outcome_ids"] = []
        region["pedagogical_intent"]["no_direct_outcome_rationale"] = None
        raw["units"].append(region)

        with self.assertRaises(ContentOntologyError):
            load_modified_ontology(raw)

    def test_meaningful_visual_can_explicitly_have_no_direct_outcome(self) -> None:
        raw = read_ontology_json()
        region = region_unit(outcome_ids=[])
        region["pedagogical_intent"]["no_direct_outcome"] = True
        region["pedagogical_intent"]["outcome_ids"] = []
        region["pedagogical_intent"]["no_direct_outcome_rationale"] = (
            "The Core Values visual is not tied to a Session 5 Guide outcome."
        )
        raw["units"].append(region)

        ontology = load_modified_ontology(raw)

        self.assertIn(region["unit_id"], {unit.unit_id for unit in ontology.units})

    def test_meaningful_visual_requires_message_and_bounds(self) -> None:
        raw = read_ontology_json()
        region = region_unit(message=None, bounds=None)
        region["visual_role"] = "example"
        region["pedagogical_intent"]["what"] = ""
        region["locator"].pop("bbox")
        raw["units"].append(region)

        with self.assertRaises(ContentOntologyError):
            load_modified_ontology(raw)


if __name__ == "__main__":
    unittest.main()
