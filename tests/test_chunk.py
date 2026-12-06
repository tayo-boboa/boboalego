from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.chunk import (  # noqa: E402
    chunk_all,
    chunk_pdf,
    chunk_pptx,
    chunk_xlsx,
    count_tokens,
)

SHA = "1d75a04a887f" + "0" * 52


def block(
    text: str,
    *,
    page: int = 1,
    heading: bool = False,
    bbox: list[float] | None = None,
    is_table: bool = False,
) -> dict:
    return {
        "record_id": f"session-guide#p{page:03d}#b00",
        "doc_id": "session-guide",
        "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
        "page": page,
        "page_width": 600.0,
        "page_height": 800.0,
        "bbox": bbox or [50.0, 50.0, 550.0, 120.0],
        "text": text,
        "is_heading": heading,
        "is_table": is_table,
        "table_index": 0 if is_table else None,
        "font_size": 22.0 if heading else 11.0,
        "bold": heading,
    }


def pdf_document(records: list[dict]) -> dict:
    pages: dict[int, list[dict]] = {}
    for record in records:
        pages.setdefault(record["page"], []).append(record)
    return {
        "doc_id": "session-guide",
        "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
        "page_count": len(pages),
        "pages": [
            {
                "page": page,
                "width": 600.0,
                "height": 800.0,
                "blocks": pages[page],
                "tables": [],
                "removed_repeated": [],
            }
            for page in sorted(pages)
        ],
    }


