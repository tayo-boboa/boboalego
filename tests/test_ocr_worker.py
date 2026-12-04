from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

import pymupdf  # noqa: E402

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.ocr_worker import (  # noqa: E402
    DockerOcrRunner,
    normalize_page,
    parse_paddle_blocks,
    render_pages,
    run_cli,
    run_ocr,
)


def make_pdf(path: Path, *, pages: int, width: float, height: float) -> None:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page(width=width, height=height)
    document.save(path)
    document.close()


def settings_for(root: Path) -> Settings:
    data = root / "data"
    source = root / "source"
    data.mkdir(parents=True, exist_ok=True)
    source.mkdir(parents=True, exist_ok=True)
    return replace(
        Settings.from_env(),
        root=root,
        source_dir=source,
        data_dir=data,
        chroma_dir=data / "chroma",
        media_dir=data / "media",
        db_path=data / "bioglow.sqlite3",
    )


class RenderPagesTests(unittest.TestCase):
    def test_render_pages_writes_300_dpi_pngs_and_reports_point_size(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            pdf = root / "build-visual-1.pdf"
            make_pdf(pdf, pages=3, width=200.0, height=100.0)
            out = root / "raw" / "build-visual-1"

            pages = render_pages(pdf, "build-visual-1", out, dpi=300)

            self.assertEqual([page.page for page in pages], [1, 2, 3])
            self.assertEqual(
                [page.png_path.name for page in pages],
                ["page-1.png", "page-2.png", "page-3.png"],
            )
            for page in pages:
                self.assertTrue(page.png_path.is_file())
                self.assertEqual(page.png_path.parent, out)
                self.assertEqual(page.width, 200.0)
                self.assertEqual(page.height, 100.0)
                self.assertLessEqual(abs(page.width_px - 200.0 * 300 / 72), 1)
                self.assertLessEqual(abs(page.height_px - 100.0 * 300 / 72), 1)
                self.assertEqual(page.dpi, 300)


class NormalizePageTests(unittest.TestCase):
    def test_scales_word_spans_with_their_layout_block(self) -> None:
        page = normalize_page(
            [
                {
                    "bbox": [0, 0, 1000, 500],
                    "text": "1 1x",
                    "confidence": 0.9,
                    "type": "image",
                    "spans": [
                        {
                            "text": "1",
                            "bbox": [100, 300, 200, 425],
                            "confidence": 0.93,
                        },
                        {
                            "text": "1x",
                            "bbox": [350, 50, 500, 90],
                            "confidence": 0.8,
                        },
                    ],
                }
            ],
            doc_id="build-visual-2",
            source_path="Session Material/build-visual-2.pdf",
            page=4,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(
            page["blocks"][0]["spans"],
            [
                {"text": "1", "bbox": [20.0, 60.0, 40.0, 85.0], "confidence": 0.93},
                {"text": "1x", "bbox": [70.0, 10.0, 100.0, 18.0], "confidence": 0.8},
            ],
        )

    def test_drops_improbable_glyph_noise_from_word_spans(self) -> None:
        page = normalize_page(
            [
                {
                    "bbox": [0, 0, 1000, 500],
                    "text": "E 1888888 O 1x 000000 D 2×",
                    "confidence": 0.9,
                    "type": "image",
                    "spans": [
                        {"text": "E", "bbox": [10, 10, 20, 40], "confidence": 0.07},
                        {
                            "text": "1888888",
                            "bbox": [30, 10, 80, 40],
                            "confidence": 0.95,
                        },
                        {"text": "O", "bbox": [90, 10, 100, 40], "confidence": 0.33},
                        {"text": "1x", "bbox": [110, 10, 130, 40], "confidence": 0.8},
                        {
                            "text": "000000",
                            "bbox": [140, 10, 190, 40],
                            "confidence": 0.29,
                        },
                        {"text": "D", "bbox": [200, 10, 210, 40], "confidence": 0.18},
                        {"text": "2×", "bbox": [220, 10, 240, 40], "confidence": 0.9},
                    ],
                }
            ],
            doc_id="build-visual-2",
            source_path="Session Material/build-visual-2.pdf",
            page=5,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(
            [span["text"] for span in page["blocks"][0]["spans"]],
            ["1x", "2×"],
        )

    def test_keeps_element_numbers_in_inventory_image_blocks(self) -> None:
        page = normalize_page(
            [
                {
                    "bbox": [0, 0, 1000, 500],
                    "text": "6655731",
                    "confidence": 0.99,
                    "type": "image",
                    "spans": [
                        {
                            "text": "6655731",
                            "bbox": [10, 10, 80, 40],
                            "confidence": 0.99,
                        }
                    ],
                }
            ],
            doc_id="build-visual-2",
            source_path="Session Material/build-visual-2.pdf",
            page=60,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(
            [span["text"] for span in page["blocks"][0]["spans"]],
            ["6655731"],
        )

    def test_preserves_reading_order_and_scales_bbox_to_points(self) -> None:
        blocks = [
            {
                "bbox": [500, 50, 900, 150],
                "text": "Second column first",
                "confidence": 0.9,
                "type": "text",
            },
            {
                "bbox": [100, 50, 400, 150],
                "text": "Left column next",
                "confidence": 0.8,
                "type": "text",
            },
        ]

        page = normalize_page(
            blocks,
            doc_id="build-visual-1",
            source_path="Session Material/biglow-buidling-instrction-visual-1.pdf",
            page=7,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(page["doc_id"], "build-visual-1")
        self.assertEqual(page["page"], 7)
        self.assertEqual(page["width"], 200.0)
        self.assertEqual(page["height"], 100.0)
        self.assertEqual(page["width_px"], 1000)
        self.assertEqual(page["height_px"], 500)
        self.assertEqual(page["dpi"], 300)
        self.assertEqual([block["order"] for block in page["blocks"]], [0, 1])
        self.assertEqual(
            [block["text"] for block in page["blocks"]],
            ["Second column first", "Left column next"],
        )
        self.assertEqual(page["blocks"][0]["bbox"], [100.0, 10.0, 180.0, 30.0])
        self.assertEqual(page["blocks"][1]["bbox"], [20.0, 10.0, 80.0, 30.0])
        self.assertEqual(page["text"], "Second column first\nLeft column next")

    def test_weights_confidence_by_text_length_and_flags_low_pages(self) -> None:
        blocks = [
            {"bbox": [0, 0, 10, 10], "text": "a" * 10, "confidence": 1.0, "type": "text"},
            {"bbox": [10, 0, 20, 10], "text": "b" * 90, "confidence": 0.5, "type": "text"},
        ]

        page = normalize_page(
            blocks,
            doc_id="build-visual-1",
            source_path="book.pdf",
            page=3,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(page["mean_confidence"], 0.55)
        self.assertTrue(page["low_confidence"])
        self.assertIn("low_confidence", page["flags"])
        self.assertNotIn("no_text", page["flags"])

    def test_flags_a_page_with_no_text(self) -> None:
        page = normalize_page(
            [{"bbox": [0, 0, 10, 10], "text": "   ", "confidence": 0.99, "type": "image"}],
            doc_id="build-visual-1",
            source_path="book.pdf",
            page=4,
            width=200.0,
            height=100.0,
            width_px=1000,
            height_px=500,
            dpi=300,
        )

        self.assertEqual(page["mean_confidence"], 0.0)
        self.assertTrue(page["low_confidence"])
        self.assertEqual(page["flags"], ["no_text", "low_confidence"])
        self.assertEqual(page["text"], "")


class FakeRunner:
    def __init__(self, confidence_by_page: dict[int, float]) -> None:
        self.confidence_by_page = confidence_by_page
        self.calls: list[list[Path]] = []

    def __call__(self, image_paths: list[Path]) -> dict[int, list[dict[str, object]]]:
        self.calls.append(list(image_paths))
        return {
            page: [
                {
                    "bbox": [0, 0, 100, 50],
                    "text": f"Step {page}",
                    "confidence": confidence,
                    "type": "text",
                }
            ]
            for page, confidence in self.confidence_by_page.items()
            if any(path.stem == f"page-{page}" for path in image_paths)
        }


class RunOcrTests(unittest.TestCase):
    def test_reruns_page_records_from_before_word_span_schema(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            pdf = root / "build-visual-1.pdf"
            make_pdf(pdf, pages=1, width=200.0, height=100.0)
            raw = root / "raw" / "build-visual-1"
            runner = FakeRunner({1: 0.9})
            run_ocr(pdf, "build-visual-1", "book.pdf", raw, runner=runner)

            page_path = raw / "page-1.json"
            previous = json.loads(page_path.read_text(encoding="utf-8"))
            previous["schema_version"] = 1
            page_path.write_text(json.dumps(previous), encoding="utf-8")
            runner.calls.clear()

            result = run_ocr(pdf, "build-visual-1", "book.pdf", raw, runner=runner)

            updated = json.loads(page_path.read_text(encoding="utf-8"))
            self.assertEqual(len(runner.calls), 1)
            self.assertEqual(result.processed, 1)
            self.assertEqual(updated["schema_version"], 2)

    def test_writes_per_page_json_and_flags_low_confidence_pages(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            pdf = root / "build-visual-1.pdf"
            make_pdf(pdf, pages=3, width=200.0, height=100.0)
            raw = root / "raw" / "build-visual-1"
            runner = FakeRunner({1: 0.9, 2: 0.6, 3: 0.9})

            summary = run_ocr(
                pdf,
                "build-visual-1",
                "Session Material/biglow-buidling-instrction-visual-1.pdf",
                raw,
                runner=runner,
                dpi=300,
            )

            self.assertEqual(summary.page_count, 3)
            self.assertEqual(summary.processed, 3)
            self.assertEqual(summary.skipped, 0)
            self.assertEqual(summary.flagged_pages, [2])
            self.assertEqual(summary.mean_confidence, 0.8)
            self.assertEqual(len(runner.calls), 1)
            self.assertEqual(
                [path.name for path in runner.calls[0]],
                ["page-1.png", "page-2.png", "page-3.png"],
            )
            self.assertEqual(
                sorted(path.name for path in raw.glob("page-*.json")),
                ["page-1.json", "page-2.json", "page-3.json"],
            )
            low = json.loads((raw / "page-2.json").read_text(encoding="utf-8"))
            self.assertTrue(low["low_confidence"])
            self.assertEqual(low["page"], 2)
            self.assertEqual(low["source_path"], summary.source_path)
            self.assertEqual(low["blocks"][0]["bbox"][:2], [0.0, 0.0])
            self.assertAlmostEqual(
                low["blocks"][0]["bbox"][2], 100 * low["width"] / low["width_px"], places=2
            )
            self.assertAlmostEqual(
                low["blocks"][0]["bbox"][3], 50 * low["height"] / low["height_px"], places=2
            )

            report = json.loads((raw / "ocr.json").read_text(encoding="utf-8"))
            self.assertEqual(report["doc_id"], "build-visual-1")
            self.assertEqual(report["page_count"], 3)
            self.assertEqual(report["flagged_pages"], [2])
            self.assertEqual(report["dpi"], 300)
            self.assertEqual(report["threshold"], 0.8)
            self.assertEqual(
                [page["page"] for page in report["pages"]],
                [1, 2, 3],
            )

    def test_missing_page_result_is_an_error(self) -> None:
        class PartialRunner:
            def __call__(
                self, image_paths: list[Path]
            ) -> dict[int, list[dict[str, object]]]:
                return {
                    1: [
                        {
                            "bbox": [0, 0, 1, 1],
                            "text": "Step 1",
                            "confidence": 0.9,
                            "type": "text",
                        }
                    ]
                }

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            pdf = root / "book.pdf"
            make_pdf(pdf, pages=3, width=200.0, height=100.0)
            with self.assertRaises(RuntimeError):
                run_ocr(
                    pdf,
                    "build-visual-1",
                    "book.pdf",
                    root / "raw",
                    runner=PartialRunner(),
                )

    def test_rerun_skips_pages_without_calling_the_runner(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            pdf = root / "build-visual-1.pdf"
            make_pdf(pdf, pages=3, width=200.0, height=100.0)
            raw = root / "raw" / "build-visual-1"
            runner = FakeRunner({1: 0.9, 2: 0.6, 3: 0.9})
            run_ocr(pdf, "build-visual-1", "book.pdf", raw, runner=runner)
            runner.calls.clear()

            second = run_ocr(pdf, "build-visual-1", "book.pdf", raw, runner=runner)

            self.assertEqual(runner.calls, [])
            self.assertEqual(second.processed, 0)
            self.assertEqual(second.skipped, 3)
            self.assertEqual(second.flagged_pages, [2])

            forced = run_ocr(
                pdf, "build-visual-1", "book.pdf", raw, runner=runner, force=True
            )

            self.assertEqual(len(runner.calls), 1)
            self.assertEqual(forced.processed, 3)
            self.assertEqual(forced.skipped, 0)


class DockerRunnerTests(unittest.TestCase):
    def test_mounts_input_and_output_and_reads_page_blocks(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            images = [root / "page-1.png", root / "page-2.png"]
            for image in images:
                image.write_bytes(b"png")

            commands: list[list[str]] = []

            def fake_run(command: list[str], output_dir: Path) -> None:
                commands.append(list(command))
                for page in (1, 2):
                    (output_dir / f"page-{page}.json").write_text(
                        json.dumps(
                            {
                                "blocks": [
                                    {
                                        "text": f"Step {page}",
                                        "bbox": [0, 0, 10, 10],
                                        "confidence": 0.9,
                                        "type": "text",
                                    }
                                ]
                            }
                        ),
                        encoding="utf-8",
                    )

            runner = DockerOcrRunner(command_runner=fake_run)
            blocks = runner(images)

        self.assertEqual(sorted(blocks), [1, 2])
        self.assertEqual(blocks[1][0]["text"], "Step 1")
        command = commands[0]
        self.assertEqual(command[:3], ["docker", "run", "--rm"])
        self.assertIn("bioglow-ocr:latest", command)
        self.assertIn(f"{root}:/input:ro", command)
        self.assertEqual(command[command.index("--pages") + 1], "1,2")
        self.assertTrue(any(arg.endswith(":/output") for arg in command))


SCANNED_SOURCE = "Session Material/biglow-buidling-instrction-visual-1.pdf"


class OcrCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)
        self.settings = settings_for(self.root)
        self.pdf = self.settings.source_dir / SCANNED_SOURCE
        self.pdf.parent.mkdir(parents=True, exist_ok=True)
        make_pdf(self.pdf, pages=2, width=200.0, height=100.0)
        (self.settings.data_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "files": [
                        {"path": SCANNED_SOURCE, "sha256": "x", "kind": "pdf_scanned"}
                    ]
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_render_only_processes_selected_scanned_doc(self) -> None:
        code = run_cli(
            ["--doc", "build-visual-1", "--render-only"], settings=self.settings
        )

        self.assertEqual(code, 0)
        raw = self.settings.data_dir / "raw" / "build-visual-1"
        self.assertTrue((raw / "page-1.png").is_file())
        self.assertTrue((raw / "page-2.png").is_file())
        self.assertFalse((raw / "ocr.json").exists())

    def test_cli_uses_injected_runner_and_writes_summary(self) -> None:
        code = run_cli(
            ["--doc", "build-visual-1"],
            settings=self.settings,
            runner=FakeRunner({1: 0.9, 2: 0.9}),
        )

        self.assertEqual(code, 0)
        raw = self.settings.data_dir / "raw" / "build-visual-1"
        report = json.loads((raw / "ocr.json").read_text(encoding="utf-8"))
        self.assertEqual(report["page_count"], 2)
        self.assertEqual(report["flagged_pages"], [])

    def test_unknown_doc_returns_2(self) -> None:
        self.assertEqual(
            run_cli(["--doc", "nope", "--render-only"], settings=self.settings),
            2,
        )


class ParsePaddleBlocksTests(unittest.TestCase):
    def test_preserves_word_level_spans_inside_layout_blocks(self) -> None:
        payload = {
            "res": {
                "parsing_res_list": [
                    {
                        "block_bbox": [0, 0, 100, 100],
                        "block_content": "1 1x",
                        "block_label": "image",
                    }
                ],
                "overall_ocr_res": {
                    "rec_texts": ["1", "1x"],
                    "rec_scores": [0.93, 0.8],
                    "rec_boxes": [[10, 60, 30, 85], [35, 10, 50, 18]],
                },
            }
        }

        blocks = parse_paddle_blocks(payload)

        self.assertEqual(
            blocks[0]["spans"],
            [
                {"text": "1", "bbox": [10.0, 60.0, 30.0, 85.0], "confidence": 0.93},
                {"text": "1x", "bbox": [35.0, 10.0, 50.0, 18.0], "confidence": 0.8},
            ],
        )

    def test_parses_real_layout_blocks_and_maps_confidence(self) -> None:
        payload = {
            "res": {
                "parsing_res_list": [
                    {
                        "block_bbox": [0, 0, 100, 50],
                        "block_content": "First",
                        "block_label": "text",
                        "block_order": 1,
                    },
                    {
                        "block_bbox": [0, 60, 100, 110],
                        "block_content": "Second",
                        "block_label": "paragraph_title",
                        "block_order": 0,
                    },
                ],
                "overall_ocr_res": {
                    "rec_texts": ["First", "Second"],
                    "rec_scores": [0.9, 0.5],
                    "rec_boxes": [[10, 10, 20, 20], [10, 70, 30, 80]],
                },
            }
        }

        blocks = parse_paddle_blocks(payload)

        # Sorted by block_order: the "Second" block comes first.
        self.assertEqual([block["text"] for block in blocks], ["Second", "First"])
        self.assertEqual(blocks[0]["type"], "paragraph_title")
        self.assertEqual(blocks[1]["type"], "text")
        self.assertEqual(blocks[1]["confidence"], 0.9)
        self.assertEqual(blocks[0]["confidence"], 0.5)

    def test_word_outside_a_block_does_not_affect_its_confidence(self) -> None:
        payload = {
            "res": {
                "parsing_res_list": [
                    {"block_bbox": [0, 0, 10, 10], "block_content": "", "block_label": "image"}
                ],
                "overall_ocr_res": {
                    "rec_texts": ["far"],
                    "rec_scores": [0.99],
                    "rec_boxes": [[500, 500, 510, 510]],
                },
            }
        }

        blocks = parse_paddle_blocks(payload)

        self.assertEqual(blocks[0]["confidence"], 0.0)

    def test_falls_back_to_flat_overall_ocr_result(self) -> None:
        payload = {
            "overall_ocr_res": {
                "rec_texts": ["A", "B"],
                "rec_scores": [0.9, 0.8],
                "rec_boxes": [[0, 0, 1, 1], [2, 2, 3, 3]],
            }
        }

        blocks = parse_paddle_blocks(payload)

        self.assertEqual([block["text"] for block in blocks], ["A", "B"])
        self.assertEqual([block["confidence"] for block in blocks], [0.9, 0.8])

    def test_accepts_a_paddle_result_object_with_json(self) -> None:
        class Result:
            def json(self) -> dict[str, object]:
                return {
                    "res": {
                        "parsing_res_list": [
                            {
                                "block_bbox": [0, 0, 1, 1],
                                "block_content": "Obj",
                                "block_label": "text",
                            }
                        ]
                    }
                }

        blocks = parse_paddle_blocks(Result())

        self.assertEqual(blocks[0]["text"], "Obj")


if __name__ == "__main__":
    unittest.main()
