from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.build_guide_semantics import (  # noqa: E402
    SOURCE_ROOT,
    build_pages,
    build_parts,
    build_registry,
)

REGISTRY = REPO_ROOT / "data" / "ontology" / "supplement-build-registry.json"
PAGES = REPO_ROOT / "data" / "ontology" / "supplement-build-pages.json"
PARTS = REPO_ROOT / "data" / "ontology" / "supplement-build-parts.json"

TARGET_IDS = {
    "high-tech-playground",
    "literary-randomizer",
    "trash-monster-machine",
    "winning-goal",
    "weightlifter",
    "good-morning-machine",
    "big-little-helper",
    "race-car",
    "free-throw",
    "bobsled",
    "gravity-car-derby",
    "fast-lane",
    "classic-carousel",
    "perfect-swing",
    "twirling-teacups",
    "spinning-ferris-wheel",
    "mini-mini-golf",
    "bowling-fun",
    "high-stick-hockey",
    "a-maze-ing",
    "avoid-the-edge",
    "junior-pinball",
    "hovering-helicopter",
    "cable-car",
    "big-bus",
    "gears",
    "levers",
    "pulleys",
    "wheels-and-axles",
    "merry-go-round",
    "car-launcher",
    "catapult",
    "cooling-fan",
    "crazy-floors",
    "detecting-motion",
    "flashing-snail",
    "go-cart",
    "grabber",
}


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(REGISTRY.read_text(encoding="utf-8"))
        cls.builds = {build["build_id"]: build for build in cls.data["builds"]}

    def test_counts(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["builds"], 42)
        self.assertEqual(summary["target_builds"], 38)
        self.assertEqual(summary["extra_builds"], 4)
        self.assertEqual(summary["physical_guide_files"], 43)
        self.assertEqual(summary["canonical_guides"], 42)
        self.assertEqual(summary["variants"], 5)

    def test_all_target_builds_are_present(self) -> None:
        target_ids = {
            build["build_id"]
            for build in self.data["builds"]
            if build["target"]
        }
        self.assertEqual(target_ids, TARGET_IDS)

    def test_every_guide_path_exists(self) -> None:
        for guide in self.data["guide_files"]:
            path = REPO_ROOT / guide["guide_path"]
            self.assertTrue(path.is_file(), guide["guide_path"])
        self.assertEqual(
            {guide["guide_path"] for guide in self.data["guide_files"]},
            {
                str(path.relative_to(REPO_ROOT)).replace("\\", "/")
                for path in SOURCE_ROOT.glob("*.md")
            },
        )

    def test_weightlifter_uses_the_complete_book_b_guide(self) -> None:
        build = self.builds["weightlifter"]
        self.assertEqual(build["canonical_guide"], "ELR-068-complete.md")
        self.assertEqual((build["page_start"], build["page_end"]), (68, 87))
        self.assertIn("No dedicated guide", build["notes"])

    def test_book_b_variants_are_registered(self) -> None:
        variants = [
            guide
            for guide in self.data["guide_files"]
            if guide["role"] == "book_variant"
        ]
        self.assertEqual(
            {guide["build_id"] for guide in variants},
            {"race-car", "free-throw", "bobsled", "gravity-car-derby"},
        )
        for guide in variants:
            self.assertEqual(guide["guide_path"].split("/")[-1], "ELR-068-complete.md")

    def test_gears_has_a_duplicate_variant(self) -> None:
        variants = [
            guide
            for guide in self.data["guide_files"]
            if guide["build_id"] == "gears" and guide["role"] != "canonical"
        ]
        self.assertEqual(len(variants), 1)
        self.assertEqual(
            variants[0]["guide_path"].split("/")[-1],
            "gears-principle-building-guide.md",
        )

    def test_no_approved_or_released_build(self) -> None:
        for build in self.data["builds"]:
            self.assertEqual(build["review_state"], "needs_review")
            self.assertEqual(build["rights_status"], "pending")
        self.assertEqual(self.data["boundaries"]["rights"],
                         "Every build guide record stays rights_status=pending.")


class PageSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(PAGES.read_text(encoding="utf-8"))
        cls.builds = {build["build_id"]: build for build in cls.data["builds"]}

    def test_summary(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["builds"], 42)
        self.assertEqual(summary["pages"], 978)
        self.assertGreaterEqual(summary["pages_with_parts"], 850)
        self.assertGreaterEqual(summary["pages_with_orientation"], 800)
        self.assertGreaterEqual(summary["pages_with_verification"], 800)
        self.assertGreaterEqual(summary["pieces"], 1400)
        self.assertEqual(summary["inventory_rows"], 277)
        self.assertEqual(summary["rights_approved"], 0)

    def test_every_record_has_the_semantic_layers(self) -> None:
        for build in self.data["builds"]:
            for page in build["pages"]:
                self.assertEqual(page["claim_type"], "derived", page["record_id"])
                self.assertEqual(page["review_state"], "needs_review", page["record_id"])
                self.assertEqual(page["rights_status"], "pending", page["record_id"])
                self.assertIn("visual_representation", page)
                self.assertIn("orientation", page)
                self.assertIn("spatial_action", page)
                self.assertIn("verification", page)
                self.assertIn("safety", page)
                self.assertIn("provenance", page)
                self.assertTrue(page["provenance"]["guide_path"], page["record_id"])
                self.assertTrue(page["provenance"]["source_pdf"], page["record_id"])
                for piece in page["pieces_needed"]:
                    self.assertIn("label", piece)

    def test_fast_lane_parts_are_linked(self) -> None:
        page = self.builds["fast-lane"]["pages"][0]
        pieces = {piece["label"]: piece for piece in page["pieces_needed"]}
        self.assertEqual(
            pieces["yellow-and-white two-port hub"]["candidate_design_id"], "67351"
        )
        self.assertEqual(pieces["yellow-and-white two-port hub"]["confidence"], "exact")
        self.assertEqual(
            pieces["green short mounting connectors"]["candidate_design_id"], "65826"
        )
        self.assertEqual(page["orientation"]["view_type"], "underside")

    def test_high_tech_baseplate_is_linked(self) -> None:
        page = self.builds["high-tech-playground"]["pages"][0]
        self.assertEqual(
            page["pieces_needed"][0]["candidate_design_id"], "91405"
        )
        self.assertEqual(page["pieces_needed"][0]["confidence"], "exact")

    def test_bobsled_is_step_level_and_unique(self) -> None:
        pages = self.builds["bobsled"]["pages"]
        self.assertEqual(len(pages), 48)
        self.assertEqual(len({page["record_id"] for page in pages}), 48)
        self.assertEqual(pages[0]["record_id"], "bobsled#p040-step01")
        self.assertEqual(pages[-1]["record_id"], "bobsled#p066-step48")
        self.assertTrue(any(page["spatial_action"]["actions"] for page in pages))

    def test_weightlifter_pages_are_the_book_section(self) -> None:
        pages = self.builds["weightlifter"]["pages"]
        self.assertEqual(len(pages), 20)
        self.assertEqual(pages[0]["record_id"], "weightlifter#p068")
        self.assertEqual(pages[-1]["record_id"], "weightlifter#p087")
        self.assertTrue(
            all(
                page["provenance"]["source_pdf"] == "45401_BI_BK2_V143_6324972.pdf"
                for page in pages
            )
        )

    def test_book2_inventory_rows(self) -> None:
        pages = self.builds["bioglow-book-2-inventory"]["pages"]
        self.assertEqual(len(pages), 5)
        self.assertEqual(
            sum(len(page.get("inventory_rows") or []) for page in pages),
            277,
        )
        self.assertTrue(all(page["record_type"] == "inventory" for page in pages))

    def test_linked_piece_candidates_are_not_unresolved(self) -> None:
        for build in self.data["builds"]:
            for page in build["pages"]:
                for piece in page["pieces_needed"]:
                    if piece["candidate_design_id"]:
                        self.assertIn(
                            piece["confidence"],
                            {"exact", "probable", "uncertain"},
                            page["record_id"],
                        )


class PartsAndDeterminismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.parts = json.loads(PARTS.read_text(encoding="utf-8"))

    def test_parts_rows(self) -> None:
        summary = self.parts["summary"]
        self.assertEqual(summary["rows"], 1185)
        self.assertEqual(summary["builds"], 38)
        self.assertEqual(summary["exact"], 457)
        self.assertEqual(summary["probable"], 629)
        self.assertEqual(summary["uncertain"], 38)
        self.assertEqual(summary["unresolved"], 59)
        for row in self.parts["rows"]:
            self.assertEqual(row["claim_type"], "derived")
            self.assertEqual(row["review_state"], "needs_review")
            self.assertEqual(row["rights_status"], "pending")

    def test_registry_and_parts_are_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(build_registry(), sort_keys=True),
            json.dumps(build_registry(), sort_keys=True),
        )
        self.assertEqual(
            json.dumps(build_parts(), sort_keys=True),
            json.dumps(build_parts(), sort_keys=True),
        )

    def test_pages_are_deterministic(self) -> None:
        first = build_pages()
        second = build_pages()
        self.assertEqual(first["summary"], second["summary"])
        self.assertEqual(
            json.dumps(first, sort_keys=True),
            json.dumps(second, sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
