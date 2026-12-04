from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.vocabulary.registry import (  # noqa: E402
    PartConcept,
    PartOccurrence,
    SemanticClaim,
    derive_capabilities,
    load_vocabulary,
    resolve_element,
    review_queue,
    write_registry,
)


def seed_fixture() -> dict:
    return {
        "schema_version": "0.2",
        "counts": {
            "parts": 2,
            "pieces": 3,
            "text_concepts": 1,
            "text_concepts_book_1": 1,
            "text_concepts_book_2": 0,
            "text_concepts_union": 1,
            "text_concepts_shared": 0,
            "semantic_supplement": 1,
        },
        "sources": {"inventory_pdf": "build-visual-2.pdf"},
        "categories": ["brick", "gear"],
        "colours": ["brown", "black"],
        "capabilities": {"physical": ["stack", "transmit_rotation"]},
        "functional_roles": ["structure", "transmission"],
        "affordance_rules": [
            {
                "rule_id": "AFF-STRUCT-01",
                "category": "brick",
                "affords": ["stack"],
                "roles": ["structure"],
                "limitations": [],
                "required_reviewed_attributes": ["category"],
                "rationale": "Bricks stack.",
                "review_state": "reviewed",
            },
            {
                "rule_id": "AFF-GEAR-01",
                "category": "gear",
                "affords": ["transmit_rotation"],
                "roles": ["transmission"],
                "limitations": ["teeth must mesh"],
                "required_reviewed_attributes": ["category"],
                "rationale": "Gears transfer rotation.",
                "review_state": "needs_review",
            },
        ],
        "semantic_supplement": [
            {
                "concept_id": "part:gear",
                "display_name": "gear",
                "category": "gear",
                "colours": [],
                "dimensions": None,
                "definition": "a toothed wheel",
                "capabilities": ["transmit_rotation"],
                "roles": ["transmission"],
                "what_it_does": "passes rotation along",
                "analogy": "teeth on a zipper",
                "geometry": {"axle_hole": True},
                "limitations": ["teeth must mesh"],
                "affordance_rule": "AFF-GEAR-01",
                "definition_claim_type": "source_stated",
                "capability_claim_type": "derived",
                "source": {"doc_id": "build-text-2", "page": 2},
                "review_state": "needs_review",
            }
        ],
        "glossary": {"book_2": []},
        "parts": [
            {
                "element_id": "10001",
                "project_id": "bk1",
                "quantity": 2,
                "inventory_page": 60,
                "image": "parts/10001.png",
                "native_px": [20, 40],
                "bbox_pt": [10.0, 10.0, 13.6, 17.2],
                "source_hash": "pdf-hash",
                "concept_id": "bk1:brick:2x2:brown",
                "category": "brick",
                "colour": {"value": "brown", "review_state": "reviewed"},
                "dimensions": "2x2",
                "geometry": {"studs_top": 4},
                "limitations": [],
                "aliases": ["brown 2x2 brick"],
                "description": {
                    "short": "brown 2x2 brick",
                    "sprout": "a brown brick with four bumps",
                    "builder": "Brown Brick 2 x 2",
                },
                "review_state": "reviewed",
                "provenance": {"doc_id": "build-visual-2", "page": 60},
            },
            {
                "element_id": "10002",
                "project_id": "bk1",
                "quantity": 1,
                "inventory_page": 60,
                "image": "parts/10002.png",
                "native_px": [46, 71],
                "bbox_pt": [20.0, 20.0, 23.6, 27.2],
                "source_hash": "pdf-hash",
                "concept_id": None,
                "category": None,
                "colour": {"value": None, "suggestion": "black", "review_state": "needs_review"},
                "dimensions": None,
                "geometry": {},
                "limitations": [],
                "aliases": [],
                "description": {},
                "review_state": "needs_review",
                "provenance": {"doc_id": "build-visual-2", "page": 60},
            },
        ],
        "text_concepts": [
            {
                "concept_id": "bk1:brick:2x2:brown",
                "category": "brick",
                "qualifiers": [],
                "colour": "brown",
                "dimensions": "2x2",
                "books": [1],
                "occurrences": {"total": 2, "book_1": 2, "book_2": 0},
                "aliases": ["brown 2x2 brick"],
                "pages": [5],
                "affordance_rule": "AFF-STRUCT-01",
                "claim_type": "derived",
                "review_state": "reviewed",
                "description": {
                    "short": "brown 2x2 brick",
                    "sprout": "a brown brick with four bumps",
                    "builder": "Brown Brick 2 x 2",
                },
                "analogy": "a strong box you can stack",
                "geometry": {},
                "limitations": [],
                "idea_uses": [],
            }
        ],
        "occurrences": [
            {
                "occurrence_id": "occ:1",
                "project_id": "bk1",
                "sub_build_id": None,
                "step": "1",
                "substep": None,
                "concept_id": "bk1:brick:2x2:brown",
                "quantity": 2,
                "attributes": {"colour": "brown"},
                "review_state": "source_stated",
                "provenance": {"doc_id": "build-text-1", "page": 3},
            }
        ],
    }


