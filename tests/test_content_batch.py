from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    ContentBatch,
    ContentOntologyError,
    load_content_ontology,
    release_content_batch,
)
from bioglow.vocabulary.registry import load_vocabulary  # noqa: E402


def _source(
    source_id: str,
    *,
    audience: str | None = None,
    approval_state: str = "approved",
    kind: str = "slides",
    authority_role: str = "instructional_delivery",
) -> dict:
    source = {
        "source_id": source_id,
        "kind": kind,
        "authority_role": authority_role,
        "label": source_id,
        "source_hash": f"hash-{source_id}",
        "rights_status": "provided",
        "approval_state": approval_state,
    }
    if audience is not None:
        source["audience"] = audience
    return source


def _slide(unit_id: str, source_id: str, *, review_state: str = "reviewed") -> dict:
    return {
        "unit_id": unit_id,
        "unit_type": "slide",
        "source_id": source_id,
        "parent_id": None,
        "locator": {"slide": int(unit_id.rsplit("-", 1)[-1])},
        "pedagogical_intent": {
            "primary": "define_explain",
            "secondary": [],
            "what": "A sourced fact.",
            "how": "Explain it.",
            "sequence_role": "opening",
            "learner_action": "Listen.",
            "outcome_ids": ["outcome-1"],
            "no_direct_outcome": False,
            "no_direct_outcome_rationale": None,
        },
        "assistant_intents": ["explain"],
        "timing": {},
        "review_state": review_state,
        "visual_role": None,
        "visual_message": None,
        "bounds": None,
    }


def batch_ontology() -> dict:
    return {
        "schema_version": "1.1",
        "program_purpose": "A source-grounded curriculum.",
        "sources": [
            _source(
                "guide",
                kind="guide",
                authority_role="curriculum_authority",
                audience="mixed",
            ),
            _source("slides", audience="learner"),
            _source("team", audience="coach"),
            _source("unknown-source"),
            _source("unapproved", audience="learner", approval_state="provided"),
        ],
        "sessions": [
            {
                "session_id": "session-1",
                "number": 1,
                "title": "One",
                "outcome_ids": ["outcome-1"],
            }
        ],
        "outcomes": [
            {
                "outcome_id": "outcome-1",
                "text": "Explain a sourced fact.",
                "source_id": "guide",
                "review_state": "source_stated",
                "locator": {"page": 1},
            }
        ],
        "units": [
            _slide("slides-1", "slides"),
            _slide("team-2", "team"),
            _slide("unknown-3", "unknown-source"),
            _slide("unapproved-4", "unapproved"),
            _slide("slides-5", "slides", review_state="needs_review"),
        ],
        "governance": [],
        "coverage": [
            {
                "source_kind": "slides",
                "status": "covered",
                "reason": "All slides are inventoried.",
            },
            {
                "source_kind": "link",
                "status": "unavailable",
                "reason": "No approved link snapshots.",
            },
        ],
    }


def write_ontology(raw: dict) -> Path:
    directory = Path(tempfile.mkdtemp())
    path = directory / "ontology.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def release(raw: dict, consumer: str, **kwargs) -> ContentBatch:
    return release_content_batch(
        load_content_ontology(write_ontology(raw)), consumer=consumer, **kwargs
    )


class ReleaseContentBatchAudienceTests(unittest.TestCase):
    def test_child_game_suggestions_only_use_learner_and_mixed_audience(self) -> None:
        batch = release(batch_ontology(), "child_game_suggestion")

        self.assertEqual(
            {record.record_id for record in batch.eligible},
            {"slides-1"},
        )
        reasons = {
            record.record_id: record.reason_code for record in batch.excluded
        }
        self.assertEqual(reasons["team-2"], "audience_disallowed")
        self.assertEqual(reasons["unknown-3"], "audience_unknown")
        self.assertEqual(reasons["unapproved-4"], "source_not_approved")

    def test_course_authoring_uses_coach_and_unknown_audience_with_label(self) -> None:
        batch = release(batch_ontology(), "course_authoring")

        by_id = {record.record_id: record for record in batch.eligible}
        self.assertEqual(
            set(by_id),
            {"slides-1", "team-2", "unknown-3"},
        )
        self.assertEqual(by_id["team-2"].audience, "coach")
        self.assertEqual(by_id["unknown-3"].audience, "unknown")
        self.assertNotIn("unapproved-4", by_id)

    def test_unreviewed_claims_are_excluded_for_both_consumers(self) -> None:
        for consumer in ("child_game_suggestion", "course_authoring"):
            batch = release(batch_ontology(), consumer)
            excluded = {record.record_id: record for record in batch.excluded}
            self.assertEqual(
                excluded["slides-5"].reason_code,
                "claim_not_approved",
                consumer,
            )

    def test_legacy_1_0_records_are_child_ineligible_without_audience(self) -> None:
        raw = batch_ontology()
        raw["schema_version"] = "1.0"
        for source in raw["sources"]:
            source.pop("audience", None)

        batch = release(raw, "child_game_suggestion")

        self.assertEqual(batch.eligible, ())
        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["slides-1"].reason_code, "audience_unknown")

    def test_records_keep_source_locator_and_role(self) -> None:
        batch = release(batch_ontology(), "course_authoring")

        record = next(r for r in batch.eligible if r.record_id == "team-2")
        self.assertEqual(record.source_id, "team")
        self.assertEqual(record.authority_role, "instructional_delivery")
        self.assertEqual(record.locator, {"slide": 2})
        self.assertEqual(record.review_state, "reviewed")


