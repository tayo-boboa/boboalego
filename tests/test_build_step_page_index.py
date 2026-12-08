from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

_SPEC = importlib.util.spec_from_file_location(
    "build_step_page_index", REPO_ROOT / "scripts" / "build_step_page_index.py"
)
assert _SPEC is not None and _SPEC.loader is not None
page_index = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(page_index)


class ParseStepsTests(unittest.TestCase):
    def test_explicit_range_yields_every_number(self) -> None:
        self.assertEqual(page_index.parse_steps("Base steps 1-2: join", None), ([1, 2], "range"))

    def test_en_dash_range_is_supported(self) -> None:
        self.assertEqual(page_index.parse_steps("Steps 3\u20134", None), ([3, 4], "range"))

    def test_substep_clause_is_not_a_range(self) -> None:
        self.assertEqual(
            page_index.parse_steps("Step 25, substeps 4-5", "25"), ([25], "named")
        )

    def test_single_named_step(self) -> None:
        self.assertEqual(page_index.parse_steps("Step 5: add the hub", None), ([5], "named"))

    def test_duplicate_named_steps_collapse(self) -> None:
        self.assertEqual(page_index.parse_steps("Step 5 and step 5", None), ([5], "named"))

    def test_step_field_is_the_fallback(self) -> None:
        self.assertEqual(page_index.parse_steps("Prepare the beams", "7"), ([7], "field"))

    def test_unparseable_page_has_no_steps(self) -> None:
        self.assertEqual(page_index.parse_steps("Build the tower", None), ([], "none"))


class ClassifyPageTests(unittest.TestCase):
    def test_page_naming_a_step_is_a_step_page(self) -> None:
        self.assertEqual(
            page_index.classify_page("C3 step 5 — Add the arm", [5], "C3"),
            ("step", "C3"),
        )

    def test_finished_model_reference_is_not_a_step(self) -> None:
        self.assertEqual(
            page_index.classify_page("C3 finished model overview", [], "C3"),
            ("reference", "C3"),
        )

    def test_cover_is_reference(self) -> None:
        self.assertEqual(
            page_index.classify_page("Cover — Catapult", [], None),
            ("reference", None),
        )

    def test_new_sub_build_code_is_a_section(self) -> None:
        self.assertEqual(
            page_index.classify_page("A1 — Equal-sized gears", [], None),
            ("section", "A1"),
        )

    def test_existing_code_without_a_number_is_an_unnumbered_step(self) -> None:
        self.assertEqual(
            page_index.classify_page("A1 — Rotation marker", [], "A1"),
            ("step", "A1"),
        )

    def test_page_that_mentions_steps_unresolved_needs_review(self) -> None:
        self.assertEqual(
            page_index.classify_page("Add the remaining steps", [], "C3"),
            ("needs_review", "C3"),
        )


if __name__ == "__main__":
    unittest.main()
