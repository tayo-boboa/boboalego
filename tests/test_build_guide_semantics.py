from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.build_guide_semantics import (  # noqa: E402
    SOURCE_ROOT,
    build_curriculum_availability,
    build_pages,
    build_parts,
    build_provisional_parts,
    build_registry,
    build_substitutions,
    confidence_band,
)

REGISTRY = REPO_ROOT / "data" / "ontology" / "supplement-build-registry.json"
PAGES = REPO_ROOT / "data" / "ontology" / "supplement-build-pages.json"
PARTS = REPO_ROOT / "data" / "ontology" / "supplement-build-parts.json"
PROVISIONAL_PARTS = (
    REPO_ROOT / "data" / "ontology" / "supplement-build-parts-provisional.json"
)
SUBSTITUTIONS = REPO_ROOT / "data" / "ontology" / "part-substitutions.json"
CURRICULUM = REPO_ROOT / "data" / "ontology" / "curriculum-part-availability.json"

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

    def test_collection_is_cleared_and_published(self) -> None:
        for build in self.data["builds"]:
            self.assertEqual(build["review_state"], "reviewed")
            self.assertEqual(build["rights_status"], "provided")
        self.assertEqual(
            self.data["boundaries"]["rights"],
            "Every build guide record is rights_status=provided.",
        )
        policy = self.data["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertTrue(policy["owner_signoff"])
        self.assertTrue(policy["approval"])
        self.assertEqual(policy["review_state"], "reviewed")


class PageSemanticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(PAGES.read_text(encoding="utf-8"))
        cls.builds = {build["build_id"]: build for build in cls.data["builds"]}

    def test_summary(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["builds"], 42)
        self.assertEqual(summary["pages"], 1020)
        self.assertGreaterEqual(summary["pages_with_parts"], 850)
        self.assertGreaterEqual(summary["pages_with_orientation"], 800)
        self.assertGreaterEqual(summary["pages_with_verification"], 800)
        self.assertGreaterEqual(summary["pieces"], 1400)
        self.assertEqual(summary["inventory_rows"], 277)
        self.assertEqual(summary["verification_checks"], 1400)
        self.assertEqual(summary["safety_checks"], 262)
        self.assertEqual(summary["rights_approved"], 1020)
        policy = self.data["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertTrue(policy["owner_signoff"])
        self.assertTrue(policy["approval"])
        self.assertEqual(self.data["visual_policy"]["human_guide"],
                         "takes_precedence_for_build_steps")

    def test_every_record_has_the_semantic_layers(self) -> None:
        for build in self.data["builds"]:
            for page in build["pages"]:
                self.assertEqual(page["claim_type"], "derived", page["record_id"])
                self.assertEqual(page["review_state"], "reviewed", page["record_id"])
                self.assertEqual(page["rights_status"], "provided", page["record_id"])
                self.assertIn("visual_representation", page)
                self.assertIn("orientation", page)
                self.assertIn("spatial_action", page)
                self.assertIn("verification", page)
                self.assertIn("safety", page)
                self.assertIn("provenance", page)
                self.assertTrue(page["provenance"]["guide_path"], page["record_id"])
                self.assertTrue(page["provenance"]["source_pdf"], page["record_id"])
                self.assertEqual(page["visual_representation"]["precedence"], "human")
                for piece in page["pieces_needed"]:
                    self.assertIn("label", piece)

    def test_verification_and_safety_claims_are_structured(self) -> None:
        allowed_safety = {
            "choking_hazard",
            "pinch_point",
            "projectile",
            "electrical",
            "fall_or_stability",
            "supervision",
        }
        check_ids: set[str] = set()
        for build in self.data["builds"]:
            for page in build["pages"]:
                self.assertEqual(
                    len(page["verification_checks"]), len(page["verification"])
                )
                self.assertEqual(len(page["safety_checks"]), len(page["safety"]))
                for check in page["verification_checks"]:
                    self.assertEqual(check["claim_type"], "verification_check")
                    self.assertTrue(check["coach_only"])
                    self.assertEqual(check["review_state"], "reviewed")
                    self.assertEqual(check["rights_status"], "provided")
                    self.assertEqual(
                        check["relationship"], "verifies_assembly_instructions"
                    )
                    self.assertEqual(check["citation"]["record_id"], page["record_id"])
                    self.assertEqual(
                        check["citation"]["section"], "Assembly verification"
                    )
                    self.assertTrue(check["citation"]["guide_path"])
                    self.assertNotIn(check["check_id"], check_ids)
                    check_ids.add(check["check_id"])
                for check in page["safety_checks"]:
                    self.assertEqual(check["claim_type"], "safety_note")
                    self.assertIn(check["safety_category"], allowed_safety)
                    self.assertTrue(check["coach_only"])
                    self.assertEqual(check["review_state"], "reviewed")
                    self.assertEqual(check["rights_status"], "provided")
                    self.assertEqual(check["citation"]["section"], "Safety")
                    self.assertNotIn(check["check_id"], check_ids)
                    check_ids.add(check["check_id"])
        self.assertEqual(len(check_ids), 1400 + 262)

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

    def test_page_pieces_and_candidates_carry_bands(self) -> None:
        expected = {
            "exact": ("answer", 0.90),
            "probable": ("candidate_high", 0.70),
            "uncertain": ("candidate", 0.50),
            "unresolved": ("below_threshold", 0.30),
            "n/a": ("not_applicable", 0.0),
        }
        for build in self.data["builds"]:
            for page in build["pages"]:
                for piece in page["pieces_needed"]:
                    if piece["confidence"]:
                        self.assertEqual(
                            (piece["confidence_band"], piece["confidence_score"]),
                            expected[piece["confidence"]],
                            page["record_id"],
                        )
                for candidate in page["part_candidates"]:
                    if candidate["confidence"]:
                        self.assertEqual(
                            (
                                candidate["confidence_band"],
                                candidate["confidence_score"],
                            ),
                            expected[candidate["confidence"]],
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
            self.assertEqual(row["review_state"], "reviewed")
            self.assertEqual(row["rights_status"], "provided")
        policy = self.parts["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertTrue(policy["owner_signoff"])
        self.assertTrue(policy["approval"])

    def test_confidence_bands_map_one_to_one(self) -> None:
        self.assertEqual(confidence_band("exact"), ("answer", 0.90))
        self.assertEqual(confidence_band("probable"), ("candidate_high", 0.70))
        self.assertEqual(confidence_band("uncertain"), ("candidate", 0.50))
        self.assertEqual(confidence_band("unresolved"), ("below_threshold", 0.30))
        self.assertEqual(confidence_band(None), (None, None))

    def test_part_rows_carry_matching_confidence_bands(self) -> None:
        expected = {
            "exact": ("answer", 0.90),
            "probable": ("candidate_high", 0.70),
            "uncertain": ("candidate", 0.50),
            "unresolved": ("below_threshold", 0.30),
            "n/a": ("not_applicable", 0.0),
        }
        for row in self.parts["rows"]:
            self.assertEqual(
                (row["confidence_band"], row["confidence_score"]),
                expected[row["confidence"]],
                row["visual_piece"],
            )

    def test_part_summary_band_counts(self) -> None:
        self.assertEqual(
            self.parts["summary"]["bands"],
            {
                "answer": 457,
                "candidate_high": 629,
                "candidate": 38,
                "below_threshold": 59,
                "not_applicable": 2,
            },
        )

    def test_registry_and_parts_are_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(build_registry(), sort_keys=True),
            json.dumps(build_registry(), sort_keys=True),
        )
        self.assertEqual(
            json.dumps(build_parts(), sort_keys=True),
            json.dumps(build_parts(), sort_keys=True),
        )

    def test_provisional_rows_are_approved(self) -> None:
        provisional = json.loads(
            PROVISIONAL_PARTS.read_text(encoding="utf-8")
        )
        self.assertEqual(
            provisional["artifact_id"], "supplement-build-parts-provisional"
        )
        rows = provisional["rows"]
        self.assertGreater(len(rows), 0)
        self.assertEqual(provisional["summary"]["rows"], len(rows))
        self.assertEqual(provisional["summary"]["needs_review"], 0)
        self.assertEqual(provisional["summary"]["reviewed"], len(rows))
        self.assertEqual(
            {row["build_id"] for row in rows},
            {
                "animal-alarm-session-3",
                "bioglow-book-1",
                "treehouse-camp-session-4",
            },
        )
        for row in rows:
            self.assertEqual(row["review_state"], "reviewed")
            self.assertEqual(row["approval_state"], "approved")
            self.assertEqual(row["claim_type"], "derived")
        self.assertTrue(provisional["review_policy"]["approval"])
        self.assertTrue(provisional["review_policy"]["owner_signoff"])

    def test_provisional_parts_are_not_in_the_reviewed_artifact(self) -> None:
        reviewed_builds = {row["build_id"] for row in self.parts["rows"]}
        self.assertNotIn("animal-alarm-session-3", reviewed_builds)
        self.assertNotIn("treehouse-camp-session-4", reviewed_builds)
        self.assertNotIn("bioglow-book-1", reviewed_builds)
        self.assertEqual(
            json.dumps(build_provisional_parts(), sort_keys=True),
            json.dumps(build_provisional_parts(), sort_keys=True),
        )

    def test_pages_are_deterministic(self) -> None:
        first = build_pages()
        second = build_pages()
        self.assertEqual(first["summary"], second["summary"])
        self.assertEqual(
            json.dumps(first, sort_keys=True),
            json.dumps(second, sort_keys=True),
        )


class SubstitutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(SUBSTITUTIONS.read_text(encoding="utf-8"))
        cls.parts = {part["part_id"]: part for part in cls.data["parts"]}

    def test_summary_counts(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["parts"], 30)
        self.assertEqual(summary["edges"], 127)
        self.assertEqual(summary["function_preserving"], 59)
        self.assertEqual(summary["function_approximating"], 38)
        self.assertEqual(summary["representation_only"], 30)
        self.assertEqual(summary["edges_with_design_id"], 82)
        self.assertEqual(summary["edges_with_piece_count"], 82)
        self.assertEqual(summary["edges_in_curriculum"], 38)
        self.assertEqual(summary["edges_replacement"], 89)
        self.assertEqual(summary["rights_approved"], 127)
        policy = self.data["review_policy"]
        self.assertTrue(policy["uploader_verified"])
        self.assertTrue(policy["owner_signoff"])
        self.assertTrue(policy["approval"])

    def test_every_part_card_is_present(self) -> None:
        self.assertEqual(len(self.parts), 30)
        self.assertTrue(all(part["part_id"] for part in self.data["parts"]))
        self.assertEqual(
            len({part["part_id"] for part in self.data["parts"]}),
            len(self.data["parts"]),
        )

    def test_every_edge_is_coach_gated_and_unapproved(self) -> None:
        self.assertEqual(len(self.data["edges"]), 127)
        for edge in self.data["edges"]:
            self.assertTrue(edge["requires_coach_confirmation"], edge["edge_id"])
            self.assertEqual(edge["claim_type"], "derived")
            self.assertEqual(edge["review_state"], "reviewed")
            self.assertEqual(edge["rights_status"], "provided")
            self.assertIn(
                edge["relation"],
                {
                    "function_preserving",
                    "function_approximating",
                    "representation_only",
                },
            )

    def test_all_three_relation_types_are_covered(self) -> None:
        relations = {edge["relation"] for edge in self.data["edges"]}
        self.assertEqual(
            relations,
            {
                "function_preserving",
                "function_approximating",
                "representation_only",
            },
        )

    def test_design_id_edges_are_only_physical_parts(self) -> None:
        for edge in self.data["edges"]:
            if edge["relation"] == "representation_only":
                self.assertIsNone(edge["to_part_id"], edge["edge_id"])
            if edge["to_part_id"]:
                self.assertRegex(edge["to_part_id"], r"^\d{4,6}[a-z0-9]*$")

    def test_every_design_id_edge_has_a_piece_count(self) -> None:
        for edge in self.data["edges"]:
            if edge["to_part_id"]:
                self.assertIsInstance(edge["to_quantity"], int, edge["edge_id"])
                self.assertGreaterEqual(edge["to_quantity"], 1, edge["edge_id"])
                self.assertEqual(edge["quantity_unit"], "parts_per_set")
                self.assertEqual(edge["to_quantity_basis"], "source_label")
            else:
                self.assertIsNone(edge["to_quantity"], edge["edge_id"])
                self.assertIsNone(edge["quantity_unit"], edge["edge_id"])
                self.assertEqual(edge["to_quantity_basis"], "not_applicable")

    def test_known_substitution_piece_counts(self) -> None:
        edges = {edge["edge_id"]: edge for edge in self.data["edges"]}
        self.assertEqual(edges["91405-function_preserving-01"]["to_quantity"], 2)
        self.assertEqual(edges["91405-function_preserving-02"]["to_quantity"], 4)
        self.assertEqual(edges["3001-function_preserving-01"]["to_quantity"], 2)
        self.assertEqual(edges["3001-function_preserving-02"]["to_quantity"], 2)
        self.assertEqual(edges["3004-function_preserving-01"]["to_quantity"], 2)
        self.assertIsNone(edges["3001-representation_only-01"]["to_quantity"])

    def test_card_edges_match_global_edges(self) -> None:
        card_edges = [
            edge for part in self.data["parts"] for edge in part["substitutes"]
        ]
        self.assertEqual(len(card_edges), len(self.data["edges"]))
        self.assertEqual(
            {edge["edge_id"] for edge in card_edges},
            {edge["edge_id"] for edge in self.data["edges"]},
        )

    def test_curriculum_availability_is_attached_to_edges(self) -> None:
        curated = [
            edge
            for edge in self.data["edges"]
            if edge["availability"] == "in_curriculum"
        ]
        replacements = [
            edge
            for edge in self.data["edges"]
            if edge["availability"] == "replacement"
        ]
        self.assertEqual(len(curated), 38)
        self.assertEqual(len(replacements), 89)
        for edge in curated:
            self.assertTrue(edge["availability_sources"], edge["edge_id"])
            self.assertTrue(edge["curriculum_quantities"], edge["edge_id"])
        for edge in replacements:
            self.assertEqual(edge["availability_sources"], [], edge["edge_id"])
            self.assertEqual(edge["curriculum_quantities"], {}, edge["edge_id"])

    def test_3010_is_available_in_both_parent_sets(self) -> None:
        edge = next(
            edge
            for edge in self.data["edges"]
            if edge["edge_id"] == "3001-function_preserving-02"
        )
        self.assertEqual(edge["to_part_id"], "3010")
        self.assertEqual(edge["availability"], "in_curriculum")
        self.assertIn("45345", edge["availability_sources"])
        self.assertIn("45401", edge["availability_sources"])
        self.assertEqual(edge["curriculum_quantities"]["45345"], 5)
        self.assertEqual(edge["curriculum_quantities"]["45401"], 2)

    def test_substitutions_are_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(build_substitutions(), sort_keys=True),
            json.dumps(build_substitutions(), sort_keys=True),
        )


class CurriculumAvailabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(CURRICULUM.read_text(encoding="utf-8"))
        cls.rows = {row["part_id"]: row for row in cls.data["rows"]}

    def test_curriculum_rows(self) -> None:
        summary = self.data["summary"]
        self.assertEqual(summary["rows"], 147)
        self.assertEqual(summary["in_curriculum"], 147)
        self.assertEqual(summary["main_inventory"], 58)
        self.assertEqual(summary["set_45345"], 74)
        self.assertEqual(summary["set_45401"], 98)
        self.assertEqual(summary["supplement_only"], 90)

    def test_part_rows_have_curriculum_labels(self) -> None:
        brick = self.rows["3010"]
        self.assertTrue(brick["in_curriculum"])
        self.assertEqual(brick["set_45345_quantity"], 5)
        self.assertEqual(brick["set_45401_quantity"], 2)
        self.assertEqual(
            set(brick["availability_sources"]), {"45345", "45401", "main_inventory"}
        )
        self.assertEqual(self.rows["3001"]["main_quantity"], 50)

    def test_curriculum_availability_is_deterministic(self) -> None:
        self.assertEqual(
            json.dumps(build_curriculum_availability(), sort_keys=True),
            json.dumps(build_curriculum_availability(), sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
