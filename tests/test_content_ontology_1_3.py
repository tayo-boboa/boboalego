from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    CONSUMER_USES,
    ContentOntologyError,
    load_content_ontology,
    release_content_batch,
    validate_exclusion_reason,
)


def ontology() -> dict:
    return {
        "schema_version": "1.3",
        "program_purpose": "Test purpose",
        "sources": [
            {
                "source_id": "XLR-001",
                "kind": "supplemental",
                "authority_role": "supplemental",
                "label": "Complementary source",
                "source_hash": "a" * 64,
                "rights_status": "pending",
                "approval_state": "candidate",
                "audience": "mixed",
                "source_type": "web",
                "snapshot_id": "XLR-001-S001",
                "rights_basis": "free_access",
                "license_id": "test-terms",
                "attribution": "Test publisher",
                "redistribution": "not_allowed",
                "adaptation": "permission_required",
                "storage": "metadata_only",
            }
        ],
        "sessions": [],
        "outcomes": [],
        "units": [
            {
                "unit_id": "XLR-001-U001",
                "unit_type": "lesson",
                "source_id": "XLR-001",
                "parent_id": None,
                "locator": {"section": "lesson"},
                "pedagogical_intent": None,
                "assistant_intents": ["explain"],
                "facilitation_moves": [],
                "timing": {},
                "review_state": "needs_review",
                "audience": "learner",
                "approval_state": "candidate",
                "snapshot_id": "XLR-001-S001",
                "material_profile": {
                    "material_class": ["printed_paper"],
                    "items": ["worksheet"],
                },
                "time_profile": {
                    "source_stated_minutes": None,
                    "estimate_minutes": 45,
                    "time_band": "40_plus",
                },
                "age_profile": {"source_stated": "5-8", "reviewed": None},
                "safety_profile": {
                    "hazards": [],
                    "supervision": "coach_nearby",
                    "mitigations": "Use washable materials.",
                    "review_state": "needs_review",
                },
                "adaptation_profile": {
                    "tags": ["visual"],
                    "notes": "Offer picture cards.",
                },
                "game_profile": {
                    "structure": "matching",
                    "mechanic": "matching",
                    "scoring_policy": "no_score",
                    "players": "small_group",
                    "end_condition": "cooperative",
                    "reflection_prompt": "What did you notice?",
                },
                "source_use": ["curriculum_subject"],
                "delivery_lane": ["course"],
            }
        ],
        "governance": [],
        "coverage": [],
    }


def registry_reference() -> dict:
    return {
        "registry_id": "complementary-learning-resources",
        "schema_version": "1.1",
        "semantic_units_annotation_id": (
            "complementary-source-semantic-units"
        ),
        "semantic_units_schema_version": "1.1",
        "page_annotations_id": "complementary-source-page-annotations",
        "page_annotations_schema_version": "1.0",
        "coverage_id": "complementary-source-coverage",
        "coverage_schema_version": "1.0",
        "source_family_ids": ["XLR-001", "XLR-002"],
        "snapshot_ids": ["XLR-001-S001", "XLR-002-S001"],
    }


