from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.acceptance import (  # noqa: E402
    CORE_GOLDEN,
    REPORT_PATH,
    XLR_GOLDEN,
    run_acceptance,
)

pytestmark = pytest.mark.eval


class AcceptanceHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_acceptance(write=True)
        cls.core = json.loads(CORE_GOLDEN.read_text(encoding="utf-8"))
        cls.xlr = json.loads(XLR_GOLDEN.read_text(encoding="utf-8"))

    def test_core_sets_have_five_to_eight_questions_and_a_negative(self) -> None:
        by_session: dict[str, list[dict[str, object]]] = {}
        for entry in self.core["entries"]:
            by_session.setdefault(str(entry["session"]), []).append(entry)
        self.assertEqual(len(by_session), 10)
        for session, entries in by_session.items():
            questions = [
                entry
                for entry in entries
                if entry.get("expect_status") != "refused"
            ]
            negatives = [
                entry
                for entry in entries
                if entry.get("expect_status") == "refused"
            ]
            self.assertGreaterEqual(len(questions), 5, session)
            self.assertLessEqual(len(questions), 8, session)
            self.assertGreaterEqual(len(negatives), 1, session)

    def test_xlr_suite_has_five_to_eight_questions_and_a_negative(self) -> None:
        questions = [
            entry
            for entry in self.xlr["entries"]
            if entry.get("expect_status") != "refused"
        ]
        negatives = [
            entry
            for entry in self.xlr["entries"]
            if entry.get("expect_status") == "refused"
        ]
        self.assertGreaterEqual(len(questions), 5)
        self.assertLessEqual(len(questions), 8)
        self.assertGreaterEqual(len(negatives), 1)

    def test_all_gates_pass(self) -> None:
        self.assertEqual(self.report["failures"], [])
        self.assertTrue(all(self.report["gates"].values()))
        self.assertFalse(self.report["acceptance_blocked"])
        self.assertTrue(self.report["release_blocked"])
        self.assertFalse(self.report["release_allowed"])
        self.assertTrue(self.report["release_blocked_reasons"])

    def test_negative_entries_refuse(self) -> None:
        refused = [
            entry
            for entry in self.report["entries"]
            if str(entry["id"]).endswith("-negative")
        ]
        self.assertEqual(len(refused), 11)
        for entry in refused:
            self.assertEqual(entry["status"], "refused", entry["id"])
            self.assertTrue(entry["passed"], entry["id"])

    def test_no_cross_session_or_pending_child_results(self) -> None:
        self.assertTrue(self.report["gates"]["exact_ids_and_refusals"])
        self.assertTrue(self.report["gates"]["outline_citations"])

    def test_supplement_semantics_is_counted_and_gated(self) -> None:
        counts = self.report["supplement_semantics"]
        self.assertEqual(counts["builds"], 42)
        self.assertEqual(counts["target_builds"], 38)
        self.assertEqual(counts["page_records"], 1020)
        self.assertEqual(counts["verification_checks"], 1400)
        self.assertEqual(counts["safety_checks"], 262)
        self.assertEqual(counts["part_rows"], 1185)
        self.assertEqual(counts["substitute_edges"], 127)
        self.assertEqual(counts["book2_rows"], 277)
        self.assertTrue(self.report["gates"]["supplement_semantics_reviewed"])
        self.assertTrue(self.report["gates"]["supplement_semantics_rights_cleared"])
        self.assertTrue(self.report["gates"]["supplement_publication_allowed"])
        self.assertTrue(self.report["gates"]["supplement_substitutes_coach_gated"])
        self.assertTrue(self.report["gates"]["book2_inventory_reconciled"])
        publication = self.report["publication"]["human_verify"]
        self.assertTrue(publication["allowed"])
        self.assertTrue(publication["child_facing"])
        self.assertTrue(publication["downloadable"])
        self.assertEqual(publication["redistribution"], "allowed")

    def test_supplement_build_golden_questions_pass(self) -> None:
        counts = self.report["supplement_build"]
        self.assertEqual(counts["questions"], 7)
        self.assertEqual(counts["passed"], 7)
        self.assertTrue(self.report["gates"]["supplement_build_golden"])
        entries = [
            entry
            for entry in self.report["entries"]
            if entry["suite"] == "supplement-build"
        ]
        self.assertEqual(len(entries), 7)
        self.assertTrue(all(entry["passed"] for entry in entries))
        for entry_id in (
            "supplement-substitute-refusal",
            "supplement-substitute-child",
        ):
            refusal = next(
                entry for entry in entries if entry["id"] == entry_id
            )
            self.assertIn(
                "part-card:3001#substitutes", refusal["citations"]
            )

    def test_stored_report_is_current_and_diffable(self) -> None:
        self.assertTrue(REPORT_PATH.is_file())
        stored = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(stored, self.report)
        self.assertIn("gates", stored)
        self.assertIn("release_blocked", stored)
        self.assertNotIn("timestamp", stored)


if __name__ == "__main__":
    unittest.main()
