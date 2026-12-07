from __future__ import annotations

import base64
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

import httpx  # noqa: E402
from PIL import Image  # noqa: E402

from bioglow.config import Settings  # noqa: E402
from bioglow.ingest.build_steps import (  # noqa: E402
    CAPTION_PROMPT,
    PLACEHOLDER_CAPTION,
    FallbackCaptioner,
    GeminiVisionCaptioner,
    OpenAIVisionCaptioner,
    StepRegion,
    build_captioner,
    build_record_chunks,
    build_step_chunks,
    crop_region,
    detect_steps,
    merge_text,
    repair_chunk_ids,
    run_cli,
    run_document,
)
from bioglow.ingest.step_records import (  # noqa: E402
    BUILD_RECORD_SCHEMA_VERSION,
    StepRecord,
)


def block(text: str, bbox: list[float], confidence: float = 0.9, type_: str = "text"):
    return {"text": text, "bbox": bbox, "confidence": confidence, "type": type_}


def page_fixture(blocks: list[dict]) -> dict:
    return {
        "doc_id": "build-visual-1",
        "source_path": "Session Material/biglow-buidling-instrction-visual-1.pdf",
        "page": 23,
        "width": 200.0,
        "height": 100.0,
        "width_px": 1000,
        "height_px": 500,
        "dpi": 300,
        "blocks": blocks,
        "text": "\n".join(b["text"] for b in blocks if b["text"].strip()),
        "mean_confidence": 0.9,
        "low_confidence": False,
        "flags": [],
    }


