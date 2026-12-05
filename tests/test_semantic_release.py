from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.coach_archive_annotations import (  # noqa: E402
    AnnotatedSourceUnit,
    AnnotationAudience,
    AnnotationEvidence,
    CoachArchiveAnnotationBatch,
    SourceAnnotationCoverage,
    load_semantic_units,
)
from bioglow.content_ontology import (  # noqa: E402
    ContentOntology,
    release_content_batch,
)
from bioglow.crosswalks import (  # noqa: E402
    Crosswalk,
    CrosswalkEvidence,
    CrosswalkRegister,
)
from bioglow.source_register import (  # noqa: E402
    RegisterAudience,
    Snapshot,
    SourceFamily,
    SourceRegister,
    load_source_register,
)

ANNOTATION_ID = "complementary-source-semantic-units"
REGISTER_ID = "complementary-learning-resources"


def make_unit(**overrides):
    values = {
        "unit_id": "XLR-001-U001",
        "source_id": "XLR-001",
        "source_path": "",
        "sha256": "a" * 64,
        "unit_type": "lesson",
        "title": "A test lesson",
        "source_locator": "Lesson 1",
        "audience": AnnotationAudience(
            controlled_value="learner",
            inferred_audience="learner",
            confidence="high",
            review_state="reviewed",
        ),
        "source_intent": "Teach a lesson.",
        "source_intent_evidence": "source_stated",
        "inference": "Supplemental candidate.",
        "inference_review_state": "reviewed",
        "what": "A test lesson.",
        "how": "Run the source activity.",
        "sequence_role": "Standalone.",
        "learner_action": "Participate.",
        "coach_action": "Prepare materials.",
        "action_evidence": "source_stated",
        "controlled_intent_values": ("define_explain",),
        "controlled_intent_review_state": "candidate_needs_review",
        "assistant_intents": ("explain",),
        "evidence": AnnotationEvidence(
            text_or_paraphrase="Source lesson evidence.",
            exact_locator="Lesson 1",
            review_state="reviewed",
        ),
        "bioglow_alignment": "not_established",
        "proposed_application": "Supplemental course candidate.",
        "review_state": "reviewed",
        "visual_review_status": "not_visually_reviewed",
        "disposition": "course_candidate",
        "extraction_method": "manual_web_review",
        "snapshot_id": "XLR-001-S001",
        "approval_state": "approved",
        "reviewer": "owner",
        "material_profile": {
            "material_class": ["printed_paper"],
            "items": ["paper"],
            "substitutions": [],
            "availability": "common",
            "cost": "low",
            "prep": "review",
        },
        "time_profile": {
            "source_stated_minutes": 45,
            "estimate_minutes": 45,
            "time_band": "40_plus",
        },
        "age_profile": {"source_stated": "5-8", "reviewed": "5-8"},
        "safety_profile": {
            "hazards": [],
            "supervision": "coach_nearby",
            "mitigations": "Review materials.",
            "review_state": "reviewed",
        },
        "adaptation_profile": {"tags": ["visual"], "notes": "Offer alternatives."},
        "game_profile": None,
        "source_use": ("curriculum_subject",),
        "delivery_lane": ("course",),
    }
    values.update(overrides)
    return AnnotatedSourceUnit(**values)


def make_batch(*units: AnnotatedSourceUnit) -> CoachArchiveAnnotationBatch:
    return CoachArchiveAnnotationBatch(
        schema_version="1.1",
        annotation_id=ANNOTATION_ID,
        source_register_id=REGISTER_ID,
        scope="test",
        sources=(
            SourceAnnotationCoverage(
                source_id=units[0].source_id,
                meaningful_unit_count=len(units),
                unit_ids=tuple(unit.unit_id for unit in units),
                disposition="course_candidate",
                review_state="reviewed",
            ),
        ),
        units=tuple(units),
        summary={},
    )


