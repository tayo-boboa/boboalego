from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.content_ontology import (  # noqa: E402
    ContentOntologyError,
    load_content_ontology,
)


def base_ontology() -> dict:
    return {
        "schema_version": "1.4",
        "program_purpose": "Test purpose",
        "sources": [
            {
                "source_id": "src",
                "kind": "slides",
                "authority_role": "instructional_delivery",
                "label": "Test slides",
                "source_hash": "a" * 64,
                "rights_status": "provided",
                "approval_state": "approved",
            }
        ],
        "sessions": [
            {
                "session_id": "session-1",
                "number": 1,
                "title": "Test session",
                "outcome_ids": ["outcome-1"],
                "session_arc": [
                    {"sequence_role": "opener", "unit_id": "slide-1"},
                ],
            }
        ],
        "outcomes": [
            {
                "outcome_id": "outcome-1",
                "text": "The team will test the contract.",
                "source_id": "src",
                "review_state": "reviewed",
            }
        ],
        "units": [
            {
                "unit_id": "slide-1",
                "unit_type": "slide",
                "source_id": "src",
                "parent_id": None,
                "locator": {"slide": 1, "chunk_id": "src#s01#c01"},
                "pedagogical_intent": {
                    "primary": "orient_recall",
                    "secondary": [],
                    "what": "Test slide",
                    "how": "Show it",
                    "sequence_role": "opener",
                    "learner_action": "Look",
                    "outcome_ids": ["outcome-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "session_id": "session-1",
                "review_state": "reviewed",
                "approval_state": "approved",
            },
            {
                "unit_id": "build-1",
                "unit_type": "build_step",
                "source_id": "src",
                "parent_id": None,
                "locator": {"page": 1, "step": 1, "chunk_id": "build-1"},
                "session_id": "session-1",
                "review_state": "reviewed",
                "approval_state": "approved",
            },
            {
                "unit_id": "region-1",
                "unit_type": "region",
                "source_id": "src",
                "parent_id": "slide-1",
                "locator": {
                    "slide": 1,
                    "shape_name": "Picture 1",
                    "chunk_id": "src#s01#c01",
                    "bbox": {"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.3},
                },
                "bounds": {"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.3},
                "visual_role": "example",
                "visual_message": "A test diagram.",
                "what_it_shows": "A simple frame.",
                "parts_unknown_reason": "not_applicable",
                "pedagogical_intent": {
                    "primary": "demonstrate",
                    "secondary": [],
                    "what": "Test visual",
                    "how": "Show it",
                    "sequence_role": "opener",
                    "learner_action": "Look",
                    "outcome_ids": ["outcome-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "session_id": "session-1",
                "review_state": "reviewed",
                "approval_state": "approved",
            },
            {
                "unit_id": "diagram-1",
                "unit_type": "diagram",
                "source_id": "src",
                "parent_id": "region-1",
                "locator": {
                    "slide": 1,
                    "shape_name": "Picture 1",
                    "chunk_id": "src#s01#c01",
                    "bbox": {"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.3},
                },
                "bounds": {"x": 0.1, "y": 0.1, "width": 0.3, "height": 0.3},
                "visual_role": "process",
                "visual_message": "A test build step.",
                "what_it_shows": "A frame with two pins.",
                "parts_unknown_reason": "unreviewed",
                "diagram_type": "build_step",
                "pedagogical_intent": {
                    "primary": "demonstrate",
                    "secondary": [],
                    "what": "Test build step",
                    "how": "Show it",
                    "sequence_role": "opener",
                    "learner_action": "Look",
                    "outcome_ids": ["outcome-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "session_id": "session-1",
                "review_state": "reviewed",
                "approval_state": "approved",
            },
            {
                "unit_id": "activity-1",
                "unit_type": "activity",
                "source_id": "src",
                "parent_id": None,
                "locator": {"slide": 1, "chunk_id": "src#s01#c01"},
                "session_id": "session-1",
                "activity_kind": "curriculum_task",
                "activity_role": "activity",
                "title": "Activity 1",
                "sequence": 1,
                "source_unit_ids": ["slide-1"],
                "tasks": [
                    {
                        "task_id": "activity-1#t01",
                        "text": "Build the frame.",
                        "locator": {"slide": 1},
                    }
                ],
                "required_build_steps": ["build-1"],
                "related_build_steps": [],
                "required_visual_ids": ["diagram-1"],
                "pedagogical_intent": {
                    "primary": "build_code",
                    "secondary": [],
                    "what": "Test activity",
                    "how": "Build it",
                    "sequence_role": "activity",
                    "learner_action": "Build",
                    "outcome_ids": ["outcome-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "review_state": "needs_review",
                "approval_state": "candidate",
            },
        ],
        "topic_alignment": [
            {
                "activity_unit_id": "activity-1",
                "build_step_unit_id": "build-1",
                "evidence": {
                    "source_id": "src",
                    "page": 1,
                    "span": "Build the frame.",
                },
                "confidence": 0.9,
                "review_state": "needs_review",
            }
        ],
        "governance": [
            {
                "principle": "transparency/explainability",
                "concern": "Test",
                "safeguard": "Test",
                "owner": "Test",
                "review_state": "reviewed",
            }
        ],
    }


def load_document(document: dict):
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "ontology.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        return load_content_ontology(path)


class ContentOntology14Tests(unittest.TestCase):
    def test_schema_1_4_loads(self) -> None:
        ontology = load_document(base_ontology())
        self.assertEqual(ontology.schema_version, "1.4")
        self.assertEqual(ontology.topic_alignment[0].confidence, 0.9)
        self.assertEqual(ontology.sessions[0].session_arc[0]["unit_id"], "slide-1")

    def test_null_session_requires_reason(self) -> None:
        document = base_ontology()
        document["units"][0]["session_id"] = None
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_session_id_must_match_outcomes(self) -> None:
        document = base_ontology()
        document["sessions"].append(
            {
                "session_id": "session-2",
                "number": 2,
                "title": "Other",
                "outcome_ids": [],
                "session_arc": [
                    {"sequence_role": "opener", "unit_id": "slide-1"}
                ],
            }
        )
        document["units"][0]["session_id"] = "session-2"
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_curriculum_task_requires_slide_source(self) -> None:
        document = base_ontology()
        document["units"][4]["source_unit_ids"] = ["build-1"]
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_reviewed_visual_requires_description(self) -> None:
        document = base_ontology()
        del document["units"][2]["what_it_shows"]
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_topic_alignment_must_resolve(self) -> None:
        document = base_ontology()
        document["topic_alignment"][0]["build_step_unit_id"] = "missing"
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_session_arc_must_match_session(self) -> None:
        document = base_ontology()
        document["units"][1]["session_id"] = None
        document["units"][1]["sessionless_reason"] = "supplemental"
        document["sessions"][0]["session_arc"][0]["unit_id"] = "build-1"
        with self.assertRaises(ContentOntologyError):
            load_document(document)

    def test_sessionless_reason_is_validated(self) -> None:
        document = base_ontology()
        document["units"][1]["session_id"] = None
        document["units"][1]["sessionless_reason"] = "bogus"
        with self.assertRaises(ContentOntologyError):
            load_document(document)


if __name__ == "__main__":
    unittest.main()
