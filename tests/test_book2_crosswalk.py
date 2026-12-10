from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.build_lab.content import (  # noqa: E402
    inventory_from_availability,
    inventory_from_book2,
    load_crosswalk,
)
from bioglow.build_lab.types import TIER_ORDER  # noqa: E402

CROSSWALK = REPO_ROOT / "data" / "ontology" / "book2-element-crosswalk.json"
UNRESOLVED = {"6606095", "6618295", "6621800"}


class CrosswalkTests(unittest.TestCase):
    data: dict[str, Any]
    rows: list[dict[str, Any]]
    designs: list[dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(CROSSWALK.read_text(encoding="utf-8"))
        cls.rows = cls.data["rows"]
        cls.designs = cls.data["designs"]

    def test_summary(self) -> None:
        self.assertEqual(
            self.data["summary"],
            {
                "elements": 277,
                "resolved": 274,
                "unresolved": 3,
                "designs": 169,
            },
        )
        self.assertEqual(len(self.rows), 277)
        self.assertEqual(len(self.designs), 169)

    def test_unresolved_elements_are_the_known_three(self) -> None:
        unresolved = {
            row["element_id"] for row in self.rows if not row["design_id"]
        }
        self.assertEqual(unresolved, UNRESOLVED)
        for row in self.rows:
            if row["element_id"] in UNRESOLVED:
                self.assertEqual(row["lookup_status"], "no_design")

    def test_rows_are_reviewed_derived_references(self) -> None:
        for row in self.rows:
            self.assertEqual(row["claim_type"], "derived")
            self.assertEqual(row["review_state"], "reviewed")
            self.assertEqual(row["approval_state"], "approved")
            self.assertEqual(row["rights_status"], "public_reference")
            self.assertTrue(row["source_url"].startswith("https://brickset.com/"))
        self.assertTrue(self.data["review_policy"]["approval"])
        self.assertEqual(self.data["review_policy"]["review_state"], "reviewed")

    def test_unresolved_rows_are_approved_but_unresolved(self) -> None:
        for row in self.rows:
            if row["element_id"] not in UNRESOLVED:
                continue
            self.assertEqual(row["review_state"], "reviewed")
            self.assertEqual(row["approval_state"], "approved")
            self.assertIsNone(row["design_id"])
            self.assertEqual(row["lookup_status"], "no_design")

    def test_design_name_is_the_part_name_not_the_number(self) -> None:
        for row in self.rows:
            if not row["design_id"]:
                continue
            self.assertEqual(row["design_name"], row["element_name"])
            self.assertNotEqual(row["design_name"], row["design_id"])

    def test_rollup_matches_the_element_rows(self) -> None:
        expected: Counter[str] = Counter()
        for row in self.rows:
            if row["design_id"]:
                expected[row["design_id"]] += row["book2_quantity"]
        rolled = {entry["design_id"]: entry for entry in self.designs}
        self.assertEqual(set(rolled), set(expected))
        for design_id, quantity in expected.items():
            self.assertEqual(rolled[design_id]["quantity"], quantity, design_id)

    def test_rollup_names_are_present(self) -> None:
        for entry in self.designs:
            self.assertTrue(entry["design_name"], entry["design_id"])
            self.assertGreater(entry["elements"], 0)
            self.assertGreater(entry["quantity"], 0)


class Book2InventoryTests(unittest.TestCase):
    def test_tier_order_includes_the_folded_book2_tier(self) -> None:
        self.assertIn("set_45833", TIER_ORDER)
        baseline = inventory_from_availability()
        self.assertIn("set_45833", baseline.tiers)
        self.assertEqual(baseline.unreviewed_tiers, ())

    def test_default_snapshot_folds_book2_without_double_counting(self) -> None:
        baseline = inventory_from_availability()
        book2 = inventory_from_book2().tiers["set_45833"]
        main = baseline.tiers["main_inventory"]
        folded = baseline.tiers["set_45833"]
        self.assertEqual(set(folded), set(book2) - set(main))
        for design_id, quantity in book2.items():
            self.assertEqual(
                main.get(design_id, 0) + folded.get(design_id, 0),
                max(main.get(design_id, 0), quantity),
                design_id,
            )

    def test_book2_snapshot_is_the_complete_set(self) -> None:
        snapshot = inventory_from_book2()
        self.assertEqual(set(snapshot.tiers), {"set_45833"})
        self.assertEqual(snapshot.source, "book2_crosswalk")
        self.assertEqual(snapshot.unreviewed_tiers, ())
        parts = snapshot.tiers["set_45833"]
        self.assertEqual(len(parts), 169)
        self.assertEqual(parts["3001"], 50)
        self.assertEqual(parts["3002"], 1)
        self.assertEqual(parts["4294"], 8)
        self.assertEqual(parts["91405"], 3)
        crosswalk = load_crosswalk()
        resolved_quantity = sum(
            row["book2_quantity"]
            for row in crosswalk["rows"]
            if row["design_id"]
        )
        self.assertEqual(sum(parts.values()), resolved_quantity)


if __name__ == "__main__":
    unittest.main()
