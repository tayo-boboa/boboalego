from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from openpyxl import Workbook  # noqa: E402
from pptx import Presentation  # noqa: E402

from bioglow.ingest.pptx import extract_all_pptx, extract_pptx  # noqa: E402
from bioglow.ingest.xlsx import extract_all_xlsx, extract_xlsx  # noqa: E402

SESSION_SLIDES = (
    REPO_ROOT
    / "docs/source/First-Inspires/First-Inspires/Team-Curricullum/Session-Slides"
)


class PptxExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_deck(
        self,
        path: Path,
        slides: list[dict[str, object]],
    ) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        presentation = Presentation()
        blank = presentation.slide_layouts[6]
        for spec in slides:
            slide = presentation.slides.add_slide(blank)
            for paragraphs in spec.get("text_frames", []):
                frame = slide.shapes.add_textbox(0, 0, 100, 100).text_frame
                frame.text = paragraphs[0]
                for paragraph in paragraphs[1:]:
                    frame.add_paragraph().text = paragraph
            notes = spec.get("notes")
            if notes is not None:
                slide.notes_slide.notes_text_frame.text = notes
        presentation.save(path)
        return path

    def test_extract_pptx_captures_slide_number_title_bullets_and_notes(self) -> None:
        deck = self._write_deck(
            self.root / "fll-explore-bioglow-session-slides-4.pptx",
            [
                {
                    "text_frames": [
                        ["SESSION 4", "Treehouse Camp"],
                        ["I can build a model.", "I can share what I built."],
                    ],
                    "notes": "Introduction notes.",
                },
                {
                    "text_frames": [
                        ["What did we learn?", "We learned about motors."],
                    ],
                    "notes": "",
                },
                {
                    "text_frames": [],
                    "notes": "Cleanup pointers.",
                },
            ],
        )

        record = extract_pptx(
            deck, "slides-4", "Team-Curricullum/Session-Slides/slides-4.pptx"
        )

        self.assertEqual(record["doc_id"], "slides-4")
        self.assertEqual(
            record["source_path"], "Team-Curricullum/Session-Slides/slides-4.pptx"
        )
        self.assertEqual(record["slide_count"], 3)
        first, second, third = record["slides"]
        self.assertEqual(first["slide"], 1)
        self.assertEqual(first["title"], "SESSION 4 | Treehouse Camp")
        self.assertEqual(
            first["bullets"],
            ["I can build a model.", "I can share what I built."],
        )
        self.assertEqual(first["notes"], "Introduction notes.")
        self.assertIn("SESSION 4 | Treehouse Camp", first["text"])
        self.assertIn("I can build a model.", first["text"])
        self.assertIn("Introduction notes.", first["text"])
        self.assertEqual(second["slide"], 2)
        self.assertEqual(second["title"], "What did we learn?")
        self.assertEqual(second["bullets"], ["We learned about motors."])
        self.assertEqual(second["notes"], "")
        self.assertEqual(third["slide"], 3)
        self.assertEqual(third["title"], "Treehouse Camp — slide 3")
        self.assertEqual(third["bullets"], [])
        self.assertEqual(third["notes"], "Cleanup pointers.")

    def test_all_eleven_decks_and_152_slides_are_accounted_for(self) -> None:
        out = self.root / "raw"
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in SESSION_SLIDES.glob("*.pptx")
        }

        summaries = extract_all_pptx(SESSION_SLIDES, out)

        self.assertEqual(len(summaries), 11)
        self.assertEqual(
            {summary["doc_id"] for summary in summaries},
            {"slides-intro", *(f"slides-{number}" for number in range(1, 11))},
        )
        self.assertEqual(sum(summary["slides"] for summary in summaries), 152)
        for summary in summaries:
            payload = json.loads(
                (out / summary["doc_id"] / "slides.json").read_text(encoding="utf-8")
            )
            self.assertEqual(payload["slide_count"], summary["slides"])
            self.assertEqual(
                [slide["slide"] for slide in payload["slides"]],
                list(range(1, payload["slide_count"] + 1)),
            )
            for slide in payload["slides"]:
                self.assertTrue(slide["title"])
                self.assertTrue(slide["text"])
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in SESSION_SLIDES.glob("*.pptx")
        }
        self.assertEqual(after, before)

    def test_normalized_slide_records_are_byte_identical_across_runs(self) -> None:
        source = self.root / "source"
        self._write_deck(
            source / "fll-explore-bioglow-session-slides-2.pptx",
            [
                {"text_frames": [["SESSION 2", "Creature Creators"]], "notes": "Notes."},
                {"text_frames": [["What did we learn?"]], "notes": ""},
            ],
        )
        first = self.root / "first"
        second = self.root / "second"

        extract_all_pptx(source, first)
        extract_all_pptx(source, second)

        self.assertEqual(
            (first / "slides-2" / "records.jsonl").read_bytes(),
            (second / "slides-2" / "records.jsonl").read_bytes(),
        )
        records = [
            json.loads(line)
            for line in (first / "slides-2" / "records.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        self.assertEqual(
            [record["record_id"] for record in records],
            ["slides-2#s01", "slides-2#s02"],
        )
        self.assertNotIn("extracted_at", records[0])


class XlsxExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_workbook(self, path: Path, sheets: dict[str, list[list[object]]]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        workbook = Workbook()
        workbook.remove(workbook.active)
        for name, rows in sheets.items():
            sheet = workbook.create_sheet(name)
            for row in rows:
                sheet.append(row)
        workbook.save(path)
        return path

    def test_extract_xlsx_captures_sheets_header_and_rows(self) -> None:
        workbook = self._write_workbook(
            self.root / "First-Inspire Workbook.xlsx",
            {
                "Onboarding": [
                    [
                        "Setup for First account",
                        "access to first team site",
                        "",
                        "",
                        "",
                        "access to community support",
                    ],
                    ["Setup Access to Calendar", "schedule for onboarding"],
                    [],
                    [
                        "Setup Access to Curricullum",
                        "Curricullum for Unit Project",
                        "Curricullum for Course Topics",
                    ],
                ],
                "Sheet2": [
                    ["Curricullum"],
                    ["Choose Scope Schedule", "30 hour and more"],
                ],
            },
        )

        record = extract_xlsx(workbook, "workbook", "First-Inspire Workbook.xlsx")

        self.assertEqual(record["doc_id"], "workbook")
        self.assertEqual(record["source_path"], "First-Inspire Workbook.xlsx")
        self.assertEqual(record["sheet_count"], 2)
        onboarding, sheet2 = record["sheets"]
        self.assertEqual(onboarding["sheet"], "Onboarding")
        self.assertEqual(
            onboarding["header"],
            ["section", "item 1", "item 2", "item 3", "item 4", "item 5"],
        )
        self.assertEqual([row["row"] for row in onboarding["rows"]], [1, 2, 4])
        self.assertEqual(
            onboarding["rows"][0]["text"],
            "section: Setup for First account | "
            "item 1: access to first team site | "
            "item 5: access to community support",
        )
        self.assertEqual(
            onboarding["rows"][1]["text"],
            "section: Setup Access to Calendar | "
            "item 1: schedule for onboarding",
        )
        self.assertEqual(sheet2["sheet"], "Sheet2")
        self.assertEqual(sheet2["header"], ["section", "item 1"])
        self.assertEqual([row["row"] for row in sheet2["rows"]], [1, 2])
        self.assertEqual(sheet2["rows"][0]["text"], "section: Curricullum")
        for sheet in record["sheets"]:
            for row in sheet["rows"]:
                self.assertEqual(row["header"], sheet["header"])
                for index, value in enumerate(row["values"]):
                    if value:
                        self.assertIn(f"{sheet['header'][index]}: {value}", row["text"])

    def test_workbook_two_sheets_are_extracted_as_row_records(self) -> None:
        source = self.root / "source"
        source.mkdir()
        shutil.copyfile(
            REPO_ROOT
            / "docs/source/First-Inspires/First-Inspires/First-Inspire Workbook.xlsx",
            source / "First-Inspire Workbook.xlsx",
        )
        path = source / "First-Inspire Workbook.xlsx"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        out = self.root / "raw"

        summaries = extract_all_xlsx(source, out)

        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0]["doc_id"], "workbook")
        self.assertEqual(summaries[0]["sheets"], 2)
        payload = json.loads((out / "workbook" / "sheets.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [sheet["sheet"] for sheet in payload["sheets"]], ["Onboarding", "Sheet2"]
        )
        counts = {sheet["sheet"]: len(sheet["rows"]) for sheet in payload["sheets"]}
        self.assertEqual(counts, {"Onboarding": 6, "Sheet2": 16})
        records = [
            json.loads(line)
            for line in (out / "workbook" / "records.jsonl").read_text(
                encoding="utf-8"
            ).splitlines()
        ]
        self.assertEqual(len(records), 22)
        self.assertEqual(summaries[0]["rows"], len(records))
        self.assertEqual(
            [record["record_id"] for record in records][:3],
            ["workbook#r001", "workbook#r002", "workbook#r003"],
        )
        self.assertEqual(
            {record["sheet"] for record in records}, {"Onboarding", "Sheet2"}
        )
        for record in records:
            self.assertTrue(record["text"])
            self.assertEqual(record["header"][0], "section")
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(), before
        )

    def test_workbook_records_are_byte_identical_across_runs(self) -> None:
        source = self.root / "source"
        source.mkdir()
        shutil.copyfile(
            REPO_ROOT
            / "docs/source/First-Inspires/First-Inspires/First-Inspire Workbook.xlsx",
            source / "First-Inspire Workbook.xlsx",
        )
        first = self.root / "first"
        second = self.root / "second"

        extract_all_xlsx(source, first)
        extract_all_xlsx(source, second)

        self.assertEqual(
            (first / "workbook" / "records.jsonl").read_bytes(),
            (second / "workbook" / "records.jsonl").read_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
