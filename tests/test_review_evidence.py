from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.acceptance import REPORT_PATH  # noqa: E402
from bioglow.review_evidence import (  # noqa: E402
    COMPLEMENTARY_REGISTER,
    COMPLEMENTARY_UNITS,
    MIGRATION_PATH,
    ReviewBatch,
    ReviewEvidenceError,
    ReviewRecord,
    apply_content,
    apply_rights,
    latest_by_record,
    load_evidence,
    validate_coverage,
)


def record(
    review_id: str,
    record_id: str,
    *,
    role: str,
    decision: str,
    version: int = 1,
    review_state: str | None = None,
    approval_state: str | None = None,
    rights_status: str | None = None,
    redistribution: str | None = None,
) -> ReviewRecord:
    return ReviewRecord(
        review_id=review_id,
        record_id=record_id,
        record_kind="unit",
        decision=decision,
        reviewer="Coach Tayo",
        reviewer_role=role,
        date="2026-12-05",
        version=version,
        statement="Reviewed this record.",
        evidence={"scope": "unit"},
        review_state=review_state,
        approval_state=approval_state,
        rights_status=rights_status,
        redistribution=redistribution,
    )


class ReviewEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        register = json.loads(COMPLEMENTARY_REGISTER.read_text(encoding="utf-8"))
        units = json.loads(COMPLEMENTARY_UNITS.read_text(encoding="utf-8"))
        cls.expected = {
            str(item["source_id"]) for item in register["source_families"]
        } | {
            str(item["snapshot_id"]) for item in register["snapshots"]
        } | {
            str(item["unit_id"]) for item in units["units"]
        }
        cls.batch = load_evidence(
            expected_content_ids=cls.expected,
            expected_rights_ids=cls.expected,
        )

    def test_evidence_is_per_record_and_complete(self) -> None:
        self.assertEqual(len(self.batch.content_reviews), len(self.expected))
        self.assertEqual(len(self.batch.rights_clearances), len(self.expected))
        self.assertEqual(len(self.expected), 78)
        self.assertEqual(
            sum(1 for record in self.batch.content_reviews if record.record_kind == "unit"),
            63,
        )
        for item in [*self.batch.content_reviews, *self.batch.rights_clearances]:
            self.assertTrue(item.review_id)
            self.assertTrue(item.reviewer)
            self.assertTrue(item.date)
            self.assertTrue(item.statement)
            self.assertGreaterEqual(item.version, 1)
            self.assertNotIn("*", item.record_id)

    def test_content_and_rights_never_mix(self) -> None:
        for item in self.batch.content_reviews:
            self.assertIsNone(item.rights_status)
            self.assertIsNone(item.redistribution)
            self.assertEqual(item.reviewer_role, "content")
        for item in self.batch.rights_clearances:
            self.assertIsNone(item.review_state)
            self.assertIsNone(item.approval_state)
            self.assertEqual(item.reviewer_role, "rights")

    def test_xlr_rights_stay_pending(self) -> None:
        self.assertTrue(
            all(
                item.rights_status == "pending"
                for item in self.batch.rights_clearances
            )
        )
        self.assertTrue(
            all(
                item.decision == "pending"
                for item in self.batch.rights_clearances
            )
        )

    def test_missing_and_extra_records_are_rejected(self) -> None:
        problems = validate_coverage(
            self.batch,
            expected_content_ids=self.expected | {"XLR-999-U999"},
            expected_rights_ids=self.expected - {"XLR-001-U001"},
        )
        self.assertTrue(any(problem.startswith("content: missing") for problem in problems))
        self.assertTrue(any(problem.startswith("rights: extra") for problem in problems))

    def test_wildcard_and_duplicate_evidence_are_rejected(self) -> None:
        data = {
            "schema_version": "1.0",
            "evidence_id": "record-review-evidence",
            "content_reviews": [
                {
                    "review_id": "content-1",
                    "record_id": "*",
                    "record_kind": "unit",
                    "decision": "reviewed",
                    "reviewer": "Coach Tayo",
                    "reviewer_role": "content",
                    "date": "2026-12-05",
                    "version": 1,
                    "statement": "bulk",
                    "evidence": {},
                    "review_state": "reviewed",
                    "approval_state": "approved",
                },
                {
                    "review_id": "content-1",
                    "record_id": "XLR-001-U001",
                    "record_kind": "unit",
                    "decision": "reviewed",
                    "reviewer": "Coach Tayo",
                    "reviewer_role": "content",
                    "date": "2026-12-05",
                    "version": 1,
                    "statement": "duplicate",
                    "evidence": {},
                    "review_state": "reviewed",
                    "approval_state": "approved",
                },
            ],
            "rights_clearances": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "evidence.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ReviewEvidenceError):
                load_evidence(path)

    def test_content_apply_does_not_touch_rights(self) -> None:
        batch = ReviewBatch(
            schema_version="1.0",
            evidence_id="record-review-evidence",
            content_reviews=(
                record(
                    "c1",
                    "XLR-001-U001",
                    role="content",
                    decision="reviewed",
                    review_state="reviewed",
                    approval_state="approved",
                ),
            ),
            rights_clearances=(),
        )
        records = [
            {
                "record_id": "XLR-001-U001",
                "review_state": "needs_review",
                "rights_status": "pending",
            }
        ]
        updated = apply_content(records, batch)
        self.assertEqual(updated[0]["review_state"], "reviewed")
        self.assertEqual(updated[0]["rights_status"], "pending")
        self.assertEqual(
            apply_content(updated, batch), updated
        )

    def test_rights_apply_does_not_touch_review(self) -> None:
        batch = ReviewBatch(
            schema_version="1.0",
            evidence_id="record-review-evidence",
            content_reviews=(),
            rights_clearances=(
                record(
                    "r1",
                    "XLR-001-U001",
                    role="rights",
                    decision="cleared",
                    rights_status="approved",
                    redistribution="allowed",
                ),
            ),
        )
        records = [
            {
                "record_id": "XLR-001-U001",
                "review_state": "needs_review",
                "rights_status": "pending",
            }
        ]
        updated = apply_rights(records, batch)
        self.assertEqual(updated[0]["rights_status"], "approved")
        self.assertEqual(updated[0]["redistribution"], "allowed")
        self.assertEqual(updated[0]["review_state"], "needs_review")
        self.assertEqual(apply_rights(updated, batch), updated)

    def test_newer_version_supersedes_older(self) -> None:
        older = record(
            "c-v1",
            "XLR-001-U001",
            role="content",
            decision="needs_review",
            version=1,
            review_state="needs_review",
            approval_state="candidate",
        )
        newer = record(
            "c-v2",
            "XLR-001-U001",
            role="content",
            decision="reviewed",
            version=2,
            review_state="reviewed",
            approval_state="approved",
        )
        latest = latest_by_record((older, newer))
        self.assertEqual(latest["XLR-001-U001"].version, 2)
        self.assertEqual(latest["XLR-001-U001"].review_state, "reviewed")

    def test_migration_report_counts(self) -> None:
        report = json.loads(MIGRATION_PATH.read_text(encoding="utf-8"))
        self.assertEqual(report["units"], 63)
        self.assertEqual(report["families"], 6)
        self.assertEqual(report["snapshots"], 9)
        self.assertEqual(report["content_records"], 78)
        self.assertEqual(report["rights_records"], 78)
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["extra"], [])
        self.assertEqual(report["duplicates"], [])
        self.assertEqual(report["rights_status"], "pending")


class ReleaseGateTests(unittest.TestCase):
    def test_outline_is_internal_only(self) -> None:
        for number in range(1, 11):
            text = (REPO_ROOT / "docs" / "outline" / f"session-{number}.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("internal only", text.casefold())
            self.assertIn("release blocked", text.casefold())

    def test_acceptance_report_blocks_release(self) -> None:
        report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        self.assertFalse(report["acceptance_blocked"])
        self.assertFalse(report["release_allowed"])
        self.assertTrue(report["release_blocked"])
        self.assertTrue(report["release_blocked_reasons"])
        self.assertTrue(report["gates"]["xlr_rights_pending"])
        self.assertTrue(report["gates"]["review_evidence_per_record"])


if __name__ == "__main__":
    unittest.main()
