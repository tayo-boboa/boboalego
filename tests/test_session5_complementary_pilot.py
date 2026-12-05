from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    load_semantic_units,
)
from bioglow.complementary_annotations import (  # noqa: E402
    load_complementary_annotations,
)
from bioglow.content_ontology import load_content_ontology  # noqa: E402
from bioglow.session5_complementary import (  # noqa: E402
    build_session5_complementary_pilot,
    write_session5_complementary_pilot,
)
from bioglow.source_register import load_source_register  # noqa: E402

SESSION_5_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
REGISTER_PATH = REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
UNITS_PATH = REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
ANNOTATION_PATH = REPO_ROOT / "data" / "ontology" / "complementary-page-annotations.json"
PILOT_PATH = REPO_ROOT / "data" / "ontology" / "session-5-complementary.json"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


def base_raw() -> dict:
    raw = json.loads(SESSION_5_PATH.read_text(encoding="utf-8"))
    raw["schema_version"] = "1.3"
    return raw


def add_page_region(raw: dict) -> dict:
    raw["sources"].append(
        {
            "source_id": "XLR-TEST-S001",
            "kind": "supplemental",
            "authority_role": "supplemental",
            "label": "Test web source",
            "source_hash": "a" * 64,
            "rights_status": "pending",
            "approval_state": "candidate",
            "audience": "learner",
            "source_type": "web",
            "snapshot_id": "XLR-TEST-S001",
            "rights_basis": "free_access",
            "license_id": "test terms",
            "attribution": "Test publisher",
            "redistribution": "not_allowed",
            "adaptation": "permission_required",
            "storage": "metadata_only",
        }
    )
    raw["units"].append(
        {
            "unit_id": "XLR-TEST-S001#p001",
            "unit_type": "page",
            "source_id": "XLR-TEST-S001",
            "parent_id": None,
            "locator": {"page": 1, "snapshot_id": "XLR-TEST-S001"},
            "pedagogical_intent": None,
            "assistant_intents": [],
            "facilitation_moves": [],
            "timing": {},
            "review_state": "needs_review",
            "visual_role": None,
            "visual_message": None,
            "bounds": None,
            "audience": "learner",
            "approval_state": "candidate",
            "snapshot_id": "XLR-TEST-S001",
            "source_use": ["visual_support"],
            "delivery_lane": ["reference"],
        }
    )
    raw["units"].append(
        {
            "unit_id": "XLR-TEST-S001#p001#r001",
            "unit_type": "region",
            "source_id": "XLR-TEST-S001",
            "parent_id": "XLR-TEST-S001#p001",
            "locator": {
                "page": 1,
                "shape_name": "Test object",
                "chunk_id": "XLR-TEST-S001#p001",
                "bbox": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            },
            "pedagogical_intent": {
                "primary": "demonstrate",
                "secondary": [],
                "what": "Test object",
                "how": "Shown as a source visual.",
                "sequence_role": "Supplemental source visual.",
                "learner_action": "Observe the source visual.",
                "outcome_ids": [],
                "no_direct_outcome": True,
                "no_direct_outcome_rationale": "No reviewed Session 5 crosswalk.",
            },
            "assistant_intents": [],
            "facilitation_moves": [],
            "timing": {},
            "review_state": "needs_review",
            "visual_role": "example",
            "visual_message": "Test object",
            "bounds": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            "audience": "learner",
            "approval_state": "candidate",
            "snapshot_id": "XLR-TEST-S001",
            "source_use": ["visual_support"],
            "delivery_lane": ["reference"],
        }
    )
    raw["coverage"].append(
        {
            "source_kind": "supplemental",
            "status": "needs_review",
            "reason": "test supplemental coverage",
            "unit_ids": ["XLR-TEST-S001#p001", "XLR-TEST-S001#p001#r001"],
        }
    )
    return raw