def visual_batch_ontology() -> dict:
    raw = batch_ontology()
    raw["sources"].extend(
        [
            _source("vision", audience="learner", kind="vision"),
            _source(
                "build",
                audience="learner",
                kind="build",
                authority_role="build_authority",
            ),
            _source(
                "build-coach",
                audience="coach",
                kind="build",
                authority_role="build_authority",
            ),
        ]
    )
    raw["units"].extend(
        [
            {
                "unit_id": "slides-1-region",
                "unit_type": "region",
                "source_id": "vision",
                "parent_id": "slides-1",
                "locator": {
                    "slide": 1,
                    "shape_name": "Rectangle 3",
                    "chunk_id": "slides-1#c02",
                    "bbox": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
                },
                "pedagogical_intent": {
                    "primary": "define_explain",
                    "secondary": [],
                    "what": "A lift platform.",
                    "how": "Point at the diagram.",
                    "sequence_role": "example",
                    "learner_action": "Observe.",
                    "outcome_ids": ["outcome-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "assistant_intents": ["explain"],
                "timing": {},
                "review_state": "reviewed",
                "visual_role": "process",
                "visual_message": "A lift platform assembled from beams.",
                "bounds": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            },
            {
                "unit_id": "build-1-step",
                "unit_type": "build_step",
                "source_id": "build",
                "parent_id": None,
                "locator": {"page": 1, "step": "1"},
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            },
            {
                "unit_id": "build-2-step",
                "unit_type": "build_step",
                "source_id": "build",
                "parent_id": None,
                "locator": {"page": 2, "step": "2"},
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            },
            {
                "unit_id": "build-3-step",
                "unit_type": "build_step",
                "source_id": "build",
                "parent_id": None,
                "locator": {"page": 3, "step": "3"},
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            },
            {
                "unit_id": "build-coach-step",
                "unit_type": "build_step",
                "source_id": "build-coach",
                "parent_id": None,
                "locator": {"page": 4, "step": "4"},
                "pedagogical_intent": None,
                "assistant_intents": [],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            },
        ]
    )

    def link(
        visual_unit_id: str,
        build_step_id: str,
        context_kind: str,
        review_state: str,
        build_locator: dict,
    ) -> dict:
        return {
            "visual_unit_id": visual_unit_id,
            "build_step_id": build_step_id,
            "visual_locator": {
                "slide": 1,
                "shape_name": "Rectangle 3",
                "chunk_id": "slides-1#c02",
            },
            "build_locator": build_locator,
            "context_kind": context_kind,
            "review_state": review_state,
            "evidence": {"source_id": "build", **build_locator},
        }

    raw["visual_context_links"] = [
        link(
            "slides-1-region",
            "build-1-step",
            "instruction_derived",
            "source_stated",
            {"page": 1, "step": "1"},
        ),
        link(
            "slides-1-region",
            "build-2-step",
            "visual_reviewed",
            "reviewed",
            {"page": 2, "step": "2"},
        ),
        link(
            "slides-1-region",
            "build-3-step",
            "instruction_derived",
            "needs_review",
            {"page": 3, "step": "3"},
        ),
        link(
            "slides-1-region",
            "build-coach-step",
            "instruction_derived",
            "source_stated",
            {"page": 4, "step": "4"},
        ),
    ]
    return raw


class ReleaseContentBatchVisualContextTests(unittest.TestCase):
    def test_visual_links_keep_both_locators_and_context_kind(self) -> None:
        batch = release(visual_batch_ontology(), "child_game_suggestion")

        links = {
            record.record_id: record
            for record in batch.eligible
            if record.record_type == "visual_context_link"
        }
        record = links["slides-1-region->build-1-step"]
        self.assertEqual(record.context_kind, "instruction_derived")
        self.assertEqual(record.audience, "learner")
        self.assertEqual(record.locator.get("slide"), 1)
        self.assertEqual(record.provenance["build_locator"], {"page": 1, "step": "1"})
        self.assertEqual(record.provenance["evidence"]["page"], 1)
        self.assertEqual(links["slides-1-region->build-2-step"].context_kind, "visual_reviewed")

    def test_needs_review_visual_link_is_excluded(self) -> None:
        batch = release(visual_batch_ontology(), "child_game_suggestion")

        excluded = {record.record_id: record for record in batch.excluded}
        record = excluded["slides-1-region->build-3-step"]
        self.assertEqual(record.reason_code, "claim_not_approved")

    def test_link_with_coach_build_step_is_not_child_facing(self) -> None:
        batch = release(visual_batch_ontology(), "child_game_suggestion")

        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(
            excluded["slides-1-region->build-coach-step"].reason_code,
            "endpoint_not_eligible",
        )

        course_batch = release(visual_batch_ontology(), "course_authoring")
        course_links = {
            record.record_id
            for record in course_batch.eligible
            if record.record_type == "visual_context_link"
        }
        self.assertIn("slides-1-region->build-coach-step", course_links)


def vocabulary_seed() -> dict:
    return {
        "schema_version": "0.3",
        "sources": {},
        "occurrences": [
            {
                "occurrence_id": "occ:1",
                "project_id": "book-2",
                "sub_build_id": "bag-7",
                "step": "build-1-step",
                "substep": "1.1",
                "concept_id": None,
                "quantity": 1,
                "attributes": {"source_label": "tan plate"},
                "review_state": "source_stated",
                "provenance": {"source_id": "build", "page": 1, "step": "1.1"},
            },
            {
                "occurrence_id": "occ:2",
                "project_id": "book-2",
                "sub_build_id": "bag-7",
                "step": "build-1-step",
                "substep": "1.2",
                "concept_id": None,
                "quantity": 1,
                "attributes": {"source_label": "axle"},
                "review_state": "needs_review",
                "provenance": {"source_id": "build", "page": 1, "step": "1.2"},
            },
        ],
        "function_claims": [
            {
                "claim_id": "fn:1",
                "occurrence_id": "occ:1",
                "role": "structure",
                "goal": None,
                "step": "build-1-step",
                "claim_type": "source_stated",
                "review_state": "source_stated",
                "evidence": {"source_id": "build", "page": 1, "step": "1.1"},
            }
        ],
        "selection_rationales": [
            {
                "rationale_id": "rat:1",
                "occurrence_id": "occ:1",
                "step_id": "build-1-step",
                "goal": None,
                "rationale_text": "Holds the beams apart.",
                "basis_claim_ids": [],
                "function_claim_id": "fn:1",
                "outcome_ids": [],
                "no_direct_outcome": True,
                "no_direct_outcome_rationale": "The source states no outcome.",
                "claim_type": "source_stated",
                "review_state": "source_stated",
                "evidence": {"source_id": "build", "page": 1, "step": "1.1"},
            },
            {
                "rationale_id": "rat:2",
                "occurrence_id": "occ:2",
                "step_id": "build-1-step",
                "goal": None,
                "rationale_text": "Not approved yet.",
                "basis_claim_ids": [],
                "function_claim_id": None,
                "outcome_ids": [],
                "no_direct_outcome": True,
                "no_direct_outcome_rationale": "The source states no outcome.",
                "claim_type": "source_stated",
                "review_state": "needs_review",
                "evidence": {"source_id": "build", "page": 1, "step": "1.2"},
            },
        ],
        "step_sessions": [
            {
                "step_id": "build-1-step",
                "session_id": "session-1",
                "claim_type": "source_stated",
                "review_state": "source_stated",
                "evidence": {"source_id": "guide", "page": 1},
            }
        ],
    }


def load_vocabulary_fixture(raw: dict):
    path = write_ontology(raw)
    return load_vocabulary(path)


class ReleaseContentBatchVocabularyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vocabulary = load_vocabulary_fixture(vocabulary_seed())

    def test_part_and_rationale_records_follow_consumer_gates(self) -> None:
        batch = release(
            visual_batch_ontology(),
            "child_game_suggestion",
            vocabulary=self.vocabulary,
        )

        by_id = {record.record_id: record for record in batch.eligible}
        self.assertEqual(by_id["occ:1"].record_type, "part_occurrence")
        self.assertEqual(by_id["occ:1"].audience, "learner")
        self.assertEqual(by_id["occ:1"].locator.get("page"), 1)
        self.assertEqual(by_id["rat:1"].record_type, "selection_rationale")
        self.assertEqual(by_id["fn:1"].record_type, "function_claim")
        self.assertNotIn("occ:2", by_id)
        self.assertNotIn("rat:2", by_id)

        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["occ:2"].reason_code, "claim_not_approved")
        self.assertEqual(excluded["rat:2"].reason_code, "claim_not_approved")

    def test_step_session_use_is_inherited_as_provenance(self) -> None:
        batch = release(
            visual_batch_ontology(),
            "child_game_suggestion",
            vocabulary=self.vocabulary,
        )

        record = next(r for r in batch.eligible if r.record_id == "occ:1")
        self.assertEqual(record.session_ids, ("session-1",))

    def test_rationale_evidence_is_preserved(self) -> None:
        batch = release(
            visual_batch_ontology(),
            "course_authoring",
            vocabulary=self.vocabulary,
        )

        record = next(r for r in batch.eligible if r.record_id == "rat:1")
        self.assertEqual(record.provenance["evidence"]["step"], "1.1")
        self.assertEqual(record.claim_type, "source_stated")

    def test_rationale_for_excluded_occurrence_is_not_released(self) -> None:
        seed = vocabulary_seed()
        seed["selection_rationales"][1]["review_state"] = "source_stated"
        vocabulary = load_vocabulary_fixture(seed)

        batch = release(
            visual_batch_ontology(),
            "child_game_suggestion",
            vocabulary=vocabulary,
        )

        ids = {record.record_id for record in batch.eligible}
        self.assertNotIn("rat:2", ids)
        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["rat:2"].reason_code, "occurrence_not_eligible")

    def test_function_claim_for_excluded_occurrence_is_not_released(self) -> None:
        seed = vocabulary_seed()
        seed["function_claims"][0]["occurrence_id"] = "occ:2"
        seed["selection_rationales"] = []
        vocabulary = load_vocabulary_fixture(seed)

        batch = release(
            visual_batch_ontology(),
            "child_game_suggestion",
            vocabulary=vocabulary,
        )

        ids = {record.record_id for record in batch.eligible}
        self.assertNotIn("fn:1", ids)
        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["fn:1"].reason_code, "occurrence_not_eligible")


