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
    ContentOntology,
    ContentOntologyError,
    load_content_ontology,
)


def minimal_ontology() -> dict:
    return {
        "schema_version": "1.0",
        "program_purpose": (
            "To transform our culture by creating a world where science and "
            "technology are celebrated and young people dream of becoming "
            "science and technology leaders."
        ),
        "sources": [
            {
                "source_id": "session-guide",
                "kind": "guide",
                "authority_role": "curriculum_authority",
                "label": "bioglow-Team-Session-Guide.pdf",
                "source_hash": "abc123",
                "rights_status": "local",
                "approval_state": "approved",
            },
            {
                "source_id": "slides-5",
                "kind": "slides",
                "authority_role": "instructional_delivery",
                "label": "Session 5 slides",
                "source_hash": "def456",
                "rights_status": "local",
                "approval_state": "approved",
            },
        ],
        "sessions": [
            {
                "session_id": "session-5",
                "number": 5,
                "title": "Science Helpers",
                "outcome_ids": ["outcome-5-1"],
            }
        ],
        "outcomes": [
            {
                "outcome_id": "outcome-5-1",
                "text": "Explain how scientists help the rainforest.",
                "source_id": "session-guide",
                "review_state": "source_stated",
            }
        ],
        "units": [
            {
                "unit_id": "slides-5#s1",
                "unit_type": "slide",
                "source_id": "slides-5",
                "parent_id": None,
                "locator": {"page": 1, "slide": 1},
                "pedagogical_intent": {
                    "primary": "define_explain",
                    "secondary": [],
                    "what": "Scientists study the rainforest.",
                    "how": "Define and show examples.",
                    "sequence_role": "opening",
                    "learner_action": "Listen and recall.",
                    "outcome_ids": ["outcome-5-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "assistant_intents": ["explain"],
                "timing": {
                    "source_stated_seconds": None,
                    "estimate_seconds": None,
                    "estimate_reviewer": None,
                },
                "review_state": "source_stated",
                "visual_role": None,
                "visual_message": None,
                "bounds": None,
            }
        ],
        "governance": [
            {
                "principle": "transparency/explainability",
                "concern": "Children may not understand why an answer is given.",
                "safeguard": "Cite sources in child-friendly language.",
                "owner": "coach",
                "review_state": "needs_review",
            }
        ],
    }


def write_ontology(raw: dict) -> Path:
    directory = Path(tempfile.mkdtemp())
    path = directory / "ontology.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


class LoadContentOntologyTests(unittest.TestCase):
    def test_minimal_valid_ontology_loads_into_graph(self) -> None:
        path = write_ontology(minimal_ontology())

        ontology = load_content_ontology(path)

        self.assertIsInstance(ontology, ContentOntology)
        self.assertEqual(ontology.schema_version, "1.0")
        self.assertEqual(len(ontology.sources), 2)
        self.assertEqual(len(ontology.sessions), 1)
        self.assertEqual(len(ontology.outcomes), 1)
        self.assertEqual(len(ontology.units), 1)
        self.assertEqual(len(ontology.governance), 1)
        self.assertEqual(ontology.units[0].pedagogical_intent.primary, "define_explain")


class ContentAudienceTests(unittest.TestCase):
    def test_legacy_records_load_with_unknown_audience(self) -> None:
        ontology = load_content_ontology(write_ontology(minimal_ontology()))

        self.assertEqual(ontology.sources[0].audience, "unknown")
        self.assertEqual(ontology.units[0].audience, "unknown")
        self.assertEqual(ontology.effective_audience("slides-5#s1"), "unknown")

    def test_source_audience_is_default_and_unit_override_wins(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sources"][1]["audience"] = "coach"
        ontology = load_content_ontology(write_ontology(raw))

        self.assertEqual(ontology.audience_for_source("slides-5"), "coach")
        self.assertEqual(ontology.effective_audience("slides-5#s1"), "coach")

        raw["units"][0]["audience"] = "learner"
        ontology = load_content_ontology(write_ontology(raw))

        self.assertEqual(ontology.effective_audience("slides-5#s1"), "learner")

    def test_invalid_audience_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sources"][0]["audience"] = "child"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))


class Version12ContractTests(unittest.TestCase):
    def test_1_2_accepts_caregiver_audience_and_supplemental_kind(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["schema_version"] = "1.2"
        raw["sources"].append(
            {
                "source_id": "family-notes",
                "kind": "supplemental",
                "authority_role": "supplemental",
                "label": "Family engagement notes",
                "source_hash": "family789",
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "caregiver",
            }
        )

        ontology = load_content_ontology(write_ontology(raw))

        source = next(
            item for item in ontology.sources if item.source_id == "family-notes"
        )
        self.assertEqual(source.kind, "supplemental")
        self.assertEqual(source.audience, "caregiver")

    def test_legacy_versions_reject_1_2_audience_values(self) -> None:
        for version in ("1.0", "1.1"):
            with self.subTest(version=version):
                raw = copy.deepcopy(minimal_ontology())
                raw["schema_version"] = version
                raw["sources"][0]["audience"] = "caregiver"

                with self.assertRaises(ContentOntologyError):
                    load_content_ontology(write_ontology(raw))

    def test_legacy_versions_reject_supplemental_source_kind(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["schema_version"] = "1.1"
        raw["sources"][0]["kind"] = "supplemental"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

def visual_ontology() -> dict:
    raw = minimal_ontology()
    raw["schema_version"] = "1.1"
    raw["sources"].extend(
        [
            {
                "source_id": "build-text-2",
                "kind": "build",
                "authority_role": "build_authority",
                "label": "Book 2 build instructions",
                "source_hash": "build789",
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "learner",
            },
            {
                "source_id": "vision-5",
                "kind": "vision",
                "authority_role": "instructional_delivery",
                "label": "Session 5 slide visuals",
                "source_hash": "vision123",
                "rights_status": "provided",
                "approval_state": "approved",
                "audience": "learner",
            },
        ]
    )
    raw["units"].extend(
        [
            {
                "unit_id": "slides-5#s1-region1",
                "unit_type": "region",
                "source_id": "vision-5",
                "parent_id": "slides-5#s1",
                "locator": {
                    "slide": 1,
                    "shape_name": "Rectangle 3",
                    "chunk_id": "slides-5#s1#c02",
                    "bbox": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
                },
                "pedagogical_intent": {
                    "primary": "define_explain",
                    "secondary": [],
                    "what": "A lift platform.",
                    "how": "Point at the diagram.",
                    "sequence_role": "example",
                    "learner_action": "Observe the platform.",
                    "outcome_ids": ["outcome-5-1"],
                    "no_direct_outcome": False,
                    "no_direct_outcome_rationale": None,
                },
                "assistant_intents": ["explain"],
                "timing": {},
                "review_state": "source_stated",
                "visual_role": "process",
                "visual_message": "A lift platform assembled from beams.",
                "bounds": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            },
            {
                "unit_id": "build-text-2#p012-step1",
                "unit_type": "build_step",
                "source_id": "build-text-2",
                "parent_id": None,
                "locator": {"page": 12, "step": "1", "bag": 7},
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
    raw["visual_context_links"] = [
        {
            "visual_unit_id": "slides-5#s1-region1",
            "build_step_id": "build-text-2#p012-step1",
            "visual_locator": {
                "slide": 1,
                "shape_name": "Rectangle 3",
                "chunk_id": "slides-5#s1#c02",
                "bbox": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.4},
            },
            "build_locator": {"page": 12, "step": "1", "bag": 7},
            "context_kind": "instruction_derived",
            "review_state": "source_stated",
            "evidence": {
                "source_id": "build-text-2",
                "page": 12,
                "step": "1",
            },
        }
    ]
    return raw


class VisualContextLinkTests(unittest.TestCase):
    def test_valid_link_preserves_both_locators_and_kind(self) -> None:
        ontology = load_content_ontology(write_ontology(visual_ontology()))

        self.assertEqual(len(ontology.visual_context_links), 1)
        link = ontology.visual_context_links[0]
        self.assertEqual(link.visual_unit_id, "slides-5#s1-region1")
        self.assertEqual(link.build_step_id, "build-text-2#p012-step1")
        self.assertEqual(link.context_kind, "instruction_derived")
        self.assertEqual(link.review_state, "source_stated")
        self.assertEqual(link.visual_locator.get("slide"), 1)
        self.assertEqual(link.build_locator.get("page"), 12)
        self.assertEqual(link.evidence.get("step"), "1")

    def test_dangling_build_step_is_rejected(self) -> None:
        raw = visual_ontology()
        raw["visual_context_links"][0]["build_step_id"] = "build-text-2#missing"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_invalid_context_kind_is_rejected(self) -> None:
        raw = visual_ontology()
        raw["visual_context_links"][0]["context_kind"] = "observed"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_link_to_non_visual_unit_is_rejected(self) -> None:
        raw = visual_ontology()
        raw["visual_context_links"][0]["visual_unit_id"] = "slides-5#s1"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_evidence_without_locator_is_rejected(self) -> None:
        raw = visual_ontology()
        raw["visual_context_links"][0]["evidence"] = {"source_id": "build-text-2"}

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))


class ContentSourceAndLocatorValidationTests(unittest.TestCase):
    def test_outcome_source_must_resolve(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["outcomes"][0]["source_id"] = "missing-source"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_source_requires_identity_and_content_hash(self) -> None:
        for field in ("source_id", "source_hash"):
            with self.subTest(field=field):
                raw = copy.deepcopy(minimal_ontology())
                raw["sources"][0][field] = ""

                with self.assertRaises(ContentOntologyError):
                    load_content_ontology(write_ontology(raw))

    def test_unit_locator_must_match_its_type(self) -> None:
        cases = [
            ("slide", {"page": 9}),
            ("page", {"slide": 9}),
            ("build_step", {"page": 9}),
            ("transcript_window", {"end": 9.0}),
        ]
        for unit_type, locator in cases:
            with self.subTest(unit_type=unit_type):
                raw = copy.deepcopy(minimal_ontology())
                if unit_type == "slide":
                    raw["units"][0]["locator"] = locator
                else:
                    raw["units"].append(
                        {
                            "unit_id": f"slides-5#{unit_type}-1",
                            "unit_type": unit_type,
                            "source_id": "slides-5",
                            "parent_id": None,
                            "locator": locator,
                            "pedagogical_intent": None,
                            "assistant_intents": [],
                            "timing": {},
                            "review_state": "source_stated",
                            "visual_role": None,
                            "visual_message": None,
                            "bounds": None,
                        }
                    )

                with self.assertRaises(ContentOntologyError):
                    load_content_ontology(write_ontology(raw))

    def test_transcript_window_requires_ordered_numeric_bounds(self) -> None:
        cases = [
            {"start": 10.0, "end": 5.0},
            {"start": "ten", "end": 5.0},
            {"start": 0.0, "end": True},
        ]
        for locator in cases:
            with self.subTest(locator=locator):
                raw = copy.deepcopy(minimal_ontology())
                raw["units"].append(
                    {
                        "unit_id": "video-5#t-bad",
                        "unit_type": "transcript_window",
                        "source_id": "slides-5",
                        "parent_id": None,
                        "locator": locator,
                        "pedagogical_intent": None,
                        "assistant_intents": [],
                        "timing": {},
                        "review_state": "source_stated",
                        "visual_role": None,
                        "visual_message": None,
                        "bounds": None,
                    }
                )

                with self.assertRaises(ContentOntologyError):
                    load_content_ontology(write_ontology(raw))


class LoadContentOntologyValidationTests(unittest.TestCase):
    def test_invalid_pedagogical_intent_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["pedagogical_intent"]["primary"] = "not_a_real_intent"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_invalid_assistant_intent_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["assistant_intents"] = ["frobnicate"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_unselected_governance_principle_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["governance"][0]["principle"] = "justice"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_governance_missing_safeguard_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        del raw["governance"][0]["safeguard"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_invalid_review_state_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["outcomes"][0]["review_state"] = "maybe"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_multiple_problems_are_reported_together(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["pedagogical_intent"]["primary"] = "nope"
        raw["governance"][0]["principle"] = "risk/benefit assessment"

        with self.assertRaises(ContentOntologyError) as raised:
            load_content_ontology(write_ontology(raw))

        message = str(raised.exception)
        self.assertIn("nope", message)
        self.assertIn("risk/benefit assessment", message)


class LoadContentOntologyReferenceTests(unittest.TestCase):
    def test_duplicate_source_id_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sources"].append(dict(raw["sources"][0]))

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_duplicate_unit_id_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"].append(dict(raw["units"][0]))

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_missing_unit_id_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["unit_id"] = ""

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_dangling_source_reference_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["source_id"] = "does-not-exist"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_dangling_parent_reference_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["parent_id"] = "missing-region"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_dangling_outcome_reference_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["pedagogical_intent"]["outcome_ids"] = ["ghost-outcome"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_slide_missing_primary_intent_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        del raw["units"][0]["pedagogical_intent"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_session_outcome_reference_is_validated(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sessions"][0]["outcome_ids"] = ["ghost-outcome"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))


class LoadContentOntologyVisualTests(unittest.TestCase):
    def _region_unit(self) -> dict:
        return {
            "unit_id": "slides-5#s1#r1",
            "unit_type": "region",
            "source_id": "slides-5",
            "parent_id": "slides-5#s1",
            "locator": {
                "page": 1,
                "slide": 1,
                "shape_name": "Picture 1",
                "chunk_id": "slides-5#s1#c01",
                "bbox": {"x": 0.1, "y": 0.1, "width": 0.5, "height": 0.4},
            },
            "pedagogical_intent": {
                "primary": "demonstrate",
                "secondary": [],
                "what": "The visual demonstrates the outcome.",
                "how": "Show an example.",
                "sequence_role": "Example.",
                "learner_action": "Observe.",
                "outcome_ids": ["outcome-5-1"],
                "no_direct_outcome": False,
                "no_direct_outcome_rationale": None,
            },
            "assistant_intents": [],
            "timing": {},
            "review_state": "reviewed",
            "visual_role": "example",
            "visual_message": "A scientist in the canopy.",
            "bounds": {"x": 0.1, "y": 0.1, "width": 0.5, "height": 0.4},
        }

    def _with_region(self, region: dict) -> Path:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"].append(region)
        return write_ontology(raw)

    def test_valid_region_with_parent_and_bounds_is_accepted(self) -> None:
        ontology = load_content_ontology(self._with_region(self._region_unit()))

        self.assertEqual(len(ontology.units), 2)

    def test_region_without_parent_is_rejected(self) -> None:
        region = self._region_unit()
        region["parent_id"] = None

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))

    def test_out_of_bounds_region_is_rejected(self) -> None:
        region = self._region_unit()
        region["bounds"] = {"x": 0.9, "y": 0.1, "width": 0.5, "height": 0.4}

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))

    def test_zero_width_bounds_is_rejected(self) -> None:
        region = self._region_unit()
        region["bounds"] = {"x": 0.1, "y": 0.1, "width": 0.0, "height": 0.4}

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))

    def test_invalid_visual_role_is_rejected(self) -> None:
        region = self._region_unit()
        region["visual_role"] = "sparkle"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))

    def test_reviewed_interpretation_without_locator_is_rejected(self) -> None:
        region = self._region_unit()
        region["locator"] = {}

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))

    def test_decorative_region_with_message_is_rejected(self) -> None:
        region = self._region_unit()
        region["visual_role"] = "decorative"
        region["visual_message"] = "Look, a decorative tree!"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(self._with_region(region))


class LoadContentOntologySchemaTests(unittest.TestCase):
    def test_invalid_unit_type_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["unit_type"] = "poster"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_invalid_source_kind_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sources"][0]["kind"] = "mystery"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_invalid_source_authority_role_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sources"][0]["authority_role"] = "overlord"

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_duplicate_outcome_id_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["outcomes"].append(dict(raw["outcomes"][0]))

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_duplicate_session_id_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["sessions"].append(dict(raw["sessions"][0]))

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_negative_timing_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["units"][0]["timing"]["source_stated_seconds"] = -5

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_missing_schema_version_is_rejected(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["schema_version"] = ""

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))

    def test_outcome_locator_is_exposed(self) -> None:
        raw = copy.deepcopy(minimal_ontology())
        raw["outcomes"][0]["locator"] = {
            "page": 18,
            "chunk_id": "session-guide#p018#c02",
        }

        ontology = load_content_ontology(write_ontology(raw))

        self.assertEqual(ontology.outcomes[0].locator["page"], 18)
        self.assertEqual(
            ontology.outcomes[0].locator["chunk_id"], "session-guide#p018#c02"
        )


