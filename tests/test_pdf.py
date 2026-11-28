from __future__ import annotations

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
        self.assertTrue(all(block["block_id"].startswith("session-guide#p001#") for block in first["blocks"]))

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
