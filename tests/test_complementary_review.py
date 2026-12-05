from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_coverage import (  # noqa: E402
    build_complementary_coverage,
)
from bioglow.complementary_review import (  # noqa: E402
    ComplementaryReviewError,
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
EVIDENCE_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)
ANNOTATIONS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-page-annotations.json"
)


class ReviewEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)
        cls.evidence = load_review_evidence(
            EVIDENCE_PATH, cls.register, cls.units
        )
        cls.applied_register, cls.applied_units = apply_review_evidence(
            cls.register, cls.units, cls.evidence
        )

    def load_modified(self, raw: dict):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_review_evidence(path, self.register, self.units)

    def test_review_evidence_covers_all_records(self) -> None:
        self.assertEqual(len(self.evidence.families), 6)
        self.assertEqual(len(self.evidence.snapshots), 9)
        self.assertEqual(len(self.evidence.units), 63)
        self.assertEqual(self.evidence.reviewer, "Coach Tayo")
        self.assertEqual(self.evidence.date, "2026-12-05")
        self.assertEqual(
            self.evidence.reviewer_roles, ("content", "rights")
        )
        self.assertTrue(self.evidence.retrieval_use_allowed)
        self.assertFalse(self.evidence.release_use_allowed)
        self.assertEqual(self.evidence.rights_state, "pending")
        self.assertEqual(self.evidence.redistribution, "not_allowed")
        self.assertIn("No child-facing release", self.evidence.statement)

    def test_apply_sets_approval_and_review_without_changing_rights(self) -> None:
        for family, before in zip(
            self.applied_register.source_families,
            self.register.source_families,
            strict=True,
        ):
            self.assertEqual(family.approval_state, "approved")
            self.assertEqual(family.review_state, "reviewed")
            self.assertEqual(family.rights_state, before.rights_state)
            self.assertEqual(family.redistribution, before.redistribution)
        for snapshot, before in zip(
            self.applied_register.snapshots,
            self.register.snapshots,
            strict=True,
        ):
            self.assertEqual(snapshot.approval_state, "approved")
            self.assertEqual(snapshot.review_state, "reviewed")
            self.assertEqual(snapshot.rights_state, before.rights_state)
        for unit, before in zip(
            self.applied_units.units, self.units.units, strict=True
        ):
            self.assertEqual(unit.approval_state, "approved")
            self.assertEqual(unit.review_state, "reviewed")
            self.assertEqual(unit.reviewer, "Coach Tayo")
            self.assertEqual(unit.evidence.review_state, "reviewed")
            self.assertEqual(
                unit.inference_review_state, before.inference_review_state
            )
            self.assertEqual(
                unit.controlled_intent_review_state,
                before.controlled_intent_review_state,
            )
            self.assertEqual(
                unit.visual_review_status, before.visual_review_status
            )

    def test_apply_does_not_touch_page_annotations(self) -> None:
        before = ANNOTATIONS_PATH.read_bytes()
        apply_review_evidence(self.register, self.units, self.evidence)
        self.assertEqual(ANNOTATIONS_PATH.read_bytes(), before)

    def test_coverage_reports_covered_records(self) -> None:
        coverage = build_complementary_coverage(
            self.applied_register, self.applied_units
        )
        self.assertEqual(
            coverage.summary["family_status_counts"]["covered"], 6
        )
        self.assertEqual(
            coverage.summary["snapshot_status_counts"]["covered"], 7
        )
        self.assertEqual(
            coverage.summary["snapshot_status_counts"]["not_applicable"], 2
        )
        self.assertEqual(coverage.summary["unit_status_counts"]["covered"], 63)
        self.assertEqual(
            coverage.summary["crosswalk_status_counts"]["not_applicable"], 63
        )
        not_applicable = {
            item.snapshot_id
            for item in coverage.snapshots
            if item.status == "not_applicable"
        }
        self.assertEqual(
            not_applicable, {"XLR-005-S001", "XLR-006-S001"}
        )

    def test_loader_rejects_rights_or_release_changes(self) -> None:
        raw = copy.deepcopy(
            json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        )
        raw["rights_policy"]["rights_state"] = "approved"
        with self.assertRaises(ComplementaryReviewError):
            self.load_modified(raw)

        raw = copy.deepcopy(
            json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        )
        raw["release_use_allowed"] = True
        with self.assertRaises(ComplementaryReviewError):
            self.load_modified(raw)

    def test_loader_rejects_missing_duplicate_or_wrong_reviewer(self) -> None:
        raw = copy.deepcopy(
            json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        )
        raw["units"].pop()
        with self.assertRaises(ComplementaryReviewError):
            self.load_modified(raw)

        raw = copy.deepcopy(
            json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        )
        raw["units"].append(copy.deepcopy(raw["units"][0]))
        with self.assertRaises(ComplementaryReviewError):
            self.load_modified(raw)

        raw = copy.deepcopy(
            json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        )
        raw["units"][0]["reviewer"] = "Someone Else"
        with self.assertRaises(ComplementaryReviewError):
            self.load_modified(raw)


if __name__ == "__main__":
    unittest.main()
