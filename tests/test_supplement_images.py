from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.supplement_images import (  # noqa: E402
    BUILD_SOURCES,
    SupplementBuildSource,
    derive_page_record,
    normalize_instruction_text,
    parse_part_counts,
    parse_step_number,
)

ARTIFACT = REPO_ROOT / "data" / "ontology" / "supplement-build-annotations.json"


def sample_source() -> SupplementBuildSource:
    return SupplementBuildSource(
        source_id="ELR-999",
        tier="tier_1",
        title="Sample Build",
        path=Path("sample.pdf"),
        lesson_source_id="ELR-998",
        lesson_path=Path("lesson.pdf"),
    )


class InstructionParsingTests(unittest.TestCase):
    def test_normalize_and_step_number(self) -> None:
        self.assertEqual(normalize_instruction_text(" 4x\n 1x \n 3 "), "4x 1x 3")
        self.assertEqual(parse_step_number("4x 1x 3"), 3)
        self.assertIsNone(parse_step_number("4x 1x"))
        self.assertIsNone(parse_step_number("no numerals"))
        self.assertIsNone(parse_step_number("100"))
        self.assertIsNone(
            parse_step_number("4 68 40 20 88 45401 - B V29.indd 1 5/19/20 6:04 PM")
        )

    def test_part_counts(self) -> None:
        self.assertEqual(parse_part_counts("4x 1x 2X 12x"), ("4x", "1x", "2x", "12x"))
        self.assertEqual(parse_part_counts("no counts"), ())


class PageRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.record = derive_page_record(
            sample_source(),
            page=7,
            text="4x 1x 7",
            image_path="data/media/supplement-builds/ELR-999/page-7.png",
            image_sha256="a" * 64,
            width=595.0,
            height=842.0,
            lesson_text="Children build a model and test it.",
        )

    def test_identity_and_locator(self) -> None:
        self.assertEqual(self.record["record_id"], "ELR-999#p007")
        self.assertEqual(self.record["unit_type"], "build_step")
        self.assertEqual(self.record["tier"], "tier_1")
        self.assertEqual(self.record["source_page"], 7)
        self.assertEqual(self.record["step"], 7)
        self.assertEqual(self.record["step_status"], "source_stated")
        self.assertEqual(self.record["locator"]["bbox"], [0.0, 0.0, 595.0, 842.0])
        self.assertEqual(self.record["bounds"]["width"], 1.0)

    def test_inferred_fields_are_derived_and_reviewed(self) -> None:
        self.assertEqual(self.record["claim_type"], "derived")
        self.assertEqual(self.record["review_state"], "needs_review")
        self.assertEqual(self.record["approval_state"], "candidate")
        self.assertEqual(self.record["rights_status"], "pending")
        self.assertEqual(self.record["audience"], "coach")
        for field in ("placement", "action", "intended_outcome"):
            self.assertEqual(self.record[field]["claim_type"], "derived")
            self.assertEqual(self.record[field]["review_state"], "needs_review")
        self.assertLess(self.record["confidence"], 0.8)
        self.assertTrue(self.record["limitations"])

    def test_parts_are_explicitly_unknown(self) -> None:
        self.assertEqual(self.record["part_labels"], [])
        self.assertEqual(self.record["part_candidate_ids"], [])
        self.assertEqual(self.record["part_count_tokens"], ["4x", "1x"])
        self.assertEqual(
            self.record["parts_unknown_reason"], "part_identity_not_source_stated"
        )
        self.assertEqual(
            self.record["part_candidates_unknown_reason"], "no_part_labels_to_match"
        )

    def test_every_use_has_context_and_source_reference(self) -> None:
        self.assertEqual(len(self.record["uses"]), 2)
        for use in self.record["uses"]:
            self.assertTrue(use["surrounding_description"])
            self.assertTrue(use["explanation"])
            self.assertTrue(use["source_ref"]["source_id"])
            self.assertTrue(use["source_ref"]["locator"])

    def test_derivation_is_deterministic(self) -> None:
        again = derive_page_record(
            sample_source(),
            page=7,
            text="4x 1x 7",
            image_path="data/media/supplement-builds/ELR-999/page-7.png",
            image_sha256="a" * 64,
            width=595.0,
            height=842.0,
            lesson_text="Children build a model and test it.",
        )
        self.assertEqual(again, self.record)


