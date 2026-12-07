from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

ARTIFACT = REPO_ROOT / "data" / "ontology" / "deck-visual-records.json"
MANIFEST = REPO_ROOT / "data" / "ontology" / "deck-image-manifest.json"
ONTOLOGIES = (
    REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3-v1.3.json",
    REPO_ROOT / "data" / "ontology" / "sessions-4-6-7-v1.3.json",
    REPO_ROOT / "data" / "ontology" / "sessions-8-10-v1.3.json",
    REPO_ROOT / "data" / "ontology" / "session-5-v1.4.json",
)


class DeckVisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.units = {}
        for path in ONTOLOGIES:
            ontology = load_content_ontology(path)
            for unit in ontology.units:
                cls.units.setdefault(unit.unit_id, unit)
        cls.media_by_output = {
            media["output_name"]: media
            for deck in cls.manifest["decks"]
            for media in deck["media"]
        }

    def test_summary_and_activity_coverage(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["activities"], 22)
        self.assertEqual(summary["with_visuals"], 22)
        self.assertEqual(summary["visual_units"], 33)
        self.assertEqual(summary["created_units"], 30)
        self.assertEqual(summary["reused_units"], 3)
        self.assertEqual(summary["gaps"], 0)
        for activity in self.data["activities"]:
            self.assertTrue(activity["required_visual_ids"], activity["activity_id"])
            for visual_id in activity["required_visual_ids"]:
                self.assertIn(visual_id, self.units, activity["activity_id"])

    def test_decorative_and_layout_media_are_excluded(self) -> None:
        for activity in self.data["activities"]:
            seen_hashes: set[str] = set()
            for visual_id in activity["required_visual_ids"]:
                unit = self.units[visual_id]
                output = str(unit.locator.get("output_name") or "")
                if not output:
                    continue
                media = self.media_by_output[output]
                self.assertEqual(media["role"], "content", visual_id)
                self.assertNotEqual(media["role"], "layout_branding", visual_id)
                digest = str(media["output_sha256"])
                self.assertNotIn(digest, seen_hashes, visual_id)
                seen_hashes.add(digest)

    def test_every_new_visual_has_the_required_fields(self) -> None:
        new_units = [
            unit
            for unit in self.units.values()
            if "#media-" in unit.unit_id
        ]
        self.assertEqual(len(new_units), 30)
        for unit in new_units:
            self.assertEqual(unit.unit_type, "diagram", unit.unit_id)
            self.assertEqual(unit.diagram_type, "activity_visual", unit.unit_id)
            self.assertEqual(unit.visual_role, "example", unit.unit_id)
            self.assertIsNotNone(unit.parent_id, unit.unit_id)
            self.assertTrue(unit.what_it_shows, unit.unit_id)
            self.assertTrue(unit.visual_message, unit.unit_id)
            self.assertEqual(
                unit.parts_unknown_reason, "image_parts_not_reviewed", unit.unit_id
            )
            self.assertEqual(unit.rights_status, "provided", unit.unit_id)
            self.assertEqual(unit.review_state, "needs_review", unit.unit_id)
            self.assertEqual(len(unit.uses), 2, unit.unit_id)
            for use in unit.uses:
                self.assertTrue(use.get("surrounding_description"), unit.unit_id)
                self.assertTrue(use.get("explanation"), unit.unit_id)
                self.assertTrue(use["source_ref"]["source_id"], unit.unit_id)
            self.assertTrue(Path(unit.crop_path).is_file(), unit.crop_path)

    def test_reused_slide_regions_are_preferred_for_session_five(self) -> None:
        reused = [
            activity
            for activity in self.data["activities"]
            if activity["selection"] == "existing_region"
        ]
        self.assertEqual(len(reused), 2)
        for activity in reused:
            self.assertEqual(activity["session_id"], "session-5")
            self.assertTrue(activity["required_visual_ids"])

    def test_gaps_are_explicit(self) -> None:
        self.assertIsInstance(self.data["gaps"], list)
        self.assertEqual(self.data["gaps"], [])
        self.assertEqual(
            self.data["boundaries"]["review"],
            "Every new visual is needs_review; no visual is source-described.",
        )

    def test_outline_shows_deck_visuals(self) -> None:
        six = (REPO_ROOT / "docs" / "outline" / "session-6.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("slides-6#media-image23", six)
        self.assertIn("slides-6#media-image25", six)
        for number in (1, 2, 3, 4, 5, 7, 8, 9, 10):
            text = (
                REPO_ROOT / "docs" / "outline" / f"session-{number}.md"
            ).read_text(encoding="utf-8")
            self.assertIn("**Visuals:**", text)


if __name__ == "__main__":
    unittest.main()