class LoadContentOntologyFacilitationTests(unittest.TestCase):
    def _facilitation_policy(self, **overrides: object) -> dict:
        policy = {
            "stance": "facilitator",
            "moves": ["ask_open_ended_question", "guide_not_tell"],
            "avoid": ["give_answer"],
            "evidence": {
                "source_id": "session-guide",
                "pages": [4, 9],
                "text": "guide and support your team while allowing the children to take ownership",
            },
            "review_state": "source_stated",
        }
        policy.update(overrides)
        return policy

    def _with_facilitation(self, policy: dict) -> dict:
        raw = copy.deepcopy(minimal_ontology())
        raw["facilitation"] = policy
        return raw

    def test_facilitation_policy_loads(self) -> None:
        ontology = load_content_ontology(
            write_ontology(self._with_facilitation(self._facilitation_policy()))
        )

        self.assertIsNotNone(ontology.facilitation)
        assert ontology.facilitation is not None
        self.assertEqual(ontology.facilitation.stance, "facilitator")
        self.assertIn("ask_open_ended_question", ontology.facilitation.moves)
        self.assertIn("give_answer", ontology.facilitation.avoid)

    def test_invalid_facilitation_move_is_rejected(self) -> None:
        policy = self._facilitation_policy(moves=["shout_answer"])

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(self._with_facilitation(policy)))

    def test_invalid_avoid_behavior_is_rejected(self) -> None:
        policy = self._facilitation_policy(avoid=["ignore_child"])

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(self._with_facilitation(policy)))

    def test_facilitation_requires_evidence(self) -> None:
        policy = self._facilitation_policy(evidence={})

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(self._with_facilitation(policy)))

    def test_unit_facilitation_moves_are_exposed(self) -> None:
        raw = self._with_facilitation(self._facilitation_policy())
        raw["units"][0]["facilitation_moves"] = ["ask_open_ended_question"]

        ontology = load_content_ontology(write_ontology(raw))

        self.assertIn("ask_open_ended_question", ontology.units[0].facilitation_moves)

    def test_unit_invalid_facilitation_move_is_rejected(self) -> None:
        raw = self._with_facilitation(self._facilitation_policy())
        raw["units"][0]["facilitation_moves"] = ["shout_answer"]

        with self.assertRaises(ContentOntologyError):
            load_content_ontology(write_ontology(raw))


