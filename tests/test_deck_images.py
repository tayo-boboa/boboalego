from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.deck_images import (  # noqa: E402
    _write_png_placeholder,
    extract_deck_images,
    plan_deck_images,
)

DECK_DIR = (
    REPO_ROOT
    / "docs"
    / "source"
    / "First-Inspires"
    / "First-Inspires"
    / "Team-Curricullum"
    / "Session-Slides"
)
DECKS = sorted(DECK_DIR.glob("*.pptx"))


class DeckPlanTests(unittest.TestCase):
    def test_every_deck_has_media_plans(self) -> None:
        self.assertEqual(len(DECKS), 11)
        for deck in DECKS:
            plans = plan_deck_images(deck)
            self.assertTrue(plans, deck.name)

    def test_formats_are_covered(self) -> None:
        strategies = {plan.strategy for deck in DECKS for plan in plan_deck_images(deck)}
        self.assertIn("copy", strategies)
        self.assertIn("render_svg", strategies)
        self.assertIn("render_emf", strategies)
        self.assertIn("wdp_raster_fallback", strategies)

    def test_svg_and_emf_roles(self) -> None:
        for deck in DECKS:
            for plan in plan_deck_images(deck):
                if plan.extension == ".svg":
                    self.assertEqual(plan.role, "content", plan.media_name)
                    self.assertTrue(plan.slides, plan.media_name)
                if plan.extension in {".emf", ".wmf"}:
                    self.assertEqual(plan.role, "layout_branding", plan.media_name)

    def test_plan_is_deterministic(self) -> None:
        deck = DECKS[0]
        self.assertEqual(plan_deck_images(deck), plan_deck_images(deck))

    def test_wdp_uses_a_raster_fallback(self) -> None:
        wdp = [
            plan for deck in DECKS for plan in plan_deck_images(deck) if plan.extension == ".wdp"
        ]
        self.assertTrue(wdp)
        for plan in wdp:
            self.assertEqual(plan.strategy, "wdp_raster_fallback")
            self.assertIsNotNone(plan.fallback_media)


class DeckExtractTests(unittest.TestCase):
    def _fake_renderer(self, source: Path, output: Path) -> None:
        self.assertTrue(Path(source).is_file())
        _write_png_placeholder(output)

    def test_extract_a_raster_and_vector_subset(self) -> None:
        deck = next(deck for deck in DECKS if "intro" in deck.name)
        plans = plan_deck_images(deck)
        raster = next(plan for plan in plans if plan.strategy == "copy")
        svg = next(plan for plan in plans if plan.strategy == "render_svg")
        emf = next(plan for plan in plans if plan.strategy == "render_emf")
        selected = {raster.media_name, svg.media_name, emf.media_name}

        with tempfile.TemporaryDirectory() as temp_dir:
            result = extract_deck_images(
                deck,
                Path(temp_dir),
                renderers={
                    "svg": self._fake_renderer,
                    "emf": self._fake_renderer,
                    "wdp": self._fake_renderer,
                },
                selected_media=selected,
            )
            self.assertEqual(len(result.media), 3)
            for item in result.media:
                self.assertEqual(item.status, "extracted", item.media_name)
                self.assertIsNotNone(item.output_sha256, item.media_name)
                self.assertTrue(
                    (Path(temp_dir) / item.output_name).is_file(),
                    item.output_name,
                )

    def test_renderer_failure_is_recorded(self) -> None:
        deck = next(deck for deck in DECKS if "intro" in deck.name)
        svg = next(plan for plan in plan_deck_images(deck) if plan.strategy == "render_svg")

        def fail(_source: Path, _output: Path) -> None:
            raise RuntimeError("renderer unavailable")

        with tempfile.TemporaryDirectory() as temp_dir:
            result = extract_deck_images(
                deck,
                Path(temp_dir),
                renderers={"svg": fail},
                selected_media={svg.media_name},
            )
            self.assertEqual(result.media[0].status, "not_extracted")
            self.assertIn("renderer unavailable", result.media[0].error or "")

    def test_wdp_fallback_is_recorded(self) -> None:
        deck = next(deck for deck in DECKS if "intro" in deck.name)
        wdp = next(
            plan for plan in plan_deck_images(deck) if plan.strategy == "wdp_raster_fallback"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = extract_deck_images(
                deck,
                Path(temp_dir),
                selected_media={wdp.media_name},
            )
            self.assertEqual(result.media[0].status, "raster_fallback")
            self.assertEqual(result.media[0].fallback_media, wdp.fallback_media)
            self.assertTrue((Path(temp_dir) / result.media[0].output_name).is_file())


if __name__ == "__main__":
    unittest.main()
