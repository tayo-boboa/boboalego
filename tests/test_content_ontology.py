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
                "locator": {"page": 1},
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
            "locator": {"page": 1, "bbox": [0.1, 0.1, 0.5, 0.4]},
            "pedagogical_intent": None,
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


if __name__ == "__main__":
    unittest.main()
