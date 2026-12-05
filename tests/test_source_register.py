from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.source_register import (  # noqa: E402
    SourceRegister,
    SourceRegisterError,
    build_source_register,
    load_source_register,
    write_source_register,
)

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
RESEARCH_PATH = (
    REPO_ROOT
    / "docs"
    / "research"
    / "2026-12-05-extended-learning-resources-evidence-register.json"
)
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


def source_record() -> dict:
    return {
        "source_id": "ELR-001",
        "path": "sources/example.pdf",
        "sha256": "a" * 64,
        "size": 123,
        "format": "pdf",
        "kind": "pdf",
        "counts": {"page_count": 1},
        "aliases": [],
        "duplicate_of": None,
        "related_to": [],
        "audience": {
            "declared": None,
            "inferred": "unknown",
            "confidence": "low",
            "review_state": "inferred_needs_owner_review",
        },
        "authority": "supplemental_or_archived_not_bioglow_authority",
        "source_role": "Supplemental visual/template/reference",
        "rights_state": "approved",
        "approval_state": "approved_for_processing",
        "provenance_state": "owner_approved",
        "safety_state": "owner_confirmed_child_safe",
        "approval_evidence": {
            "reviewer": "owner",
            "date": "2026-12-05",
            "scope": "test fixture",
            "statement": "Owner confirms permitted use and child safety."
        },
        "extraction_method": "native_pdf_text",
        "text_extraction_status": "complete",
        "ocr_status": "not_run",
        "image_layer_status": "not_extracted",
        "visual_review_status": "not_visually_reviewed",
        "meaningful_unit_count": 1,
        "grouped_variant_count": 0,
        "coverage_status": "triaged_not_approved",
        "residual_scope": {},
        "disposition": "visual_review_required",
        "disposition_rationale": "Candidate only after owner review.",
        "review_state": "needs_review",
    }


