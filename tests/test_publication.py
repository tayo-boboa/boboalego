from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.human_verify_clearance import clearance_record  # noqa: E402
from bioglow.publication import build_publication  # noqa: E402

CLEARANCE = REPO_ROOT / "data" / "review" / "human-verify-rights-clearance.json"
MANIFEST = REPO_ROOT / "data" / "publication" / "human-verify-manifest.json"


class ClearanceTests(unittest.TestCase):
    def test_clearance_is_owner_approved_and_publishable(self) -> None:
        record = clearance_record()
        self.assertEqual(record["decision"], "cleared")
        self.assertEqual(record["review_state"], "reviewed")
        self.assertEqual(record["rights_status"], "provided")
        self.assertEqual(record["approval_state"], "approved")
        self.assertEqual(record["redistribution"], "allowed")
        self.assertTrue(record["publication"]["allowed"])
        self.assertTrue(record["publication"]["child_facing"])
        self.assertTrue(record["publication"]["downloadable"])
        self.assertIn("source PDFs", record["statement"])
        self.assertIn("page images", record["statement"])

    def test_stored_clearance_matches(self) -> None:
        stored = json.loads(CLEARANCE.read_text(encoding="utf-8"))
        self.assertEqual(stored, clearance_record())


class PublicationManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_manifest_is_cleared_for_download(self) -> None:
        self.assertTrue(self.manifest["publication"]["allowed"])
        self.assertTrue(self.manifest["publication"]["child_facing"])
        self.assertTrue(self.manifest["publication"]["downloadable"])
        self.assertEqual(
            self.manifest["publication"]["redistribution_allowed"], True
        )
        self.assertEqual(self.manifest["rights_status"], "provided")
        self.assertEqual(self.manifest["review_state"], "reviewed")
        self.assertTrue(self.manifest["download"]["available"])

    def test_counts(self) -> None:
        summary = self.manifest["summary"]
        self.assertEqual(summary["files"], 1319)
        self.assertEqual(summary["guides"], 43)
        self.assertEqual(summary["source_pdfs"], 38)
        self.assertEqual(summary["page_images"], 1014)
        self.assertEqual(summary["part_images"], 195)
        self.assertGreater(summary["bytes"], 0)

    def test_every_file_is_present_and_cleared(self) -> None:
        for entry in self.manifest["files"]:
            path = REPO_ROOT / entry["path"]
            self.assertTrue(path.is_file(), entry["path"])
            self.assertEqual(entry["rights_status"], "provided")
            self.assertEqual(entry["review_state"], "reviewed")
            self.assertTrue(entry["child_facing"])
            self.assertTrue(entry["downloadable"])
            self.assertEqual(entry["redistribution"], "allowed")
            self.assertEqual(len(entry["sha256"]), 64, entry["path"])

    def test_manifest_matches_builder_summary(self) -> None:
        rebuilt = build_publication()
        self.assertEqual(rebuilt["summary"], self.manifest["summary"])
        self.assertEqual(rebuilt["clearance_id"], self.manifest["clearance_id"])


if __name__ == "__main__":
    unittest.main()
