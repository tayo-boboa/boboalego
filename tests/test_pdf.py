from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

import pymupdf  # noqa: E402

from bioglow.ingest.pdf import (  # noqa: E402
    doc_id_for,
    extract_all,
    extract_pdf,
    normalize_repeated,
    should_skip,
)


class PdfExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pdf = self.root / "bioglow-Team-Session-Guide.pdf"
        document = pymupdf.open()
        for number in range(1, 4):
            page = document.new_page()
            heading = "Session 4: Treehouse Camp" if number == 1 else f"Activity {number}"
            page.insert_text((72, 80), heading, fontsize=22)
            page.insert_text((72, 130), f"Body text for page {number}.", fontsize=11)
            page.insert_text((72, 750), f"BIOGLOW {number}", fontsize=9)
        document.save(self.pdf)
        document.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_pdf(self, root: Path, relative: str, pages: int = 3) -> Path:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        document = pymupdf.open()
        for number in range(1, pages + 1):
            page = document.new_page()
            page.insert_text((72, 80), f"Heading {number}", fontsize=22)
            page.insert_text((72, 130), f"Body text for page {number}.", fontsize=11)
        document.save(path)
        document.close()
        return path

    def test_extract_all_records_skipped_alias_and_scanned_books(self) -> None:
        source = self.root / "source"
        self._write_pdf(source, "Supporting-Material-Index-Page.pdf")
        self._write_pdf(source, "fll-explore-bioglow-multimedia-connections.pdf")
        self._write_pdf(source, "biglow-buidling-instrction-visual-1.pdf")
        out = self.root / "raw"

        summaries = extract_all(source, out)

        self.assertEqual([summary["doc_id"] for summary in summaries], ["index-page"])
        skipped = json.loads((out / "skipped.json").read_text(encoding="utf-8"))
        by_doc = {entry["doc_id"]: entry for entry in skipped["documents"]}
        self.assertTrue(by_doc["multimedia-connections"]["skipped"])
        self.assertEqual(by_doc["multimedia-connections"]["reason"], "duplicate_alias")
        self.assertEqual(by_doc["multimedia-connections"]["canonical_doc_id"], "index-page")
        self.assertTrue(by_doc["build-visual-1"]["skipped"])
        self.assertEqual(by_doc["build-visual-1"]["reason"], "deferred_scanned")

    def test_extract_all_writes_normalized_block_records(self) -> None:
        source = self.root / "source"
        self._write_pdf(source, "Supporting-Material-Index-Page.pdf", pages=2)
        out = self.root / "raw"

        extract_all(source, out)

        pages = json.loads((out / "index-page" / "pages.json").read_text(encoding="utf-8"))
        records = [
            json.loads(line)
            for line in (out / "index-page" / "records.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        blocks = [block for page in pages["pages"] for block in page["blocks"]]
        self.assertEqual(len(records), len(blocks))
        self.assertEqual(
            [record["record_id"] for record in records],
            [block["block_id"] for block in blocks],
        )
        for record in records:
            self.assertEqual(record["doc_id"], "index-page")
            self.assertGreaterEqual(record["page"], 1)
            self.assertEqual(len(record["bbox"]), 4)
            self.assertTrue(record["text"])
            self.assertIn("is_table", record)
            self.assertIn("table_index", record)
            self.assertNotIn("extracted_at", record)

    def test_normalized_records_are_byte_identical_across_runs(self) -> None:
        source = self.root / "source"
        self._write_pdf(source, "Supporting-Material-Index-Page.pdf", pages=2)
        first = self.root / "first"
        second = self.root / "second"

        extract_all(source, first)
        extract_all(source, second)

        self.assertEqual(
            (first / "index-page" / "records.jsonl").read_bytes(),
            (second / "index-page" / "records.jsonl").read_bytes(),
        )

    def test_alternating_page_number_footers_are_removed(self) -> None:
        pdf = self.root / "footers.pdf"
        document = pymupdf.open()
        for number in range(1, 6):
            page = document.new_page(width=595, height=842)
            page.insert_text((72, 80), f"Section {number}", fontsize=22)
            page.insert_text((72, 130), f"Body text for page {number}.", fontsize=11)
            footer = (
                f"BIOGLOW {number}" if number % 2 else f"{number} Team Meeting Guide"
            )
            page.insert_text((72, 780), footer, fontsize=9)
            if number == 3:
                page.insert_text((72, 740), "See page 5 for details.", fontsize=9)
        document.save(pdf)
        document.close()

        record = extract_pdf(pdf, "session-guide", "bioglow-Team-Session-Guide.pdf")

        texts = [block["text"] for page in record["pages"] for block in page["blocks"]]
        self.assertNotIn("BIOGLOW 3", texts)
        self.assertNotIn("2 Team Meeting Guide", texts)
        self.assertIn("See page 5 for details.", texts)
        for page in record["pages"]:
            self.assertTrue(page["removed_repeated"])

    def test_table_blocks_are_flagged_and_kept(self) -> None:
        pdf = self.root / "table.pdf"
        document = pymupdf.open()
        page = document.new_page(width=400, height=300)
        for x in (50, 150, 250, 350):
            page.draw_line((x, 50), (x, 200), color=(0, 0, 0), width=1)
        for y in (50, 100, 150, 200):
            page.draw_line((50, y), (350, y), color=(0, 0, 0), width=1)
        cells = [["A", "B", "C"], ["1", "2", "3"], ["4", "5", "6"]]
        for row_index, row in enumerate(cells):
            for column_index, value in enumerate(row):
                page.insert_text(
                    (60 + column_index * 100, 80 + row_index * 50),
                    value,
                    fontsize=12,
                )
        page.insert_text((60, 240), "Outside the table.", fontsize=12)
        document.save(pdf)
        document.close()

        record = extract_pdf(pdf, "scope-sequence", "scope-sequence.pdf")
        page_record = record["pages"][0]

        self.assertEqual(len(page_record["tables"]), 1)
        table_blocks = [block for block in page_record["blocks"] if block["is_table"]]
        self.assertTrue(table_blocks)
        self.assertTrue(all(block["table_index"] == 0 for block in table_blocks))
        outside = [
            block
            for block in page_record["blocks"]
            if "Outside the table." in block["text"]
        ]
        self.assertTrue(outside)
        self.assertFalse(outside[0]["is_table"])
        self.assertIsNone(outside[0]["table_index"])

    def test_page_records_carry_page_number_and_bounds(self) -> None:
        record = extract_pdf(
            self.pdf, "session-guide", "bioglow-Team-Session-Guide.pdf"
        )

        for page in record["pages"]:
            self.assertGreaterEqual(page["page"], 1)
            self.assertEqual(page["bbox"], [0.0, 0.0, page["width"], page["height"]])
            self.assertTrue(page["blocks"])
            for block in page["blocks"]:
                self.assertEqual(len(block["bbox"]), 4)

    def test_all_six_canonical_text_pdfs_are_extracted_without_modifying_sources(
        self,
    ) -> None:
        source = self.root / "source"
        canonical = [
            "bioglow-Team-Session-Guide.pdf",
            "bioglow-student-engineering-book.pdf",
            "biglow-buidling-instrction-Text-1.pdf",
            "Supporting-Material-Index-Page.pdf",
            "scope-sequence-fle-30-hour-option.pdf",
            "fll-explore-bioglow-reviewing-flowchart.pdf",
        ]
        for name in canonical:
            self._write_pdf(source, name, pages=2)
        self._write_pdf(
            source, "fll-explore-bioglow-multimedia-connections.pdf", pages=2
        )
        self._write_pdf(source, "biglow-buidling-instrction-visual-1.pdf", pages=2)
        self._write_pdf(source, "biglow-buidling-instrction-visual-2.pdf", pages=2)
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source.rglob("*.pdf")
        }
        out = self.root / "raw"

        summaries = extract_all(source, out)

        self.assertEqual(
            {summary["doc_id"] for summary in summaries},
            {
                "session-guide",
                "student-engineering-book",
                "build-text-1",
                "index-page",
                "scope-sequence",
                "reviewing-flowchart",
            },
        )
        self.assertEqual(len(summaries), 6)
        for summary in summaries:
            self.assertEqual(summary["pages"], 2)
            self.assertGreater(summary["records"], 0)
        skipped = json.loads((out / "skipped.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {entry["doc_id"] for entry in skipped["documents"]},
            {"multimedia-connections", "build-visual-1", "build-visual-2"},
        )
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source.rglob("*.pdf")
        }
        self.assertEqual(after, before)

    def test_normalize_repeated(self) -> None:
        self.assertEqual(normalize_repeated("BIOGLOW 12"), "bioglow #")
        self.assertEqual(normalize_repeated("  Page   3  "), "page #")

    def test_doc_id_mapping(self) -> None:
        self.assertEqual(doc_id_for(self.pdf), "session-guide")
        self.assertEqual(doc_id_for(Path("unknown-name.pdf")), "unknown-name")

    def test_skip_duplicate_and_scanned(self) -> None:
        self.assertTrue(should_skip(Path("fll-explore-bioglow-multimedia-connections.pdf")))
        self.assertTrue(should_skip(Path("biglow-buidling-instrction-visual-1.pdf")))
        self.assertFalse(should_skip(self.pdf))

    def test_extract_pages_blocks_and_footer(self) -> None:
        record = extract_pdf(self.pdf, "session-guide", "bioglow-Team-Session-Guide.pdf")
        self.assertEqual(record["page_count"], 3)
        self.assertEqual(len(record["pages"]), 3)
        first = record["pages"][0]
        self.assertEqual(first["page"], 1)
        self.assertTrue(first["blocks"])
        self.assertTrue(first["removed_repeated"])
        self.assertIn("BIOGLOW 1", first["removed_repeated"])
        self.assertTrue(any(block["is_heading"] for block in first["blocks"]))
        self.assertTrue(
            all(
                block["block_id"].startswith("session-guide#p001#")
                for block in first["blocks"]
            )
        )

    def test_extract_all_writes_json_and_skips(self) -> None:
        skipped = self.root / "fll-explore-bioglow-multimedia-connections.pdf"
        skipped.write_bytes(self.pdf.read_bytes())
        out = self.root / "raw"
        summaries = extract_all(self.root, out)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0]["doc_id"], "session-guide")
        payload = json.loads((out / "session-guide" / "pages.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["page_count"], 3)


if __name__ == "__main__":
    unittest.main()
