from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.session_outline import (  # noqa: E402
    GENERATED_MARKER,
    build_index,
    build_session_outline,
    load_bundle,
    write_outlines,
)

OUTLINE_DIR = REPO_ROOT / "docs" / "outline"


class OutlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = load_bundle()
        cls.outlines = {
            number: build_session_outline(cls.bundle, f"session-{number}")
            for number in range(1, 11)
        }

    def test_all_ten_sessions_are_generated(self) -> None:
        self.assertEqual(len(self.outlines), 10)
        for number, text in self.outlines.items():
            self.assertTrue(text.startswith(GENERATED_MARKER), number)
            self.assertIn(f"# {number} —", text)

    def test_every_section_cites_a_unit(self) -> None:
        citation = re.compile(r"`(?:session-\d+|activity-|slides-|build-|outcome-|CORPUS-|XLR-)")
        for number, text in self.outlines.items():
            sections = re.split(r"\n## ", text)
            for section in sections:
                if not section.strip():
                    continue
                heading = section.splitlines()[0]
                self.assertTrue(
                    citation.search(section),
                    f"session {number} section {heading!r} has no citation",
                )

    def test_session_six_required_and_related_builds(self) -> None:
        text = self.outlines[6]
        self.assertIn(
            "**Required build:** [Bag 8 — Hub and Sensor Frame]"
            "(#bag-8-hub-and-sensor-frame) — 13 step(s)",
            text,
        )
        self.assertIn(
            "> [Bag 7 — Lift Research Device]"
            "(session-5.md#bag-7-lift-research-device) — 41 step(s).",
            text,
        )
        self.assertIn('<a id="bag-8-hub-and-sensor-frame"></a>', text)
        self.assertIn("**Steps:** 13", text)
        self.assertEqual(text.count("| build-text-2#p017-step"), 9)

    def test_session_one_links_every_required_bag(self) -> None:
        text = self.outlines[1]
        self.assertIn(
            "**Required build:** [Bag 1](#bag-1), [Bag 2](#bag-2), [Bag 3](#bag-3) — 109 step(s)",
            text,
        )
        for bag in (1, 2, 3):
            self.assertIn(f'<a id="bag-{bag}"></a>', text)
            self.assertIn(f"### Build — Bag {bag}", text)

    def test_sessions_three_and_four_list_planned_steps(self) -> None:
        three = self.outlines[3]
        four = self.outlines[4]
        self.assertIn("[Animal Alarm](#animal-alarm) — 28 step(s)", three)
        self.assertIn("[Treehouse Camp](#treehouse-camp) — 21 step(s)", four)
        self.assertIn("planned_pending_extraction", build_index(self.bundle))
        self.assertIn("#diagram", three)
        self.assertNotIn("no visual record", three)

    def test_session_five_flags_stale_pilot_steps(self) -> None:
        text = self.outlines[5]
        self.assertIn("[Bag 7 — Lift Research Device](#bag-7-lift-research-device)", text)
        self.assertIn("activity step IDs are not present in the current build map", text)
        self.assertIn("do not resolve to the current build map", text)
        self.assertIn("**Steps:** 41", text)

    def test_challenge_is_separate(self) -> None:
        text = self.outlines[6]
        before_build = text.split("## Build map", 1)[0]
        self.assertIn("## Challenges", before_build)
        self.assertIn("### Challenge 1", before_build)
        self.assertIn("`activity-6-3`", before_build)
        self.assertIn("Activity 2", before_build)

    def test_supplements_come_after_the_core_build_map(self) -> None:
        for number in (3, 4, 5, 6):
            text = self.outlines[number]
            activity = text.index("## Activity 1")
            build_map = text.index("## Build map")
            supplements = text.index("## Supplements")
            gaps = text.index("## Gaps and discrepancies")
            self.assertLess(activity, build_map, number)
            self.assertLess(build_map, supplements, number)
            self.assertLess(supplements, gaps, number)
        self.assertIn("CORPUS-062", self.outlines[3])
        self.assertIn("CORPUS-063", self.outlines[4])
        for family in ("XLR-001", "XLR-002", "XLR-005", "XLR-006"):
            self.assertIn(family, self.outlines[5])
        self.assertIn("No supplement is explicitly mapped", self.outlines[6])

    def test_gaps_include_known_discrepancies(self) -> None:
        self.assertIn("Guide `9-12` vs slide `9-13`", self.outlines[6])
        self.assertIn("No matching notebook page unit", self.outlines[6])
        self.assertIn("needs_review", self.outlines[6])
        self.assertIn("Session 7 is a self-directed motor build", self.outlines[7])

    def test_every_activity_unit_and_task_is_cited(self) -> None:
        for number, text in self.outlines.items():
            units = [
                unit
                for unit in self.bundle.units_by_session.get(f"session-{number}", ())
                if unit.unit_type == "activity"
            ]
            for unit in units:
                self.assertIn(f"`{unit.unit_id}`", text)
                for task in unit.tasks:
                    task_id = str(task.get("task_id"))
                    self.assertIn(f"`{task_id}`", text)

    def test_index_links_all_sessions(self) -> None:
        index = build_index(self.bundle)
        self.assertTrue(index.startswith(GENERATED_MARKER))
        for number in range(1, 11):
            self.assertIn("[", index)
            self.assertIn(f"session-{number}.md", index)
        self.assertIn("CORPUS-062", index)
        self.assertIn("XLR-001", index)
        self.assertIn("release blocked", index)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            first_files = write_outlines(self.bundle, first)
            second_files = write_outlines(self.bundle, second)
            self.assertEqual(len(first_files), 11)
            self.assertEqual(len(second_files), 11)
            for left, right in zip(first_files, second_files, strict=True):
                self.assertEqual(left.read_bytes(), right.read_bytes(), left.name)


@unittest.skipUnless(OUTLINE_DIR.is_dir(), "outline directory is not present")
class CommittedOutlineTests(unittest.TestCase):
    def test_committed_files_match_generated_output(self) -> None:
        bundle = load_bundle()
        for number in range(1, 11):
            path = OUTLINE_DIR / f"session-{number}.md"
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                build_session_outline(bundle, f"session-{number}"),
                path.name,
            )
        index_path = OUTLINE_DIR / "index.md"
        self.assertEqual(
            index_path.read_text(encoding="utf-8"),
            build_index(bundle),
            index_path.name,
        )


if __name__ == "__main__":
    unittest.main()