def write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class ContentOntology13Tests(unittest.TestCase):
    def load(self, payload: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "ontology.json", payload)
            return load_content_ontology(path)

    def test_loads_source_and_unit_1_3_fields(self) -> None:
        loaded = self.load(ontology())

        source = loaded.sources[0]
        self.assertEqual(source.source_type, "web")
        self.assertEqual(source.rights_basis, "free_access")
        self.assertEqual(source.redistribution, "not_allowed")
        self.assertEqual(source.storage, "metadata_only")
        unit = loaded.units[0]
        self.assertEqual(unit.unit_type, "lesson")
        self.assertEqual(unit.snapshot_id, "XLR-001-S001")
        self.assertEqual(unit.approval_state, "candidate")
        self.assertEqual(
            unit.material_profile["material_class"], ["printed_paper"]
        )
        self.assertEqual(unit.time_profile["time_band"], "40_plus")
        self.assertEqual(unit.game_profile["scoring_policy"], "no_score")
        self.assertEqual(unit.source_use, ("curriculum_subject",))
        self.assertEqual(unit.delivery_lane, ("course",))

    def test_loads_typed_supplemental_registry_reference(self) -> None:
        raw = ontology()
        raw["supplemental_registry_refs"] = [registry_reference()]

        loaded = self.load(raw)

        self.assertEqual(len(loaded.supplemental_registry_refs), 1)
        reference = loaded.supplemental_registry_refs[0]
        self.assertEqual(
            reference.registry_id, "complementary-learning-resources"
        )
        self.assertEqual(
            reference.semantic_units_annotation_id,
            "complementary-source-semantic-units",
        )
        self.assertEqual(reference.source_family_ids, ("XLR-001", "XLR-002"))
        self.assertEqual(
            reference.snapshot_ids, ("XLR-001-S001", "XLR-002-S001")
        )

    def test_legacy_ontology_defaults_to_no_registry_references(self) -> None:
        loaded = self.load(ontology())
        self.assertEqual(loaded.supplemental_registry_refs, ())

    def test_rejects_malformed_and_duplicate_registry_references(self) -> None:
        raw = ontology()
        bad_reference = registry_reference()
        bad_reference["registry_id"] = ""
        raw["supplemental_registry_refs"] = [bad_reference]
        with self.assertRaises(ContentOntologyError):
            self.load(raw)

        for field, value in (
            ("schema_version", "latest"),
            ("semantic_units_schema_version", "v1"),
            ("page_annotations_schema_version", "../1.0"),
            ("coverage_schema_version", ""),
            ("source_family_ids", ["XLR-001", "XLR-001"]),
            ("snapshot_ids", []),
            ("path", "data/ontology/complementary-learning-source-register.json"),
        ):
            with self.subTest(field=field):
                raw = ontology()
                reference = registry_reference()
                reference[field] = value
                raw["supplemental_registry_refs"] = [reference]
                with self.assertRaises(ContentOntologyError):
                    self.load(raw)

        raw = ontology()
        raw["supplemental_registry_refs"] = [
            registry_reference(),
            registry_reference(),
        ]
        with self.assertRaises(ContentOntologyError):
            self.load(raw)

    def test_registry_references_require_ontology_1_3(self) -> None:
        raw = ontology()
        raw["schema_version"] = "1.2"
        raw["supplemental_registry_refs"] = [registry_reference()]
        with self.assertRaises(ContentOntologyError):
            self.load(raw)

    def test_registry_reference_loading_never_resolves_or_uses_network(self) -> None:
        raw = ontology()
        reference = registry_reference()
        reference["registry_id"] = "a-reference-that-is-not-installed"
        raw["supplemental_registry_refs"] = [reference]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = write_json(Path(temp_dir) / "ontology.json", raw)
            with (
                patch(
                    "socket.socket",
                    side_effect=AssertionError("network disabled"),
                ),
                patch(
                    "socket.create_connection",
                    side_effect=AssertionError("network disabled"),
                ),
            ):
                loaded = load_content_ontology(path)

        loaded_reference = loaded.supplemental_registry_refs[0]
        self.assertEqual(
            loaded_reference.registry_id,
            "a-reference-that-is-not-installed",
        )
        self.assertFalse(hasattr(loaded_reference, "path"))
        self.assertFalse(hasattr(loaded_reference, "url"))

    def test_schema_documents_supplemental_registry_references(self) -> None:
        schema = json.loads(
            (
                REPO_ROOT
                / "src"
                / "bioglow"
                / "assets"
                / "content_ontology.schema.json"
            ).read_text(encoding="utf-8")
        )
        self.assertIn("supplemental_registry_refs", schema["properties"])
        ref_schema = schema["$defs"]["supplemental_registry_ref"]
        self.assertFalse(ref_schema["additionalProperties"])
        for field in (
            "registry_id",
            "schema_version",
            "semantic_units_annotation_id",
            "semantic_units_schema_version",
            "page_annotations_id",
            "page_annotations_schema_version",
            "coverage_id",
            "coverage_schema_version",
            "source_family_ids",
            "snapshot_ids",
        ):
            self.assertIn(field, ref_schema["required"])

    def test_existing_1_0_ontology_loads_with_defaults(self) -> None:
        loaded = load_content_ontology(
            REPO_ROOT / "data" / "ontology" / "session-5.json"
        )
        self.assertEqual(loaded.sources[0].source_type, "local_file")
        self.assertEqual(loaded.sources[0].rights_basis, "unknown")
        self.assertEqual(loaded.units[0].approval_state, "candidate")
        self.assertIsNone(loaded.units[0].material_profile)
        self.assertEqual(loaded.units[0].source_use, ())
        self.assertEqual(loaded.units[0].delivery_lane, ())

    def test_rejects_invalid_source_fields(self) -> None:
        cases = (
            ("source_type", "scraper"),
            ("rights_basis", "free"),
            ("redistribution", "maybe"),
            ("adaptation", "maybe"),
            ("storage", "copy"),
        )
        for field, value in cases:
            with self.subTest(field=field):
                raw = ontology()
                raw["sources"][0][field] = value
                with self.assertRaises(ContentOntologyError):
                    self.load(raw)

    def test_rejects_invalid_unit_fields(self) -> None:
        cases = (
            ("approval_state", "done"),
            ("material_profile", {"material_class": ["unknown"]}),
            ("time_profile", {"time_band": "forever"}),
            ("safety_profile", {"supervision": "unsupervised"}),
            ("game_profile", {"structure": "unknown"}),
            ("game_profile", {"scoring_policy": "points"}),
            ("source_use", ["unknown"]),
            ("delivery_lane", ["unknown"]),
        )
        for field, value in cases:
            with self.subTest(field=field, value=value):
                raw = ontology()
                raw["units"][0][field] = value
                with self.assertRaises(ContentOntologyError):
                    self.load(raw)

    def test_family_engagement_is_a_consumer(self) -> None:
        self.assertIn("family_engagement", CONSUMER_USES)
        loaded = self.load(ontology())
        batch = release_content_batch(
            loaded, consumer="family_engagement"
        )
        self.assertIsNotNone(batch)

    def test_rejects_unknown_exclusion_reason(self) -> None:
        self.assertEqual(
            validate_exclusion_reason("lane_not_eligible"),
            "lane_not_eligible",
        )
        with self.assertRaises(ContentOntologyError):
            validate_exclusion_reason("unknown_reason")


if __name__ == "__main__":
    unittest.main()