def write_seed(root: Path) -> Path:
    path = root / "seed.json"
    path.write_text(json.dumps(seed_fixture()), encoding="utf-8")
    return path


class LoadVocabularyTests(unittest.TestCase):
    def test_loads_parts_concepts_and_rules_with_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)), source_hash="pdf-hash")

            self.assertEqual(registry.schema_version, "0.2")
            self.assertEqual(len(registry.parts), 2)
            self.assertEqual(sum(part.quantity for part in registry.parts), 3)
            self.assertEqual(len(registry.concepts), 2)
            self.assertEqual(len(registry.rules), 2)
            self.assertEqual(registry.counts["pieces"], 3)
            self.assertEqual(registry.part_by_id["10001"].concept_id, "bk1:brick:2x2:brown")
            self.assertEqual(registry.part_by_id["10001"].source_hash, "pdf-hash")
            self.assertEqual(registry.part_by_id["10002"].colour, None)
            self.assertEqual(registry.concept_by_id["part:gear"].definition, "a toothed wheel")
            self.assertEqual(registry.rule_by_id["AFF-STRUCT-01"].review_state, "reviewed")

    def test_rejects_duplicate_element_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            seed = seed_fixture()
            seed["parts"][1]["element_id"] = "10001"
            path = Path(temp_dir) / "seed.json"
            path.write_text(json.dumps(seed), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Duplicate element_id"):
                load_vocabulary(path)

    def test_rejects_count_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            seed = seed_fixture()
            seed["counts"]["pieces"] = 99
            path = Path(temp_dir) / "seed.json"
            path.write_text(json.dumps(seed), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "counts.pieces"):
                load_vocabulary(path)

    def test_rejects_unknown_rule_reference(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            seed = seed_fixture()
            seed["text_concepts"][0]["affordance_rule"] = "AFF-MISSING"
            path = Path(temp_dir) / "seed.json"
            path.write_text(json.dumps(seed), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unknown rule_id"):
                load_vocabulary(path)

    def test_uses_source_hash_fallback_when_part_has_no_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            seed = seed_fixture()
            seed["parts"][0].pop("source_hash")
            path = Path(temp_dir) / "seed.json"
            path.write_text(json.dumps(seed), encoding="utf-8")

            registry = load_vocabulary(path, source_hash="pdf-fallback")

            self.assertEqual(registry.part_by_id["10001"].source_hash, "pdf-fallback")


class RegistryShapeTests(unittest.TestCase):
    def test_occurrences_are_distinct_from_concepts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            self.assertEqual(len(registry.occurrences), 1)
            occurrence = registry.occurrences[0]
            self.assertIsInstance(occurrence, PartOccurrence)
            self.assertNotIsInstance(occurrence, PartConcept)
            self.assertEqual(occurrence.occurrence_id, "occ:1")
            self.assertEqual(occurrence.concept_id, "bk1:brick:2x2:brown")
            self.assertEqual(occurrence.quantity, 2)
            self.assertEqual(registry.occurrence_by_id["occ:1"].step, "1")

    def test_profile_exposes_geometry_and_limitations(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            profile = resolve_element(registry, "10001")
            gear = registry.concept_by_id["part:gear"]

            self.assertEqual(profile.geometry, {"studs_top": 4})
            self.assertEqual(profile.limitations, ())
            self.assertEqual(gear.geometry, {"axle_hole": True})
            self.assertEqual(gear.limitations, ("teeth must mesh",))

    def test_every_populated_element_field_has_a_claim(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            element = registry.part_by_id["10001"]
            for field in (
                "element_id",
                "quantity",
                "image",
                "category",
                "colour",
                "dimensions",
                "source_hash",
            ):
                self.assertIn(field, element.claims)
            self.assertIsInstance(element.claims["category"], SemanticClaim)
            self.assertEqual(element.claims["category"].claim_type, "source_stated")
            self.assertEqual(element.claims["colour"].review_state, "reviewed")
            self.assertIn("category", resolve_element(registry, "10001").claims)


class RealVocabularySeedTests(unittest.TestCase):
    def test_real_seed_has_277_elements_761_pieces_and_112_text_concepts(self) -> None:
        seed_path = REPO_ROOT / "data/media/build/parts/_vocabulary.seed.json"
        if not seed_path.is_file():
            self.skipTest("generated vocabulary seed is not present")

        registry = load_vocabulary(seed_path, source_hash="pdf-hash")

        self.assertEqual(len(registry.parts), 277)
        self.assertEqual(len({part.element_id for part in registry.parts}), 277)
        self.assertEqual(sum(part.quantity for part in registry.parts), 761)
        self.assertEqual(registry.counts["text_concepts"], 112)
        self.assertEqual(len(registry.concepts), 122)
        self.assertEqual(
            sum(1 for part in registry.parts if part.concept_id is None), 277
        )
        self.assertEqual(len(registry.rules), 19)
        self.assertTrue(all(part.source_hash == "pdf-hash" for part in registry.parts))
        self.assertEqual(
            registry.part_by_id["306201"].asset_id, "part-image:306201"
        )


class DeriveCapabilitiesTests(unittest.TestCase):
    def test_reviewed_rule_and_reviewed_inputs_produce_claim_with_rule_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            claims = derive_capabilities(registry, "bk1:brick:2x2:brown")

            self.assertEqual([claim.capability for claim in claims], ["stack"])
            self.assertEqual(claims[0].rule_id, "AFF-STRUCT-01")
            self.assertEqual(claims[0].claim_type, "derived")
            self.assertEqual(claims[0].review_state, "reviewed")
            self.assertEqual(
                claims[0].evidence["source_concept_id"], "bk1:brick:2x2:brown"
            )

    def test_unreviewed_rule_suppresses_capabilities(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            claims = derive_capabilities(registry, "part:gear")

            self.assertEqual(claims, ())


class ResolveElementTests(unittest.TestCase):
    def test_linked_element_resolves_concept_asset_and_capability(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            profile = resolve_element(registry, "10001")

            self.assertEqual(profile.asset_id, "part-image:10001")
            self.assertIsNotNone(profile.concept)
            self.assertEqual(profile.concept.concept_id, "bk1:brick:2x2:brown")
            self.assertEqual(profile.category, "brick")
            self.assertEqual(profile.colour, "brown")
            self.assertEqual(profile.dimensions, "2x2")
            self.assertEqual([claim.capability for claim in profile.capabilities], ["stack"])
            self.assertEqual(profile.unknowns, ())

    def test_unlinked_element_keeps_image_suggestion_out_of_colour_facts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))

            profile = resolve_element(registry, "10002")

            self.assertIsNone(profile.concept)
            self.assertIsNone(profile.category)
            self.assertIsNone(profile.colour)
            self.assertIsNone(profile.dimensions)
            self.assertEqual(profile.capabilities, ())
            self.assertIn("category", profile.unknowns)
            self.assertIn("colour", profile.unknowns)
            self.assertIn(
                ("concept_id", "needs_review"),
                [(item.field, item.state) for item in profile.review_items],
            )


class ReviewQueueTests(unittest.TestCase):
    def test_flags_unlinked_element_unreviewed_concept_and_rule(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_seed(Path(temp_dir)))
            queue = review_queue(registry)
            keys = {(item.subject_id, item.field, item.state) for item in queue}

            self.assertIn(("10002", "concept_id", "needs_review"), keys)
            self.assertIn(("10002", "colour", "needs_review"), keys)
            self.assertIn(("part:gear", "review_state", "needs_review"), keys)
            self.assertIn(("AFF-GEAR-01", "review_state", "needs_review"), keys)
            self.assertNotIn(("10001", "concept_id", "needs_review"), keys)
            self.assertEqual(queue, review_queue(registry))


class WriteRegistryTests(unittest.TestCase):
    def test_writes_deterministic_normalized_registry(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            seed_path = write_seed(root)
            seed_before = seed_path.read_bytes()
            registry = load_vocabulary(seed_path)
            output_path = root / "registry.json"

            write_registry(registry, output_path)
            first = output_path.read_bytes()
            write_registry(registry, output_path)
            second = output_path.read_bytes()

            self.assertEqual(first, second)
            self.assertEqual(seed_path.read_bytes(), seed_before)
            payload = json.loads(first)
            self.assertEqual(payload["schema_version"], "1.0")
            self.assertEqual(payload["counts"]["parts"], 2)
            self.assertEqual(payload["counts"]["pieces"], 3)
            self.assertEqual(len(payload["parts"]), 2)
            self.assertEqual(len(payload["concepts"]), 2)
            self.assertEqual(len(payload["rules"]), 2)
            self.assertTrue(payload["review_queue"])


if __name__ == "__main__":
    unittest.main()
