from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.matching.part_matching import (  # noqa: E402
    InventoryAsset,
    bind_concept_to_element,
    enrich_occurrence,
    load_inventory_assets,
    load_links,
    match_inventory_image,
    matching_report,
    matching_review_queue,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402


def make_image(path: Path, colour: tuple[int, int, int] = (30, 80, 160)) -> Path:
    image = Image.new("RGB", (80, 60), colour)
    for x in range(10, 70, 8):
        for y in range(10, 50, 8):
            image.putpixel((x, y), (250, 250, 250))
    image.save(path)
    return path


class MatchInventoryImageTests(unittest.TestCase):
    def test_exact_raster_identity_returns_the_matching_element(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            inventory_path = make_image(root / "inventory.png")
            callout_path = root / "callout.png"
            shutil.copyfile(inventory_path, callout_path)
            asset = InventoryAsset.from_path(
                element_id="10001",
                asset_id="part-image:10001",
                image_path=inventory_path,
            )

            matches = match_inventory_image(callout_path, [asset])

            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0].element_id, "10001")
            self.assertEqual(matches[0].method, "exact_sha256")
            self.assertEqual(matches[0].confidence, 1.0)
            self.assertEqual(
                matches[0].evidence["inventory_image"],
                str(inventory_path),
            )
            self.assertEqual(matches[0].evidence["callout_image"], str(callout_path))

    def test_perceptual_identity_returns_a_reviewable_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            inventory_path = make_image(root / "inventory.png")
            callout_path = root / "callout.png"
            with Image.open(inventory_path) as image:
                image.resize((160, 120)).save(callout_path)
            asset = InventoryAsset.from_path(
                element_id="10001",
                asset_id="part-image:10001",
                image_path=inventory_path,
            )

            matches = match_inventory_image(callout_path, [asset])

            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0].method, "perceptual_hash")
            self.assertLess(matches[0].confidence, 1.0)
            self.assertLessEqual(matches[0].evidence["hamming_distance"], 4)


def matching_seed() -> dict[str, Any]:
    return {
        "schema_version": "0.2",
        "counts": {
            "parts": 2,
            "pieces": 2,
            "text_concepts": 2,
            "text_concepts_book_1": 2,
            "text_concepts_book_2": 0,
            "text_concepts_union": 2,
            "text_concepts_shared": 0,
            "semantic_supplement": 0,
            "occurrences": 1,
        },
        "sources": {"inventory_pdf": "build-visual-2.pdf"},
        "categories": ["brick"],
        "colours": ["brown"],
        "capabilities": {},
        "functional_roles": [],
        "affordance_rules": [],
        "semantic_supplement": [],
        "glossary": {},
        "parts": [
            {
                "element_id": "10001",
                "project_id": "bk1",
                "quantity": 1,
                "inventory_page": 60,
                "image": "parts/10001.png",
                "native_px": [20, 40],
                "bbox_pt": [10.0, 10.0, 13.6, 17.2],
                "source_hash": "pdf-hash",
                "concept_id": None,
                "category": "brick",
                "colour": {"value": "brown", "review_state": "reviewed"},
                "dimensions": "2x2",
                "review_state": "needs_review",
            },
            {
                "element_id": "10002",
                "project_id": "bk1",
                "quantity": 1,
                "inventory_page": 60,
                "image": "parts/10002.png",
                "native_px": [20, 40],
                "bbox_pt": [20.0, 20.0, 23.6, 27.2],
                "source_hash": "pdf-hash",
                "concept_id": None,
                "category": None,
                "colour": {"value": None, "review_state": "needs_review"},
                "dimensions": None,
                "review_state": "needs_review",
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
                "occurrences": {"total": 1, "book_1": 1, "book_2": 0},
                "aliases": ["brown 2x2 brick"],
                "pages": [5],
                "claim_type": "source_stated",
                "review_state": "reviewed",
                "description": {"short": "brown 2x2 brick"},
                "geometry": {},
                "limitations": [],
            },
            {
                "concept_id": "bk1:plate:1x2:brown",
                "category": "plate",
                "qualifiers": [],
                "colour": "brown",
                "dimensions": "1x2",
                "books": [1],
                "occurrences": {"total": 1, "book_1": 1, "book_2": 0},
                "aliases": ["brown 1x2 plate"],
                "pages": [6],
                "claim_type": "source_stated",
                "review_state": "reviewed",
                "description": {"short": "brown 1x2 plate"},
                "geometry": {},
                "limitations": [],
            },
        ],
        "occurrences": [
            {
                "occurrence_id": "occ:1",
                "project_id": "bk1",
                "step": "1",
                "substep": None,
                "concept_id": "bk1:brick:2x2:brown",
                "quantity": 1,
                "attributes": {"colour": "brown"},
                "review_state": "source_stated",
                "provenance": {"doc_id": "build-text-1", "page": 5},
            }
        ],
    }