def v12_ontology() -> dict:
    raw = batch_ontology()
    raw["schema_version"] = "1.2"
    raw["sources"].append(
        _source(
            "family-notes",
            audience="caregiver",
            kind="supplemental",
            authority_role="supplemental",
        )
    )
    raw["units"].append(_slide("family-6", "family-notes"))
    return raw


class ReleaseContentBatchVersion12Tests(unittest.TestCase):
    def test_course_authoring_keeps_caregiver_and_supplemental_labels(self) -> None:
        batch = release(v12_ontology(), "course_authoring")
        record = next(item for item in batch.eligible if item.record_id == "family-6")

        self.assertEqual(record.audience, "caregiver")
        self.assertEqual(record.source_kind, "supplemental")
        self.assertTrue(record.supplemental)

    def test_caregiver_audience_is_not_child_facing(self) -> None:
        batch = release(v12_ontology(), "child_game_suggestion")
        excluded = {item.record_id: item for item in batch.excluded}

        self.assertEqual(excluded["family-6"].reason_code, "audience_disallowed")

    def test_reviewed_learner_override_can_release_a_supplemental_unit(self) -> None:
        raw = v12_ontology()
        unit = next(item for item in raw["units"] if item["unit_id"] == "family-6")
        unit["audience"] = "learner"
        unit["review_state"] = "reviewed"

        batch = release(raw, "child_game_suggestion")
        record = next(item for item in batch.eligible if item.record_id == "family-6")

        self.assertEqual(record.audience, "learner")
        self.assertEqual(record.source_kind, "supplemental")
        self.assertTrue(record.supplemental)


