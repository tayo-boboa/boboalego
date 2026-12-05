from __future__ import annotations

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import load_semantic_units  # noqa: E402
from bioglow.complementary_coverage import (  # noqa: E402
    ComplementaryCoverageError,
    build_complementary_coverage,
    load_complementary_coverage,
    write_complementary_coverage,
)
from bioglow.content_ontology import (  # noqa: E402
    ContentOntology,
    load_content_ontology,
    release_content_batch,
)
from bioglow.crosswalks import (  # noqa: E402
    Crosswalk,
    CrosswalkEvidence,
    CrosswalkRegister,
    write_crosswalks,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
UNITS_PATH = REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
COVERAGE_PATH = REPO_ROOT / "data" / "ontology" / "complementary-coverage.json"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"
EXTENDED_REGISTER_PATH = REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
EXTENDED_EXTRACTION_PATH = REPO_ROOT / "data" / "ontology" / "extended-learning-extraction.json"
EXTENDED_VISUAL_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-visual-descriptions.json"
)
SESSION_5_PATH = REPO_ROOT / "data" / "ontology" / "session-5.json"
INTRO_PATH = REPO_ROOT / "data" / "ontology" / "intro-sessions-1-3.json"
BOOK1_PATH = REPO_ROOT / "data" / "ontology" / "book1-build-ontology.json"
RETRIEVAL_PATH = REPO_ROOT / "src" / "bioglow" / "retrieval.py"


def empty_ontology() -> ContentOntology:
    return ContentOntology(
        schema_version="1.3",
        program_purpose="test",
        sources=(),
        sessions=(),
        outcomes=(),
        units=(),
        governance=(),
        facilitation=None,
        coverage=(),
    )


class ComplementaryCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)

    def test_coverage_accounts_for_six_families_nine_snapshots_63_units(
        self,
    ) -> None:
        coverage = build_complementary_coverage(self.register, self.units)

        self.assertEqual(len(coverage.families), 6)
        self.assertEqual(len(coverage.snapshots), 9)
        self.assertEqual(len(coverage.units), 63)
        self.assertEqual(coverage.summary["family_count"], 6)
        self.assertEqual(coverage.summary["snapshot_count"], 9)
        self.assertEqual(coverage.summary["unit_count"], 63)
        self.assertEqual(
            {family.source_id for family in coverage.families},
            {family.source_id for family in self.register.source_families},
        )
        self.assertEqual(
            {snapshot.snapshot_id for snapshot in coverage.snapshots},
            {snapshot.snapshot_id for snapshot in self.register.snapshots},
        )
        self.assertEqual(
            {unit.unit_id for unit in coverage.units},
            {unit.unit_id for unit in self.units.units},
        )

    def single_family_fixture(
        self,
        *,
        family: dict | None = None,
        snapshot: dict | None = None,
        unit: dict | None = None,
    ):
        family_values = {
            "source_id": self.register.source_families[0].source_id,
            "approval_state": self.register.source_families[0].approval_state,
            "review_state": self.register.source_families[0].review_state,
            "rights_state": self.register.source_families[0].rights_state,
        }
        snapshot_values = {
            "snapshot_id": self.register.snapshots[0].snapshot_id,
            "source_id": self.register.snapshots[0].source_id,
            "approval_state": self.register.snapshots[0].approval_state,
            "review_state": self.register.snapshots[0].review_state,
            "http_status": self.register.snapshots[0].http_status,
        }
        unit_values = {
            "unit_id": self.units.units[0].unit_id,
            "source_id": self.units.units[0].source_id,
            "snapshot_id": self.units.units[0].snapshot_id,
            "approval_state": self.units.units[0].approval_state,
            "review_state": self.units.units[0].review_state,
        }
        family_values.update(family or {})
        snapshot_values.update(snapshot or {})
        unit_values.update(unit or {})
        fixture_family = replace(
            self.register.source_families[0],
            **family_values,
        )
        fixture_snapshot = replace(
            self.register.snapshots[0],
            **snapshot_values,
        )
        fixture_unit = replace(self.units.units[0], **unit_values)
        register = replace(
            self.register,
            source_families=(fixture_family,),
            snapshots=(fixture_snapshot,),
        )
        batch = replace(self.units, units=(fixture_unit,))
        return register, batch

    def crosswalk_fixture(
        self,
        unit_id: str,
        *,
        approval_state: str = "approved",
        review_state: str = "reviewed",
    ) -> CrosswalkRegister:
        return CrosswalkRegister(
            schema_version="1.0",
            crosswalk_register_id="complementary-crosswalks",
            content_ontology_schema_version="1.3",
            semantic_units_annotation_id=self.units.annotation_id,
            crosswalks=(
                Crosswalk(
                    crosswalk_id=f"{unit_id}#cw001",
                    unit_id=unit_id,
                    session_id="session-1",
                    outcome_ids=("outcome-1",),
                    claim_type="reviewed",
                    review_state=review_state,
                    approval_state=approval_state,
                    no_direct_outcome=False,
                    no_direct_outcome_rationale=None,
                    evidence=CrosswalkEvidence(
                        source_id="XLR-001",
                        snapshot_id="XLR-001-S001",
                        locator={"page": 1},
                        quote_or_paraphrase="Source evidence.",
                        review_state="reviewed",
                    ),
                ),
            ),
            summary={},
        )

    def test_default_statuses_are_explicit(self) -> None:
        coverage = build_complementary_coverage(self.register, self.units)

        self.assertEqual(
            {family.status for family in coverage.families},
            {"needs_review"},
        )
        self.assertEqual(coverage.summary["snapshot_status_counts"]["needs_review"], 7)
        self.assertEqual(coverage.summary["snapshot_status_counts"]["not_applicable"], 2)
        self.assertEqual(
            {
                snapshot.snapshot_id
                for snapshot in coverage.snapshots
                if snapshot.status == "not_applicable"
            },
            {"XLR-005-S001", "XLR-006-S001"},
        )
        self.assertEqual(coverage.summary["unit_status_counts"]["needs_review"], 63)
        self.assertEqual(coverage.summary["crosswalk_status_counts"]["not_applicable"], 63)
        self.assertEqual(coverage.summary["family_status_counts"]["needs_review"], 6)

    def test_unavailable_snapshot_propagates(self) -> None:
        register, units = self.single_family_fixture(snapshot={"http_status": 500})
        coverage = build_complementary_coverage(register, units)

        self.assertEqual(coverage.families[0].status, "unavailable")
        self.assertEqual(coverage.snapshots[0].status, "unavailable")
        self.assertEqual(coverage.units[0].status, "unavailable")
        self.assertIn("http_status=500", coverage.snapshots[0].reason)

    def test_approved_fixtures_are_covered(self) -> None:
        register, units = self.single_family_fixture(
            family={
                "approval_state": "approved",
                "review_state": "reviewed",
                "rights_state": "approved",
            },
            snapshot={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
            unit={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
        )
        coverage = build_complementary_coverage(register, units)

        self.assertEqual(coverage.families[0].status, "covered")
        self.assertEqual(coverage.snapshots[0].status, "covered")
        self.assertEqual(coverage.units[0].status, "covered")

    def test_crosswalk_coverage_is_explicit(self) -> None:
        register, units = self.single_family_fixture()
        unit_id = units.units[0].unit_id

        approved = build_complementary_coverage(
            register,
            units,
            crosswalks=self.crosswalk_fixture(unit_id),
        )
        self.assertEqual(approved.units[0].crosswalk_status, "covered")
        self.assertEqual(approved.units[0].crosswalk_ids, (f"{unit_id}#cw001",))
        self.assertEqual(approved.summary["units_with_approved_crosswalk"], 1)

        pending = build_complementary_coverage(
            register,
            units,
            crosswalks=self.crosswalk_fixture(
                unit_id,
                approval_state="candidate",
                review_state="needs_review",
            ),
        )
        self.assertEqual(pending.units[0].crosswalk_status, "needs_review")

    def test_crosswalk_write_is_deterministic(self) -> None:
        crosswalks = self.crosswalk_fixture(self.units.units[0].unit_id)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "crosswalks.json"
            write_crosswalks(crosswalks, path)
            first = path.read_bytes()
            write_crosswalks(crosswalks, path)
            self.assertEqual(first, path.read_bytes())

    def test_build_write_and_load_are_deterministic(self) -> None:
        first = build_complementary_coverage(self.register, self.units)
        second = build_complementary_coverage(self.register, self.units)
        self.assertEqual(first, second)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "coverage.json"
            write_complementary_coverage(first, path)
            first_bytes = path.read_bytes()
            write_complementary_coverage(first, path)
            self.assertEqual(first_bytes, path.read_bytes())
            loaded = load_complementary_coverage(path, self.register, self.units)
            self.assertEqual(loaded, first)

    def test_retrieval_timestamps_do_not_change_output(self) -> None:
        modified = replace(
            self.register,
            snapshots=tuple(
                replace(snapshot, retrieved_at="2099-01-01T00:00:00Z")
                for snapshot in self.register.snapshots
            ),
        )
        self.assertEqual(
            build_complementary_coverage(modified, self.units),
            build_complementary_coverage(self.register, self.units),
        )
        raw = json.dumps(
            build_complementary_coverage(self.register, self.units).summary,
            sort_keys=True,
        )
        for key in ("retrieved_at", "generated_at", "timestamp"):
            self.assertNotIn(key, raw)

    def test_committed_coverage_artifact_loads(self) -> None:
        if not COVERAGE_PATH.is_file():
            self.skipTest("coverage artifact has not been generated")
        coverage = load_complementary_coverage(COVERAGE_PATH, self.register, self.units)
        self.assertEqual(coverage.summary["family_count"], 6)
        self.assertEqual(coverage.summary["snapshot_count"], 9)
        self.assertEqual(coverage.summary["unit_count"], 63)

    def test_loader_rejects_coverage_drift(self) -> None:
        coverage = build_complementary_coverage(self.register, self.units)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "coverage.json"
            write_complementary_coverage(coverage, path)
            raw = json.loads(path.read_text(encoding="utf-8"))

            missing = json.loads(json.dumps(raw))
            missing["families"] = missing["families"][1:]
            path.write_text(json.dumps(missing), encoding="utf-8")
            with self.assertRaises(ComplementaryCoverageError):
                load_complementary_coverage(path, self.register, self.units)

            bad_status = json.loads(json.dumps(raw))
            bad_status["units"][0]["status"] = "made_up"
            path.write_text(json.dumps(bad_status), encoding="utf-8")
            with self.assertRaises(ComplementaryCoverageError):
                load_complementary_coverage(path, self.register, self.units)

            bad_crosswalk = json.loads(json.dumps(raw))
            bad_crosswalk["units"][0]["crosswalk_status"] = "made_up"
            path.write_text(json.dumps(bad_crosswalk), encoding="utf-8")
            with self.assertRaises(ComplementaryCoverageError):
                load_complementary_coverage(path, self.register, self.units)

    def test_existing_registers_and_ontology_versions_load_unchanged(
        self,
    ) -> None:
        old_register = load_source_register(EXTENDED_REGISTER_PATH)
        self.assertEqual(old_register.schema_version, "1.0")
        self.assertEqual(len(old_register.sources), 57)
        self.assertEqual(old_register.source_families, ())
        self.assertEqual(old_register.snapshots, ())

        ontology_1_0 = load_content_ontology(SESSION_5_PATH)
        self.assertEqual(ontology_1_0.schema_version, "1.0")
        self.assertTrue(ontology_1_0.units)

        ontology_1_1 = load_content_ontology(INTRO_PATH)
        self.assertEqual(ontology_1_1.schema_version, "1.1")
        self.assertTrue(ontology_1_1.units)

        raw = json.loads(INTRO_PATH.read_text(encoding="utf-8"))
        raw["schema_version"] = "1.2"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "ontology-1.2.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            ontology_1_2 = load_content_ontology(path)
        self.assertEqual(ontology_1_2.schema_version, "1.2")
        self.assertTrue(ontology_1_2.units)

    def test_build_does_not_mutate_sources_or_existing_artifacts(self) -> None:
        paths = (
            MANIFEST_PATH,
            EXTENDED_REGISTER_PATH,
            EXTENDED_EXTRACTION_PATH,
            EXTENDED_VISUAL_PATH,
            SESSION_5_PATH,
            BOOK1_PATH,
            RETRIEVAL_PATH,
        )
        before = {path: path.read_bytes() for path in paths}
        coverage = build_complementary_coverage(self.register, self.units)
        with tempfile.TemporaryDirectory() as temp_dir:
            write_complementary_coverage(coverage, Path(temp_dir) / "coverage.json")
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, path)

    def test_load_makes_no_network_call(self) -> None:
        coverage = build_complementary_coverage(self.register, self.units)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "coverage.json"
            write_complementary_coverage(coverage, path)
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
                load_source_register(REGISTER_PATH)
                load_semantic_units(UNITS_PATH, self.register)
                load_complementary_coverage(path, self.register, self.units)

    def test_child_game_excludes_all_six_source_families(self) -> None:
        batch = release_content_batch(
            empty_ontology(),
            consumer="child_game_suggestion",
            semantic_units=self.units,
            source_register=self.register,
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(
            {item.source_id for item in batch.excluded},
            {family.source_id for family in self.register.source_families},
        )
        self.assertEqual(
            {item.reason_code for item in batch.excluded},
            {"lane_not_eligible"},
        )

    def test_null_caregiver_remains_ineligible(self) -> None:
        register, units = self.single_family_fixture(
            family={
                "approval_state": "approved",
                "review_state": "reviewed",
                "rights_state": "approved",
            },
            snapshot={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
            unit={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
        )
        unit = units.units[0]
        unit = replace(
            unit,
            audience=replace(
                unit.audience,
                controlled_value=None,
                inferred_audience="caregiver",
            ),
            source_use=("family_engagement",),
            delivery_lane=("family",),
        )
        units = replace(units, units=(unit,))

        batch = release_content_batch(
            empty_ontology(),
            consumer="family_engagement",
            semantic_units=units,
            source_register=register,
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "audience_unknown")

    def test_approved_course_release_is_supplemental(self) -> None:
        register, units = self.single_family_fixture(
            family={
                "approval_state": "approved",
                "review_state": "reviewed",
                "rights_state": "approved",
            },
            snapshot={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
            unit={
                "approval_state": "approved",
                "review_state": "reviewed",
            },
        )
        batch = release_content_batch(
            empty_ontology(),
            consumer="course_authoring",
            semantic_units=units,
            source_register=register,
        )

        self.assertEqual(len(batch.eligible), 1)
        self.assertTrue(batch.eligible[0].supplemental)
        self.assertEqual(batch.eligible[0].alignment_status, "supplemental")


if __name__ == "__main__":
    unittest.main()
