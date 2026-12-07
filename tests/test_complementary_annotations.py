from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.complementary_annotations import (  # noqa: E402
    OMITTED_LAYER_IDS,
    ComplementaryAnnotationError,
    build_complementary_annotations,
    load_complementary_annotations,
    replace_snapshot_annotations,
    write_complementary_annotations,
)
from bioglow.complementary_visual_seeds import (  # noqa: E402
    DESCRIPTION_SEEDS,
)
from bioglow.manifest import sha256_file  # noqa: E402
from bioglow.source_register import (  # noqa: E402
    Snapshot,
    SourceRegister,
    load_source_register,
)

REGISTER_PATH = REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
ANNOTATION_PATH = REPO_ROOT / "data" / "ontology" / "complementary-page-annotations.json"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


class ComplementaryAnnotationCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.raw = json.loads(ANNOTATION_PATH.read_text(encoding="utf-8"))
        cls.batch = load_complementary_annotations(ANNOTATION_PATH, cls.register)

    def load_modified(self, raw: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_complementary_annotations(path, self.register)

    def test_all_nine_snapshots_and_pages_are_covered(self) -> None:
        self.assertEqual(len(self.batch.snapshots), 9)
        self.assertEqual(
            {item.snapshot_id for item in self.batch.snapshots},
            {item.snapshot_id for item in self.register.snapshots},
        )
        self.assertEqual(self.batch.summary["snapshot_count"], 9)
        self.assertEqual(
            self.batch.summary["page_layer_count"],
            sum(item.page_count for item in self.batch.snapshots),
        )
        for snapshot in self.batch.snapshots:
            self.assertIn(snapshot.storage, {"metadata_only", "private_cache"})
            self.assertTrue(snapshot.prepared_pdf_path.startswith("data/cache/complementary/"))

    def test_pdf_snapshot_hashes_match_the_register(self) -> None:
        registered = {item.snapshot_id: item for item in self.register.snapshots}
        for snapshot in self.batch.snapshots:
            item = registered[snapshot.snapshot_id]
            self.assertEqual(snapshot.content_hash, item.content_hash)
            if item.media_type == "application/pdf":
                self.assertEqual(snapshot.prepared_pdf_sha256, item.content_hash)

    def test_snapshot_replacement_updates_only_selected_snapshot(self) -> None:
        snapshot_id = "XLR-005-S002"
        changed_pdf_hash = "f" * 64
        changed_image_hash = "e" * 64
        target_snapshot = next(
            item for item in self.batch.snapshots if item.snapshot_id == snapshot_id
        )
        replacement_snapshots = (
            replace(target_snapshot, prepared_pdf_sha256=changed_pdf_hash),
        )
        replacement_layers = tuple(
            replace(layer, image_sha256=changed_image_hash)
            if layer.layer_id == f"{snapshot_id}#p002"
            else layer
            for layer in self.batch.layers
            if layer.snapshot_id == snapshot_id
        )
        replacement_descriptions = tuple(
            replace(item, image_sha256=changed_image_hash)
            if item.layer_id == f"{snapshot_id}#p002"
            else item
            for item in self.batch.descriptions
            if item.snapshot_id == snapshot_id
        )
        replacement_regions = tuple(
            replace(item, image_sha256=changed_image_hash)
            if item.layer_id == f"{snapshot_id}#p002"
            else item
            for item in self.batch.regions
            if item.snapshot_id == snapshot_id
        )
        replacement = replace(
            self.batch,
            snapshots=replacement_snapshots,
            layers=replacement_layers,
            assets=tuple(
                item for item in self.batch.assets if item.snapshot_id == snapshot_id
            ),
            descriptions=replacement_descriptions,
            regions=replacement_regions,
        )

        updated = replace_snapshot_annotations(
            self.batch, replacement, snapshot_id
        )

        updated_snapshot = next(
            item for item in updated.snapshots if item.snapshot_id == snapshot_id
        )
        self.assertEqual(updated_snapshot.prepared_pdf_sha256, changed_pdf_hash)
        updated_layer = next(
            item for item in updated.layers if item.layer_id == f"{snapshot_id}#p002"
        )
        self.assertEqual(updated_layer.image_sha256, changed_image_hash)
        self.assertEqual(
            len(updated.snapshots), len(self.batch.snapshots)
        )
        self.assertEqual(
            {item.snapshot_id for item in updated.snapshots},
            {item.snapshot_id for item in self.batch.snapshots},
        )
        for layer in updated.layers:
            if layer.snapshot_id != snapshot_id:
                self.assertEqual(
                    layer,
                    next(
                        original
                        for original in self.batch.layers
                        if original.layer_id == layer.layer_id
                    ),
                )
        self.assertEqual(
            updated.summary["snapshot_count"], self.batch.summary["snapshot_count"]
        )
        self.assertEqual(
            updated.summary["page_layer_count"], len(updated.layers)
        )

    def test_snapshot_replacement_rejects_source_snapshot_drift(self) -> None:
        snapshot_id = "XLR-005-S002"
        target = next(
            item for item in self.batch.snapshots if item.snapshot_id == snapshot_id
        )
        replacement = replace(
            self.batch,
            snapshots=(replace(target, content_hash="0" * 64),),
            layers=tuple(
                item for item in self.batch.layers if item.snapshot_id == snapshot_id
            ),
            assets=tuple(
                item for item in self.batch.assets if item.snapshot_id == snapshot_id
            ),
            descriptions=tuple(
                item
                for item in self.batch.descriptions
                if item.snapshot_id == snapshot_id
            ),
            regions=tuple(
                item for item in self.batch.regions if item.snapshot_id == snapshot_id
            ),
        )
        with self.assertRaises(ComplementaryAnnotationError):
            replace_snapshot_annotations(self.batch, replacement, snapshot_id)

    def test_page_layers_have_locators_and_text_bounds(self) -> None:
        for layer in self.batch.layers:
            self.assertEqual(layer.review_state, "needs_review")
            self.assertIn(layer.text_method, {"native", "ocr", "none"})
            self.assertGreater(layer.width, 0)
            self.assertGreater(layer.height, 0)
            self.assertEqual(
                layer.locator["bbox"],
                [0.0, 0.0, layer.width, layer.height],
            )
            self.assertTrue(layer.image_path.startswith("data/cache/complementary/"))
            self.assertEqual(len(layer.image_sha256), 64)
            for block in layer.text_blocks:
                self.assertGreaterEqual(block.bbox[0], 0)
                self.assertGreaterEqual(block.bbox[1], 0)
                self.assertLessEqual(block.bbox[2], layer.width + 0.01)
                self.assertLessEqual(block.bbox[3], layer.height + 0.01)
                for span in block.spans:
                    self.assertGreaterEqual(span.bbox[0], 0)
                    self.assertGreaterEqual(span.bbox[1], 0)
                    self.assertLessEqual(span.bbox[2], layer.width + 0.01)
                    self.assertLessEqual(span.bbox[3], layer.height + 0.01)
            if layer.text_method == "native":
                self.assertTrue(layer.text)
            for block in layer.text_blocks:
                if layer.text_method == "native":
                    self.assertIsNone(block.confidence)

    def test_image_assets_have_page_boxes_and_hashes(self) -> None:
        layers = {layer.layer_id: layer for layer in self.batch.layers}
        self.assertEqual(self.batch.summary["image_asset_count"], len(self.batch.assets))
        for asset in self.batch.assets:
            layer = layers[asset.layer_id]
            self.assertEqual(asset.snapshot_id, layer.snapshot_id)
            self.assertEqual(asset.source_id, layer.source_id)
            self.assertGreaterEqual(asset.bbox[0], 0)
            self.assertGreaterEqual(asset.bbox[1], 0)
            self.assertLessEqual(asset.bbox[2], layer.width + 0.01)
            self.assertLessEqual(asset.bbox[3], layer.height + 0.01)
            self.assertAlmostEqual(
                asset.bbox_normalized[0],
                asset.bbox[0] / layer.width,
                places=5,
            )
            self.assertAlmostEqual(
                asset.bbox_normalized[3],
                asset.bbox[3] / layer.height,
                places=5,
            )
            self.assertEqual(len(asset.image_sha256), 64)
            self.assertTrue(asset.image_path.startswith("data/cache/complementary/"))

    def test_descriptions_and_regions_are_linked(self) -> None:
        layers = {layer.layer_id: layer for layer in self.batch.layers}
        assets = {asset.asset_id: asset for asset in self.batch.assets}
        self.assertEqual(len(self.batch.descriptions), 48)
        self.assertEqual(len(self.batch.regions), 103)
        self.assertEqual(
            {item.layer_id for item in self.batch.descriptions},
            set(DESCRIPTION_SEEDS),
        )
        for description in self.batch.descriptions:
            layer = layers[description.layer_id]
            self.assertEqual(description.image_sha256, layer.image_sha256)
            self.assertEqual(description.locator, layer.locator)
            self.assertEqual(description.method, "visual_review")
            self.assertEqual(description.review_state, "needs_review")
            self.assertTrue(description.short_description)
            self.assertTrue(description.elements)
        for region in self.batch.regions:
            description = next(
                item
                for item in self.batch.descriptions
                if item.description_id == region.description_id
            )
            layer = layers[region.layer_id]
            self.assertEqual(region.layer_id, description.layer_id)
            self.assertEqual(region.image_sha256, layer.image_sha256)
            self.assertTrue(region.label)
            self.assertGreaterEqual(region.bbox[0], 0)
            self.assertGreaterEqual(region.bbox[1], 0)
            self.assertLessEqual(region.bbox[2], layer.width + 0.01)
            self.assertLessEqual(region.bbox[3], layer.height + 0.01)
            if region.asset_id is not None:
                asset = assets[region.asset_id]
                self.assertEqual(asset.layer_id, region.layer_id)
                self.assertEqual(region.asset_sha256, asset.image_sha256)

    def test_blank_page_is_explicitly_omitted(self) -> None:
        omitted = set(OMITTED_LAYER_IDS)
        self.assertEqual(omitted, {"XLR-004-S002#p006"})
        self.assertEqual(set(self.batch.summary["omitted_layer_ids"]), omitted)
        self.assertFalse(omitted & {item.layer_id for item in self.batch.descriptions})
        self.assertEqual(self.batch.summary["omitted_layer_count"], 1)

    def test_full_text_and_rights_safe_storage_decision(self) -> None:
        self.assertTrue(self.batch.owner_decisions["full_derived_text"])
        self.assertEqual(self.batch.owner_decisions["reviewer"], "owner")
        self.assertFalse(self.batch.storage_policy["committed_media"])
        self.assertFalse(self.batch.storage_policy["manifest_mutated"])
        self.assertFalse(self.batch.storage_policy["source_approved"])
        self.assertFalse(self.batch.storage_policy["unit_approved"])
        for layer in self.batch.layers:
            if layer.text_method != "none":
                self.assertTrue(layer.text)
            self.assertNotIn("docs/source/", layer.image_path)
        for asset in self.batch.assets:
            self.assertNotIn("docs/source/", asset.image_path)

    def test_no_interpretation_or_direct_link_leaks(self) -> None:
        for item in self.batch.descriptions:
            self.assertFalse(hasattr(item, "ocr_text"))
            self.assertFalse(hasattr(item, "bioglow_alignment"))
            self.assertFalse(hasattr(item, "outcome_ids"))
            self.assertFalse(hasattr(item, "session_ids"))
        for item in self.batch.regions:
            self.assertFalse(hasattr(item, "bioglow_alignment"))
            self.assertFalse(hasattr(item, "outcome_ids"))
            self.assertFalse(hasattr(item, "session_ids"))

    def test_loader_rejects_snapshot_and_storage_drift(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["snapshots"][0]["snapshot_id"] = "XLR-999-S999"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["snapshots"][0]["storage"] = "tracked"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["storage_policy"]["source_approved"] = True
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["owner_decisions"]["full_derived_text"] = False
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

    def test_loader_rejects_geometry_and_identity_drift(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["layers"][0]["text_method"] = "made_up"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["assets"][0]["bbox_normalized"] = [0.1, 0.1, 0.2, 0.2]
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["regions"][0]["bbox"] = [0, 0, 10_000, 10_000]
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["layers"].append(copy.deepcopy(raw["layers"][0]))
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

    def test_loader_rejects_description_drift_and_leaks(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["image_sha256"] = "0" * 64
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["review_state"] = "approved"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["bioglow_alignment"] = "curriculum_aligned"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["regions"][0]["asset_id"] = "XLR-999-S999#p001#img01"
        with self.assertRaises(ComplementaryAnnotationError):
            self.load_modified(raw)

    def test_load_and_write_are_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "annotations.json"
            write_complementary_annotations(self.batch, path)
            first = path.read_bytes()
            write_complementary_annotations(self.batch, path)
            self.assertEqual(first, path.read_bytes())
            loaded = load_complementary_annotations(path, self.register)
            self.assertEqual(loaded.snapshots, self.batch.snapshots)
            self.assertEqual(loaded.layers, self.batch.layers)
            self.assertEqual(loaded.assets, self.batch.assets)
            self.assertEqual(loaded.descriptions, self.batch.descriptions)
            self.assertEqual(loaded.regions, self.batch.regions)

    def test_manifest_is_untouched(self) -> None:
        before = MANIFEST_PATH.read_bytes()
        _ = load_complementary_annotations(ANNOTATION_PATH, self.register)
        self.assertEqual(MANIFEST_PATH.read_bytes(), before)


def write_fixture_pdf(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    first = document.new_page()
    first.insert_text((72, 72), "A source text page for annotation.", fontsize=12)
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 150), 0)
    pixmap.set_rect(pixmap.irect, (200, 30, 30))
    first.insert_image(
        pymupdf.Rect(72, 150, 400, 400),
        stream=pixmap.tobytes("png"),
    )
    document.new_page()
    document.save(path)
    document.close()


def register_fixture(path: Path) -> SourceRegister:
    snapshot = Snapshot(
        snapshot_id="XLR-001-S001",
        source_id="XLR-001",
        url="https://example.com/source.pdf",
        retrieved_at="2026-12-05T00:00:00Z",
        http_status=200,
        media_type="application/pdf",
        content_hash=sha256_file(path),
        storage="private_cache",
        rights_state="pending",
        approval_state="candidate",
        review_state="needs_review",
        locator={"scope": "test"},
    )
    return SourceRegister(
        schema_version="1.1",
        register_id="test-complementary",
        scope="test",
        manifest_policy={
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        sources=(),
        summary={},
        processing_outcomes={},
        source_families=(),
        snapshots=(snapshot,),
    )


class ComplementaryAnnotationBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.pdf = self.root / "sources" / "source.pdf"
        write_fixture_pdf(self.pdf)
        self.register = register_fixture(self.pdf)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_native_and_ocr_pages_with_assets(self) -> None:
        calls: list[list[Path]] = []

        def runner(paths):
            calls.append(list(paths))
            return {
                2: [
                    {
                        "bbox": [0, 0, 100, 20],
                        "text": "OCR page two",
                        "confidence": 0.9,
                        "type": "text",
                    }
                ]
            }

        batch = build_complementary_annotations(
            self.register,
            {"XLR-001-S001": self.pdf},
            self.root / "media",
            root=self.root,
            ocr_runner=runner,
            seeds={},
            omitted_layer_ids=(),
        )

        self.assertEqual(len(calls), 1)
        self.assertEqual(len(batch.layers), 2)
        layers = {layer.layer_id: layer for layer in batch.layers}
        first = layers["XLR-001-S001#p001"]
        second = layers["XLR-001-S001#p002"]
        self.assertEqual(first.text_method, "native")
        self.assertIn("source text page", first.text.lower())
        self.assertTrue(first.text_blocks)
        self.assertEqual(second.text_method, "ocr")
        self.assertEqual(second.text, "OCR page two")
        self.assertTrue(second.text_blocks)
        self.assertEqual(second.text_blocks[0].confidence, 0.9)
        self.assertEqual(len(batch.assets), 1)
        asset = batch.assets[0]
        self.assertEqual(asset.layer_id, first.layer_id)
        self.assertGreater(asset.width_px, 0)
        self.assertGreater(asset.height_px, 0)
        self.assertTrue((self.root / asset.image_path).is_file())
        self.assertEqual(
            sha256_file(self.root / first.image_path),
            first.image_sha256,
        )

    def test_build_is_deterministic(self) -> None:
        first = build_complementary_annotations(
            self.register,
            {"XLR-001-S001": self.pdf},
            self.root / "media",
            root=self.root,
            seeds={},
            omitted_layer_ids=(),
        )
        second = build_complementary_annotations(
            self.register,
            {"XLR-001-S001": self.pdf},
            self.root / "media",
            root=self.root,
            seeds={},
            omitted_layer_ids=(),
        )
        self.assertEqual(first.layers, second.layers)
        self.assertEqual(first.assets, second.assets)
        self.assertEqual(first.summary, second.summary)


if __name__ == "__main__":
    unittest.main()
