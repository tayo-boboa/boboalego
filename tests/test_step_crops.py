from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from PIL import Image, ImageDraw  # noqa: E402

from bioglow.step_crops import (  # noqa: E402
    content_box,
    split_page,
    split_page_with_boxes,
    strip_corner_marks,
    strip_header_banner,
)

WHITE = (255, 255, 255)
INK = (30, 30, 30)


def blank(width: int = 400, height: int = 300) -> Image.Image:
    return Image.new("RGB", (width, height), WHITE)


def box(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], fill=INK) -> None:
    draw.rectangle(xy, fill=fill)


def bars(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    *,
    width: int = 90,
    count: int = 2,
    height: int = 30,
    gap: int = 24,
) -> None:
    """Draw a small stack of solid bars, like a diagram plus caption block."""
    for index in range(count):
        top = y + index * (height + gap)
        box(draw, (x, top, x + width, top + height))


class CornerMarkTests(unittest.TestCase):
    def test_small_page_number_is_erased(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        box(draw, (370, 262, 379, 273))
        cleaned = strip_corner_marks(image)
        self.assertEqual(cleaned.getpixel((374, 267)), WHITE)

    def test_large_model_part_in_corner_is_kept(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        box(draw, (330, 250, 390, 290))
        cleaned = strip_corner_marks(image)
        self.assertEqual(cleaned.getpixel((360, 270)), INK)


class HeaderBannerTests(unittest.TestCase):
    def test_solid_top_banner_is_erased(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        box(draw, (0, 0, 399, 29), fill=(0, 150, 150))
        box(draw, (100, 100, 300, 200))
        cleaned = strip_header_banner(image)
        self.assertEqual(cleaned.getpixel((10, 10)), WHITE)
        self.assertEqual(cleaned.getpixel((200, 150)), INK)

    def test_narrow_top_strip_is_kept(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        box(draw, (100, 0, 120, 29))
        cleaned = strip_header_banner(image)
        self.assertEqual(cleaned.getpixel((110, 10)), INK)


class ContentBoxTests(unittest.TestCase):
    def test_box_wraps_ink_and_ignores_footer(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        box(draw, (100, 80, 300, 200))
        box(draw, (190, 290, 199, 299))
        x0, y0, x1, y1 = content_box(image)
        self.assertLessEqual(x0, 100)
        self.assertLessEqual(y0, 80)
        self.assertGreaterEqual(x1, 301)
        self.assertGreaterEqual(y1, 201)
        self.assertLessEqual(y1, 260)


class SplitTests(unittest.TestCase):
    def test_stacked_panels_split_top_to_bottom(self) -> None:
        image = blank(520, 600)
        draw = ImageDraw.Draw(image)
        bars(draw, 180, 80)
        bars(draw, 180, 380)
        crops = split_page_with_boxes(image, 2)
        self.assertEqual(len(crops), 2)
        self.assertLess(crops[0].bbox[1], crops[1].bbox[1])
        self.assertLessEqual(crops[0].bbox[3], crops[1].bbox[1])
        self.assertEqual(len(split_page(image, 2)), 2)

    def test_side_by_side_panels_split_left_to_right(self) -> None:
        image = blank(600, 400)
        draw = ImageDraw.Draw(image)
        bars(draw, 80, 120)
        bars(draw, 400, 120)
        crops = split_page_with_boxes(image, 2)
        self.assertEqual(len(crops), 2)
        self.assertLess(crops[0].bbox[0], crops[1].bbox[0])
        self.assertLessEqual(crops[0].bbox[2], crops[1].bbox[0])

    def test_thin_gutter_line_does_not_block_a_split(self) -> None:
        image = blank(600, 400)
        draw = ImageDraw.Draw(image)
        bars(draw, 80, 120)
        bars(draw, 400, 120)
        # A two-pixel book gutter runs through the empty gap.
        box(draw, (299, 90, 300, 250))
        crops = split_page_with_boxes(image, 2)
        self.assertEqual(len(crops), 2)
        self.assertLess(crops[0].bbox[0], crops[1].bbox[0])

    def test_single_panel_page_returns_one_crop(self) -> None:
        image = blank()
        draw = ImageDraw.Draw(image)
        bars(draw, 100, 80)
        crops = split_page_with_boxes(image, 1)
        self.assertEqual(len(crops), 1)
        width, height = crops[0].image.size
        self.assertGreater(width, 0)
        self.assertLessEqual(width, 400)
        self.assertGreater(height, 0)
        self.assertLessEqual(height, 300)


if __name__ == "__main__":
    unittest.main()
