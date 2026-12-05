from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.extended_extraction import load_extended_extraction  # noqa: E402
from bioglow.source_register import load_source_register  # noqa: E402
from bioglow.visual_descriptions import (  # noqa: E402
    OMITTED_BLANK_LAYER_IDS,
    VisualDescriptionError,
    build_visual_descriptions,
    load_visual_descriptions,
    write_visual_descriptions,
)

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
EXTRACTION_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-extraction.json"
)
DESCRIPTION_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-visual-descriptions.json"
)


class VisualDescriptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.extraction = load_extended_extraction(EXTRACTION_PATH, cls.register)
        cls.raw = json.loads(DESCRIPTION_PATH.read_text(encoding="utf-8"))
        cls.batch = load_visual_descriptions(DESCRIPTION_PATH, cls.extraction)

    def load_modified(self, raw: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "descriptions.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_visual_descriptions(path, self.extraction)

    def test_covers_every_reviewed_text_missing_layer(self) -> None:
        missing = {
            layer.layer_id
            for layer in self.extraction.layers
            if layer.text_method == "none"
        }
        described = {item.layer_id for item in self.batch.descriptions}
        omitted = set(OMITTED_BLANK_LAYER_IDS)

        self.assertEqual(described, missing - omitted)
        self.assertEqual(len(described), 6)
        self.assertEqual(len(missing), 8)
        self.assertEqual(
            self.batch.summary["text_missing_layer_count"], 8
        )
        self.assertEqual(
            set(self.batch.summary["omitted_blank_layer_ids"]), omitted
        )

    def test_descriptions_preserve_image_hash_and_locator(self) -> None:
        layers = {layer.layer_id: layer for layer in self.extraction.layers}
        for item in self.batch.descriptions:
            layer = layers[item.layer_id]
            self.assertEqual(item.source_id, layer.source_id)
            self.assertEqual(item.image_sha256, layer.image_sha256)
            self.assertEqual(item.image_path, layer.image_path)
            self.assertEqual(item.locator, layer.locator)
            self.assertEqual(item.method, "visual_review")
            self.assertEqual(item.review_state, "reviewed")
            self.assertTrue(item.short_description)
            self.assertFalse(hasattr(item, "bioglow_alignment"))
            self.assertFalse(hasattr(item, "ocr_text"))

    def test_owner_approval_is_recorded_for_all_six(self) -> None:
        self.assertEqual(self.batch.summary["reviewed_layers"], 6)
        self.assertEqual(self.batch.summary["needs_review_layers"], 0)
        self.assertEqual(self.batch.approval["reviewer"], "owner")
        self.assertEqual(self.batch.approval["date"], "2026-12-05")
        self.assertTrue(self.batch.approval["statement"])
        self.assertEqual(
            {item.review_state for item in self.batch.descriptions},
            {"reviewed"},
        )

    def test_blank_pages_are_explicitly_omitted(self) -> None:
        self.assertEqual(
            {item.layer_id for item in self.batch.descriptions}
            & set(OMITTED_BLANK_LAYER_IDS),
            set(),
        )
        self.assertEqual(self.batch.summary["blank_layers"], 0)
        self.assertEqual(self.batch.summary["omitted_blank_layer_count"], 2)
        self.assertEqual(
            set(self.batch.summary["omitted_blank_layer_ids"]),
            {"ELR-053#p003", "ELR-053#p004"},
        )

    def test_loader_rejects_unknown_layer_and_duplicate(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["layer_id"] = "ELR-999#p001"
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"].append(copy.deepcopy(raw["descriptions"][0]))
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

    def test_loader_rejects_hash_or_locator_mismatch(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["image_sha256"] = "0" * 64
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["locator"] = {}
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

    def test_loader_rejects_missing_approval_or_bad_review_state(self) -> None:
        raw = copy.deepcopy(self.raw)
        del raw["approval"]
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["approval"]["reviewer"] = ""
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["review_state"] = "needs_review"
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

    def test_loader_rejects_ocr_or_alignment_leak(self) -> None:
        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["ocr_text"] = "inferred text"
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

        raw = copy.deepcopy(self.raw)
        raw["descriptions"][0]["bioglow_alignment"] = "curriculum_aligned"
        with self.assertRaises(VisualDescriptionError):
            self.load_modified(raw)

    def test_build_is_deterministic_and_leaves_extraction_unchanged(self) -> None:
        before = EXTRACTION_PATH.read_bytes()
        first = build_visual_descriptions(self.extraction)
        second = build_visual_descriptions(self.extraction)

        self.assertEqual(first.descriptions, second.descriptions)
        self.assertEqual(first.summary, second.summary)
        self.assertEqual(EXTRACTION_PATH.read_bytes(), before)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "descriptions.json"
            write_visual_descriptions(self.batch, path)
            first = path.read_bytes()
            write_visual_descriptions(self.batch, path)
            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
