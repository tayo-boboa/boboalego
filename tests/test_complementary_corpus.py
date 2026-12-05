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
from bioglow.complementary_corpus import (  # noqa: E402
    build_complementary_corpus,
)
from bioglow.complementary_review import (  # noqa: E402
    apply_review_evidence,
    load_review_evidence,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
)
UNITS_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json"
)
EVIDENCE_PATH = (
    REPO_ROOT / "data" / "ontology" / "complementary-review-evidence.json"
)
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


class ComplementaryCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(REGISTER_PATH)
        cls.units = load_semantic_units(UNITS_PATH, cls.register)
        cls.evidence = load_review_evidence(
            EVIDENCE_PATH, cls.register, cls.units
        )

    def test_six_source_families(self) -> None:
        self.assertEqual(
            [family.source_id for family in self.register.source_families],
            ["XLR-001", "XLR-002", "XLR-003", "XLR-004", "XLR-005", "XLR-006"],
        )
        for family in self.register.source_families:
            self.assertEqual(family.approval_state, "approved")
            self.assertEqual(family.review_state, "reviewed")
            self.assertEqual(family.rights_state, "pending")
            self.assertTrue(family.snapshot_ids)
        self.assertGreaterEqual(len(self.register.snapshots), 6)

    def test_63_approved_units(self) -> None:
        counts = {
            "XLR-001": 6,
            "XLR-002": 17,
            "XLR-003": 10,
            "XLR-004": 12,
            "XLR-005": 7,
            "XLR-006": 11,
        }
        self.assertEqual(len(self.units.units), 63)
        for source_id, expected in counts.items():
            actual = sum(
                1 for unit in self.units.units if unit.source_id == source_id
            )
            self.assertEqual(actual, expected, source_id)
        for unit in self.units.units:
            self.assertEqual(unit.approval_state, "approved")
            self.assertEqual(unit.review_state, "reviewed")
            self.assertEqual(unit.reviewer, "Coach Tayo")
            self.assertEqual(unit.visual_review_status, "not_visually_reviewed")

    def test_every_unit_resolves_to_family_and_snapshot(self) -> None:
        families = {
            family.source_id: family
            for family in self.register.source_families
        }
        snapshots = {
            snapshot.snapshot_id: snapshot
            for snapshot in self.register.snapshots
        }
        for unit in self.units.units:
            family = families[unit.source_id]
            self.assertIn(unit.snapshot_id, family.snapshot_ids)
            snapshot = snapshots[unit.snapshot_id]
            self.assertEqual(snapshot.source_id, unit.source_id)
            self.assertTrue(unit.source_locator)
            self.assertEqual(
                unit.evidence.exact_locator, unit.source_locator
            )

    def test_units_have_no_direct_session_or_outcome_links(self) -> None:
        data = json.loads(UNITS_PATH.read_text(encoding="utf-8"))
        for unit in data["units"]:
            self.assertNotIn("session_ids", unit)
            self.assertNotIn("outcome_ids", unit)

    def test_rights_safe_storage(self) -> None:
        for family in self.register.source_families:
            for snapshot in self.register.snapshots:
                if snapshot.source_id != family.source_id:
                    continue
                self.assertIn(
                    snapshot.storage, {"metadata_only", "private_cache", "tracked"}
                )
                if family.rights_basis != "open_license":
                    self.assertNotEqual(snapshot.storage, "tracked")

    def test_builder_is_deterministic_and_matches_artifacts(self) -> None:
        manifest_before = MANIFEST_PATH.read_bytes()
        first = build_complementary_corpus()
        second = build_complementary_corpus()
        self.assertEqual(first.register, second.register)
        self.assertEqual(first.units, second.units)
        applied_register, applied_units = apply_review_evidence(
            first.register, first.units, self.evidence
        )
        stored_register = load_source_register(REGISTER_PATH)
        self.assertEqual(
            applied_register.source_families, stored_register.source_families
        )
        self.assertEqual(
            applied_register.snapshots, stored_register.snapshots
        )
        self.assertEqual(
            applied_units.units,
            load_semantic_units(UNITS_PATH, stored_register).units,
        )
        self.assertEqual(MANIFEST_PATH.read_bytes(), manifest_before)

    def test_writes_are_deterministic(self) -> None:
        corpus = build_complementary_corpus()
        with tempfile.TemporaryDirectory() as temp_dir:
            register_path = Path(temp_dir) / "register.json"
            units_path = Path(temp_dir) / "units.json"
            corpus.write(register_path, units_path)
            first_register = register_path.read_bytes()
            first_units = units_path.read_bytes()
            corpus.write(register_path, units_path)
            self.assertEqual(first_register, register_path.read_bytes())
            self.assertEqual(first_units, units_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