def make_register(
    *,
    family: dict | None = None,
    snapshot: dict | None = None,
) -> SourceRegister:
    family_values = {
        "source_id": "XLR-001",
        "title": "Test family",
        "publisher": "Test publisher",
        "canonical_url": "https://example.com/curriculum",
        "source_type": "web",
        "source_kind": "supplemental",
        "authority_role": "supplemental",
        "rights_state": "approved",
        "rights_basis": "open_license",
        "license_id": "CC BY-NC-SA 4.0",
        "attribution": "Test publisher",
        "redistribution": "allowed_with_conditions",
        "adaptation": "allowed_with_conditions",
        "approval_state": "approved",
        "review_state": "reviewed",
        "audience": RegisterAudience(
            declared="learner",
            inferred="learner",
            confidence="high",
            review_state="reviewed",
        ),
        "scope": ("5-8",),
        "snapshot_ids": ("XLR-001-S001",),
        "related_sources": (),
    }
    snapshot_values = {
        "snapshot_id": "XLR-001-S001",
        "source_id": "XLR-001",
        "url": "https://example.com/curriculum",
        "retrieved_at": "2026-12-05T00:00:00Z",
        "http_status": 200,
        "media_type": "text/html",
        "content_hash": "b" * 64,
        "storage": "metadata_only",
        "rights_state": "approved",
        "approval_state": "approved",
        "review_state": "reviewed",
        "locator": {"scope": "test"},
    }
    if family:
        family_values.update(family)
    if snapshot:
        snapshot_values.update(snapshot)
    return SourceRegister(
        schema_version="1.1",
        register_id=REGISTER_ID,
        scope="test",
        manifest_policy={
            "mutates_manifest": False,
            "source_approval": "not_granted",
        },
        sources=(),
        summary={},
        processing_outcomes={},
        source_families=(SourceFamily(**family_values),),
        snapshots=(Snapshot(**snapshot_values),),
    )


def make_ontology() -> ContentOntology:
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


def make_crosswalk(
    *,
    approval_state: str = "approved",
    review_state: str = "reviewed",
    session_id: str = "session-1",
) -> CrosswalkRegister:
    return CrosswalkRegister(
        schema_version="1.0",
        crosswalk_register_id="complementary-crosswalks",
        content_ontology_schema_version="1.3",
        semantic_units_annotation_id=ANNOTATION_ID,
        crosswalks=(
            Crosswalk(
                crosswalk_id="XLR-001-U001#cw001",
                unit_id="XLR-001-U001",
                session_id=session_id,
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


class SemanticReleaseGateTests(unittest.TestCase):
    def test_child_game_excludes_complementary_unit_by_lane(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="child_game_suggestion",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), 1)
        self.assertEqual(batch.excluded[0].reason_code, "lane_not_eligible")

    def test_source_rights_and_family_approval_are_required(self) -> None:
        rights = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(family={"rights_state": "pending"}),
        )
        self.assertEqual(rights.eligible, ())
        self.assertEqual(rights.excluded[0].reason_code, "rights_not_cleared")

        approval = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(family={"approval_state": "candidate"}),
        )
        self.assertEqual(approval.eligible, ())
        self.assertEqual(approval.excluded[0].reason_code, "approval_missing")

    def test_snapshot_must_exist_and_be_approved(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(snapshot={"approval_state": "candidate"}),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "snapshot_unavailable")

    def test_unit_evidence_must_be_reviewed(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit(review_state="needs_review")),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "claim_not_approved")