class ReleaseContentBatchScopeTests(unittest.TestCase):
    def test_unknown_consumer_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            release(batch_ontology(), "public_chat")

    def test_source_ids_limit_the_released_batch(self) -> None:
        batch = release(
            batch_ontology(),
            "course_authoring",
            source_ids=["slides"],
        )

        self.assertEqual({record.record_id for record in batch.eligible}, {"slides-1"})

    def test_unit_without_source_is_excluded_not_silently_dropped(self) -> None:
        raw = batch_ontology()
        raw["units"][0]["source_id"] = ""

        batch = release(raw, "course_authoring")

        excluded = {record.record_id: record for record in batch.excluded}
        self.assertEqual(excluded["slides-1"].reason_code, "source_not_approved")

    def test_coverage_is_returned_for_the_batch(self) -> None:
        batch = release(
            batch_ontology(),
            "course_authoring",
            source_ids=["slides"],
        )

        self.assertEqual(
            [(entry.source_kind, entry.status) for entry in batch.coverage],
            [("slides", "covered")],
        )

    def test_invalid_ontology_still_fails_at_the_loader(self) -> None:
        raw = copy.deepcopy(batch_ontology())
        raw["units"][0]["source_id"] = "missing"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))


if __name__ == "__main__":
    unittest.main()
