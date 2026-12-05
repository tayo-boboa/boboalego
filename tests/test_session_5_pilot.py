from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import load_content_ontology  # noqa: E402

ONTOLOGY_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
VIDEO_DURATION_SECONDS = 269.0


class Session5CrossSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = load_content_ontology(ONTOLOGY_PATH)

    def units_of(self, unit_type: str) -> list:
        return [unit for unit in self.ontology.units if unit.unit_type == unit_type]

    def test_cross_source_records_are_registered(self) -> None:
        by_id = {source.source_id: source for source in self.ontology.sources}

        self.assertEqual(by_id["student-engineering-book"].kind, "notebook")
        self.assertEqual(
            by_id["student-engineering-book"].authority_role, "student_task_source"
        )
        self.assertEqual(by_id["video-5"].kind, "transcript")
        self.assertEqual(by_id["build-text-2"].kind, "build")
        self.assertEqual(by_id["build-text-2"].authority_role, "build_authority")
        for source_id in ("student-engineering-book", "video-5", "build-text-2"):
            self.assertEqual(len(by_id[source_id].source_hash), 64, source_id)

    def test_coverage_declares_every_source_kind(self) -> None:
        by_kind = {entry.source_kind: entry for entry in self.ontology.coverage}

        self.assertEqual(
            set(by_kind),
            {"guide", "slides", "notebook", "transcript", "build", "link"},
        )
        link = by_kind["link"]
        self.assertEqual(link.status, "unavailable")
        self.assertIn("approved", link.reason.lower())

    def test_unapproved_links_are_not_included_as_units(self) -> None:
        self.assertEqual(self.units_of("link_section"), [])
        for unit in self.ontology.units:
            self.assertFalse(unit.unit_id.startswith("link-"), unit.unit_id)

    def test_notebook_page_16_has_two_activity_units(self) -> None:
        units = self.units_of("page")

        self.assertEqual(len(units), 2)
        for unit in units:
            self.assertEqual(unit.source_id, "student-engineering-book")
            self.assertEqual(unit.locator.get("page"), 16)
            self.assertIn("Activity", unit.locator.get("section", ""))
            intent = unit.pedagogical_intent
            self.assertIsNotNone(intent, unit.unit_id)
            assert intent is not None
            self.assertTrue(intent.outcome_ids, unit.unit_id)

    def test_transcript_windows_cover_the_session_in_order(self) -> None:
        units = self.units_of("transcript_window")

        self.assertEqual(len(units), 5)
        windows = sorted(
            (float(unit.locator["start"]), float(unit.locator["end"])) for unit in units
        )
        for start, end in windows:
            self.assertGreaterEqual(start, 0)
            self.assertLessEqual(end, VIDEO_DURATION_SECONDS)
            self.assertLess(start, end)
        for previous, following in zip(windows, windows[1:], strict=False):
            self.assertLessEqual(previous[1], following[0])
        for unit in units:
            self.assertEqual(unit.source_id, "video-5")

    def test_build_units_reference_real_bag_7_steps(self) -> None:
        units = self.units_of("build_step")
        build_ids = {
            json.loads(line)["chunk_id"]
            for line in (REPO_ROOT / "data" / "chunks" / "build-text-2.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        }

        self.assertEqual(len(units), 8)
        for unit in units:
            self.assertEqual(unit.source_id, "build-text-2")
            self.assertIn("page", unit.locator)
            self.assertIn("step", unit.locator)
            self.assertEqual(unit.locator.get("bag"), "7")
            self.assertIn(unit.unit_id, build_ids)

    def test_every_unit_resolves_to_a_source_record(self) -> None:
        source_ids = {source.source_id for source in self.ontology.sources}

        for unit in self.ontology.units:
            self.assertIn(unit.source_id, source_ids, unit.unit_id)

    def test_locators_match_unit_type(self) -> None:
        required = {
            "slide": ("slide",),
            "page": ("page",),
            "transcript_window": ("start", "end"),
            "build_step": ("page", "step"),
        }
        for unit in self.ontology.units:
            keys = required.get(unit.unit_type, ())
            for key in keys:
                self.assertIn(key, unit.locator, unit.unit_id)

    def test_cross_source_units_link_outcomes_or_declare_none(self) -> None:
        outcome_ids = {outcome.outcome_id for outcome in self.ontology.outcomes}

        for unit in self.ontology.units:
            intent = unit.pedagogical_intent
            if intent is None:
                continue
            if intent.no_direct_outcome:
                self.assertTrue(
                    intent.no_direct_outcome_rationale.strip(), unit.unit_id
                )
                self.assertEqual(intent.outcome_ids, (), unit.unit_id)
            else:
                self.assertTrue(intent.outcome_ids, unit.unit_id)
                self.assertLessEqual(set(intent.outcome_ids), outcome_ids, unit.unit_id)

    def test_all_cross_source_annotations_are_reviewed(self) -> None:
        source_units = [
            unit
            for unit in self.ontology.units
            if unit.unit_type not in {"region", "diagram"}
        ]
        for unit in source_units:
            self.assertEqual(unit.review_state, "reviewed", unit.unit_id)

    def test_cross_source_units_have_facilitation_moves(self) -> None:
        source_units = [
            unit
            for unit in self.ontology.units
            if unit.unit_type not in {"region", "diagram"}
        ]
        for unit in source_units:
            self.assertTrue(unit.facilitation_moves, unit.unit_id)


if __name__ == "__main__":
    unittest.main()