class SemanticReleaseInputTests(unittest.TestCase):
    def test_course_authoring_rejects_disallowed_source_use_and_lane(self) -> None:
        use = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit(source_use=("reference_only",))),
            source_register=make_register(),
        )
        self.assertEqual(use.excluded[0].reason_code, "source_use_not_allowed")

        lane = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit(delivery_lane=("reference",))),
            source_register=make_register(),
        )
        self.assertEqual(lane.excluded[0].reason_code, "lane_not_eligible")

    def test_family_engagement_rejects_disallowed_source_use_and_lane(self) -> None:
        common = {
            "audience": AnnotationAudience(
                controlled_value="caregiver",
                inferred_audience="caregiver",
                confidence="high",
                review_state="reviewed",
            )
        }
        use = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    **common,
                    source_use=("curriculum_subject",),
                    delivery_lane=("family",),
                )
            ),
            source_register=make_register(),
        )
        self.assertEqual(use.excluded[0].reason_code, "source_use_not_allowed")

        lane = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    **common,
                    source_use=("family_engagement",),
                    delivery_lane=("course",),
                )
            ),
            source_register=make_register(),
        )
        self.assertEqual(lane.excluded[0].reason_code, "lane_not_eligible")

    def test_source_ids_filter_semantic_units(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            source_ids=("XLR-999",),
            semantic_units=make_batch(make_unit()),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded, ())

    def test_crosswalk_register_must_match_semantic_units(self) -> None:
        crosswalks = make_crosswalk()
        mismatched = CrosswalkRegister(
            schema_version=crosswalks.schema_version,
            crosswalk_register_id=crosswalks.crosswalk_register_id,
            content_ontology_schema_version=(crosswalks.content_ontology_schema_version),
            semantic_units_annotation_id="different-annotation",
            crosswalks=crosswalks.crosswalks,
            summary={},
        )

        with self.assertRaises(ValueError):
            release_content_batch(
                make_ontology(),
                consumer="course_authoring",
                semantic_units=make_batch(make_unit()),
                source_register=make_register(),
                crosswalks=mismatched,
            )


class SemanticReleaseCrosswalkTests(unittest.TestCase):
    def test_unapproved_crosswalk_blocks_course_release(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(),
            crosswalks=make_crosswalk(
                approval_state="candidate",
                review_state="needs_review",
            ),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), 1)
        self.assertEqual(batch.excluded[0].reason_code, "crosswalk_not_approved")

    def test_approved_crosswalk_labels_alignment(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(),
            crosswalks=make_crosswalk(),
        )

        self.assertEqual(len(batch.eligible), 1)
        record = batch.eligible[0]
        self.assertEqual(record.alignment_status, "crosswalk_approved")
        self.assertEqual(record.crosswalk_ids, ("XLR-001-U001#cw001",))
        self.assertEqual(record.session_ids, ("session-1",))
        self.assertEqual(record.provenance["alignment_status"], "crosswalk_approved")

    def test_family_engagement_does_not_require_a_crosswalk(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    audience=AnnotationAudience(
                        controlled_value="caregiver",
                        inferred_audience="caregiver",
                        confidence="high",
                        review_state="reviewed",
                    ),
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                )
            ),
            source_register=make_register(),
            crosswalks=make_crosswalk(
                approval_state="candidate",
                review_state="needs_review",
            ),
        )

        self.assertEqual(len(batch.eligible), 1)
        self.assertEqual(batch.eligible[0].alignment_status, "supplemental")