class PdfChunkTests(unittest.TestCase):
    def test_heading_sections_become_cited_chunks(self) -> None:
        body_one = "The children explore the rainforest canopy and name the animals. " * 6
        body_two = "Teams read the Explore Story and talk about biodiversity together. " * 6
        document = pdf_document(
            [
                block("Session 1: Canopy Connections", heading=True),
                block(body_one, bbox=[50.0, 140.0, 550.0, 400.0]),
                block("Explore Story", page=2, heading=True),
                block(body_two, page=2, bbox=[50.0, 140.0, 550.0, 400.0]),
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            ["session-guide#p001#c01", "session-guide#p002#c01"],
        )
        self.assertEqual(
            [chunk["title"] for chunk in chunks],
            ["Session 1: Canopy Connections", "Explore Story"],
        )
        self.assertEqual([chunk["page"] for chunk in chunks], [1, 2])
        self.assertEqual([chunk["session"] for chunk in chunks], [1, 1])
        self.assertTrue(chunks[0]["text"].startswith("Session 1: Canopy Connections"))
        self.assertTrue(chunks[1]["text"].startswith("Explore Story"))

        required = {
            "chunk_id",
            "doc_id",
            "source_path",
            "source_url",
            "doc_type",
            "title",
            "session",
            "session_id",
            "sessionless_reason",
            "page",
            "slide",
            "step",
            "row",
            "sheet",
            "bbox",
            "crop_path",
            "text",
            "age_band",
            "visibility",
            "rights_status",
            "approved",
            "retrieved_at",
            "sha256",
            "embedding_model",
            "chunker_version",
        }
        self.assertEqual(set(chunks[0]), required)
        self.assertEqual(chunks[0]["doc_type"], "pdf")
        self.assertEqual(chunks[0]["age_band"], "all")
        self.assertEqual(chunks[0]["visibility"], "kid")
        self.assertEqual(chunks[0]["rights_status"], "provided")
        self.assertTrue(chunks[0]["approved"])
        self.assertEqual(chunks[0]["sha256"], SHA)
        self.assertEqual(chunks[0]["chunker_version"], "1")
        self.assertEqual(chunks[0]["embedding_model"], "bge-small-en-v1.5")

    def test_page_number_comes_from_the_pdf_page_not_the_block(self) -> None:
        blocks = [
            block("Session 6: Research Tools", heading=True),
            block("Teams choose a tool to research their animal. " * 8),
            block("Research Tools", heading=True),
            block("Each team explains how the tool works. " * 8),
        ]
        for record in blocks:
            record.pop("page")
        document = {
            "doc_id": "session-guide",
            "source_path": "Session Material/bioglow-Team-Session-Guide.pdf",
            "page_count": 2,
            "pages": [
                {"page": 11, "width": 600.0, "height": 800.0, "blocks": blocks[:2], "tables": []},
                {"page": 12, "width": 600.0, "height": 800.0, "blocks": blocks[2:], "tables": []},
            ],
        }

        chunks = chunk_pdf(document, sha256=SHA)

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            ["session-guide#p011#c01", "session-guide#p012#c01"],
        )
        self.assertEqual([chunk["page"] for chunk in chunks], [11, 12])
        self.assertEqual(chunks[1]["session"], 6)

    def test_long_section_splits_with_overlap_and_keeps_every_paragraph(self) -> None:
        paragraphs = [
            f"Paragraph {number:02d}. The team explores the canopy and names a rainforest animal."
            for number in range(1, 81)
        ]
        document = pdf_document(
            [
                block("Session 1: Canopy Connections", heading=True),
                *[block(text) for text in paragraphs],
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            [f"session-guide#p001#c{number:02d}" for number in range(1, len(chunks) + 1)],
        )
        for chunk in chunks:
            self.assertLessEqual(count_tokens(chunk["text"]), 512)
            self.assertTrue(chunk["text"].startswith("Session 1: Canopy Connections"))

        def markers(chunk: dict) -> set[int]:
            return {int(match) for match in re.findall(r"Paragraph (\d{2})\.", chunk["text"])}

        self.assertEqual(set().union(*(markers(chunk) for chunk in chunks)), set(range(1, 81)))
        self.assertTrue(markers(chunks[0]) & markers(chunks[1]), "expected 100-token overlap")

    def test_tables_and_lists_are_never_split(self) -> None:
        table = block(
            "\n".join(
                f"ROW-{number:03d} | a long table cell about the rainforest"
                for number in range(1, 61)
            ),
            is_table=True,
        )
        bullet_list = block(
            "\n".join(f"- ITEM-{number:03d} collect a different leaf" for number in range(1, 41))
        )
        document = pdf_document(
            [
                block("Session 2: Creature Creators", heading=True),
                *[
                    block(f"Intro paragraph {number} about animal adaptations.")
                    for number in range(1, 10)
                ],
                table,
                *[
                    block(f"Middle paragraph {number} about creature features.")
                    for number in range(1, 10)
                ],
                bullet_list,
                *[
                    block(f"Closing paragraph {number} about sharing ideas.")
                    for number in range(1, 10)
                ],
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        def owners(marker: str) -> list[int]:
            return [index for index, chunk in enumerate(chunks) if marker in chunk["text"]]

        for number in range(1, 61):
            self.assertEqual(len(owners(f"ROW-{number:03d}")), 1)
        for number in range(1, 41):
            self.assertEqual(len(owners(f"ITEM-{number:03d}")), 1)

    def test_font_size_false_positives_do_not_start_sections(self) -> None:
        document = pdf_document(
            [
                block("TEAM MEETING", heading=True),
                block("Welcome to the team meeting guide. " * 8),
                block("FUN", heading=True),
                block("HAVE", heading=True),
                block("x", heading=True),
                block(
                    "The team could test the tool with the animals they built in Session 2.",
                    heading=True,
                ),
                block("Body under the noisy headings. " * 8),
                block("Session 3: Animal Alarm", heading=True),
                block("Teams build an alarm for their animal. " * 8),
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        self.assertEqual(
            [chunk["title"] for chunk in chunks],
            ["TEAM MEETING", "Session 3: Animal Alarm"],
        )
        self.assertEqual([chunk["session"] for chunk in chunks], [None, 3])
        self.assertIn("FUN", chunks[0]["text"])
        self.assertIn("HAVE", chunks[0]["text"])

    def test_sections_below_the_minimum_merge_into_a_neighbour(self) -> None:
        document = pdf_document(
            [
                block("Session 4: Treehouse Camp", heading=True),
                block("Teams design a treehouse for their rainforest animal. " * 8),
                block("Materials", heading=True),
                block("Scissors, tape, and recycled cardboard."),
                block("Share", page=2, heading=True),
                block("Each team shows their treehouse and explains one choice. " * 8, page=2),
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        self.assertEqual(len(chunks), 2)
        self.assertEqual(
            [chunk["title"] for chunk in chunks],
            ["Session 4: Treehouse Camp", "Share"],
        )
        self.assertIn("Materials", chunks[0]["text"])
        self.assertIn("Scissors, tape, and recycled cardboard.", chunks[0]["text"])
        for chunk in chunks:
            self.assertGreaterEqual(count_tokens(chunk["text"]), 50)

    def test_overlap_that_fills_the_budget_still_makes_progress(self) -> None:
        paragraphs = [
            f"Marker{number:02d} " + ("rainforest canopy " * 220) for number in range(1, 6)
        ]
        document = pdf_document(
            [
                block("Session 5: Science Helpers", heading=True),
                *[block(text) for text in paragraphs],
            ]
        )

        chunks = chunk_pdf(document, sha256=SHA)

        for number in range(1, 6):
            self.assertEqual(
                sum(f"Marker{number:02d}" in chunk["text"] for chunk in chunks),
                1,
            )


def pptx_document(doc_id: str, slides: list[dict]) -> dict:
    return {
        "doc_id": doc_id,
        "source_path": (
            "Team-Curricullum/Session-Slides/"
            f"fll-explore-bioglow-session-slides-{doc_id.removeprefix('slides-')}.pptx"
        ),
        "slide_count": len(slides),
        "slides": slides,
    }


def slide(number: int, title: str, bullets: list[str], notes: str = "") -> dict:
    parts = [title, *bullets]
    if notes:
        parts.append(notes)
    return {
        "slide": number,
        "title": title,
        "bullets": bullets,
        "notes": notes,
        "text": "\n".join(parts),
    }


class PptxChunkTests(unittest.TestCase):
    def test_one_chunk_per_slide(self) -> None:
        document = pptx_document(
            "slides-4",
            [
                slide(1, "SESSION 4 | Treehouse Camp", ["I can design a treehouse."], "Say hello."),
                slide(2, "Key Vocabulary", ["Habitat: a home for an animal."]),
            ],
        )

        chunks = chunk_pptx(document, sha256=SHA)

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            ["slides-4#s01#c01", "slides-4#s02#c01"],
        )
        self.assertEqual([chunk["slide"] for chunk in chunks], [1, 2])
        self.assertEqual([chunk["session"] for chunk in chunks], [4, 4])
        self.assertEqual(chunks[0]["doc_type"], "pptx")
        self.assertIsNone(chunks[0]["page"])
        self.assertIn("Say hello.", chunks[0]["text"])
        self.assertTrue(chunks[1]["text"].startswith("Key Vocabulary"))

    def test_oversized_slide_splits_by_bullet_and_keeps_notes_last(self) -> None:
        bullets = [
            f"Bullet {number:02d}. Teams explain how their animal survives in the canopy. " * 4
            for number in range(1, 31)
        ]
        document = pptx_document(
            "slides-4",
            [slide(7, "Team Sharing", bullets, "Close with one thing you learned.")],
        )

        chunks = chunk_pptx(document, sha256=SHA)

        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            [f"slides-4#s07#c{number:02d}" for number in range(1, len(chunks) + 1)],
        )
        for chunk in chunks:
            self.assertLessEqual(count_tokens(chunk["text"]), 512)
            self.assertTrue(chunk["text"].startswith("Team Sharing"))
        for number in range(1, 31):
            self.assertEqual(
                sum(f"Bullet {number:02d}." in chunk["text"] for chunk in chunks),
                1,
            )
        self.assertNotIn("Close with one thing you learned.", chunks[0]["text"])
        self.assertIn("Close with one thing you learned.", chunks[-1]["text"])

    def test_legal_boilerplate_slide_is_not_chunked(self) -> None:
        legal = (
            "LEGO, the LEGO logo, the Minifigure, LEGO Education and the SPIKE logo "
            "are trademarks of the LEGO Group. All rights reserved. "
            "FIRST and the FIRST logo are trademarks of FIRST."
        )
        document = pptx_document(
            "slides-4",
            [
                slide(1, "SESSION 4 | Treehouse Camp", ["I can design a treehouse."]),
                slide(2, legal, []),
            ],
        )

        chunks = chunk_pptx(document, sha256=SHA)

        self.assertEqual([chunk["slide"] for chunk in chunks], [1])


class XlsxChunkTests(unittest.TestCase):
    def test_one_chunk_per_row_with_header_prefix(self) -> None:
        document = {
            "doc_id": "workbook",
            "source_path": "First-Inspire Workbook.xlsx",
            "sheet_count": 2,
            "sheets": [
                {
                    "sheet": "Onboarding",
                    "header": ["section", "item 1"],
                    "rows": [
                        {
                            "row": 1,
                            "values": ["Setup account", "access to team site"],
                            "header": ["section", "item 1"],
                            "text": "section: Setup account | item 1: access to team site",
                        },
                        {
                            "row": 3,
                            "values": ["Calendar", "schedule"],
                            "header": ["section", "item 1"],
                            "text": "section: Calendar | item 1: schedule",
                        },
                    ],
                },
                {
                    "sheet": "Sheet2",
                    "header": ["section", "item 1"],
                    "rows": [
                        {
                            "row": 2,
                            "values": ["Materials", "cardboard"],
                            "header": ["section", "item 1"],
                            "text": "section: Materials | item 1: cardboard",
                        },
                    ],
                },
            ],
        }

        chunks = chunk_xlsx(document, sha256=SHA)

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            ["workbook#r001", "workbook#r002", "workbook#r003"],
        )
        self.assertEqual([chunk["row"] for chunk in chunks], [1, 3, 2])
        self.assertEqual(
            [chunk["sheet"] for chunk in chunks], ["Onboarding", "Onboarding", "Sheet2"]
        )
        self.assertEqual(
            [chunk["title"] for chunk in chunks], ["Setup account", "Calendar", "Materials"]
        )
        self.assertEqual(chunks[0]["doc_type"], "xlsx")
        self.assertIsNone(chunks[0]["session"])
        self.assertIsNone(chunks[0]["page"])
        self.assertTrue(chunks[0]["text"].startswith("section: Setup account"))


class ChunkAllTests(unittest.TestCase):
    def test_writes_deterministic_jsonl_and_uses_manifest_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "raw"
            out = root / "chunks"
            pdf = pdf_document(
                [
                    block("Session 4: Treehouse Camp", heading=True),
                    block("Teams design a treehouse for their rainforest animal. " * 8),
                ]
            )
            pptx = pptx_document(
                "slides-4",
                [slide(1, "SESSION 4 | Treehouse Camp", ["I can design a treehouse."])],
            )
            duplicate_deck = pptx_document(
                "slides-5",
                [
                    slide(1, "SESSION 4 | Treehouse Camp", ["I can design a treehouse."]),
                    slide(2, "Science Helpers", ["Scientists study the rainforest."]),
                ],
            )
            (raw / "session-guide").mkdir(parents=True)
            (raw / "session-guide" / "pages.json").write_text(json.dumps(pdf), encoding="utf-8")
            (raw / "slides-4").mkdir(parents=True)
            (raw / "slides-4" / "slides.json").write_text(json.dumps(pptx), encoding="utf-8")
            (raw / "slides-5").mkdir(parents=True)
            (raw / "slides-5" / "slides.json").write_text(
                json.dumps(duplicate_deck), encoding="utf-8"
            )
            manifest = {
                "files": [
                    {
                        "path": "Session Material/bioglow-Team-Session-Guide.pdf",
                        "sha256": "pdf-hash",
                        "kind": "pdf",
                    },
                    {
                        "path": (
                            "Team-Curricullum/Session-Slides/"
                            "fll-explore-bioglow-session-slides-4.pptx"
                        ),
                        "sha256": "pptx-hash",
                        "kind": "pptx",
                    },
                    {
                        "path": (
                            "Team-Curricullum/Session-Slides/"
                            "fll-explore-bioglow-session-slides-5.pptx"
                        ),
                        "sha256": "pptx-5-hash",
                        "kind": "pptx",
                    },
                ]
            }
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            summaries = chunk_all(raw, out, manifest_path)
            first = {path.name: path.read_bytes() for path in sorted(out.glob("*.jsonl"))}
            summaries_again = chunk_all(raw, out, manifest_path)
            second = {path.name: path.read_bytes() for path in sorted(out.glob("*.jsonl"))}

        self.assertEqual(first, second)
        self.assertEqual(summaries, summaries_again)
        self.assertEqual(
            [entry["doc_id"] for entry in summaries],
            ["session-guide", "slides-4", "slides-5"],
        )
        self.assertEqual([entry["chunks"] for entry in summaries], [1, 1, 1])
        self.assertEqual(summaries[2]["duplicates_skipped"], 1)

        pdf_chunk = json.loads(first["session-guide.jsonl"].decode("utf-8"))
        pptx_chunk = json.loads(first["slides-4.jsonl"].decode("utf-8"))
        duplicate_chunk = json.loads(first["slides-5.jsonl"].decode("utf-8"))
        self.assertEqual(duplicate_chunk["title"], "Science Helpers")
        self.assertEqual(
            pdf_chunk["source_path"], "Session Material/bioglow-Team-Session-Guide.pdf"
        )
        self.assertEqual(pdf_chunk["sha256"], "pdf-hash")
        self.assertEqual(
            pptx_chunk["source_path"],
            "Team-Curricullum/Session-Slides/fll-explore-bioglow-session-slides-4.pptx",
        )
        self.assertEqual(pptx_chunk["sha256"], "pptx-hash")

    def test_doc_filter_writes_only_selected_docs_and_dedupes_against_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "raw"
            out = root / "chunks"
            body = "Teams design a treehouse for their rainforest animal. " * 8
            pdf = pdf_document(
                [
                    block("Session 4: Treehouse Camp", heading=True),
                    block(body),
                ]
            )
            pptx = pptx_document(
                "slides-4",
                [slide(1, "Session 4: Treehouse Camp", [body])],
            )
            (raw / "session-guide").mkdir(parents=True)
            (raw / "session-guide" / "pages.json").write_text(json.dumps(pdf), encoding="utf-8")
            (raw / "slides-4").mkdir(parents=True)
            (raw / "slides-4" / "slides.json").write_text(json.dumps(pptx), encoding="utf-8")
            manifest = {
                "files": [
                    {
                        "path": "Session Material/bioglow-Team-Session-Guide.pdf",
                        "sha256": "pdf-hash",
                        "kind": "pdf",
                    },
                    {
                        "path": (
                            "Team-Curricullum/Session-Slides/"
                            "fll-explore-bioglow-session-slides-4.pptx"
                        ),
                        "sha256": "pptx-hash",
                        "kind": "pptx",
                    },
                ]
            }
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            first = chunk_all(raw, out, manifest_path, doc_ids=["session-guide"])
            guide_bytes = (out / "session-guide.jsonl").read_bytes()
            second = chunk_all(raw, out, manifest_path, doc_ids=["slides-4"])
            guide_after = (out / "session-guide.jsonl").read_bytes()
            slides_text = (out / "slides-4.jsonl").read_text(encoding="utf-8")

        self.assertEqual([entry["doc_id"] for entry in first], ["session-guide"])
        self.assertEqual([entry["doc_id"] for entry in second], ["slides-4"])
        self.assertEqual(second[0]["chunks"], 0)
        self.assertEqual(second[0]["duplicates_skipped"], 1)
        self.assertEqual(guide_after, guide_bytes)
        self.assertEqual(slides_text, "")


if __name__ == "__main__":
    unittest.main()
