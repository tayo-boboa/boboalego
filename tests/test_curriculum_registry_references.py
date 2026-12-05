from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import load_semantic_units  # noqa: E402
from bioglow.complementary_annotations import (  # noqa: E402
    load_complementary_annotations,
)
from bioglow.complementary_coverage import (  # noqa: E402
    load_complementary_coverage,
)
from bioglow.content_ontology import load_content_ontology  # noqa: E402
from bioglow.curriculum_registry_references import (  # noqa: E402
    attach_complementary_registry_reference,
    build_complementary_registry_reference,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT
    / "data"
    / "ontology"
    / "complementary-learning-source-register.json"
)
SEMANTIC_UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
PAGE_ANNOTATIONS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-page-annotations.json"
)
COVERAGE_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-coverage.json"
)
BATCH_PATHS = (
    REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3.json",
    REPO_ROOT / "data" / "ontology" / "sessions-4-6-7.json",
    REPO_ROOT / "data" / "ontology" / "sessions-8-10.json",
)


class CurriculumRegistryReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.semantic_units = load_semantic_units(
            SEMANTIC_UNITS_PATH, cls.register
        )
        cls.annotations = load_complementary_annotations(
            PAGE_ANNOTATIONS_PATH, cls.register
        )
        cls.coverage = load_complementary_coverage(
            COVERAGE_PATH, cls.register, cls.semantic_units
        )
        cls.reference = build_complementary_registry_reference(
            cls.register,
            cls.semantic_units,
            cls.annotations,
            cls.coverage,
        )

    def test_reference_identifies_canonical_registries(self) -> None:
        reference = self.reference
        self.assertEqual(
            reference["registry_id"], "complementary-learning-resources"
        )
        self.assertEqual(reference["schema_version"], "1.1")
        self.assertEqual(
            reference["semantic_units_annotation_id"],
            "complementary-source-semantic-units",
        )
        self.assertEqual(
            reference["page_annotations_id"],
            "complementary-source-page-annotations",
        )
        self.assertEqual(
            reference["coverage_id"], "complementary-source-coverage"
        )
        self.assertEqual(len(reference["source_family_ids"]), 6)
        self.assertEqual(len(reference["snapshot_ids"]), 9)

    def test_attaching_reference_preserves_batch_content(self) -> None:
        baseline = json.loads(BATCH_PATHS[0].read_text(encoding="utf-8"))
        attached = attach_complementary_registry_reference(
            baseline, self.reference
        )

        self.assertEqual(attached["schema_version"], "1.3")
        self.assertEqual(attached["sources"], baseline["sources"])
        self.assertEqual(attached["units"], baseline["units"])
        self.assertEqual(attached["outcomes"], baseline["outcomes"])
        self.assertEqual(
            attached["supplemental_registry_refs"], [self.reference]
        )
        self.assertEqual(len(attached["units"]), 59)
        self.assertFalse(any(unit["unit_id"].startswith("XLR-") for unit in attached["units"]))
        supplemental = [
            item
            for item in attached["coverage"]
            if item["source_kind"] == "supplemental"
        ]
        self.assertEqual(len(supplemental), 1)
        self.assertEqual(supplemental[0]["status"], "needs_review")
        self.assertEqual(supplemental[0]["unit_ids"], [])

    def test_attached_batch_loads_through_public_ontology_loader(self) -> None:
        baseline = json.loads(BATCH_PATHS[0].read_text(encoding="utf-8"))
        attached = attach_complementary_registry_reference(
            baseline, self.reference
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "intro-sessions-1-3-v1.3.json"
            path.write_text(
                json.dumps(attached, ensure_ascii=False), encoding="utf-8"
            )
            ontology = load_content_ontology(path)

        self.assertEqual(ontology.schema_version, "1.3")
        self.assertEqual(
            ontology.supplemental_registry_refs[0].registry_id,
            "complementary-learning-resources",
        )
        self.assertEqual(len(ontology.units), 59)

    def test_all_original_batch_inputs_remain_unchanged(self) -> None:
        before = {path: path.read_bytes() for path in BATCH_PATHS}
        for path in BATCH_PATHS:
            raw = json.loads(path.read_text(encoding="utf-8"))
            _ = attach_complementary_registry_reference(raw, self.reference)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, path)


if __name__ == "__main__":
    unittest.main()