class SemanticReleaseMaterialSafetyTests(unittest.TestCase):
    def test_material_profile_is_required(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit(material_profile=None)),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "material_not_inventory")

    def test_unreviewed_safety_blocks_release(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(
                make_unit(
                    material_profile={
                        "material_class": ["household_consumable"],
                        "items": ["scissors", "paper"],
                        "substitutions": [],
                        "availability": "common",
                        "cost": "low",
                        "prep": "review",
                    },
                    safety_profile={
                        "hazards": ["scissors"],
                        "supervision": "adult_required",
                        "mitigations": "Supervise cutting.",
                        "review_state": "needs_review",
                    },
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "safety_not_reviewed")

    def test_family_engagement_rejects_dangerous_tools(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    audience=AnnotationAudience(
                        controlled_value="caregiver",
                        inferred_audience="caregiver",
                        confidence="high",
                        review_state="reviewed",
                    ),
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                    material_profile={
                        "material_class": ["dangerous_tool"],
                        "items": ["craft knife"],
                        "substitutions": [],
                        "availability": "common",
                        "cost": "low",
                        "prep": "review",
                    },
                    safety_profile={
                        "hazards": ["sharp_tool"],
                        "supervision": "adult_required",
                        "mitigations": "Adult only.",
                        "review_state": "reviewed",
                    },
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "material_not_inventory")

    def test_family_engagement_rejects_source_scored_game(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    audience=AnnotationAudience(
                        controlled_value="caregiver",
                        inferred_audience="caregiver",
                        confidence="high",
                        review_state="reviewed",
                    ),
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                    game_profile={
                        "structure": "relay",
                        "mechanic": "sorting",
                        "scoring_policy": "source_scored_reference_only",
                        "players": "family",
                        "end_condition": "time_end",
                        "reflection_prompt": "What helped?",
                    },
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(batch.excluded[0].reason_code, "scoring_not_allowed")


class SemanticReleaseFamilyTests(unittest.TestCase):
    def test_family_engagement_requires_caregiver_value(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    audience=AnnotationAudience(
                        controlled_value=None,
                        inferred_audience="caregiver",
                        confidence="medium",
                        review_state="inferred_needs_owner_review",
                    ),
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), 1)
        self.assertEqual(batch.excluded[0].reason_code, "audience_unknown")

    def test_family_engagement_releases_approved_caregiver_unit(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    audience=AnnotationAudience(
                        controlled_value="caregiver",
                        inferred_audience="caregiver",
                        confidence="high",
                        review_state="reviewed",
                    ),
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(len(batch.eligible), 1)
        self.assertEqual(batch.eligible[0].audience, "caregiver")
        self.assertTrue(batch.eligible[0].supplemental)
        self.assertEqual(batch.excluded, ())

    def test_family_engagement_rejects_non_caregiver_audience(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="family_engagement",
            semantic_units=make_batch(
                make_unit(
                    source_use=("family_engagement",),
                    delivery_lane=("family",),
                )
            ),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), 1)
        self.assertEqual(batch.excluded[0].reason_code, "audience_disallowed")


class SemanticReleaseCourseTests(unittest.TestCase):
    def test_course_authoring_releases_approved_supplemental_unit(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit()),
            source_register=make_register(),
        )

        self.assertEqual(len(batch.eligible), 1)
        self.assertEqual(batch.eligible[0].record_type, "semantic_unit")
        self.assertEqual(batch.eligible[0].record_id, "XLR-001-U001")
        self.assertTrue(batch.eligible[0].supplemental)
        self.assertEqual(batch.eligible[0].provenance["snapshot_id"], "XLR-001-S001")
        self.assertEqual(batch.eligible[0].provenance["alignment_status"], "supplemental")
        self.assertEqual(batch.excluded, ())

    def test_course_authoring_excludes_candidate_unit(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="course_authoring",
            semantic_units=make_batch(make_unit(approval_state="candidate")),
            source_register=make_register(),
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), 1)
        self.assertEqual(batch.excluded[0].reason_code, "approval_missing")


class SemanticReleaseCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = load_source_register(
            REPO_ROOT / "data" / "ontology" / "complementary-learning-source-register.json"
        )
        cls.units = load_semantic_units(
            REPO_ROOT / "data" / "ontology" / "complementary-semantic-units.json",
            cls.register,
        )

    def test_child_game_excludes_every_candidate_unit(self) -> None:
        batch = release_content_batch(
            make_ontology(),
            consumer="child_game_suggestion",
            semantic_units=self.units,
            source_register=self.register,
        )

        self.assertEqual(batch.eligible, ())
        self.assertEqual(len(batch.excluded), len(self.units.units))
        self.assertEqual(
            {item.record_id for item in batch.excluded},
            {unit.unit_id for unit in self.units.units},
        )
        self.assertEqual(
            {item.reason_code for item in batch.excluded},
            {"lane_not_eligible"},
        )

    def test_course_and_family_release_no_candidate_unit(self) -> None:
        for consumer in ("course_authoring", "family_engagement"):
            with self.subTest(consumer=consumer):
                batch = release_content_batch(
                    make_ontology(),
                    consumer=consumer,
                    semantic_units=self.units,
                    source_register=self.register,
                )
                self.assertEqual(batch.eligible, ())
                self.assertEqual(len(batch.excluded), len(self.units.units))


if __name__ == "__main__":
    unittest.main()