@unittest.skipUnless(ARTIFACT.is_file(), "supplement annotation artifact is not present")
class SupplementArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        cls.records = cls.data["records"]

    def test_summary_counts(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["records"], 196)
        self.assertEqual(summary["tier_1_records"], 92)
        self.assertEqual(summary["tier_2_records"], 104)
        self.assertEqual(summary["tier_3_sources"], 9)
        self.assertEqual(summary["sources"], 5)
        self.assertEqual(len(self.records), 196)

    def test_tier_1_and_2_sources_are_extracted(self) -> None:
        self.assertEqual(
            [source["source_id"] for source in self.data["sources"]],
            [source.source_id for source in BUILD_SOURCES],
        )
        for source in self.data["sources"]:
            self.assertEqual(source["status"], "extracted")
            self.assertGreater(source["page_count"], 0)
            self.assertEqual(source["page_count"], source["records"])
            self.assertEqual(source["rights_status"], "pending")
            self.assertEqual(source["review_state"], "needs_review")

    def test_every_record_is_page_level_and_derived(self) -> None:
        for record in self.records:
            self.assertTrue(record["record_id"])
            self.assertIn(record["tier"], {"tier_1", "tier_2"})
            self.assertEqual(record["unit_type"], "build_step")
            self.assertIn(
                record["step_status"], {"source_stated", "not_source_stated"}
            )
            self.assertEqual(record["claim_type"], "derived")
            self.assertEqual(record["review_state"], "needs_review")
            self.assertEqual(record["approval_state"], "candidate")
            self.assertEqual(record["rights_status"], "pending")
            for field in ("placement", "action", "intended_outcome"):
                self.assertEqual(record[field]["claim_type"], "derived")
            self.assertTrue(record["evidence"])
            self.assertTrue(record["limitations"])
            self.assertTrue(record["crop_path"])

    def test_every_use_has_context_and_reference(self) -> None:
        for record in self.records:
            for use in record["uses"]:
                self.assertTrue(use["surrounding_description"], record["record_id"])
                self.assertTrue(use["explanation"], record["record_id"])
                self.assertTrue(use["source_ref"]["source_id"], record["record_id"])
                self.assertTrue(use["source_ref"]["locator"], record["record_id"])

    def test_tier_3_sources_are_extraction_only_or_explicit_gaps(self) -> None:
        self.assertEqual(len(self.data["tier_3_sources"]), 9)
        for source in self.data["tier_3_sources"]:
            self.assertIn(
                source["status"], {"extraction_only", "not_extracted"}
            )
            if source["status"] == "not_extracted":
                self.assertTrue(source["reason"])
            else:
                self.assertGreater(source["media_count"], 0)
                self.assertTrue(source["media"])
                for media in source["media"]:
                    self.assertTrue(media["locator"])
            self.assertEqual(source["rights_status"], "pending")
            self.assertEqual(source["review_state"], "needs_review")

    def test_no_record_or_boundary_is_approved(self) -> None:
        for record in self.records:
            self.assertNotEqual(record["approval_state"], "approved")
            self.assertNotEqual(record["rights_status"], "approved")
        self.assertEqual(self.data["summary"]["approved_records"], 0)
        self.assertEqual(self.data["summary"]["rights_approved_records"], 0)
        self.assertEqual(self.data["boundaries"]["approval"], "No record is approved.")
        self.assertEqual(
            self.data["boundaries"]["redistribution"], "not_allowed"
        )


if __name__ == "__main__":
    unittest.main()