def write_matching_seed(root: Path) -> Path:
    path = root / "seed.json"
    path.write_text(json.dumps(matching_seed()), encoding="utf-8")
    return path


class EnrichOccurrenceTests(unittest.TestCase):
    def test_reviewed_unique_link_enriches_an_occurrence_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            link = bind_concept_to_element(
                "10001",
                "bk1:brick:2x2:brown",
                {
                    "inventory_image": "parts/10001.png",
                    "text_span": "Place a brown 2x2 brick.",
                    "doc_id": "build-text-1",
                    "page": 5,
                },
                review_state="reviewed",
            )

            enriched = enrich_occurrence(registry.occurrences[0], registry, [link])

            self.assertEqual(enriched.occurrence_id, "occ:1")
            self.assertEqual(enriched.concept_id, "bk1:brick:2x2:brown")
            self.assertEqual(enriched.candidate_element_ids, ("10001",))
            self.assertEqual(enriched.status, "matched")

    def test_multiple_reviewed_matches_remain_ambiguous(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            links = [
                bind_concept_to_element(
                    element_id,
                    "bk1:brick:2x2:brown",
                    {"inventory_image": f"parts/{element_id}.png"},
                    review_state="reviewed",
                )
                for element_id in ("10001", "10002")
            ]

            enriched = enrich_occurrence(registry.occurrences[0], registry, links)

            self.assertEqual(enriched.candidate_element_ids, ("10001", "10002"))
            self.assertEqual(enriched.status, "ambiguous")

    def test_pending_link_does_not_enrich_an_occurrence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            link = bind_concept_to_element(
                "10002",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10002.png"},
                review_state="needs_review",
            )

            enriched = enrich_occurrence(registry.occurrences[0], registry, [link])

            self.assertEqual(enriched.candidate_element_ids, ())
            self.assertEqual(enriched.status, "unmatched")


class MatchingReviewQueueTests(unittest.TestCase):
    def test_queue_flags_unlinked_pending_and_conflicting_elements(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            pending = bind_concept_to_element(
                "10001",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10001.png"},
                review_state="needs_review",
            )
            reviewed_a = bind_concept_to_element(
                "10002",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10002.png"},
                review_state="reviewed",
            )
            reviewed_b = bind_concept_to_element(
                "10002",
                "bk1:plate:1x2:brown",
                {"inventory_image": "parts/10002.png"},
                review_state="reviewed",
            )

            queue = matching_review_queue(
                registry, [pending, reviewed_a, reviewed_b]
            )

            keys = {(item.subject_id, item.field, item.state) for item in queue}
            self.assertIn(("10001", "concept_id", "needs_review"), keys)
            self.assertIn(("10002", "concept_id", "conflict"), keys)

    def test_reviewed_link_clears_the_concept_link_item(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            reviewed = bind_concept_to_element(
                "10001",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10001.png"},
                review_state="reviewed",
            )

            queue = matching_review_queue(registry, [reviewed])

            self.assertNotIn(
                ("10001", "concept_id"),
                {(item.subject_id, item.field) for item in queue},
            )
            self.assertIn(
                ("10002", "concept_id"),
                {(item.subject_id, item.field) for item in queue},
            )


class MatchingReportTests(unittest.TestCase):
    def test_report_counts_links_occurrences_and_unsupported_links(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))
            reviewed = bind_concept_to_element(
                "10001",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10001.png"},
                review_state="reviewed",
                match_method="exact_sha256",
            )
            pending = bind_concept_to_element(
                "10002",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10002.png"},
                review_state="needs_review",
                match_method="perceptual_hash",
            )
            unsupported = bind_concept_to_element(
                "99999",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/missing.png"},
                review_state="reviewed",
            )

            report = matching_report(
                registry,
                [reviewed, pending, unsupported],
                registry.occurrences,
            )

            self.assertEqual(report["elements_total"], 2)
            self.assertEqual(report["reviewed_links"], 2)
            self.assertEqual(report["pending_links"], 1)
            self.assertEqual(report["exact_image_links"], 1)
            self.assertEqual(report["perceptual_image_links"], 1)
            self.assertEqual(report["unsupported_links"], 1)
            self.assertEqual(report["unmatched_elements"], 0)
            self.assertEqual(report["occurrences"]["matched"], 1)
            self.assertEqual(report["review_queue_count"], 2)


class LoadLinksTests(unittest.TestCase):
    def test_reviewed_links_json_loads_into_typed_links(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "links.json"
            path.write_text(
                json.dumps(
                    {
                        "links": [
                            {
                                "element_id": "10001",
                                "concept_id": "bk1:brick:2x2:brown",
                                "match_method": "exact_sha256",
                                "match_evidence": {
                                    "inventory_image": "parts/10001.png",
                                    "callout_image": "callout.png",
                                },
                                "confidence": 1.0,
                                "review_state": "reviewed",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            links = load_links(path)

            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].element_id, "10001")
            self.assertEqual(links[0].match_method, "exact_sha256")
            self.assertEqual(links[0].review_state, "reviewed")


class RealInventoryMatchingTests(unittest.TestCase):
    def test_real_seed_loads_all_assets_and_queues_links_deterministically(self) -> None:
        seed_path = REPO_ROOT / "data/media/build/parts/_vocabulary.seed.json"
        assets_root = REPO_ROOT / "data/media/build"
        if not seed_path.is_file():
            self.skipTest("local part vocabulary seed is unavailable")
        registry = load_vocabulary(seed_path)

        assets = load_inventory_assets(registry, assets_root)
        report = matching_report(registry, [], registry.occurrences)

        self.assertEqual(len(registry.parts), 277)
        self.assertEqual(len(assets), 277)
        self.assertEqual(report["elements_total"], 277)
        self.assertEqual(report["unmatched_elements"], 277)
        self.assertEqual(report["unsupported_links"], 0)
        self.assertEqual(
            report,
            matching_report(registry, [], registry.occurrences),
        )


class BindConceptToElementTests(unittest.TestCase):
    def test_reviewed_link_keeps_method_confidence_and_source_evidence(self) -> None:
        evidence = {
            "inventory_image": "data/media/build/parts/10001.png",
            "callout_image": "data/media/build/build-visual-2/page-1-step-01.png",
            "text_span": "Place a brown 2x2 brick.",
            "doc_id": "build-text-1",
            "page": 5,
        }

        link = bind_concept_to_element(
            "10001",
            "bk1:brick:2x2:brown",
            evidence,
            review_state="reviewed",
            match_method="exact_sha256",
            confidence=1.0,
        )

        self.assertEqual(link.element_id, "10001")
        self.assertEqual(link.concept_id, "bk1:brick:2x2:brown")
        self.assertEqual(link.match_method, "exact_sha256")
        self.assertEqual(link.confidence, 1.0)
        self.assertEqual(link.review_state, "reviewed")
        self.assertEqual(dict(link.match_evidence), evidence)

    def test_link_without_source_evidence_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            bind_concept_to_element(
                "10001",
                "bk1:brick:2x2:brown",
                {"confidence": 1.0},
                review_state="reviewed",
            )

    def test_conflicting_text_constraints_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))

            with self.assertRaises(ValueError):
                bind_concept_to_element(
                    "10001",
                    "bk1:plate:1x2:brown",
                    {"inventory_image": "parts/10001.png"},
                    review_state="reviewed",
                    registry=registry,
                )

    def test_missing_element_attributes_downgrade_the_link_to_review(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            registry = load_vocabulary(write_matching_seed(Path(temp_dir)))

            link = bind_concept_to_element(
                "10002",
                "bk1:brick:2x2:brown",
                {"inventory_image": "parts/10002.png"},
                review_state="reviewed",
                registry=registry,
            )

            self.assertEqual(link.review_state, "needs_review")