def minimal_register() -> dict:
    return {
        "schema_version": "1.0",
        "register_id": "test-extended-sources",
        "scope": "sources",
        "manifest_policy": {
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        "sources": [source_record()],
    }


def write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class SourceRegisterLoaderTests(unittest.TestCase):
    def test_loads_valid_register(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", minimal_register())

            register = load_source_register(path)

            self.assertIsInstance(register, SourceRegister)
            self.assertEqual(register.register_id, "test-extended-sources")
            self.assertEqual(len(register.sources), 1)
            source = register.sources[0]
            self.assertEqual(source.source_id, "ELR-001")
            self.assertEqual(source.audience.declared, None)
            self.assertFalse(register.manifest_policy["mutates_manifest"])
            self.assertTrue(
                register.processing_outcomes["register_statuses_are_pre_processing"]
            )
            self.assertIn(
                "extended-learning-extraction.json",
                register.processing_outcomes["extraction_artifact"],
            )

    def test_rejects_duplicate_source_ids(self) -> None:
        raw = minimal_register()
        raw["sources"].append(copy.deepcopy(raw["sources"][0]))

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_absolute_or_parent_relative_paths(self) -> None:
        for bad_path in ("C:/source.pdf", "../source.pdf", "/source.pdf"):
            with self.subTest(path=bad_path):
                raw = minimal_register()
                raw["sources"][0]["path"] = bad_path
                with tempfile.TemporaryDirectory() as temp_dir:
                    path = write_json(Path(temp_dir) / "register.json", raw)
                    with self.assertRaises(SourceRegisterError):
                        load_source_register(path)

    def test_rejects_invalid_hash(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["sha256"] = "not-a-hash"

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_unknown_audience_value(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["audience"]["declared"] = "child"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_accepts_caregiver_audience_after_contract_1_2(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["audience"]["declared"] = "caregiver"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            register = load_source_register(path)
            self.assertEqual(register.sources[0].audience.declared, "caregiver")

    def test_rejects_duplicate_hash_without_canonical(self) -> None:
        raw = minimal_register()
        duplicate = copy.deepcopy(raw["sources"][0])
        duplicate["source_id"] = "ELR-002"
        duplicate["path"] = "sources/copy.pdf"
        raw["sources"].append(duplicate)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_duplicate_hash_with_duplicate_of_and_alias_is_accepted(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["aliases"] = ["sources/copy.pdf"]
        duplicate = copy.deepcopy(raw["sources"][0])
        duplicate["source_id"] = "ELR-002"
        duplicate["path"] = "sources/copy.pdf"
        duplicate["duplicate_of"] = "ELR-001"
        duplicate["aliases"] = []
        raw["sources"].append(duplicate)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            register = load_source_register(path)
            self.assertEqual(register.sources[1].duplicate_of, "ELR-001")

    def test_rejects_dangling_related_source(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["related_to"] = ["ELR-999"]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_manifest_mutation(self) -> None:
        raw = minimal_register()
        raw["manifest_policy"]["mutates_manifest"] = True

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_approval_without_reviewed_state(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["approval_state"] = "approved"

        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_accepts_processing_approval_with_pending_content_review(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", minimal_register())
            source = load_source_register(path).sources[0]

        self.assertEqual(source.rights_state, "approved")
        self.assertEqual(source.approval_state, "approved_for_processing")
        self.assertEqual(source.safety_state, "owner_confirmed_child_safe")
        self.assertEqual(source.review_state, "needs_review")


class ExtendedSourceRegisterCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.research = json.loads(RESEARCH_PATH.read_text(encoding="utf-8"))

    def test_every_research_source_is_accounted_for(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        research = {item["id"]: item for item in self.research["resources"]}

        self.assertEqual(set(by_id), set(research))
        self.assertEqual(len(self.register.sources), 57)
        for source_id, item in research.items():
            self.assertEqual(by_id[source_id].path, item["relative_path"])
            self.assertEqual(by_id[source_id].sha256, item["sha256"])
        self.assertEqual(len({source.sha256 for source in self.register.sources}), 57)

    def test_extraction_ocr_and_image_layer_status_are_explicit(self) -> None:
        for source in self.register.sources:
            self.assertIn(
                source.text_extraction_status,
                {"complete", "partial", "not_extracted", "unknown"},
                source.source_id,
            )
            self.assertEqual(source.ocr_status, "not_run", source.source_id)
            self.assertEqual(
                source.image_layer_status, "not_extracted", source.source_id
            )
        self.assertEqual(self.register.summary["ocr_not_run_sources"], 57)
        self.assertEqual(
            self.register.summary["image_layers_not_extracted_sources"], 57
        )

    def test_visual_review_does_not_imply_extracted_image_layers(self) -> None:
        reviewed = [
            source
            for source in self.register.sources
            if "visually_reviewed" in source.visual_review_status
            and "not_visually_reviewed" not in source.visual_review_status
        ]
        self.assertTrue(reviewed)
        for source in reviewed:
            self.assertEqual(source.image_layer_status, "not_extracted")
            self.assertEqual(source.ocr_status, "not_run")

    def test_family_remains_unknown_and_content_review_remains_pending(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}
        family = by_id["ELR-002"]

        self.assertIsNone(family.audience.declared)
        self.assertEqual(family.audience.confidence, "high")
        self.assertEqual(family.visual_review_status, "not_visually_reviewed_text_extraction_only")
        for source in self.register.sources:
            self.assertEqual(source.rights_state, "approved", source.source_id)
            self.assertEqual(
                source.approval_state,
                "approved_for_processing",
                source.source_id,
            )
            self.assertEqual(
                source.safety_state,
                "owner_confirmed_child_safe",
                source.source_id,
            )
            self.assertEqual(source.review_state, "needs_review", source.source_id)
            self.assertTrue(source.approval_evidence, source.source_id)

    def test_related_formats_remain_distinct(self) -> None:
        by_id = {source.source_id: source for source in self.register.sources}

        self.assertNotEqual(by_id["ELR-034"].sha256, by_id["ELR-056"].sha256)
        self.assertIn("ELR-056", by_id["ELR-034"].related_to)
        self.assertIn("ELR-034", by_id["ELR-056"].related_to)
        self.assertEqual(len({by_id[f"ELR-{n:03d}"].sha256 for n in range(19, 29)}), 10)

    def test_residual_and_visual_gaps_remain_explicit(self) -> None:
        with_residual = [
            source for source in self.register.sources if source.residual_scope
        ]
        self.assertTrue(with_residual)
        self.assertTrue(
            any(
                "visual" in source.visual_review_status
                and "not_visually_reviewed" in source.visual_review_status
                for source in self.register.sources
            )
        )
        self.assertEqual(self.register.summary["total_sources"], 57)
        self.assertEqual(self.register.summary["approved_sources"], 0)

    def test_rebuild_is_deterministic_and_manifest_unchanged(self) -> None:
        manifest_before = MANIFEST_PATH.read_bytes()

        first = build_source_register(REPO_ROOT, RESEARCH_PATH)
        second = build_source_register(REPO_ROOT, RESEARCH_PATH)

        self.assertEqual(first.sources, second.sources)
        self.assertEqual(first.summary, second.summary)
        self.assertEqual(MANIFEST_PATH.read_bytes(), manifest_before)

    def test_write_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "register.json"
            write_source_register(self.register, path)
            first = path.read_bytes()
            write_source_register(self.register, path)

            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