class Session5ComplementaryPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.session5 = json.loads(SESSION_5_PATH.read_text(encoding="utf-8"))
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)
        cls.annotations = load_complementary_annotations(ANNOTATION_PATH, cls.register)
        cls.pilot = build_session5_complementary_pilot(
            cls.session5, cls.register, cls.units, cls.annotations
        )

    def load_raw(self, raw: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "pilot.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return load_content_ontology(path)

    def test_page_region_hierarchy_loads(self) -> None:
        ontology = self.load_raw(add_page_region(base_raw()))
        units = {unit.unit_id: unit for unit in ontology.units}
        page = units["XLR-TEST-S001#p001"]
        region = units["XLR-TEST-S001#p001#r001"]

        self.assertEqual(page.unit_type, "page")
        self.assertEqual(region.unit_type, "region")
        self.assertEqual(region.parent_id, page.unit_id)
        self.assertEqual(region.locator["page"], page.locator["page"])
        self.assertEqual(region.bounds, region.locator["bbox"])
        self.assertTrue(region.pedagogical_intent.no_direct_outcome)
        self.assertEqual(region.pedagogical_intent.outcome_ids, ())

    def test_pilot_adds_families_and_snapshot_sources(self) -> None:
        source_ids = {source["source_id"] for source in self.pilot["sources"]}
        existing = {source["source_id"] for source in self.session5["sources"]}
        families = {family.source_id for family in self.register.source_families}
        snapshots = {snapshot.snapshot_id for snapshot in self.register.snapshots}
        self.assertEqual(source_ids, existing | families | snapshots)
        self.assertEqual(len(source_ids), 20)
        snapshot_sources = {
            source["source_id"]: source
            for source in self.pilot["sources"]
            if source["source_id"] in snapshots
        }
        for snapshot in self.register.snapshots:
            source = snapshot_sources[snapshot.snapshot_id]
            self.assertEqual(source["source_hash"], snapshot.content_hash)
            self.assertEqual(source["source_type"], "web")
            self.assertEqual(source["snapshot_id"], snapshot.snapshot_id)
            self.assertEqual(source["kind"], "supplemental")
            self.assertEqual(source["authority_role"], "supplemental")
            self.assertIn(source["approval_state"], {"candidate", "approved"})

    def test_pilot_adds_page_and_region_units_without_outcomes(self) -> None:
        snapshot_ids = {snapshot.snapshot_id for snapshot in self.register.snapshots}
        pages = [
            unit
            for unit in self.pilot["units"]
            if unit["unit_type"] == "page" and unit["source_id"] in snapshot_ids
        ]
        regions = [
            unit
            for unit in self.pilot["units"]
            if unit["unit_type"] == "region" and unit["source_id"] in snapshot_ids
        ]
        self.assertEqual(len(pages), 141)
        self.assertEqual(len(regions), 103)
        page_ids = {unit["unit_id"] for unit in pages}
        for page in pages:
            self.assertIn(page["source_id"], snapshot_ids)
            self.assertEqual(page["source_id"], page["snapshot_id"])
            self.assertIsNone(page["parent_id"])
        for region in regions:
            self.assertIn(region["parent_id"], page_ids)
            parent = next(unit for unit in pages if unit["unit_id"] == region["parent_id"])
            self.assertEqual(region["locator"]["page"], parent["locator"]["page"])
            self.assertTrue(region["pedagogical_intent"]["no_direct_outcome"])
            self.assertEqual(region["pedagogical_intent"]["outcome_ids"], [])
            self.assertTrue(region["pedagogical_intent"]["no_direct_outcome_rationale"].strip())
            self.assertEqual(region["bounds"], region["locator"]["bbox"])

    def test_pilot_loads_and_reports_supplemental_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "pilot.json"
            write_session5_complementary_pilot(self.pilot, path)
            ontology = load_content_ontology(path)
        supplemental = [entry for entry in ontology.coverage if entry.source_kind == "supplemental"]
        self.assertEqual(len(supplemental), 1)
        self.assertEqual(supplemental[0].status, "needs_review")
        snapshot_ids = {snapshot.snapshot_id for snapshot in self.register.snapshots}
        semantic_ids = {unit.unit_id for unit in self.units.units}
        expected = {
            unit.unit_id
            for unit in ontology.units
            if (unit.unit_type in {"page", "region"} and unit.source_id in snapshot_ids)
            or unit.unit_id in semantic_ids
        }
        self.assertEqual(set(supplemental[0].unit_ids), expected)
        self.assertEqual(len(expected), 307)

    def test_pilot_adds_semantic_registry_units(self) -> None:
        family_ids = {family.source_id for family in self.register.source_families}
        source_units = {unit.unit_id: unit for unit in self.units.units}
        pilot_units = {unit["unit_id"]: unit for unit in self.pilot["units"]}
        self.assertEqual(set(source_units) - set(pilot_units), set())
        for unit_id, unit in source_units.items():
            pilot_unit = pilot_units[unit_id]
            self.assertEqual(pilot_unit["unit_type"], unit.unit_type)
            self.assertIn(pilot_unit["source_id"], family_ids)
            self.assertEqual(pilot_unit["snapshot_id"], unit.snapshot_id)
            self.assertIsNone(pilot_unit["parent_id"])
            self.assertIsNone(pilot_unit["pedagogical_intent"])
            self.assertEqual(tuple(pilot_unit["source_use"]), unit.source_use)
            self.assertEqual(tuple(pilot_unit["delivery_lane"]), unit.delivery_lane)
            self.assertNotIn("outcome_ids", pilot_unit)
            self.assertNotIn("session_ids", pilot_unit)

    def test_committed_pilot_artifact_loads(self) -> None:
        if not PILOT_PATH.is_file():
            self.skipTest("pilot artifact has not been generated")
        ontology = load_content_ontology(PILOT_PATH)
        self.assertEqual(ontology.schema_version, "1.3")
        self.assertEqual(len(ontology.sources), 20)
        self.assertEqual(len(ontology.units), 343)
        supplemental = [entry for entry in ontology.coverage if entry.source_kind == "supplemental"]
        self.assertEqual(len(supplemental), 1)
        self.assertEqual(len(supplemental[0].unit_ids), 307)

    def test_pilot_is_deterministic_and_preserves_inputs(self) -> None:
        first = build_session5_complementary_pilot(
            self.session5, self.register, self.units, self.annotations
        )
        second = build_session5_complementary_pilot(
            self.session5, self.register, self.units, self.annotations
        )
        self.assertEqual(first, second)
        before = {
            path: path.read_bytes() for path in (SESSION_5_PATH, MANIFEST_PATH, ANNOTATION_PATH)
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "pilot.json"
            write_session5_complementary_pilot(first, path)
            first_bytes = path.read_bytes()
            write_session5_complementary_pilot(first, path)
            self.assertEqual(first_bytes, path.read_bytes())
        for file_path, content in before.items():
            self.assertEqual(file_path.read_bytes(), content, file_path)

    def test_existing_session5_records_are_preserved(self) -> None:
        existing_sources = {source["source_id"]: source for source in self.session5["sources"]}
        pilot_sources = {source["source_id"]: source for source in self.pilot["sources"]}
        for source_id, source in existing_sources.items():
            self.assertEqual(pilot_sources[source_id]["source_hash"], source["source_hash"])
        existing_units = {unit["unit_id"]: unit for unit in self.session5["units"]}
        pilot_units = {unit["unit_id"]: unit for unit in self.pilot["units"]}
        for unit_id, unit in existing_units.items():
            self.assertEqual(pilot_units[unit_id], unit)
        self.assertEqual(self.pilot["schema_version"], "1.3")


if __name__ == "__main__":
    unittest.main()
