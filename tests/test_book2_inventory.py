from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.book2_inventory import build_reconciliation  # noqa: E402

RECONCILIATION = (
    REPO_ROOT / "data" / "ontology" / "book2-inventory-reconciliation.json"
)


class Book2ReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(RECONCILIATION.read_text(encoding="utf-8"))

    def test_exact_match_summary(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(self.data["status"], "exact_match")
        self.assertEqual(summary["book2_rows"], 277)
        self.assertEqual(summary["book2_unique_element_ids"], 277)
        self.assertEqual(summary["manifest_elements"], 277)
        self.assertEqual(summary["manifest_unique_element_ids"], 277)
        self.assertEqual(summary["matched_element_ids"], 277)
        self.assertEqual(summary["missing_from_book2"], 0)
        self.assertEqual(summary["missing_from_manifest"], 0)
        self.assertEqual(summary["quantity_mismatches"], 0)
        self.assertEqual(summary["duplicate_book2_ids"], 0)
        self.assertEqual(summary["duplicate_manifest_ids"], 0)
        self.assertEqual(summary["inventory_pages"], 5)
        self.assertEqual(summary["reviewed"], 0)

    def test_no_exceptions(self) -> None:
        for key, value in self.data["exceptions"].items():
            self.assertEqual(value, [], key)

    def test_rows_are_one_to_one_and_quantities_match(self) -> None:
        rows = self.data["rows"]
        self.assertEqual(len(rows), 277)
        self.assertEqual(len({row["element_id"] for row in rows}), 277)
        for row in rows:
            self.assertTrue(row["quantity_match"], row["element_id"])
            self.assertEqual(row["book2_quantity"], row["manifest_quantity"])
            self.assertTrue(row["image"], row["element_id"])
            self.assertTrue(row["record_id"], row["element_id"])

    def test_review_and_rights_are_cleared(self) -> None:
        self.assertEqual(self.data["claim_type"], "derived")
        self.assertEqual(self.data["review_state"], "reviewed")
        self.assertEqual(self.data["rights_status"], "provided")
        self.assertEqual(self.data["approval_state"], "approved")
        policy = self.data["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertTrue(policy["owner_signoff"])
        self.assertTrue(policy["approval"])

    def test_reconciliation_is_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(build_reconciliation(), sort_keys=True),
            json.dumps(build_reconciliation(), sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
