from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    EXTENDED_UNIT_FIELDS,
    CoachArchiveAnnotationError,
    annotation_to_dict,
    load_coach_archive_annotations,
    load_semantic_units,
    semantic_units_to_dict,
    write_semantic_units,
)
from bioglow.source_register import load_source_register  # noqa: E402

REGISTER_ID = "complementary-learning-resources"
ANNOTATION_ID = "complementary-source-semantic-units"
EXTENDED_REGISTER_PATH = (
    REPO_ROOT / "data" / "ontology" / "extended-learning-source-register.json"
)
COACH_ANNOTATIONS_PATH = (
    REPO_ROOT / "data" / "ontology" / "coach-archive-semantic-units.json"
)


def source_register() -> dict:
    return {
        "schema_version": "1.1",
        "register_id": REGISTER_ID,
        "scope": "one complementary source",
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


def semantic_units() -> dict:
    return {
        "schema_version": "1.1",
        "annotation_id": ANNOTATION_ID,
        "source_register_id": REGISTER_ID,
        "scope": "one complementary source",
        "coverage": [
            {
                "source_id": "XLR-001",
                "meaningful_unit_count": 1,
                "unit_ids": ["XLR-001-U001"],
                "disposition": "course_candidate",
                "review_state": "needs_review",
            }
        ],
        "units": [
            {
                "unit_id": "XLR-001-U001",
                "source_id": "XLR-001",
                "snapshot_id": "XLR-001-S001",
                "source_path": "",
                "sha256": "a" * 64,
                "unit_type": "lesson",
                "title": "Ages 5-8, Lesson 1: What Animals Live in the Rainforest?",
                "source_locator": "lesson page",
                "audience": {
                    "controlled_value": "learner",
                    "inferred_audience": "learner",
                    "confidence": "high",
                    "review_state": "inferred_needs_owner_review",
                },
                "source_intent": "Introduce rainforest animals and layers.",
                "source_intent_evidence": "source_stated",
                "inference": "Candidate subject content.",
                "inference_review_state": "needs_review",
                "what": "Rainforest animals and layers.",
                "how": "Video, matching, art.",
                "sequence_role": "Standalone lesson.",
                "learner_action": "Watch, match, discuss.",
                "coach_action": "Prepare printables and guide discussion.",
                "action_evidence": "source_stated",
                "controlled_intent_values": [
                    "define_explain",
                    "practice_apply",
                ],
                "controlled_intent_review_state": "candidate_needs_review",
                "assistant_intents": ["explain", "locate"],
                "evidence": {
                    "text_or_paraphrase": "Lesson overview lists the unit.",
                    "exact_locator": "lesson page",
                    "review_state": "needs_review",
                },
                "bioglow_alignment": "not_established",
                "proposed_application": "Course candidate for Session 1.",
                "review_state": "needs_review",
                "approval_state": "candidate",
                "visual_review_status": "not_visually_reviewed",
                "disposition": "course_candidate",
                "extraction_method": "native_pdf_text",
                "material_profile": {
                    "material_class": ["printed_paper"],
                    "items": ["worksheet"],
                    "substitutions": [],
                    "availability": "common",
                    "cost": "low",
                    "prep": "print",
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
                    "tags": ["visual", "language"],
                    "notes": "Offer picture cards.",
                },
                "game_profile": {
                    "structure": "matching",
                    "mechanic": "matching",
                    "scoring_policy": "no_score",
                    "players": "small_group",
                    "end_condition": "cooperative",
                    "reflection_prompt": "Which animal surprised you?",
                },
                "source_use": ["curriculum_subject"],
                "delivery_lane": ["course"],
            }
        ],
    }


def write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class SemanticUnitRegisterTests(unittest.TestCase):
    def load_batch(self, payload: dict):
        with tempfile.TemporaryDirectory() as temp_dir:
            register_path = write_json(
                Path(temp_dir) / "register.json", source_register()
            )
            units_path = write_json(
                Path(temp_dir) / "units.json", payload
            )
            register = load_source_register(register_path)
            return load_semantic_units(units_path, register)

    def test_loads_unit_with_structured_profiles(self) -> None:
        batch = self.load_batch(semantic_units())

        self.assertEqual(batch.schema_version, "1.1")
        unit = batch.units[0]
        self.assertEqual(unit.unit_id, "XLR-001-U001")
        self.assertEqual(unit.snapshot_id, "XLR-001-S001")
        self.assertEqual(unit.approval_state, "candidate")
        self.assertEqual(
            unit.material_profile["material_class"], ["printed_paper"]
        )
        self.assertEqual(unit.time_profile["time_band"], "40_plus")
        self.assertEqual(unit.game_profile["scoring_policy"], "no_score")
        self.assertEqual(unit.source_use, ("curriculum_subject",))
        self.assertEqual(unit.delivery_lane, ("course",))

    def test_family_unit_may_keep_unknown_audience(self) -> None:
        raw = semantic_units()
        raw["units"][0]["audience"]["controlled_value"] = None
        batch = self.load_batch(raw)
        self.assertIsNone(batch.units[0].audience.controlled_value)

    def test_rejects_missing_or_unknown_snapshot(self) -> None:
        for snapshot_id in (None, "XLR-001-S999"):
            with self.subTest(snapshot_id=snapshot_id):
                raw = semantic_units()
                if snapshot_id is None:
                    raw["units"][0].pop("snapshot_id")
                else:
                    raw["units"][0]["snapshot_id"] = snapshot_id
                with self.assertRaises(CoachArchiveAnnotationError):
                    self.load_batch(raw)

    def test_rejects_invalid_profiles(self) -> None:
        cases = (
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
                raw = semantic_units()
                raw["units"][0][field] = value
                with self.assertRaises(CoachArchiveAnnotationError):
                    self.load_batch(raw)

    def test_rejects_flat_scoring_and_alignment_fields(self) -> None:
        for field in ("scoring", "points", "session_ids", "outcome_ids"):
            with self.subTest(field=field):
                raw = semantic_units()
                raw["units"][0][field] = ["x"]
                with self.assertRaises(CoachArchiveAnnotationError):
                    self.load_batch(raw)

    def test_approval_requires_reviewed_evidence_and_reviewer(self) -> None:
        raw = semantic_units()
        raw["units"][0]["approval_state"] = "approved"
        with self.assertRaises(CoachArchiveAnnotationError):
            self.load_batch(raw)

        raw = semantic_units()
        raw["units"][0]["approval_state"] = "approved"
        raw["units"][0]["review_state"] = "reviewed"
        raw["units"][0]["reviewer"] = "coach"
        batch = self.load_batch(raw)
        self.assertEqual(batch.units[0].approval_state, "approved")
        self.assertEqual(batch.units[0].reviewer, "coach")

    def test_write_round_trip_is_deterministic(self) -> None:
        batch = self.load_batch(semantic_units())
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = Path(temp_dir) / "first.json"
            second_path = Path(temp_dir) / "second.json"
            write_semantic_units(batch, first_path)
            write_semantic_units(batch, second_path)
            self.assertEqual(first_path.read_bytes(), second_path.read_bytes())
            loaded = load_semantic_units(
                first_path,
                load_source_register(
                    write_json(
                        Path(temp_dir) / "register.json", source_register()
                    )
                ),
            )
        self.assertEqual(loaded.units, batch.units)

    def test_1_0_annotation_write_omits_extended_fields(self) -> None:
        register = load_source_register(EXTENDED_REGISTER_PATH)
        batch = load_coach_archive_annotations(
            COACH_ANNOTATIONS_PATH, register
        )
        data = annotation_to_dict(batch)
        self.assertEqual(data["schema_version"], "1.0")
        for field in EXTENDED_UNIT_FIELDS:
            self.assertNotIn(field, data["units"][0])
        self.assertNotIn(
            "snapshot_id", semantic_units_to_dict(batch)["units"][0]
        )


if __name__ == "__main__":
    unittest.main()
