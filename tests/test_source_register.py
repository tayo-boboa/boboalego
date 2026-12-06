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
    register_to_dict,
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


def complementary_register() -> dict:
    return {
        "schema_version": "1.1",
        "register_id": "complementary-learning-resources",
        "scope": "six reviewed external sources",
        "manifest_policy": {
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        "source_families": [
            {
                "source_id": "XLR-001",
                "title": "Rainforest Alliance Environmental Curriculum",
                "publisher": "Rainforest Alliance",
                "canonical_url": (
                    "https://www.rainforest-alliance.org/"
                    "environmental-curriculum"
                ),
                "source_type": "web",
                "source_kind": "supplemental",
                "authority_role": "supplemental",
                "rights_state": "pending",
                "rights_basis": "free_access",
                "license_id": "RA-curriculum-terms",
                "attribution": "Rainforest Alliance",
                "redistribution": "not_allowed",
                "adaptation": "permission_required",
                "approval_state": "candidate",
                "review_state": "needs_review",
                "audience": {
                    "declared": None,
                    "inferred": "mixed",
                    "confidence": "medium",
                    "review_state": "inferred_needs_owner_review",
                },
                "scope": ["ages 5-8"],
                "snapshot_ids": ["XLR-001-S001"],
                "related_sources": [],
            }
        ],
        "snapshots": [
            {
                "snapshot_id": "XLR-001-S001",
                "source_id": "XLR-001",
                "url": (
                    "https://www.rainforest-alliance.org/resource-item/"
                    "what-animals-live-in-the-rainforest-lesson/"
                ),
                "retrieved_at": "2026-12-05T00:00:00Z",
                "http_status": 200,
                "media_type": "text/html",
                "content_hash": "a" * 64,
                "storage": "metadata_only",
                "rights_state": "pending",
                "approval_state": "candidate",
                "review_state": "needs_review",
                "locator": {"section": "lesson page"},
            }
        ],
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

        self.assertTrue(set(research).issubset(set(by_id)))
        self.assertEqual(len(research), 57)
        self.assertEqual(len(self.register.sources), 74)
        for source_id, item in research.items():
            self.assertEqual(by_id[source_id].path, item["relative_path"])
            self.assertEqual(by_id[source_id].sha256, item["sha256"])
        self.assertEqual(len({source.sha256 for source in self.register.sources}), 74)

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
        self.assertEqual(self.register.summary["ocr_not_run_sources"], 74)
        self.assertEqual(
            self.register.summary["image_layers_not_extracted_sources"], 74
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
            if int(source.source_id.split("-")[1]) > 57:
                continue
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
        self.assertEqual(self.register.summary["total_sources"], 74)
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


class SourceFamilyRegisterTests(unittest.TestCase):
    def test_loads_source_family_and_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(
                Path(temp_dir) / "register.json", complementary_register()
            )

            register = load_source_register(path)

        self.assertEqual(register.register_id, "complementary-learning-resources")
        self.assertEqual(len(register.source_families), 1)
        family = register.source_families[0]
        self.assertEqual(family.source_id, "XLR-001")
        self.assertEqual(family.publisher, "Rainforest Alliance")
        self.assertEqual(
            family.canonical_url,
            "https://www.rainforest-alliance.org/environmental-curriculum",
        )
        self.assertEqual(family.source_type, "web")
        self.assertEqual(family.rights_basis, "free_access")
        self.assertEqual(family.audience.inferred, "mixed")
        self.assertEqual(family.snapshot_ids, ("XLR-001-S001",))
        snapshot = register.snapshots[0]
        self.assertEqual(snapshot.snapshot_id, "XLR-001-S001")
        self.assertEqual(snapshot.source_id, "XLR-001")
        self.assertEqual(snapshot.storage, "metadata_only")
        self.assertEqual(register.summary["total_source_families"], 1)
        self.assertEqual(register.summary["total_snapshots"], 1)

    def test_1_0_register_remains_loadable_without_family_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", minimal_register())
            register = load_source_register(path)

        self.assertEqual(register.source_families, ())
        self.assertEqual(register.snapshots, ())
        self.assertNotIn("source_families", register_to_dict(register))
        self.assertNotIn("snapshots", register_to_dict(register))

    def test_rejects_unsafe_canonical_urls(self) -> None:
        for bad_url in (
            "http://www.rainforest-alliance.org/environmental-curriculum",
            "https://user:pass@www.rainforest-alliance.org/curriculum",
            "https://www.rainforest-alliance.org/a/../curriculum",
            "https://www.rainforest-alliance.org/curriculum?source=test",
            "https://www.rainforest-alliance.org/curriculum#lessons",
        ):
            with self.subTest(url=bad_url):
                raw = complementary_register()
                raw["source_families"][0]["canonical_url"] = bad_url
                with tempfile.TemporaryDirectory() as temp_dir:
                    path = write_json(Path(temp_dir) / "register.json", raw)
                    with self.assertRaises(SourceRegisterError):
                        load_source_register(path)

    def test_rejects_unsafe_snapshot_urls(self) -> None:
        for bad_url in (
            "http://www.rainforest-alliance.org/lesson",
            "https://user:pass@www.rainforest-alliance.org/lesson",
            "https://www.rainforest-alliance.org/a/../lesson",
            "https://www.rainforest-alliance.org/lesson#section",
        ):
            with self.subTest(url=bad_url):
                raw = complementary_register()
                raw["snapshots"][0]["url"] = bad_url
                with tempfile.TemporaryDirectory() as temp_dir:
                    path = write_json(Path(temp_dir) / "register.json", raw)
                    with self.assertRaises(SourceRegisterError):
                        load_source_register(path)

    def test_accepts_snapshot_query_string(self) -> None:
        raw = complementary_register()
        raw["snapshots"][0]["url"] = (
            "https://www.rainforest-alliance.org/lesson?lang=en"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            register = load_source_register(path)
        self.assertEqual(
            register.snapshots[0].url,
            "https://www.rainforest-alliance.org/lesson?lang=en",
        )

    def test_rejects_invalid_source_family_fields(self) -> None:
        cases = (
            ("source_type", "scraper"),
            ("source_kind", "primary"),
            ("authority_role", "curriculum_authority"),
            ("rights_state", "maybe"),
            ("rights_basis", "free"),
            ("redistribution", "maybe"),
            ("adaptation", "maybe"),
            ("approval_state", "done"),
            ("review_state", "done"),
            ("title", ""),
            ("publisher", ""),
        )
        for field, value in cases:
            with self.subTest(field=field):
                raw = complementary_register()
                raw["source_families"][0][field] = value
                with tempfile.TemporaryDirectory() as temp_dir:
                    path = write_json(Path(temp_dir) / "register.json", raw)
                    with self.assertRaises(SourceRegisterError):
                        load_source_register(path)

    def test_rejects_invalid_snapshot_fields(self) -> None:
        cases = (
            ("http_status", 0),
            ("http_status", 700),
            ("media_type", ""),
            ("content_hash", "not-a-hash"),
            ("retrieved_at", "not-a-date"),
            ("storage", "copy"),
            ("rights_state", "maybe"),
            ("approval_state", "done"),
            ("review_state", "done"),
        )
        for field, value in cases:
            with self.subTest(field=field, value=value):
                raw = complementary_register()
                raw["snapshots"][0][field] = value
                with tempfile.TemporaryDirectory() as temp_dir:
                    path = write_json(Path(temp_dir) / "register.json", raw)
                    with self.assertRaises(SourceRegisterError):
                        load_source_register(path)

    def test_rejects_snapshot_with_unknown_family(self) -> None:
        raw = complementary_register()
        raw["snapshots"][0]["source_id"] = "XLR-999"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_family_snapshot_id_mismatch(self) -> None:
        raw = complementary_register()
        raw["source_families"][0]["snapshot_ids"] = ["XLR-001-S999"]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_unlisted_snapshot(self) -> None:
        raw = complementary_register()
        extra = copy.deepcopy(raw["snapshots"][0])
        extra["snapshot_id"] = "XLR-001-S002"
        raw["snapshots"].append(extra)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_duplicate_family_and_snapshot_ids(self) -> None:
        raw = complementary_register()
        raw["source_families"].append(copy.deepcopy(raw["source_families"][0]))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

        raw = complementary_register()
        raw["snapshots"].append(copy.deepcopy(raw["snapshots"][0]))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_dangling_related_source(self) -> None:
        raw = complementary_register()
        raw["source_families"][0]["related_sources"] = ["XLR-999"]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_families_in_a_1_0_register(self) -> None:
        raw = complementary_register()
        raw["schema_version"] = "1.0"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_1_1_register_without_sources_or_families(self) -> None:
        raw = complementary_register()
        raw["source_families"] = []
        raw["snapshots"] = []
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_web_family_with_local_path(self) -> None:
        raw = complementary_register()
        raw["source_families"][0]["path"] = "sources/example.html"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_rejects_local_source_with_snapshot_ids(self) -> None:
        raw = minimal_register()
        raw["sources"][0]["snapshot_ids"] = ["XLR-001-S001"]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_tracked_storage_requires_open_license(self) -> None:
        raw = complementary_register()
        raw["snapshots"][0]["storage"] = "tracked"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            with self.assertRaises(SourceRegisterError):
                load_source_register(path)

    def test_tracked_storage_allows_open_license(self) -> None:
        raw = complementary_register()
        raw["source_families"][0]["rights_basis"] = "open_license"
        raw["source_families"][0]["redistribution"] = "allowed_with_conditions"
        raw["snapshots"][0]["storage"] = "tracked"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            register = load_source_register(path)
        self.assertEqual(register.snapshots[0].storage, "tracked")

    def test_private_cache_allows_free_access(self) -> None:
        raw = complementary_register()
        raw["snapshots"][0]["storage"] = "private_cache"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "register.json", raw)
            register = load_source_register(path)
        self.assertEqual(register.snapshots[0].storage, "private_cache")

    def test_write_and_load_round_trip_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = write_json(
                Path(temp_dir) / "source.json", complementary_register()
            )
            register = load_source_register(source_path)
            output = Path(temp_dir) / "written.json"

            write_source_register(register, output)
            first = output.read_bytes()
            write_source_register(register, output)
            second = output.read_bytes()

            reloaded = load_source_register(output)

        self.assertEqual(first, second)
        self.assertEqual(reloaded.source_families, register.source_families)
        self.assertEqual(reloaded.snapshots, register.snapshots)
        self.assertEqual(reloaded.summary, register.summary)
        self.assertIn("source_families", json.loads(first))
        self.assertIn("snapshots", json.loads(first))


if __name__ == "__main__":
    unittest.main()