class LoadContentOntologyCoverageTests(unittest.TestCase):
    def _entry(self, **overrides: object) -> dict:
        entry = {
            "source_kind": "notebook",
            "status": "covered",
            "reason": "Notebook p16 supplies the session task.",
            "unit_ids": ["slides-5#s1"],
        }
        entry.update(overrides)
        return entry

    def _with_coverage(self, coverage: list) -> dict:
        raw = copy.deepcopy(minimal_ontology())
        raw["coverage"] = coverage
        return raw

    def test_coverage_entry_loads(self) -> None:
        ontology = load_content_ontology(
            write_ontology(self._with_coverage([self._entry()]))
        )

        self.assertEqual(len(ontology.coverage), 1)
        self.assertEqual(ontology.coverage[0].source_kind, "notebook")
        self.assertEqual(ontology.coverage[0].status, "covered")

    def test_invalid_coverage_status_is_rejected(self) -> None:
        with self.assertRaises(ContentOntologyError):
            load_content_ontology(
                write_ontology(self._with_coverage([self._entry(status="maybe")]))
            )

    def test_invalid_coverage_source_kind_is_rejected(self) -> None:
        with self.assertRaises(ContentOntologyError):
            load_content_ontology(
                write_ontology(self._with_coverage([self._entry(source_kind="mystery")]))
            )

    def test_coverage_requires_reason(self) -> None:
        with self.assertRaises(ContentOntologyError):
            load_content_ontology(
                write_ontology(self._with_coverage([self._entry(reason="")]))
            )

    def test_coverage_unit_reference_is_validated(self) -> None:
        with self.assertRaises(ContentOntologyError):
            load_content_ontology(
                write_ontology(self._with_coverage([self._entry(unit_ids=["ghost"])]))
            )

    def test_duplicate_coverage_kind_is_rejected(self) -> None:
        with self.assertRaises(ContentOntologyError):
            load_content_ontology(
                write_ontology(self._with_coverage([self._entry(), self._entry()]))
            )


if __name__ == "__main__":
    unittest.main()