class DetectStepsTests(unittest.TestCase):
    def test_large_word_level_numbers_split_multi_step_image_panels(self) -> None:
        page = page_fixture(
            [
                {
                    **block("1X 1 2X 2 4", [0.0, 0.0, 100.0, 100.0], type_="image"),
                    "spans": [
                        {"text": "1X", "bbox": [10.0, 10.0, 20.0, 14.0], "confidence": 0.9},
                        {"text": "1", "bbox": [10.0, 20.0, 30.0, 40.0], "confidence": 0.95},
                        {"text": "2X", "bbox": [10.0, 55.0, 20.0, 59.0], "confidence": 0.9},
                        {"text": "2", "bbox": [10.0, 65.0, 30.0, 85.0], "confidence": 0.95},
                        {"text": "4", "bbox": [5.0, 85.0, 10.0, 95.0], "confidence": 0.99},
                    ],
                },
                {
                    **block("3X 3 4X 4", [100.0, 0.0, 200.0, 100.0], type_="image"),
                    "spans": [
                        {"text": "3X", "bbox": [110.0, 10.0, 120.0, 14.0], "confidence": 0.9},
                        {"text": "3", "bbox": [110.0, 20.0, 130.0, 40.0], "confidence": 0.95},
                        {"text": "4X", "bbox": [110.0, 55.0, 120.0, 59.0], "confidence": 0.9},
                        {"text": "4", "bbox": [110.0, 65.0, 130.0, 85.0], "confidence": 0.95},
                    ],
                },
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [1, 2, 3, 4])
        self.assertEqual(
            [region.bbox for region in regions],
            [
                [0.0, 0.0, 100.0, 52.5],
                [0.0, 52.5, 100.0, 100.0],
                [100.0, 0.0, 200.0, 52.5],
                [100.0, 52.5, 200.0, 100.0],
            ],
        )
        self.assertIn("1X", regions[0].ocr_text)
        self.assertNotIn("2X", regions[0].ocr_text)
        self.assertIn("2X", regions[1].ocr_text)

    def test_large_diagram_step_span_overrides_layout_page_number(self) -> None:
        page = {
            **page_fixture([]),
            "width": 623.1,
            "height": 566.4,
            "blocks": [
                {
                    **block("1X 1", [45.0, 46.0, 504.0, 429.0], type_="image"),
                    "spans": [
                        {"text": "1X", "bbox": [80.0, 60.0, 90.0, 68.0], "confidence": 0.9},
                        {"text": "1", "bbox": [48.0, 200.0, 62.0, 225.0], "confidence": 0.99},
                    ],
                },
                block("3", [567.0, 508.0, 573.0, 516.0], type_="number"),
            ],
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [1])

    def test_circled_word_span_in_an_image_block_is_a_step_marker(self) -> None:
        page = {
            **page_fixture([]),
            "width": 200.0,
            "height": 100.0,
            "blocks": [
                {
                    **block("1X ①", [10.0, 20.0, 30.0, 40.0], type_="image"),
                    "spans": [
                        {"text": "①", "bbox": [10.0, 20.0, 30.0, 40.0], "confidence": 0.99}
                    ],
                },
                block("Place the axle", [40.0, 20.0, 160.0, 40.0], type_="image"),
            ],
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [1])

    def test_single_large_image_numeral_without_step_sequence_stays_page_level(self) -> None:
        page = page_fixture(
            [
                {
                    **block("Cover 1", [0.0, 0.0, 200.0, 100.0], type_="image"),
                    "spans": [
                        {"text": "1", "bbox": [180.0, 80.0, 195.0, 98.0], "confidence": 0.99}
                    ],
                }
            ]
        )

        regions = detect_steps(page)

        self.assertEqual(len(regions), 1)
        self.assertIsNone(regions[0].step)

    def test_real_two_panel_page_splits_steps_6_and_7_and_ignores_page_number(self) -> None:
        page = {
            **page_fixture([]),
            "width": 623.104,
            "height": 566.411,
            "blocks": [
                {
                    "type": "image",
                    "text": "1X 1X 6 7 40",
                    "bbox": [45.35, 46.54, 548.96, 519.63],
                    "spans": [
                        {"text": "1X", "bbox": [67.8, 93.1, 77.3, 101.5], "confidence": 0.75},
                        {"text": "6", "bbox": [48.0, 115.9, 66.2, 139.8], "confidence": 0.99},
                        {"text": "7", "bbox": [313.4, 109.3, 331.6, 132.8], "confidence": 0.99},
                        {"text": "40", "bbox": [47.8, 506.7, 63.4, 518.2], "confidence": 0.99},
                    ],
                }
            ],
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [6, 7])
        self.assertLess(regions[0].bbox[2], regions[1].bbox[2])
        self.assertTrue(all(region.step != 40 for region in regions))

    def test_plain_integer_near_margin_is_not_a_step(self) -> None:
        # Part-list pages print part counts as bare integers ("2", "3") near the
        # top-left; they are indistinguishable from step numbers by position, so
        # only Paddle's "number" classification counts.
        page = page_fixture(
            [
                block("2", [5.0, 5.0, 20.0, 20.0]),
                block("Place the axle", [30.0, 5.0, 150.0, 25.0]),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([r.step for r in regions], [None])

    def test_plain_integer_away_from_margin_is_not_a_step(self) -> None:
        page = page_fixture(
            [
                block("Use 4 bricks in total", [60.0, 40.0, 180.0, 60.0]),
                block("Connect them firmly", [60.0, 65.0, 180.0, 80.0]),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([r.step for r in regions], [None])
        self.assertIn("Use 4 bricks", regions[0].ocr_text)

    def test_circled_number_is_detected_without_margin(self) -> None:
        page = page_fixture(
            [
                block("\u2460", [90.0, 40.0, 110.0, 60.0], type_="number"),
                block("Snap the bricks", [120.0, 40.0, 190.0, 60.0]),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([r.step for r in regions], [1])
        self.assertIn("Snap the bricks", regions[0].ocr_text)

    def test_book_and_bag_markers_are_captured(self) -> None:
        page = page_fixture(
            [
                block("Book 1 Bag 2", [5.0, 5.0, 80.0, 20.0]),
                block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Start building", [30.0, 30.0, 150.0, 50.0]),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual(regions[0].book, 1)
        self.assertEqual(regions[0].bag, 2)
        self.assertEqual(regions[0].step, 1)

    def test_page_without_steps_emits_one_null_step_region(self) -> None:
        page = page_fixture(
            [
                block("A cover page", [40.0, 40.0, 160.0, 60.0]),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual(len(regions), 1)
        self.assertIsNone(regions[0].step)
        self.assertEqual(regions[0].bbox, [40.0, 40.0, 160.0, 60.0])

    def test_number_type_block_in_lower_corner_is_treated_as_page_number(self) -> None:
        page = page_fixture(
            [
                block("Place the axle", [30.0, 5.0, 150.0, 25.0]),
                block("5", [170.0, 90.0, 190.0, 96.0], type_="number"),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([r.step for r in regions], [None])

    def test_figure_title_number_is_a_step(self) -> None:
        page = page_fixture(
            [
                block("Place the axle", [30.0, 5.0, 150.0, 25.0]),
                block("5", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("46", [180.0, 90.0, 195.0, 96.0], type_="number"),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [5])
        self.assertLess(regions[0].bbox[3], 90.0)

    def test_paragraph_title_number_is_a_step(self) -> None:
        page = {
            **page_fixture(
                [
                    block("19", [47.5, 139.0, 74.0, 161.0], type_="paragraph_title"),
                    block("Assembly image", [20.0, 200.0, 190.0, 400.0], type_="image"),
                ]
            ),
            "width": 612.0,
            "height": 792.0,
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [19])

    def test_standalone_top_left_text_number_is_a_step(self) -> None:
        page = {
            **page_fixture(
                [
                    block("2", [48.0, 121.0, 65.0, 144.0], type_="text"),
                    block("Assembly image", [20.0, 200.0, 190.0, 400.0], type_="image"),
                ]
            ),
            "width": 612.0,
            "height": 792.0,
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [2])

    def test_image_marker_detection_recovers_a_missed_step_numeral(self) -> None:
        page_path = REPO_ROOT / "data/raw/build-visual-1/page-20.json"
        image_path = REPO_ROOT / "data/raw/build-visual-1/page-20.png"
        if not page_path.is_file() or not image_path.is_file():
            self.skipTest("local visual page fixture is unavailable")
        page = json.loads(page_path.read_text(encoding="utf-8"))
        page["image_path"] = str(image_path)

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [18])
        self.assertIn("688", regions[0].ocr_text)

    def test_image_marker_detection_recovers_both_left_steps_on_a_two_panel_page(self) -> None:
        page_path = REPO_ROOT / "data/raw/build-visual-2/page-5.json"
        image_path = REPO_ROOT / "data/raw/build-visual-2/page-5.png"
        if not page_path.is_file() or not image_path.is_file():
            self.skipTest("local visual page fixture is unavailable")
        page = json.loads(page_path.read_text(encoding="utf-8"))
        page["image_path"] = str(image_path)

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [5, 6, 7, 8])

    def test_image_marker_detection_preserves_multi_digit_step_numbers(self) -> None:
        fixtures = [
            ("build-visual-1", 12, [10]),
            ("build-visual-1", 29, [26]),
            ("build-visual-2", 34, [19]),
        ]
        for doc_id, page_number, expected in fixtures:
            page_path = REPO_ROOT / f"data/raw/{doc_id}/page-{page_number}.json"
            image_path = REPO_ROOT / f"data/raw/{doc_id}/page-{page_number}.png"
            if not page_path.is_file() or not image_path.is_file():
                self.skipTest("local visual page fixture is unavailable")
            with self.subTest(doc_id=doc_id, page=page_number):
                page = json.loads(page_path.read_text(encoding="utf-8"))
                page["image_path"] = str(image_path)

                regions = detect_steps(page)

                self.assertEqual([region.step for region in regions], expected)

    def test_small_inset_numbers_are_not_promoted_to_top_level_steps(self) -> None:
        page = {
            **page_fixture([]),
            "width": 612.0,
            "height": 792.0,
            "blocks": [
                {
                    **block("5 1 2", [65.0, 46.0, 576.0, 520.0], type_="image"),
                    "spans": [
                        {
                            "text": "5",
                            "bbox": [334.0, 109.0, 352.0, 134.0],
                            "confidence": 0.999,
                        },
                        {
                            "text": "1",
                            "bbox": [347.0, 164.0, 357.0, 179.0],
                            "confidence": 0.999,
                        },
                        {
                            "text": "2",
                            "bbox": [471.0, 164.0, 482.0, 179.0],
                            "confidence": 0.999,
                        },
                    ],
                }
            ],
        }

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [5])

    def test_figure_title_step_suppresses_nested_diagram_substep_numbers(self) -> None:
        page = page_fixture(
            [
                block("8", [5.0, 30.0, 20.0, 50.0], type_="figure_title"),
                {
                    **block("1 2 3", [30.0, 10.0, 190.0, 80.0], type_="image"),
                    "spans": [
                        {"text": "1", "bbox": [40.0, 20.0, 50.0, 30.0], "confidence": 0.99},
                        {"text": "2", "bbox": [90.0, 20.0, 100.0, 30.0], "confidence": 0.99},
                        {"text": "3", "bbox": [140.0, 20.0, 150.0, 30.0], "confidence": 0.99},
                    ],
                },
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([region.step for region in regions], [8])

    def test_number_type_block_in_footer_is_not_a_step(self) -> None:
        page = page_fixture(
            [
                block("A diagram", [30.0, 30.0, 150.0, 70.0]),
                block("46", [130.0, 98.0, 140.0, 100.0], type_="number"),
            ]
        )

        regions = detect_steps(page)

        self.assertEqual([r.step for r in regions], [None])


class CropRegionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)
        self.png = self.root / "page-23.png"
        Image.new("RGB", (1000, 500), "white").save(self.png)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_scales_points_to_pixels_and_crops(self) -> None:
        page = page_fixture([])
        region = StepRegion(step=1, bbox=[5.0, 5.0, 20.0, 20.0], ocr_text="1", book=None, bag=None)

        out = crop_region(self.png, page, region, self.root / "page-23-step-01.png", padding=0)

        self.assertTrue(out.is_file())
        with Image.open(out) as image:
            self.assertEqual(image.size, (75, 75))

    def test_padding_is_clamped_to_the_page_edges(self) -> None:
        page = page_fixture([])
        region = StepRegion(
            step=2, bbox=[190.0, 90.0, 200.0, 100.0], ocr_text="2", book=None, bag=None
        )

        out = crop_region(self.png, page, region, self.root / "page-23-step-02.png", padding=20)

        with Image.open(out) as image:
            self.assertEqual(image.size, (70, 70))


class CaptionerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)
        self.png = self.root / "crop.png"
        self.png.write_bytes(b"fakepng")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_prompt_tells_the_model_not_to_invent(self) -> None:
        self.assertIn("Do not invent", CAPTION_PROMPT)

    def test_openai_captioner_sends_prompt_and_image_and_returns_text(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            payload = json.loads(request.content)
            content = payload["messages"][0]["content"]
            self.assertTrue(any(item.get("type") == "text" for item in content))
            self.assertTrue(any(item.get("type") == "image_url" for item in content))
            image_url = next(
                item["image_url"]["url"] for item in content if item.get("type") == "image_url"
            )
            self.assertTrue(image_url.startswith("data:image/png;base64,"))
            self.assertEqual(payload["temperature"], 0)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "A blue axle."}}]},
            )

        captioner = OpenAIVisionCaptioner(
            api_key="sk-test", model="gpt-4o-mini", transport=httpx.MockTransport(handler)
        )

        self.assertEqual(captioner.caption(self.png), "A blue axle.")

    def test_gemini_captioner_sends_inline_image_and_returns_text(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertIn(":generateContent", str(request.url))
            self.assertIn("key=test", str(request.url))
            payload = json.loads(request.content)
            parts = payload["contents"][0]["parts"]
            self.assertTrue(any("text" in part for part in parts))
            self.assertTrue(any("inline_data" in part for part in parts))
            inline = next(part["inline_data"] for part in parts if "inline_data" in part)
            self.assertEqual(inline["mime_type"], "image/png")
            self.assertEqual(inline["data"], base64.b64encode(b"fakepng").decode())
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Two wheels."}]}}]},
            )

        captioner = GeminiVisionCaptioner(
            api_key="test", model="gemini-2.0-flash", transport=httpx.MockTransport(handler)
        )

        self.assertEqual(captioner.caption(self.png), "Two wheels.")

    def test_fallback_captioner_tries_the_next_provider_on_failure(self) -> None:
        class Boom:
            def caption(self, image_path: Path) -> str:
                raise RuntimeError("boom")

        class Good:
            def caption(self, image_path: Path) -> str:
                return "A brick."

        self.assertEqual(FallbackCaptioner([Boom(), Good()]).caption(self.png), "A brick.")

    def test_fallback_captioner_stops_at_the_first_success(self) -> None:
        class Good:
            def __init__(self) -> None:
                self.calls = 0

            def caption(self, image_path: Path) -> str:
                self.calls += 1
                return "First."

        class Never:
            def caption(self, image_path: Path) -> str:
                raise AssertionError("must not be called")

        first = Good()
        self.assertEqual(FallbackCaptioner([first, Never()]).caption(self.png), "First.")
        self.assertEqual(first.calls, 1)

    def test_build_captioner_composes_by_provider(self) -> None:
        openai_only = replace(
            Settings.from_env(),
            llm_provider="openai",
            openai_api_key="sk",
            gemini_api_key=None,
        )
        self.assertIsInstance(build_captioner(openai_only), OpenAIVisionCaptioner)

        both = replace(
            Settings.from_env(),
            llm_provider="openai",
            openai_api_key="sk",
            gemini_api_key="g",
        )
        wrapped = build_captioner(both)
        self.assertIsInstance(wrapped, FallbackCaptioner)

        gemini_only = replace(
            Settings.from_env(),
            llm_provider="gemini",
            openai_api_key=None,
            gemini_api_key="g",
        )
        self.assertIsInstance(build_captioner(gemini_only), GeminiVisionCaptioner)


class MergeAndChunkTests(unittest.TestCase):
    def test_merge_text_labels_ocr_and_vision(self) -> None:
        text = merge_text("1\nPlace the axle", "A blue axle goes on the red beam.")

        self.assertIn("[OCR]", text)
        self.assertIn("[VISION]", text)
        self.assertIn("Place the axle", text)
        self.assertIn("A blue axle", text)
        self.assertLess(text.index("[OCR]"), text.index("[VISION]"))

    def test_merge_text_without_ocr_keeps_only_vision(self) -> None:
        text = merge_text("", "Two wheels.")

        self.assertNotIn("[OCR]", text)
        self.assertIn("[VISION]", text)

    def test_build_step_chunks_emit_step_metadata_and_ids(self) -> None:
        page = page_fixture(
            [
                block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Place the axle", [30.0, 5.0, 150.0, 25.0]),
                block("2", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Attach the wheel", [30.0, 40.0, 150.0, 60.0]),
            ]
        )
        regions = detect_steps(page)

        chunks = build_step_chunks(
            page,
            regions,
            captions=["A blue axle.", "A yellow wheel."],
            crop_paths=[
                "data/media/build/build-visual-1/page-23-step-01.png",
                "data/media/build/build-visual-1/page-23-step-02.png",
            ],
            source_path="Session Material/biglow-buidling-instrction-visual-1.pdf",
            sha256="abc123",
        )

        self.assertEqual([c["step"] for c in chunks], [1, 2])
        self.assertEqual(chunks[0]["chunk_id"], "build-visual-1#p023-step01")
        self.assertEqual(chunks[1]["chunk_id"], "build-visual-1#p023-step02")
        for chunk in chunks:
            self.assertEqual(chunk["doc_type"], "pdf_scanned")
            self.assertEqual(chunk["page"], 23)
            self.assertEqual(chunk["doc_id"], "build-visual-1")
            self.assertIsNotNone(chunk["bbox"])
            self.assertTrue(chunk["crop_path"])
            self.assertIn("[OCR]", chunk["text"])
            self.assertIn("[VISION]", chunk["text"])

    def test_build_step_chunks_emit_page_level_record_when_step_is_none(self) -> None:
        page = page_fixture([block("A cover page", [40.0, 40.0, 160.0, 60.0])])
        regions = detect_steps(page)

        chunks = build_step_chunks(
            page,
            regions,
            captions=["A cover."],
            crop_paths=["data/media/build/build-visual-1/page-23.png"],
            source_path="Session Material/biglow-buidling-instrction-visual-1.pdf",
            sha256="abc123",
        )

        self.assertEqual(len(chunks), 1)
        self.assertIsNone(chunks[0]["step"])
        self.assertEqual(chunks[0]["chunk_id"], "build-visual-1#p023")
        self.assertEqual(chunks[0]["crop_path"], "data/media/build/build-visual-1/page-23.png")

    def test_build_step_chunks_disambiguate_duplicate_steps(self) -> None:
        page = page_fixture([])
        regions = [
            StepRegion(step=5, bbox=[0, 0, 10, 10], ocr_text="first", book=2, bag=1),
            StepRegion(step=5, bbox=[10, 10, 20, 20], ocr_text="second", book=2, bag=1),
        ]

        chunks = build_step_chunks(
            page,
            regions,
            captions=["First.", "Second."],
            crop_paths=["one.png", "two.png"],
            source_path="Session Material/biglow-buidling-instrction-visual-2.pdf",
            sha256="abc123",
        )

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            ["build-visual-1#p023-step05", "build-visual-1#p023-step05#c02"],
        )

    def test_build_record_chunks_disambiguate_duplicate_record_ids(self) -> None:
        records = [
            StepRecord(
                doc_id="build-text-2",
                source_path="Session Material/text.pdf",
                source_hash="abc123",
                page=10,
                step=8,
                substep="2.1",
                sub_build="Amphibious Creature",
                ocr_text="first",
            ),
            StepRecord(
                doc_id="build-text-2",
                source_path="Session Material/text.pdf",
                source_hash="abc123",
                page=10,
                step=8,
                substep="2.1",
                sub_build="Amphibious Creature",
                ocr_text="second",
            ),
        ]

        chunks = build_record_chunks(records, doc_type="pdf")

        self.assertEqual(
            [chunk["chunk_id"] for chunk in chunks],
            [
                "build-text-2#p010-step08.2.1-amphibious-creature",
                "build-text-2#p010-step08.2.1-amphibious-creature#c02",
            ],
        )

    def test_build_record_chunks_falls_back_to_title_for_empty_text(self) -> None:
        record = StepRecord(
            doc_id="build-visual-2",
            source_path="Session Material/visual.pdf",
            source_hash="abc123",
            page=63,
            step=None,
            substep=None,
            ocr_text="",
        )

        chunks = build_record_chunks([record], doc_type="pdf_scanned")

        self.assertEqual(chunks[0]["chunk_id"], "build-visual-2#p063")
        self.assertEqual(chunks[0]["text"], "Page 63")

    def test_repair_chunk_ids_rewrites_collisions_across_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            chunks_dir = Path(temp_dir)
            (chunks_dir / "a.jsonl").write_text(
                json.dumps({"chunk_id": "doc#p001-step01"}) + "\n",
                encoding="utf-8",
            )
            (chunks_dir / "b.jsonl").write_text(
                json.dumps({"chunk_id": "doc#p001-step01"}) + "\n",
                encoding="utf-8",
            )

            changed = repair_chunk_ids(chunks_dir)

            self.assertEqual(changed, 1)
            first = json.loads(
                (chunks_dir / "a.jsonl").read_text(encoding="utf-8")
            )
            second = json.loads(
                (chunks_dir / "b.jsonl").read_text(encoding="utf-8")
            )
            self.assertEqual(first["chunk_id"], "doc#p001-step01")
            self.assertEqual(second["chunk_id"], "doc#p001-step01#c02")

    def test_placeholder_caption_is_available_for_failed_captioning(self) -> None:
        self.assertTrue(PLACEHOLDER_CAPTION)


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


class RunDocumentTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)
        self.settings = settings_for(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_page(
        self,
        doc: str,
        number: int,
        blocks: list[dict],
        *,
        low: bool = False,
        schema_version: int = 2,
    ) -> None:
        raw = self.settings.data_dir / "raw" / doc
        raw.mkdir(parents=True, exist_ok=True)
        page = {
            "schema_version": schema_version,
            "doc_id": doc,
            "source_path": "Session Material/book.pdf",
            "page": number,
            "width": 200.0,
            "height": 100.0,
            "width_px": 1000,
            "height_px": 500,
            "dpi": 300,
            "blocks": blocks,
            "text": "\n".join(b["text"] for b in blocks),
            "mean_confidence": 0.7 if low else 0.9,
            "low_confidence": low,
            "flags": ["low_confidence"] if low else [],
        }
        (raw / f"page-{number}.json").write_text(json.dumps(page), encoding="utf-8")
        Image.new("RGB", (1000, 500), "white").save(raw / f"page-{number}.png")

    def test_run_document_writes_chunks_and_media_assets(self) -> None:
        self._write_page(
            "build-visual-1",
            1,
            [
                block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Place the axle", [30.0, 5.0, 150.0, 25.0]),
                block("2", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Attach the wheel", [30.0, 40.0, 150.0, 60.0]),
            ],
        )
        self._write_page("build-visual-1", 2, [block("A cover page", [40.0, 40.0, 160.0, 60.0])])

        summary = run_document(
            "build-visual-1",
            raw_dir=self.settings.data_dir / "raw",
            media_dir=self.settings.media_dir,
            chunks_dir=self.settings.data_dir / "chunks",
            root=self.root,
            source_path="Session Material/book.pdf",
            sha256="abc123",
        )

        self.assertEqual(summary.pages, 2)
        self.assertEqual(summary.records, 3)
        self.assertEqual(summary.steps, 2)
        self.assertEqual(summary.unresolved_records, 3)
        self.assertEqual(summary.flagged_pages, [])

        chunks_file = self.settings.data_dir / "chunks" / "build-visual-1.jsonl"
        self.assertTrue(chunks_file.is_file())
        lines = [json.loads(line) for line in chunks_file.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(
            sorted(c["chunk_id"] for c in lines),
            ["build-visual-1#p001-step01", "build-visual-1#p001-step02", "build-visual-1#p002"],
        )
        self.assertTrue(all("[VISION]" not in chunk["text"] for chunk in lines))
        self.assertTrue(all("Source:" in chunk["text"] for chunk in lines))
        steps = json.loads(
            (self.settings.data_dir / "raw" / "build-visual-1" / "steps.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(len(steps), 3)
        self.assertEqual(
            {step["record_id"] for step in steps},
            {chunk["chunk_id"] for chunk in lines},
        )

        build = self.settings.media_dir / "build" / "build-visual-1"
        self.assertTrue((build / "page-1.png").is_file())
        self.assertTrue((build / "page-1-step-01.png").is_file())
        self.assertTrue((build / "page-1-step-02.png").is_file())
        self.assertTrue((build / "page-2.png").is_file())

    def test_run_document_writes_typed_records_without_a_vision_captioner(self) -> None:
        self._write_page(
            "build-visual-1",
            3,
            [
                block("8 1X 1", [65.0, 46.0, 150.0, 80.0], type_="image"),
                block("3", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
            ],
        )

        summary = run_document(
            "build-visual-1",
            raw_dir=self.settings.data_dir / "raw",
            media_dir=self.settings.media_dir,
            chunks_dir=self.settings.data_dir / "chunks",
            root=self.root,
            source_path="Session Material/build-visual-1.pdf",
            sha256="visual-sha",
        )

        self.assertEqual(summary.records, 1)
        steps_path = self.settings.data_dir / "raw" / "build-visual-1" / "steps.json"
        records = json.loads(steps_path.read_text(encoding="utf-8"))
        self.assertEqual(records[0]["record_id"], "build-visual-1#p003-step03")
        self.assertEqual(records[0]["schema_version"], BUILD_RECORD_SCHEMA_VERSION)
        self.assertEqual(records[0]["source_hash"], "visual-sha")
        self.assertEqual(records[0]["page"], 3)
        self.assertEqual(records[0]["step"], 3)
        self.assertTrue(records[0]["bbox"])
        self.assertTrue(records[0]["crop_path"])
        self.assertEqual(records[0]["parts"], [])
        self.assertTrue(any(note["field"] == "facts" for note in records[0]["review"]))

        chunks_path = self.settings.data_dir / "chunks" / "build-visual-1.jsonl"
        chunk = json.loads(chunks_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(chunk["chunk_id"], records[0]["record_id"])
        self.assertEqual(chunk["build_schema_version"], BUILD_RECORD_SCHEMA_VERSION)
        self.assertIn("8 1X 1", chunk["text"])
        self.assertNotIn("[VISION]", chunk["text"])

    def test_run_document_rejects_ocr_pages_without_word_span_schema(self) -> None:
        self._write_page(
            "build-visual-1",
            1,
            [block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title")],
            schema_version=1,
        )

        with self.assertRaisesRegex(ValueError, "OCR page schema v2"):
            run_document(
                "build-visual-1",
                raw_dir=self.settings.data_dir / "raw",
                media_dir=self.settings.media_dir,
                chunks_dir=self.settings.data_dir / "chunks",
                root=self.root,
                source_path="Session Material/build-visual-1.pdf",
                sha256="visual-sha",
            )

    def test_run_document_flags_low_confidence_without_captioning(self) -> None:
        self._write_page(
            "build-visual-1",
            1,
            [
                block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title"),
                block("Step one", [30.0, 5.0, 150.0, 25.0]),
            ],
            low=True,
        )

        summary = run_document(
            "build-visual-1",
            raw_dir=self.settings.data_dir / "raw",
            media_dir=self.settings.media_dir,
            chunks_dir=self.settings.data_dir / "chunks",
            root=self.root,
            source_path="Session Material/book.pdf",
            sha256="abc123",
        )

        self.assertEqual(summary.unresolved_records, 1)
        self.assertEqual(summary.flagged_pages, [1])
        chunks_file = self.settings.data_dir / "chunks" / "build-visual-1.jsonl"
        chunk = json.loads(chunks_file.read_text(encoding="utf-8").splitlines()[0])
        self.assertNotIn("[VISION]", chunk["text"])
        step = json.loads(
            (self.settings.data_dir / "raw" / "build-visual-1" / "steps.json").read_text(
                encoding="utf-8"
            )
        )[0]
        self.assertTrue(any(note["field"] == "ocr" for note in step["review"]))

    def test_run_cli_does_not_require_a_vision_key(self) -> None:
        self._write_page(
            "build-visual-1",
            1,
            [block("1", [5.0, 70.0, 20.0, 85.0], type_="figure_title")],
            low=True,
        )
        (self.settings.data_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "files": [
                        {
                            "path": "Session Material/biglow-buidling-instrction-visual-1.pdf",
                            "sha256": "x",
                            "kind": "pdf_scanned",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

        output = io.StringIO()
        with redirect_stdout(output):
            code = run_cli(["--doc", "build-visual-1"], settings=self.settings)

        self.assertEqual(code, 0)
        self.assertTrue((self.settings.data_dir / "chunks" / "build-visual-1.jsonl").is_file())
        self.assertIn("pages needing review: 1", output.getvalue())

    def test_run_cli_writes_text_instruction_records_without_vision(self) -> None:
        raw = self.settings.data_dir / "raw" / "build-text-1"
        raw.mkdir(parents=True, exist_ok=True)
        source_path = "Session Material/biglow-buidling-instrction-Text-1.pdf"
        (raw / "pages.json").write_text(
            json.dumps(
                {
                    "doc_id": "build-text-1",
                    "source_path": source_path,
                    "page_count": 1,
                    "pages": [
                        {
                            "page": 2,
                            "blocks": [
                                {
                                    "text": "2. Place a red 2x2 brick on the previous piece.",
                                    "bbox": [20.0, 30.0, 200.0, 45.0],
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        (self.settings.data_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "files": [
                        {
                            "path": source_path,
                            "sha256": "text-sha",
                            "kind": "pdf",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

        code = run_cli(["--doc", "build-text-1"], settings=self.settings)

        self.assertEqual(code, 0)
        steps = json.loads((raw / "steps.json").read_text(encoding="utf-8"))
        self.assertEqual(steps[0]["doc_id"], "build-text-1")
        self.assertEqual(steps[0]["source_hash"], "text-sha")
        self.assertEqual(steps[0]["parts"][0]["concept_id"], "part:brick")
        self.assertEqual(steps[0]["parts"][0]["evidence"]["page"], 2)
        chunks = (
            self.settings.data_dir / "chunks" / "build-text-1.jsonl"
        ).read_text(encoding="utf-8")
        self.assertIn("Parts:", chunks)
        self.assertNotIn("[VISION]", chunks)

    def test_run_cli_all_sources_writes_records_without_a_vision_provider(self) -> None:
        text1_source = "Session Material/biglow-buidling-instrction-Text-1.pdf"
        text2_source = "Session Material/bioglow-building-instrction-Text-2.pdf"
        visual_source = "Session Material/biglow-buidling-instrction-visual-1.pdf"
        text_inputs = (
            (
                "build-text-1",
                text1_source,
                ["2. Place a red 2x2 brick on the previous piece."],
            ),
            (
                "build-text-2",
                text2_source,
                [
                    "Building Instructions:",
                    "Sub-Build: Creature A",
                    "1. Place a red 2x2 brick.",
                ],
            ),
        )
        for doc_id, source_path, lines in text_inputs:
            text_raw = self.settings.data_dir / "raw" / doc_id
            text_raw.mkdir(parents=True, exist_ok=True)
            (text_raw / "pages.json").write_text(
                json.dumps(
                    {
                        "doc_id": doc_id,
                        "source_path": source_path,
                        "page_count": 1,
                        "pages": [
                            {
                                "page": 2,
                                "blocks": [
                                    {
                                        "text": "\n".join(lines),
                                        "bbox": [20.0, 30.0, 200.0, 45.0],
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
        self._write_page(
            "build-visual-1",
            1,
            [
                block("Step 1", [5.0, 70.0, 40.0, 85.0], type_="figure_title"),
                block("1X", [30.0, 10.0, 40.0, 15.0], type_="image"),
            ],
        )
        (self.settings.data_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "files": [
                        {"path": text1_source, "sha256": "text-1-sha", "kind": "pdf"},
                        {"path": text2_source, "sha256": "text-2-sha", "kind": "pdf"},
                        {
                            "path": visual_source,
                            "sha256": "visual-sha",
                            "kind": "pdf_scanned",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )

        code = run_cli(["--all"], settings=self.settings)

        self.assertEqual(code, 0)
        for doc_id in ("build-text-1", "build-text-2", "build-visual-1"):
            steps = json.loads(
                (self.settings.data_dir / "raw" / doc_id / "steps.json").read_text(
                    encoding="utf-8"
                )
            )
            chunks = (
                self.settings.data_dir / "chunks" / f"{doc_id}.jsonl"
            ).read_text(encoding="utf-8")
            self.assertTrue(steps)
            self.assertNotIn("[VISION]", chunks)
        text2_steps = json.loads(
            (
                self.settings.data_dir / "raw" / "build-text-2" / "steps.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(text2_steps[0]["sub_build"], "Creature A")
        self.assertEqual(text2_steps[0]["book"], 2)


class BuildRecordChunkTests(unittest.TestCase):
    def test_chunks_include_sub_build_and_schema_without_caption(self) -> None:
        record = StepRecord(
            doc_id="build-text-2",
            source_path="Session Material/build-text-2.pdf",
            source_hash="sha",
            page=14,
            step=13,
            substep=None,
            sub_build="Lift Research Device",
            book=2,
            bag=7,
            group=18,
            ocr_text="Place a tan 20 tooth gear.",
        )

        chunks = build_record_chunks([record], doc_type="pdf")

        self.assertEqual(len(chunks), 1)
        self.assertIn("Lift Research Device", chunks[0]["title"])
        self.assertIn("Lift Research Device", chunks[0]["text"])
        self.assertEqual(
            chunks[0]["build_schema_version"], BUILD_RECORD_SCHEMA_VERSION
        )
        self.assertNotIn("caption", chunks[0])


if __name__ == "__main__":
    unittest.main()
