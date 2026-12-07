from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.extended_extraction import (  # noqa: E402
    ExtendedExtractionError,
    build_extended_extraction,
    load_extended_extraction,
    write_extended_extraction,
)
from bioglow.manifest import sha256_file  # noqa: E402
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
ARTIFACT_PATH = REPO_ROOT / "data" / "ontology" / "extended-learning-extraction.json"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


def write_pdf(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open()
    first = document.new_page()
    first.insert_text((72, 72), "A source text page for extraction.", fontsize=12)
    document.new_page()
    document.save(path)
    document.close()


def register_fixture(path: Path, *, approval: str = "approved_for_processing") -> Path:
    digest = sha256_file(path)
    raw = {
        "schema_version": "1.0",
        "register_id": "test-extended-sources",
        "scope": "sources",
        "manifest_policy": {
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        "sources": [
            {
                "source_id": "ELR-001",
                "path": "sources/test.pdf",
                "sha256": digest,
                "size": path.stat().st_size,
                "format": "pdf",
                "kind": "pdf",
                "counts": {"page_count": 2},
                "aliases": [],
                "duplicate_of": None,
                "related_to": [],
                "audience": {
                    "declared": "learner",
                    "inferred": "learner",
                    "confidence": "high",
                    "review_state": "inferred_needs_owner_review",
                },
                "authority": "supplemental_or_archived_not_bioglow_authority",
                "source_role": "Supplemental activity",
                "rights_state": (
                    "approved"
                    if approval == "approved_for_processing"
                    else "unknown_requires_owner_review"
                ),
                "approval_state": approval,
                "provenance_state": "owner_approved",
                "safety_state": "owner_confirmed_child_safe",
                "approval_evidence": {
                    "reviewer": "owner",
                    "date": "2026-12-05",
                    "scope": "test",
                },
                "extraction_method": "native_pdf_text",
                "text_extraction_status": "complete",
                "ocr_status": "not_run",
                "image_layer_status": "not_extracted",
                "visual_review_status": "not_visually_reviewed",
                "meaningful_unit_count": 1,
                "grouped_variant_count": 0,
                "coverage_status": "triaged",
                "residual_scope": {},
                "disposition": "activity_or_reference_review",
                "disposition_rationale": "Candidate only.",
                "review_state": "needs_review",
            }
        ],
    }
    out = path.parent / "register.json"
    out.write_text(json.dumps(raw), encoding="utf-8")
    return out


class ExtendedExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.pdf = self.root / "sources" / "test.pdf"
        write_pdf(self.pdf)
        self.register = load_source_register(register_fixture(self.pdf))

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_native_text_ocr_and_page_image_layers(self) -> None:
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

        batch = build_extended_extraction(
            self.register,
            self.root,
            self.root / "media",
            ocr_runner=runner,
        )

        self.assertEqual(batch.summary["source_count"], 1)
        self.assertEqual(batch.summary["layer_count"], 2)
        self.assertEqual(len(calls), 1)
        layers = {layer.layer_id: layer for layer in batch.layers}
        first = layers["ELR-001#p001"]
        second = layers["ELR-001#p002"]
        self.assertEqual(first.text_method, "native")
        self.assertIn("source text page", first.text.lower())
        self.assertEqual(second.text_method, "ocr")
        self.assertEqual(second.ocr_text, "OCR page two")
        self.assertEqual(second.ocr_confidence, 0.9)
        self.assertIsNotNone(second.image_path)
        self.assertTrue((self.root / second.image_path).is_file())
        self.assertIsNotNone(second.image_sha256)
        self.assertEqual(second.review_state, "needs_review")
        self.assertFalse(hasattr(second, "visual_message"))
        self.assertEqual(batch.sources[0].image_layer_status, "extracted")
        self.assertEqual(batch.sources[0].ocr_status, "complete")

    def test_no_ocr_runner_records_explicit_gap(self) -> None:
        before = self.pdf.read_bytes()
        batch = build_extended_extraction(
            self.register, self.root, self.root / "media"
        )
        self.assertEqual(batch.sources[0].ocr_status, "not_run")
        self.assertIn("unavailable", batch.sources[0].failure_reason or "")
        self.assertEqual(self.pdf.read_bytes(), before)

    def test_write_and_load_round_trip_is_deterministic(self) -> None:
        batch = build_extended_extraction(
            self.register, self.root, self.root / "media"
        )
        out = self.root / "report" / "extraction.json"
        write_extended_extraction(batch, out)
        first = out.read_bytes()
        write_extended_extraction(batch, out)
        self.assertEqual(first, out.read_bytes())
        loaded = load_extended_extraction(out, self.register)
        self.assertEqual(loaded.layers, batch.layers)
        self.assertEqual(loaded.sources, batch.sources)

    def test_rejects_unapproved_register(self) -> None:
        unapproved = load_source_register(
            register_fixture(self.pdf, approval="not_approved_for_bioglow_use")
        )
        with self.assertRaises(ExtendedExtractionError):
            build_extended_extraction(
                unapproved, self.root, self.root / "media"
            )

    def test_loader_rejects_visual_interpretation_or_bad_status(self) -> None:
        batch = build_extended_extraction(
            self.register, self.root, self.root / "media"
        )
        out = self.root / "report" / "extraction.json"
        write_extended_extraction(batch, out)
        raw = json.loads(out.read_text(encoding="utf-8"))
        raw["layers"][0]["visual_message"] = "A meaningful diagram"
        out.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(ExtendedExtractionError):
            load_extended_extraction(out, self.register)

        raw = json.loads(out.read_text(encoding="utf-8"))
        raw["sources"][0]["ocr_status"] = "made_up"
        out.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(ExtendedExtractionError):
            load_extended_extraction(out, self.register)


class ExtendedExtractionCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.batch = load_extended_extraction(ARTIFACT_PATH, cls.register)

    def test_all_approved_sources_are_extracted(self) -> None:
        self.assertEqual(len(self.batch.sources), 57)
        self.assertEqual(
            {source.source_id for source in self.batch.sources},
            {
                source.source_id
                for source in self.register.sources
                if source.approval_state == "approved_for_processing"
            },
        )
        self.assertEqual(self.batch.summary["source_count"], 57)
        self.assertGreater(self.batch.summary["layer_count"], 0)
        self.assertGreater(self.batch.summary["text_ocr_layers"], 0)
        self.assertEqual(self.batch.summary["reviewed_layers"], 0)

    def test_pdf_image_layers_and_nonrenderable_gaps_are_explicit(self) -> None:
        by_format = {source.format: [] for source in self.batch.sources}
        for source in self.batch.sources:
            by_format[source.format].append(source)
        self.assertTrue(all(
            source.image_layer_status == "extracted"
            for source in by_format["pdf"]
        ))
        self.assertTrue(all(
            source.image_layer_status == "not_extracted"
            for source in by_format["pptx"] + by_format["xlsx"]
        ))
        self.assertTrue(all(
            source.ocr_status
            in {
                "not_required",
                "not_run",
                "complete",
                "partial",
                "unavailable",
                "not_applicable",
            }
            for source in self.batch.sources
        ))

    def test_layers_are_source_located_and_not_child_released(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        for layer in self.batch.layers:
            source = by_id[layer.source_id]
            self.assertTrue(layer.locator)
            self.assertEqual(layer.review_state, "needs_review")
            self.assertIsNone(
                getattr(layer, "visual_message", None),
                layer.layer_id,
            )
            if layer.source_id in {s.source_id for s in self.batch.sources}:
                self.assertEqual(source.approval_state, "approved_for_processing")
        self.assertFalse(self.batch.summary["reviewed_layers"])

    def test_manifest_and_semantic_artifacts_are_untouched(self) -> None:
        before = MANIFEST_PATH.read_bytes()
        _ = load_extended_extraction(ARTIFACT_PATH, self.register)
        self.assertEqual(MANIFEST_PATH.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
