from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.supplement_eval import evaluate  # noqa: E402

CASES = REPO_ROOT / "tests" / "eval" / "supplement_build_qa.json"


class SupplementEvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.suite = json.loads(CASES.read_text(encoding="utf-8"))
        cls.report = evaluate()

    def test_all_cases_pass(self) -> None:
        self.assertEqual(self.report["suite_id"], "supplement-build-qa-10")
        self.assertEqual(self.report["cases"], 11)
        self.assertEqual(self.report["failed"], 0)
        self.assertEqual(self.report["failures"], [])
        self.assertEqual(self.report["passed"], 11)

    def test_required_question_kinds_are_covered(self) -> None:
        kinds = {case["kind"] for case in self.suite["cases"]}
        self.assertEqual(
            kinds,
            {
                "build_lookup",
                "page_lookup",
                "part_candidate",
                "substitute_check",
                "substitute_edge",
                "verification_check",
                "safety_check",
                "inventory_reconciliation",
                "confidence_band",
            },
        )

    def test_substitution_refusal_is_explicit(self) -> None:
        case = next(
            result
            for result in self.report["results"]
            if result["case_id"] == "substitute-refusal-3001"
        )
        self.assertFalse(case["actual"]["auto_apply"])
        self.assertTrue(case["actual"]["all_coach_confirmed"])
        self.assertEqual(case["actual"]["edge_count"], 6)

    def test_eval_suite_stays_unapproved(self) -> None:
        policy = self.suite["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertFalse(policy["owner_signoff"])
        self.assertFalse(policy["approval"])
        self.assertEqual(self.suite["status"], "derived_self_check")

    def test_eval_is_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(evaluate(), sort_keys=True),
            json.dumps(evaluate(), sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
